"""Lieferausnahmen bei Merch-Bestellrunden (UX-6b).

Regeln: docs/initiatives/ux-pakete/steckbriefe/MERCH_LIEFERAUSNAHMEN.md (bestaetigt
24.12.2026). Nach Rundenschluss aendert die Verwaltung nie die Runde, sondern einzelne
Bestellungen (M4, M9): Position stornieren, Ersatz anbieten (das Mitglied stimmt zu),
fehlende Menge (Teillieferung) und Ausfall einer Ausfuehrung fuer alle.

Jede Aenderung mit Geldfolge rechnet Warenwert, Zuschuss und Eigenanteil neu
(Regel 10/2026) und setzt das Soll des Offenen Postens auf den neuen Eigenanteil.
Zahlungen und Bankzuordnungen bleiben; was zu viel bezahlt ist, wird
Rueckzahlungsbedarf (keine Ueberweisung). Ein erlassener Posten sperrt Aenderungen
mit Geldfolge; ein bezahlter Posten wird nur geaendert, wenn seine Zahlungen sauber
durch Bankzuordnungen belegt sind (wie bei der BillBro-Korrektur).
"""
from dataclasses import dataclass
from datetime import datetime

from backend.extensions import db
from backend.models.accounting import ClaimStatus, ClaimType, MemberClaim
from backend.models.audit_event import AuditAction
from backend.models.merch_round import (
    MerchOrderChangeKind as CK, MerchOrderChangeState as CS, MerchRoundOrder, MerchRoundOrderChange,
    MerchRoundOrderItem, MerchRoundOrderStatus as OS, MerchRoundStatus as RS,
)
from backend.models.merch_variant import MerchVariant
from backend.services.merch_rounds import (
    Amounts, MerchRoundError, MerchRoundService as S, amounts_for, chf_text, parse_rappen_or_zero,
)

REASONS = {'NICHT_LIEFERBAR': 'Nicht lieferbar', 'AUF_WUNSCH': 'Auf Wunsch, mit Lieferant geklärt'}
MAX_TEXT = 500
# Zeitfenster je Werkzeug (Steckbrief Abschnitt 4); nach Abschluss nichts mehr.
CHANGE_STATUSES = (RS.GESCHLOSSEN, RS.BESTELLT, RS.PREISE_FEST, RS.BELEG_ERLEDIGT, RS.GELIEFERT)
OUTAGE_STATUSES = (RS.BESTELLT, RS.PREISE_FEST, RS.BELEG_ERLEDIGT, RS.GELIEFERT)
MISSING_STATUSES = (RS.BELEG_ERLEDIGT, RS.GELIEFERT)
ERLASSEN_TEXT = 'Der Posten ist erlassen. Zuerst in der Buchhaltung klären.'
EVIDENCE_TEXT = 'Die Zahlungen dieses Postens sind nicht sauber durch Bankzuordnungen belegt. Zuerst in der Buchhaltung klären.'
KIND_TEXT = {CK.STORNO: 'Storniert', CK.ERSATZ: 'Ersatz', CK.FEHLT: 'Fehlt noch',
             CK.NACHLIEFERUNG: 'Nachlieferung', CK.AUSFALL: 'Ausführung fällt aus'}
STATE_TEXT = {CS.ERLEDIGT: '', CS.ANGEBOTEN: 'wartet auf Zustimmung', CS.ANGENOMMEN: 'angenommen',
              CS.ABGELEHNT: 'abgelehnt', CS.ZURUECKGEZOGEN: 'zurückgezogen'}


@dataclass
class ChangePreview:
    """Vorher/Nachher einer Bestellung mit Folge fuers Geld (schreibt nichts)."""
    order: object
    before: Amounts
    after: Amounts
    paid: int
    priced: bool
    blocked: str | None = None

    @property
    def refund_after(self):
        return max(self.paid - self.after.due, 0) if self.priced else 0

    @property
    def open_after(self):
        return max(self.after.due - self.paid, 0) if self.priced else self.after.due

    @property
    def consequence(self):
        """Ein Satz zur Folge fuers Geld."""
        if not self.priced:
            return (f'Dein Anteil ist vorläufig CHF {chf_text(self.after.due)} statt {chf_text(self.before.due)}. '
                    'Ein Offener Posten entsteht erst mit «Preise festlegen».')
        if self.refund_after:
            return (f'CHF {chf_text(self.refund_after)} Rückzahlungsbedarf. Die App überweist nichts: Der Schatzmeister '
                    'zahlt zurück und ordnet den Ausgang im Kontoauszug dieser Forderung zu.')
        if self.after.due > self.before.due and self.paid:
            return f'Nachzahlung CHF {chf_text(self.open_after)} auf demselben Offenen Posten.'
        if self.open_after:
            return f'Offen bleiben CHF {chf_text(self.open_after)}.'
        return 'Nichts offen, nichts zurückzuzahlen.'


class MerchExceptionService:
    # ------------------------------------------------------------------ Lesen
    @staticmethod
    def tools(rnd):
        """Welche Werkzeuge im aktuellen Schritt gehen (Steckbrief Abschnitt 4)."""
        done = S.is_completed(rnd)
        return {
            'change': rnd.status in CHANGE_STATUSES and not done,
            'outage': rnd.status in OUTAGE_STATUSES and not done,
            'missing': rnd.status in MISSING_STATUSES and not done,
        }

    @staticmethod
    def is_priced(order):
        return order.status == OS.VERRECHNET

    @staticmethod
    def open_offer(order):
        return next((c for c in order.changes if c.is_open_offer), None)

    @staticmethod
    def missing_count(order):
        return sum(i.missing_quantity for i in order.items)

    @staticmethod
    def refund_due(order):
        claim = S.claim_for(order)
        return claim.refund_due_rappen if claim is not None else 0

    @staticmethod
    def paid(order):
        claim = S.claim_for(order)
        return claim.net_paid_rappen if claim is not None else 0

    @staticmethod
    def open_count(order):
        """Offene Ausnahmen einer Bestellung: Ersatzangebot, fehlende Menge, Rueckzahlung."""
        E = MerchExceptionService
        return ((1 if E.open_offer(order) else 0) + (1 if E.missing_count(order) else 0)
                + (1 if E.refund_due(order) else 0))

    @staticmethod
    def round_open_count(rnd):
        return sum(MerchExceptionService.open_count(o) for o in S.active_orders(rnd))

    @staticmethod
    def flags(order):
        """Kurze Texte fuer die Personenzeile der Verwaltung."""
        E = MerchExceptionService
        out = []
        if E.open_offer(order):
            out.append('Ersatz angefragt')
        missing = E.missing_count(order)
        if missing:
            out.append(f'{missing} Artikel fehlt' if missing == 1 else f'{missing} Artikel fehlen')
        refund = E.refund_due(order)
        if refund:
            out.append(f'CHF {chf_text(refund)} zurückzahlen')
        claim = S.claim_for(order)
        if claim is not None and claim.paid_rappen and claim.open_rappen and claim.status != ClaimStatus.ERLASSEN:
            out.append(f'Nachzahlung CHF {chf_text(claim.open_rappen)} offen')
        if order.items and order.item_count == 0:
            out.append('alles storniert')
        return out

    @staticmethod
    def round_summary(rnd):
        """Zahlen fuer «Jetzt zu tun»: wartende Angebote, fehlende Artikel, Rueckzahlungen."""
        E = MerchExceptionService
        orders = S.active_orders(rnd)
        return {
            'offers': sum(1 for o in orders if E.open_offer(o)),
            'missing': sum(E.missing_count(o) for o in orders),
            'refund': sum(E.refund_due(o) for o in orders),
        }

    @staticmethod
    def history(order):
        return sorted(order.changes, key=lambda c: (c.created_at, c.id), reverse=True)

    @staticmethod
    def change_text(change):
        """Ein Satz zur Aenderung, wie ihn das Mitglied liest."""
        if change.kind == CK.ERSATZ:
            return (f'{change.item_label} → {change.replacement_label}, '
                    f'CHF {chf_text(change.replacement_price_rappen)}')
        if change.kind == CK.FEHLT:
            return f'{change.item_label}: {change.quantity} kommt später' if change.quantity == 1 else \
                f'{change.item_label}: {change.quantity} kommen später'
        if change.kind == CK.NACHLIEFERUNG:
            return f'{change.item_label}: {change.quantity} nachgeliefert'
        reason = REASONS.get(change.reason_kind, 'Ausführung fällt aus' if change.kind == CK.AUSFALL else '')
        qty = f'{change.quantity} × ' if change.quantity > 1 else ''
        return f'{qty}{change.item_label}: {reason.lower() if reason else "storniert"}'

    @staticmethod
    def kind_text(change):
        return KIND_TEXT[change.kind]

    @staticmethod
    def state_text(change):
        return STATE_TEXT[change.state]

    @staticmethod
    def cancelled_rows(order):
        """Gestrichene Positionen fuer «Deine Bestellung»: Menge 0, Grund aus dem Verlauf."""
        rows = []
        for item in order.items:
            if item.quantity:
                continue
            last = next((c for c in sorted(order.changes, key=lambda c: c.id, reverse=True)
                         if c.round_item_id == item.round_item_id and c.kind in (CK.STORNO, CK.AUSFALL, CK.ERSATZ)
                         and c.state in (CS.ERLEDIGT, CS.ANGENOMMEN)), None)
            if last is None:
                why = 'storniert'
            elif last.kind == CK.ERSATZ:
                why = f'ersetzt durch {last.replacement_label}'
            elif last.kind == CK.AUSFALL:
                why = 'storniert: Ausführung fällt aus'
            else:
                why = 'storniert: ' + REASONS.get(last.reason_kind, '').lower()
            rows.append((item, why))
        return rows

    @staticmethod
    def offers_for_member(member):
        """Offene Ersatzangebote des Mitglieds (Dashboard «Zu erledigen»)."""
        return (MerchRoundOrderChange.query.join(MerchRoundOrder)
                .filter(MerchRoundOrder.member_id == member.id, MerchRoundOrderChange.kind == CK.ERSATZ,
                        MerchRoundOrderChange.state == CS.ANGEBOTEN)
                .order_by(MerchRoundOrderChange.id).all())

    @staticmethod
    def replacement_choices(order):
        """Ausfuehrungen aus dem Sortiment als Ersatz (aktiv, nicht schon in der Bestellung)."""
        taken = {i.round_item.variant_id for i in order.items if i.quantity}
        return [(a, [v for v in vs if v.id not in taken]) for a, vs in S.catalogue_choices()
                if any(v.id not in taken for v in vs)]

    # ------------------------------------------------------------ Vorschau
    @staticmethod
    def _project(order, rnd, quantities=None, extra=None):
        """Betraege nach einer Aenderung. quantities: {order_item_id: neue Menge};
        extra: (Menge, Preis) einer neuen Position."""
        quantities = quantities or {}
        goods = sum(quantities.get(i.id, i.quantity) * i.price_rappen for i in order.items)
        if extra:
            goods += extra[0] * extra[1]
        return amounts_for(goods, rnd.subsidy_rappen)

    @staticmethod
    def _blocked(order, due_after):
        """Grund, warum eine Aenderung mit Geldfolge nicht geht (oder None)."""
        claim = S.claim_for(order)
        if claim is None or not MerchExceptionService.is_priced(order) or due_after == claim.expected_rappen:
            return None
        if claim.status == ClaimStatus.ERLASSEN:
            return ERLASSEN_TEXT
        if claim.paid_rappen or claim.refunded_rappen:
            from backend.services.accounting import AccountingValidationError
            from backend.services.claim_payment_evidence import ClaimPaymentEvidence
            try:
                ClaimPaymentEvidence.validate(claim)
            except AccountingValidationError:
                return EVIDENCE_TEXT
        return None

    @staticmethod
    def _preview(order, rnd, quantities=None, extra=None):
        E = MerchExceptionService
        before = Amounts(order.goods_rappen, order.subsidy_rappen, order.due_rappen)
        after = E._project(order, rnd, quantities, extra)
        return ChangePreview(order=order, before=before, after=after, paid=E.paid(order),
                             priced=E.is_priced(order), blocked=E._blocked(order, after.due))

    @staticmethod
    def _order_item(order, order_item_id):
        item = next((i for i in order.items if i.id == order_item_id), None)
        if item is None:
            raise MerchRoundError('Position nicht gefunden. Seite neu laden.')
        return item

    @staticmethod
    def parse_cancel(order, form):
        """Formular «Position stornieren» -> (Position, Menge, Grundart, Text)."""
        errors = {}
        try:
            item = MerchExceptionService._order_item(order, int(form.get('item_id') or 0))
        except (TypeError, ValueError):
            raise MerchRoundError('Position wählen.', {'item_id': 'Position wählen.'}) from None
        raw = (form.get('quantity') or '').strip()
        qty = int(raw) if raw.isdigit() else 0
        if not 1 <= qty <= item.quantity:
            errors['quantity'] = f'Menge 1 bis {item.quantity}.' if item.quantity else 'Diese Position ist schon storniert.'
        reason_kind = form.get('reason_kind') or ''
        if reason_kind not in REASONS:
            errors['reason_kind'] = 'Grund wählen.'
        reason = (form.get('reason') or '').strip()
        if len(reason) > MAX_TEXT:
            errors['reason'] = 'Höchstens 500 Zeichen.'
        if errors:
            raise MerchRoundError('Bitte die markierten Felder prüfen.', errors)
        return item, qty, reason_kind, reason or None

    @staticmethod
    def preview_cancel(order, form):
        item, qty, reason_kind, reason = MerchExceptionService.parse_cancel(order, form)
        preview = MerchExceptionService._preview(order, order.round, {item.id: item.quantity - qty})
        return preview, dict(item=item, quantity=qty, reason_kind=reason_kind, reason=reason)

    @staticmethod
    def parse_offer(order, form):
        """Formular «Ersatz anbieten» -> (Position, Ausfuehrung, Preis, Nachricht)."""
        E = MerchExceptionService
        errors = {}
        try:
            item = E._order_item(order, int(form.get('item_id') or 0))
        except (TypeError, ValueError):
            raise MerchRoundError('Position wählen.', {'item_id': 'Position wählen.'}) from None
        if not item.quantity:
            errors['item_id'] = 'Diese Position ist schon storniert.'
        variant = None
        try:
            variant = db.session.get(MerchVariant, int(form.get('variant_id') or 0))
        except (TypeError, ValueError):
            pass
        allowed = {v.id for _a, vs in E.replacement_choices(order) for v in vs}
        if variant is None or variant.id not in allowed:
            errors['variant_id'] = 'Ersatz-Ausführung aus dem Sortiment wählen (nicht schon in der Bestellung).'
        price = None
        if E.is_priced(order):
            try:
                price = parse_rappen_or_zero(form.get('price'), 'Preis')
            except MerchRoundError:
                errors['price'] = 'Effektiven Preis in CHF eingeben, z.B. 65.00.'
        elif variant is not None:
            price = variant.supplier_price_rappen
        message = (form.get('message') or '').strip()
        if len(message) > MAX_TEXT:
            errors['message'] = 'Höchstens 500 Zeichen.'
        if errors:
            raise MerchRoundError('Bitte die markierten Felder prüfen.', errors)
        return item, variant, price, message or None

    @staticmethod
    def preview_offer(order, form):
        item, variant, price, message = MerchExceptionService.parse_offer(order, form)
        preview = MerchExceptionService._preview(order, order.round, {item.id: 0}, (item.quantity, price))
        return preview, dict(item=item, variant=variant, price=price, message=message)

    @staticmethod
    def offer_preview(change):
        """Folge eines offenen Angebots, wie das Mitglied sie sieht (aktueller Stand)."""
        order = change.order
        item = next((i for i in order.items if i.round_item_id == change.round_item_id), None)
        if item is None:
            return None
        return MerchExceptionService._preview(order, order.round, {item.id: item.quantity - change.quantity},
                                              (change.quantity, change.replacement_price_rappen))

    @staticmethod
    def preview_outage(rnd, round_item_id):
        """Vorschau «Ausfuehrung faellt aus»: je betroffene Bestellung Vorher/Nachher."""
        rows = []
        for order in sorted(S.active_orders(rnd), key=lambda o: o.member.display_spirit_rufname.lower()):
            item = next((i for i in order.items if i.round_item_id == round_item_id and i.quantity), None)
            if item is not None:
                rows.append(MerchExceptionService._preview(order, rnd, {item.id: 0}))
        return rows

    # ----------------------------------------------------------- Schreiben
    @staticmethod
    def _locked(actor, round_id, order_id, statuses, message):
        S._require_manager(actor)
        rnd = S._lock(round_id)
        S._expect(rnd, *statuses, message=message)
        if S.is_completed(rnd):
            raise MerchRoundError('Die Runde ist abgeschlossen. Änderungen gehen nicht mehr.')
        order = (MerchRoundOrder.query.filter_by(id=order_id, round_id=rnd.id)
                 .populate_existing().with_for_update().first())
        if order is None or order.status == OS.STORNIERT:
            raise MerchRoundError('Bestellung nicht gefunden.')
        return rnd, order

    @staticmethod
    def _settle(order, rnd):
        """Betraege neu und Offenen Posten nachfuehren. Fehler: nichts gespeichert."""
        E = MerchExceptionService
        priced = E.is_priced(order)
        S._recompute(order, rnd.subsidy_rappen, final=priced)
        if not priced:
            return
        claim = MemberClaim.query.filter_by(merch_round_order_id=order.id, claim_type=ClaimType.MERCH) \
            .populate_existing().with_for_update().first()
        if claim is None:
            if order.due_rappen > 0:
                db.session.add(MemberClaim(member_id=order.member_id, claim_type=ClaimType.MERCH,
                                           merch_round_order_id=order.id, expected_rappen=order.due_rappen,
                                           note=f'Merch {rnd.title}'[:255]))
            return
        if claim.expected_rappen == order.due_rappen:
            return
        blocked = E._blocked(order, order.due_rappen)
        if blocked:
            raise MerchRoundError(blocked)
        claim.expected_rappen = order.due_rappen
        db.session.flush()
        claim.sync_payment_status()

    @staticmethod
    def _record(actor, order, kind, state, item, quantity, before, *, reason_kind=None, reason=None,
                message=None, variant=None, price=None, paid=0):
        change = MerchRoundOrderChange(
            order_id=order.id, kind=kind, state=state, reason_kind=reason_kind, reason=reason, message=message,
            round_item_id=item.round_item_id, item_label=item.round_item.label, quantity=quantity,
            replacement_variant_id=variant.id if variant else None,
            replacement_label=f'{variant.article.name} {variant.color} · {variant.size}' if variant else None,
            replacement_price_rappen=price, goods_before_rappen=before.goods, goods_after_rappen=order.goods_rappen,
            due_before_rappen=before.due, due_after_rappen=order.due_rappen, paid_rappen=paid,
            created_by_id=actor.id)
        db.session.add(change)
        db.session.flush()
        if change not in order.changes:
            order.changes.append(change)
        S._audit(actor, AuditAction.MERCH_ROUND_ORDER_CHANGE, order.round, order=order.id, change=change.id,
                 kind=kind.value, state=state.value, due_before=before.due, due_after=order.due_rappen)
        return change

    @staticmethod
    def _before(order):
        return Amounts(order.goods_rappen, order.subsidy_rappen, order.due_rappen)

    @staticmethod
    def _cancel_qty(item, qty):
        item.quantity -= qty
        item.missing_quantity = min(max(item.missing_quantity - qty, 0), item.quantity)

    @staticmethod
    def _no_open_offer_for(order, round_item_id):
        offer = MerchExceptionService.open_offer(order)
        if offer is not None and offer.round_item_id == round_item_id:
            raise MerchRoundError('Für diese Position wartet ein Ersatzangebot. Zuerst das Angebot zurückziehen.')

    @staticmethod
    def cancel_item(actor, round_id, order_id, form):
        """Position ganz oder teilweise stornieren (Grund Pflicht, das Mitglied sieht ihn)."""
        E = MerchExceptionService

        def work():
            rnd, order = E._locked(actor, round_id, order_id, CHANGE_STATUSES,
                                   'Stornieren geht ab Rundenschluss bis zur Verteilung.')
            item, qty, reason_kind, reason = E.parse_cancel(order, form)
            E._no_open_offer_for(order, item.round_item_id)
            before, paid = E._before(order), E.paid(order)
            E._cancel_qty(item, qty)
            E._settle(order, rnd)
            return E._record(actor, order, CK.STORNO, CS.ERLEDIGT, item, qty, before,
                             reason_kind=reason_kind, reason=reason, paid=paid)
        return S._run(work)

    @staticmethod
    def offer_replacement(actor, round_id, order_id, form):
        """Ersatz anbieten; wirkt erst mit der Zustimmung des Mitglieds (L3). Eines je Bestellung."""
        E = MerchExceptionService

        def work():
            rnd, order = E._locked(actor, round_id, order_id, CHANGE_STATUSES,
                                   'Ersatz anbieten geht ab Rundenschluss bis zur Verteilung.')
            if E.open_offer(order) is not None:
                raise MerchRoundError('Für diese Bestellung wartet schon ein Angebot. Zuerst zurückziehen.')
            item, variant, price, message = E.parse_offer(order, form)
            after = E._project(order, rnd, {item.id: 0}, (item.quantity, price))
            blocked = E._blocked(order, after.due)
            if blocked:
                raise MerchRoundError(blocked)
            change = MerchRoundOrderChange(
                order_id=order.id, kind=CK.ERSATZ, state=CS.ANGEBOTEN, message=message,
                round_item_id=item.round_item_id, item_label=item.round_item.label, quantity=item.quantity,
                replacement_variant_id=variant.id,
                replacement_label=f'{variant.article.name} {variant.color} · {variant.size}',
                replacement_price_rappen=price, goods_before_rappen=order.goods_rappen,
                goods_after_rappen=after.goods, due_before_rappen=order.due_rappen, due_after_rappen=after.due,
                paid_rappen=E.paid(order), created_by_id=actor.id)
            db.session.add(change)
            db.session.flush()
            if change not in order.changes:
                order.changes.append(change)
            S._audit(actor, AuditAction.MERCH_ROUND_ORDER_CHANGE, rnd, order=order.id, change=change.id,
                     kind='ERSATZ', state='ANGEBOTEN')
            return change
        change = S._run(work)
        E.notify_offer(change)
        return change

    @staticmethod
    def withdraw_offer(actor, round_id, order_id):
        E = MerchExceptionService

        def work():
            rnd, order = E._locked(actor, round_id, order_id, CHANGE_STATUSES, 'Dieser Schritt passt nicht mehr.')
            offer = E.open_offer(order)
            if offer is None:
                return None
            offer.state, offer.decided_at, offer.decided_by_id = CS.ZURUECKGEZOGEN, datetime.utcnow(), actor.id
            S._audit(actor, AuditAction.MERCH_ROUND_ORDER_CHANGE, rnd, order=order.id, change=offer.id,
                     kind='ERSATZ', state='ZURUECKGEZOGEN')
            return offer
        return S._run(work)

    @staticmethod
    def _member_offer(member, round_id, change_id):
        rnd = S._lock(round_id)
        change = (MerchRoundOrderChange.query.filter_by(id=change_id).populate_existing().with_for_update().first())
        if change is None or change.order.round_id != rnd.id or change.order.member_id != member.id \
                or change.kind != CK.ERSATZ:
            raise MerchRoundError('Angebot nicht gefunden.')
        if change.state != CS.ANGEBOTEN:
            raise MerchRoundError('Dieses Angebot ist nicht mehr offen. Seite neu laden.')
        if rnd.status not in CHANGE_STATUSES or S.is_completed(rnd):
            raise MerchRoundError('Die Runde ist abgeschlossen. Das Angebot gilt nicht mehr.')
        return rnd, change

    @staticmethod
    def accept_offer(member, round_id, change_id):
        """Mitglied nimmt den Ersatz an: wirkt sofort (L3), Betraege und Posten neu."""
        E = MerchExceptionService

        def work():
            rnd, change = E._member_offer(member, round_id, change_id)
            order = MerchRoundOrder.query.filter_by(id=change.order_id).populate_existing().with_for_update().first()
            item = next((i for i in order.items if i.round_item_id == change.round_item_id), None)
            if item is None or item.quantity != change.quantity:
                raise MerchRoundError('Deine Bestellung hat sich inzwischen geändert. Die Verwaltung meldet sich.')
            variant = change.replacement_variant
            before, paid = E._before(order), E.paid(order)
            ri = next((r for r in rnd.items if r.variant_id == variant.id), None)
            if ri is None:
                ri = S._item_from_variant(variant)
                rnd.items.append(ri)
                db.session.flush()
            priced = E.is_priced(order)
            if priced and ri.final_price_rappen is None:
                ri.final_price_rappen = change.replacement_price_rappen
            target = next((i for i in order.items if i.round_item_id == ri.id), None)
            if target is not None and target.quantity:
                raise MerchRoundError('Deine Bestellung hat sich inzwischen geändert. Die Verwaltung meldet sich.')
            if target is None:
                target = MerchRoundOrderItem(round_item_id=ri.id, quantity=0,
                                             submitted_price_rappen=change.replacement_price_rappen)
                order.items.append(target)
            target.quantity, target.missing_quantity = change.quantity, 0
            target.submitted_price_rappen = change.replacement_price_rappen
            target.final_price_rappen = change.replacement_price_rappen if priced else None
            E._cancel_qty(item, change.quantity)
            try:
                E._settle(order, rnd)
            except MerchRoundError:
                raise MerchRoundError('Annehmen geht gerade nicht; die Buchhaltung klärt zuerst etwas. '
                                      'Die Verwaltung meldet sich.') from None
            change.state, change.decided_at, change.decided_by_id = CS.ANGENOMMEN, datetime.utcnow(), member.id
            change.goods_before_rappen, change.due_before_rappen, change.paid_rappen = before.goods, before.due, paid
            change.goods_after_rappen, change.due_after_rappen = order.goods_rappen, order.due_rappen
            S._audit(member, AuditAction.MERCH_ROUND_ORDER_CHANGE, rnd, order=order.id, change=change.id,
                     kind='ERSATZ', state='ANGENOMMEN', due_before=before.due, due_after=order.due_rappen)
            return change
        return S._run(work)

    @staticmethod
    def decline_offer(member, round_id, change_id):
        """Mitglied lehnt ab: Position bleibt, die Verwaltung entscheidet (neues Angebot oder Storno)."""
        E = MerchExceptionService

        def work():
            rnd, change = E._member_offer(member, round_id, change_id)
            change.state, change.decided_at, change.decided_by_id = CS.ABGELEHNT, datetime.utcnow(), member.id
            S._audit(member, AuditAction.MERCH_ROUND_ORDER_CHANGE, rnd, order=change.order_id, change=change.id,
                     kind='ERSATZ', state='ABGELEHNT')
            return change
        return S._run(work)

    @staticmethod
    def set_missing(actor, round_id, order_id, order_item_id, raw):
        """Fehlende Menge setzen (Teillieferung). Weniger als vorher = Nachlieferung. Kein Geld."""
        E = MerchExceptionService

        def work():
            rnd, order = E._locked(actor, round_id, order_id, MISSING_STATUSES,
                                   'Fehlende Mengen gehen ab dem Wareneingang.')
            item = E._order_item(order, order_item_id)
            text = str(raw if raw is not None else '').strip()
            if not text.isdigit() or int(text) > item.quantity:
                raise MerchRoundError(f'Fehlende Menge 0 bis {item.quantity}.', {f'missing-{item.id}': f'0 bis {item.quantity}.'})
            missing = int(text)
            if missing == item.missing_quantity:
                return None
            before = E._before(order)
            if missing < item.missing_quantity:
                kind, qty = CK.NACHLIEFERUNG, item.missing_quantity - missing
            else:
                kind, qty = CK.FEHLT, missing
            item.missing_quantity = missing
            return E._record(actor, order, kind, CS.ERLEDIGT, item, qty, before, paid=E.paid(order))
        return S._run(work)

    @staticmethod
    def outage(actor, round_id, round_item_id, reason):
        """Ausfuehrung faellt aus: fuer alle Bestellungen stornieren (Grund Pflicht)."""
        E = MerchExceptionService
        S._require_manager(actor)
        reason = (reason or '').strip()
        if len(reason) < 3:
            raise MerchRoundError('Grund eingeben (die Mitglieder sehen ihn).', {'reason': 'Grund eingeben.'})
        if len(reason) > MAX_TEXT:
            raise MerchRoundError('Grund höchstens 500 Zeichen.', {'reason': 'Höchstens 500 Zeichen.'})

        def work():
            rnd = S._lock(round_id)
            S._expect(rnd, *OUTAGE_STATUSES, message='«Ausführung fällt aus» geht ab der Lieferantenbestellung bis zur Verteilung.')
            if S.is_completed(rnd):
                raise MerchRoundError('Die Runde ist abgeschlossen. Änderungen gehen nicht mehr.')
            orders = (MerchRoundOrder.query.filter(MerchRoundOrder.round_id == rnd.id,
                                                   MerchRoundOrder.status != OS.STORNIERT)
                      .order_by(MerchRoundOrder.id).populate_existing().with_for_update().all())
            changes = []
            for order in orders:
                item = next((i for i in order.items if i.round_item_id == round_item_id and i.quantity), None)
                if item is None:
                    continue
                E._no_open_offer_for(order, round_item_id)
                before, paid, qty = E._before(order), E.paid(order), item.quantity
                E._cancel_qty(item, qty)
                try:
                    E._settle(order, rnd)
                except MerchRoundError as exc:
                    raise MerchRoundError(f'{order.member.display_spirit_rufname}: {exc}') from None
                changes.append(E._record(actor, order, CK.AUSFALL, CS.ERLEDIGT, item, qty, before,
                                         reason_kind='AUSFALL', reason=reason, paid=paid))
            if not changes:
                raise MerchRoundError('Diese Ausführung ist in keiner Bestellung mehr.')
            return changes
        return S._run(work)

    # ----------------------------------------------------------- Mitteilung
    @staticmethod
    def notify_offer(change):
        """Push nur an die betroffene Person (L9). Fehler blockieren nie."""
        try:
            from backend.models.push_subscription import PushSubscription
            from backend.services.push_notifications import PushNotificationService
            order = change.order
            payload = {
                'title': 'Merch: Ersatz bestätigen',
                'body': f'{change.item_label} ist nicht lieferbar. Angebot: {change.replacement_label}.',
                'icon': '/static/img/pwa/icon-192.png',
                'badge': '/static/img/pwa/badge-96.png',
                'tag': f'merch-offer-{change.id}',
                'data': {'url': f'/member/merch/rounds/{order.round_id}', 'type': 'merch_offer'},
            }
            sent = 0
            for sub in PushSubscription.query.filter_by(member_id=order.member_id, is_active=True).all():
                res = PushNotificationService._send_with_cleanup(sub, payload)
                if isinstance(res, dict) and res.get('success'):
                    sent += 1
            return sent
        except Exception:
            db.session.rollback()
            return 0
