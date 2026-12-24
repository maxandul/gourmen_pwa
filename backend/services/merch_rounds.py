"""Merch-Bestellrunden (UX-6a). Regeln: docs/initiatives/ux-pakete/steckbriefe/MERCH_DATENMODELL.md.

Rechenregeln (bestaetigt 10/2026, keine neue Regel): Warenwert = Summe Menge x Preis;
Zuschuss = kleiner von (Zuschuss je Mitglied, Warenwert); Eigenanteil = Warenwert - Zuschuss.
Vor «Preise festlegen» gelten die vorlaeufigen Preise, danach die effektiven.
Merch bucht nichts selbst: «Preise festlegen» legt je Bestellung mit Eigenanteil > 0
einen Offenen Posten (Art Merch) an; bezahlt wird ueber Kontoauszug wie heute.
Lesen schreibt nie (Schritt 8 «Abgeschlossen» wird berechnet).
"""
import csv
import io
import re
from dataclasses import dataclass, field
from datetime import date, datetime

from backend.extensions import db
from backend.models.accounting import ClaimStatus, ClaimType, MemberClaim
from backend.models.audit_event import AuditAction, AuditEvent
from backend.models.member import Member
from backend.models.merch_article import MerchArticle
from backend.models.merch_round import (
    MerchRound, MerchRoundItem, MerchRoundOrder, MerchRoundOrderItem,
    MerchRoundOrderStatus as OS, MerchRoundStatus as RS,
)
from backend.models.merch_variant import MerchVariant
from backend.services.area_permissions import AreaPermissionService
from backend.services.money import MoneyService

ROUND_STEPS = ['Vorbereiten', 'Bestellungen sammeln', 'Beim Lieferanten bestellen', 'Effektive Preise',
               'Beleg', 'Wareneingang', 'Verteilung', 'Abgeschlossen']
MEMBER_STEPS = ['Bestellen', 'Eingereicht, Preise folgen', 'Bezahlen', 'Abgeschlossen']
STEP_OF_STATUS = {RS.ENTWURF: 1, RS.OFFEN: 2, RS.GESCHLOSSEN: 3, RS.BESTELLT: 4, RS.PREISE_FEST: 5,
                  RS.BELEG_ERLEDIGT: 6, RS.GELIEFERT: 7}
MAX_QUANTITY = 10
MAX_CANCEL_REASON = 500
PAID_STATUSES = (ClaimStatus.BEGLICHEN, ClaimStatus.ERLASSEN)


class MerchRoundError(ValueError):
    """Fachlicher Fehler mit Text fuer die Oberflaeche. Nichts wurde gespeichert."""

    def __init__(self, message, field_errors=None):
        super().__init__(message)
        self.field_errors = field_errors or {}


@dataclass
class Amounts:
    goods: int = 0
    subsidy: int = 0
    due: int = 0


@dataclass
class PricePreview:
    prices: dict = field(default_factory=dict)       # round_item_id -> Rappen
    rows: list = field(default_factory=list)          # (order, vorlaeufig, definitiv)
    totals: tuple = (0, 0)
    claim_count: int = 0
    claim_total: int = 0
    invoice: int | None = None


def amounts_for(goods_rappen, subsidy_per_member):
    """Zuschuss und Eigenanteil zu einem Warenwert (Regel 10/2026)."""
    subsidy = min(max(subsidy_per_member or 0, 0), goods_rappen)
    return Amounts(goods_rappen, subsidy, goods_rappen - subsidy)


def chf_text(rappen):
    """CHF mit Tausendertrennzeichen wie in der Buchhaltung (11’355.00)."""
    return '{:,.2f}'.format((rappen or 0) / 100).replace(',', '’')


def parse_rappen_or_zero(value, label='Betrag'):
    """CHF-Eingabe, 0 erlaubt (Zuschuss, effektiver Preis)."""
    text = str(value if value is not None else '').strip()
    if text.startswith('CHF '):
        text = text[4:].strip()
    if re.fullmatch(r'0+(?:[.,]0{1,2})?', text or 'x'):
        return 0
    try:
        return MoneyService.parse_positive_rappen(text)
    except ValueError:
        raise MerchRoundError(f'{label}: Betrag in CHF mit höchstens zwei Nachkommastellen eingeben.') from None


class MerchRoundService:
    # ------------------------------------------------------------------ Lesen
    @staticmethod
    def step(rnd):
        """Schritt 1-8 der Verwaltung; None fuer abgebrochene Runden."""
        if rnd.status == RS.ABGEBROCHEN:
            return None
        if rnd.status == RS.GELIEFERT and MerchRoundService.is_completed(rnd):
            return 8
        return STEP_OF_STATUS[rnd.status]

    @staticmethod
    def step_label(rnd):
        step = MerchRoundService.step(rnd)
        return 'Abgebrochen' if step is None else ROUND_STEPS[step - 1]

    @staticmethod
    def active_orders(rnd):
        return [o for o in rnd.orders if o.status != OS.STORNIERT]

    @staticmethod
    def claim_for(order):
        claims = [c for c in order.claims if c.claim_type == ClaimType.MERCH]
        return claims[0] if claims else None

    @staticmethod
    def is_paid(order):
        """Bezahlt: Posten beglichen oder erlassen, oder kein Posten noetig (Eigenanteil 0).
        Mit Rueckzahlungsbedarf (UX-6b) erst, wenn der Bankausgang zugeordnet ist."""
        if order.status != OS.VERRECHNET:
            return False
        claim = MerchRoundService.claim_for(order)
        if claim is None:
            return order.due_rappen == 0
        return claim.status in PAID_STATUSES and claim.refund_due_rappen == 0

    @staticmethod
    def has_open_offer(order):
        return any(c.is_open_offer for c in order.changes)

    @staticmethod
    def is_order_done(order):
        """Bestellung erledigt: uebergeben (oder nichts mehr zu uebergeben), bezahlt, nichts fehlt,
        kein Ersatzangebot offen (L8)."""
        handed = order.handed_over_at is not None or order.item_count == 0
        return (handed and MerchRoundService.is_paid(order) and not any(i.missing_quantity for i in order.items)
                and not MerchRoundService.has_open_offer(order))

    @staticmethod
    def is_completed(rnd):
        if rnd.status != RS.GELIEFERT:
            return False
        return all(MerchRoundService.is_order_done(o) for o in MerchRoundService.active_orders(rnd))

    @staticmethod
    def open_round():
        return MerchRound.query.filter_by(status=RS.OFFEN).order_by(MerchRound.opened_at.desc()).first()

    @staticmethod
    def order_of(rnd, member):
        return MerchRoundOrder.query.filter_by(round_id=rnd.id, member_id=member.id).first()

    @staticmethod
    def totals(rnd):
        orders = MerchRoundService.active_orders(rnd)
        return Amounts(sum(o.goods_rappen for o in orders), sum(o.subsidy_rappen for o in orders),
                       sum(o.due_rappen for o in orders))

    @staticmethod
    def members_without_order(rnd):
        ordered = {o.member_id for o in MerchRoundService.active_orders(rnd)}
        members = Member.query.filter_by(is_active=True).all()
        rest = [m for m in members if m.id not in ordered]
        return sorted(rest, key=lambda m: m.display_spirit_rufname.lower())

    @staticmethod
    def active_member_count():
        return Member.query.filter_by(is_active=True).count()

    @staticmethod
    def collect_list(rnd):
        """Sammelliste: Menge je Ausfuehrung ueber alle nicht stornierten Bestellungen."""
        qty = {}
        for order in MerchRoundService.active_orders(rnd):
            for item in order.items:
                qty[item.round_item_id] = qty.get(item.round_item_id, 0) + item.quantity
        rows = [(ri, qty[ri.id]) for ri in rnd.items if qty.get(ri.id)]
        rows.sort(key=lambda r: (r[0].article_name.lower(), r[0].color.lower(), r[0].size))
        return rows

    @staticmethod
    def collect_csv(rnd):
        out = io.StringIO()
        writer = csv.writer(out, delimiter=';')
        writer.writerow(['Artikel', 'Farbe', 'Grösse', 'Menge', 'Einkaufspreis CHF', 'Summe CHF'])
        total = 0
        for ri, qty in MerchRoundService.collect_list(rnd):
            line = qty * ri.price_rappen
            total += line
            writer.writerow([ri.article_name, ri.color, ri.size, qty, f'{ri.price_rappen / 100:.2f}', f'{line / 100:.2f}'])
        writer.writerow(['Total', '', '', '', '', f'{total / 100:.2f}'])
        return '\ufeff' + out.getvalue()

    @staticmethod
    def split(rnd):
        """Aufteilung fuer die Buchhaltung (nur Anzeige): 6650 Anteile, 6660 Zuschuss, Differenz."""
        t = MerchRoundService.totals(rnd)
        diff = None if rnd.invoice_rappen is None else rnd.invoice_rappen - t.goods
        return {'goods': t.goods, 'members': t.due, 'subsidy': t.subsidy, 'invoice': rnd.invoice_rappen,
                'difference': diff}

    @staticmethod
    def member_step(order):
        """Schritt 1-4 der eigenen Bestellung."""
        if order is None or order.status == OS.STORNIERT:
            return 1
        if order.status == OS.EINGEREICHT:
            return 2
        if order.round.status == RS.GELIEFERT and MerchRoundService.is_order_done(order):
            return 4
        return 3

    @staticmethod
    def items_by_article(rnd):
        groups = {}
        for ri in rnd.items:
            groups.setdefault(ri.article_name, []).append(ri)
        return list(groups.items())

    @staticmethod
    def catalogue_choices():
        """Aktive Artikel mit aktiven Ausfuehrungen fuer das Rundenformular."""
        articles = MerchArticle.query.filter_by(is_active=True).order_by(MerchArticle.name).all()
        result = []
        for article in articles:
            variants = sorted((v for v in article.variants if v.is_active), key=lambda v: (v.color.lower(), v.size))
            if variants:
                result.append((article, variants))
        return result

    @staticmethod
    def visible_to_member(rnd):
        return rnd.status != RS.ENTWURF

    # ---------------------------------------------------------- Hilfsmittel
    @staticmethod
    def _require_manager(actor):
        if not AreaPermissionService.has_scope(actor, 'merch_manage'):
            raise MerchRoundError('Keine Berechtigung für die Merch-Verwaltung.')

    @staticmethod
    def _lock(round_id):
        rnd = MerchRound.query.filter_by(id=round_id).populate_existing().with_for_update().first()
        if rnd is None:
            raise MerchRoundError('Runde nicht gefunden.')
        return rnd

    @staticmethod
    def _audit(actor, action, rnd, **extra):
        db.session.add(AuditEvent(actor_id=actor.id, action=action, entity='merch_round', entity_id=rnd.id,
                                  extra_json=extra or None))

    @staticmethod
    def _expect(rnd, *statuses, message='Dieser Schritt passt nicht zum Stand der Runde. Seite neu laden.'):
        if rnd.status not in statuses:
            raise MerchRoundError(message)

    @staticmethod
    def _recompute(order, subsidy_per_member, *, final=False):
        goods = sum(i.quantity * (i.final_price_rappen if final else i.submitted_price_rappen) for i in order.items)
        a = amounts_for(goods, subsidy_per_member)
        order.goods_rappen, order.subsidy_rappen, order.due_rappen = a.goods, a.subsidy, a.due

    @staticmethod
    def _run(fn):
        try:
            result = fn()
            db.session.commit()
            return result
        except MerchRoundError:
            db.session.rollback()
            raise
        except Exception:
            db.session.rollback()
            raise

    # ------------------------------------------------- Verwaltung: Runde
    @staticmethod
    def parse_round_form(form, *, catalogue_ids=None):
        errors = {}
        title = (form.get('title') or '').strip()
        if not title:
            errors['title'] = 'Titel eingeben.'
        elif len(title) > 120:
            errors['title'] = 'Höchstens 120 Zeichen.'
        supplier = (form.get('supplier') or '').strip()
        if len(supplier) > 120:
            errors['supplier'] = 'Höchstens 120 Zeichen.'
        description = (form.get('description') or '').strip()
        if len(description) > 2000:
            errors['description'] = 'Höchstens 2000 Zeichen.'
        deadline = None
        raw = (form.get('deadline') or '').strip()
        if raw:
            try:
                deadline = date.fromisoformat(raw)
            except ValueError:
                errors['deadline'] = 'Datum im Format TT.MM.JJJJ wählen.'
        subsidy = None
        try:
            subsidy = parse_rappen_or_zero(form.get('subsidy'), 'Zuschuss')
        except MerchRoundError as exc:
            errors['subsidy'] = str(exc).split(': ', 1)[-1]
        variant_ids = set()
        for raw_id in form.getlist('variant_ids') if hasattr(form, 'getlist') else form.get('variant_ids', []):
            try:
                variant_ids.add(int(raw_id))
            except (TypeError, ValueError):
                errors['variant_ids'] = 'Unbekannte Ausführung.'
        if catalogue_ids is not None and variant_ids - catalogue_ids:
            errors['variant_ids'] = 'Eine gewählte Ausführung ist nicht mehr im Sortiment.'
        data = {'title': title, 'supplier': supplier or None, 'description': description or None,
                'deadline': deadline, 'subsidy_rappen': subsidy, 'variant_ids': variant_ids}
        return data, errors

    @staticmethod
    def save_round(actor, form, round_id=None):
        """Runde anlegen (Entwurf) oder bearbeiten. Rueckgabe: Runde.

        Angebot nur im Entwurf; Titel, Beschreibung, Lieferant, Frist bis zur
        Lieferantenbestellung; Zuschuss bis zur Preisfestlegung (Beitraege der
        Bestellungen rechnen sich dann neu, vorlaeufig).
        """
        MerchRoundService._require_manager(actor)
        catalogue_ids = {v.id for _a, vs in MerchRoundService.catalogue_choices() for v in vs}

        def work():
            rnd = MerchRound(created_by_id=actor.id, status=RS.ENTWURF) if round_id is None else MerchRoundService._lock(round_id)
            if rnd.status not in (RS.ENTWURF, RS.OFFEN, RS.GESCHLOSSEN, RS.BESTELLT):
                raise MerchRoundError('Diese Runde lässt sich nicht mehr bearbeiten.')
            in_draft = rnd.status == RS.ENTWURF
            data, errors = MerchRoundService.parse_round_form(form, catalogue_ids=catalogue_ids if in_draft else None)
            if errors:
                raise MerchRoundError('Bitte die markierten Felder prüfen.', errors)
            if rnd.status in (RS.ENTWURF, RS.OFFEN, RS.GESCHLOSSEN):
                rnd.title, rnd.description = data['title'], data['description']
                rnd.supplier, rnd.deadline = data['supplier'], data['deadline']
            if data['subsidy_rappen'] != rnd.subsidy_rappen:
                rnd.subsidy_rappen = data['subsidy_rappen']
                for order in MerchRoundService.active_orders(rnd):
                    MerchRoundService._recompute(order, rnd.subsidy_rappen)
            if in_draft:
                MerchRoundService._set_offer(rnd, data['variant_ids'])
            if round_id is None:
                db.session.add(rnd)
            return rnd
        return MerchRoundService._run(work)

    @staticmethod
    def _set_offer(rnd, variant_ids):
        current = {ri.variant_id: ri for ri in rnd.items}
        for variant_id, ri in current.items():
            if variant_id not in variant_ids:
                rnd.items.remove(ri)
        for variant_id in sorted(variant_ids - set(current)):
            variant = db.session.get(MerchVariant, variant_id)
            rnd.items.append(MerchRoundService._item_from_variant(variant))

    @staticmethod
    def _item_from_variant(variant):
        return MerchRoundItem(variant_id=variant.id, article_name=variant.article.name, color=variant.color,
                              size=variant.size, provisional_price_rappen=variant.supplier_price_rappen)

    @staticmethod
    def open(actor, round_id):
        """Entwurf -> offen. Hoechstens eine offene Runde (M8). Preise als Kopie aus dem Sortiment."""
        MerchRoundService._require_manager(actor)

        def work():
            rnd = MerchRoundService._lock(round_id)
            MerchRoundService._expect(rnd, RS.ENTWURF)
            if not rnd.items:
                raise MerchRoundError('Wähle zuerst mindestens eine Ausführung für das Angebot.')
            other = MerchRound.query.filter(MerchRound.status == RS.OFFEN, MerchRound.id != rnd.id).with_for_update().first()
            if other is not None:
                raise MerchRoundError(f'Die Runde «{other.title}» ist noch offen. Es kann nur eine Runde offen sein.')
            for ri in rnd.items:
                variant = ri.variant
                if variant is None or not variant.is_active or not variant.article.is_active:
                    raise MerchRoundError(f'{ri.label} ist nicht mehr im Sortiment. Angebot anpassen.')
                ri.article_name, ri.color, ri.size = variant.article.name, variant.color, variant.size
                ri.provisional_price_rappen = variant.supplier_price_rappen
            rnd.status, rnd.opened_at = RS.OFFEN, datetime.utcnow()
            MerchRoundService._audit(actor, AuditAction.MERCH_ROUND_STEP, rnd, to='OFFEN')
            return rnd
        return MerchRoundService._run(work)

    @staticmethod
    def close(actor, round_id):
        MerchRoundService._require_manager(actor)

        def work():
            rnd = MerchRoundService._lock(round_id)
            MerchRoundService._expect(rnd, RS.OFFEN)
            rnd.status, rnd.closed_at = RS.GESCHLOSSEN, datetime.utcnow()
            MerchRoundService._audit(actor, AuditAction.MERCH_ROUND_STEP, rnd, to='GESCHLOSSEN',
                                     orders=len(MerchRoundService.active_orders(rnd)))
            return rnd
        return MerchRoundService._run(work)

    @staticmethod
    def reopen(actor, round_id):
        """Geschlossen -> offen; eingereichte Bestellungen bleiben eingereicht (M4)."""
        MerchRoundService._require_manager(actor)

        def work():
            rnd = MerchRoundService._lock(round_id)
            MerchRoundService._expect(rnd, RS.GESCHLOSSEN, message='Wieder öffnen geht nur, solange beim Lieferanten nicht bestellt ist.')
            other = MerchRound.query.filter(MerchRound.status == RS.OFFEN, MerchRound.id != rnd.id).with_for_update().first()
            if other is not None:
                raise MerchRoundError(f'Die Runde «{other.title}» ist offen. Es kann nur eine Runde offen sein.')
            rnd.status, rnd.closed_at = RS.OFFEN, None
            MerchRoundService._audit(actor, AuditAction.MERCH_ROUND_STEP, rnd, to='OFFEN', reopened=True)
            return rnd
        return MerchRoundService._run(work)

    @staticmethod
    def mark_ordered(actor, round_id):
        MerchRoundService._require_manager(actor)

        def work():
            rnd = MerchRoundService._lock(round_id)
            MerchRoundService._expect(rnd, RS.GESCHLOSSEN)
            if not MerchRoundService.active_orders(rnd):
                raise MerchRoundError('Die Runde hat keine Bestellungen. Brich sie unter «Weitere Aktionen» ab.')
            rnd.status, rnd.ordered_at = RS.BESTELLT, datetime.utcnow()
            MerchRoundService._audit(actor, AuditAction.MERCH_ROUND_STEP, rnd, to='BESTELLT')
            return rnd
        return MerchRoundService._run(work)

    @staticmethod
    def ordered_items(rnd):
        """Ausfuehrungen, die in nicht stornierten Bestellungen vorkommen (fuer Preise)."""
        return [ri for ri, _qty in MerchRoundService.collect_list(rnd)]

    @staticmethod
    def preview_prices(rnd, form):
        """Effektive Preise lesen und Folgen berechnen (schreibt nichts)."""
        errors, prices = {}, {}
        for ri in MerchRoundService.ordered_items(rnd):
            try:
                prices[ri.id] = parse_rappen_or_zero(form.get(f'price-{ri.id}'), ri.label)
            except MerchRoundError:
                errors[f'price-{ri.id}'] = 'Preis in CHF eingeben, z.B. 32.00 (0 erlaubt).'
        invoice = None
        if (form.get('invoice') or '').strip():
            try:
                invoice = parse_rappen_or_zero(form.get('invoice'), 'Rechnungsbetrag')
            except MerchRoundError:
                errors['invoice'] = 'Betrag in CHF eingeben, z.B. 463.00.'
        if errors:
            raise MerchRoundError('Bitte die markierten Preise prüfen.', errors)
        preview = PricePreview(prices=prices, invoice=invoice)
        pre_total = fin_total = 0
        for order in sorted(MerchRoundService.active_orders(rnd), key=lambda o: o.member.display_spirit_rufname.lower()):
            goods = sum(i.quantity * prices.get(i.round_item_id, 0) for i in order.items)
            final = amounts_for(goods, rnd.subsidy_rappen)
            preview.rows.append((order, order.due_rappen, final.due))
            pre_total += order.due_rappen
            fin_total += final.due
            if final.due > 0:
                preview.claim_count += 1
                preview.claim_total += final.due
        preview.totals = (pre_total, fin_total)
        return preview

    @staticmethod
    def set_prices(actor, round_id, form):
        """In einem Zug: effektive Preise, Betraege, Status verrechnet, Offene Posten (idempotent)."""
        MerchRoundService._require_manager(actor)

        def work():
            rnd = MerchRoundService._lock(round_id)
            MerchRoundService._expect(rnd, RS.BESTELLT, message='Die Preise dieser Runde sind schon festgelegt oder der Schritt passt nicht.')
            preview = MerchRoundService.preview_prices(rnd, form)
            for ri in rnd.items:
                ri.final_price_rappen = preview.prices.get(ri.id)
            now = datetime.utcnow()
            created = 0
            for order in MerchRoundService.active_orders(rnd):
                for item in order.items:
                    # stornierte Positionen (Menge 0, UX-6b) behalten ihren Preis
                    item.final_price_rappen = preview.prices.get(item.round_item_id, item.submitted_price_rappen)
                MerchRoundService._recompute(order, rnd.subsidy_rappen, final=True)
                order.status = OS.VERRECHNET
                if order.due_rappen > 0 and not MemberClaim.query.filter_by(merch_round_order_id=order.id).first():
                    db.session.add(MemberClaim(member_id=order.member_id, claim_type=ClaimType.MERCH,
                                               merch_round_order_id=order.id, expected_rappen=order.due_rappen,
                                               note=f'Merch {rnd.title}'[:255]))
                    created += 1
            rnd.invoice_rappen = preview.invoice
            rnd.status, rnd.priced_at = RS.PREISE_FEST, now
            MerchRoundService._audit(actor, AuditAction.MERCH_ROUND_PRICES_SET, rnd, claims=created,
                                     total=preview.claim_total)
            return created
        return MerchRoundService._run(work)

    RECEIPT_STATUSES = (RS.BESTELLT, RS.PREISE_FEST, RS.BELEG_ERLEDIGT, RS.GELIEFERT)

    @staticmethod
    def can_attach_receipt(rnd):
        """Beleg hochladen ab der Lieferantenbestellung, solange die Runde nicht abgeschlossen ist."""
        return rnd.status in MerchRoundService.RECEIPT_STATUSES and not MerchRoundService.is_completed(rnd)

    @staticmethod
    def attach_receipt(actor, round_id, receipt):
        """Hochgeladenen Beleg der Runde zuordnen (Beleg liegt schon in der Buchhaltung)."""
        MerchRoundService._require_manager(actor)

        def work():
            rnd = MerchRoundService._lock(round_id)
            if not MerchRoundService.can_attach_receipt(rnd):
                raise MerchRoundError('Belege gehören zu einer Runde ab «Beim Lieferanten bestellt» bis zum Abschluss.')
            receipt.merch_round_id = rnd.id
            return receipt
        return MerchRoundService._run(work)

    @staticmethod
    def receipt_done(actor, round_id, invoice_raw=None):
        MerchRoundService._require_manager(actor)

        def work():
            rnd = MerchRoundService._lock(round_id)
            MerchRoundService._expect(rnd, RS.PREISE_FEST)
            if invoice_raw is not None and str(invoice_raw).strip():
                rnd.invoice_rappen = parse_rappen_or_zero(invoice_raw, 'Rechnungsbetrag')
            rnd.status, rnd.receipt_done_at = RS.BELEG_ERLEDIGT, datetime.utcnow()
            MerchRoundService._audit(actor, AuditAction.MERCH_ROUND_STEP, rnd, to='BELEG_ERLEDIGT',
                                     receipts=len(rnd.receipts))
            return rnd
        return MerchRoundService._run(work)

    @staticmethod
    def mark_delivered(actor, round_id):
        MerchRoundService._require_manager(actor)

        def work():
            rnd = MerchRoundService._lock(round_id)
            MerchRoundService._expect(rnd, RS.BELEG_ERLEDIGT)
            rnd.status, rnd.delivered_at = RS.GELIEFERT, datetime.utcnow()
            MerchRoundService._audit(actor, AuditAction.MERCH_ROUND_STEP, rnd, to='GELIEFERT')
            return rnd
        return MerchRoundService._run(work)

    @staticmethod
    def handover(actor, round_id, order_id, *, undo=False):
        """Uebergabe je Bestellung, mit Ruecknahme solange die Runde nicht abgeschlossen ist."""
        MerchRoundService._require_manager(actor)

        def work():
            rnd = MerchRoundService._lock(round_id)
            MerchRoundService._expect(rnd, RS.GELIEFERT, message='Übergeben geht erst, wenn die Ware da ist.')
            order = MerchRoundOrder.query.filter_by(id=order_id, round_id=rnd.id).populate_existing().with_for_update().first()
            if order is None or order.status == OS.STORNIERT:
                raise MerchRoundError('Bestellung nicht gefunden.')
            if undo:
                if MerchRoundService.is_completed(rnd):
                    raise MerchRoundError('Die Runde ist abgeschlossen. Übergaben bleiben stehen.')
                if order.handed_over_at is None:
                    return False
                order.handed_over_at, order.handed_over_by_id = None, None
            else:
                if order.handed_over_at is not None:
                    return False
                order.handed_over_at, order.handed_over_by_id = datetime.utcnow(), actor.id
            MerchRoundService._audit(actor, AuditAction.MERCH_ROUND_HANDOVER, rnd, order=order.id, undo=undo)
            return True
        return MerchRoundService._run(work)

    @staticmethod
    def cancel(actor, round_id, reason):
        """Runde abbrechen bis und mit geschlossen; alle Bestellungen storniert (nicht geloescht)."""
        MerchRoundService._require_manager(actor)
        reason = (reason or '').strip()
        if len(reason) < 3:
            raise MerchRoundError('Grund eingeben (die Mitglieder sehen ihn).', {'reason': 'Grund eingeben.'})
        if len(reason) > MAX_CANCEL_REASON:
            raise MerchRoundError('Grund höchstens 500 Zeichen.', {'reason': 'Höchstens 500 Zeichen.'})

        def work():
            rnd = MerchRoundService._lock(round_id)
            MerchRoundService._expect(rnd, RS.OFFEN, RS.GESCHLOSSEN,
                                      message='Abbrechen geht nur, solange beim Lieferanten nicht bestellt ist.')
            now = datetime.utcnow()
            count = 0
            for order in MerchRoundService.active_orders(rnd):
                order.status, order.cancelled_at = OS.STORNIERT, now
                count += 1
            rnd.status, rnd.cancelled_at, rnd.cancel_reason = RS.ABGEBROCHEN, now, reason
            MerchRoundService._audit(actor, AuditAction.MERCH_ROUND_CANCEL, rnd, orders=count)
            return count
        return MerchRoundService._run(work)

    @staticmethod
    def delete(actor, round_id):
        MerchRoundService._require_manager(actor)

        def work():
            rnd = MerchRoundService._lock(round_id)
            MerchRoundService._expect(rnd, RS.ENTWURF, message='Löschen geht nur im Entwurf.')
            MerchRoundService._audit(actor, AuditAction.MERCH_ROUND_DELETE, rnd, title=rnd.title)
            db.session.delete(rnd)
            return True
        return MerchRoundService._run(work)

    # ------------------------------------------------------- Mitglied
    @staticmethod
    def parse_selection(rnd, form):
        """Formular -> {round_item_id: Menge}. Fehler am Feld; leer ist ein Fehler (A-048)."""
        items = {ri.id: ri for ri in rnd.items}
        selection, errors = {}, {}
        for key in form.keys():
            if not key.startswith('qty-'):
                continue
            try:
                item_id = int(key[4:])
            except ValueError:
                raise MerchRoundError('Unbekannte Ausführung.') from None
            if item_id not in items:
                raise MerchRoundError('Eine Ausführung ist in dieser Runde nicht bestellbar. Seite neu laden.')
            raw = (form.get(key) or '').strip() or '0'
            if not raw.isdigit() or int(raw) > MAX_QUANTITY:
                errors[key] = f'Menge 0 bis {MAX_QUANTITY}.'
                continue
            if int(raw) > 0:
                selection[item_id] = int(raw)
        if errors:
            raise MerchRoundError('Bitte die markierten Mengen prüfen.', errors)
        if not selection:
            raise MerchRoundError('Wähle mindestens einen Artikel.')
        return selection

    @staticmethod
    def selection_amounts(rnd, selection):
        items = {ri.id: ri for ri in rnd.items}
        goods = sum(qty * items[item_id].provisional_price_rappen for item_id, qty in selection.items())
        return amounts_for(goods, rnd.subsidy_rappen)

    @staticmethod
    def selection_rows(rnd, selection):
        items = {ri.id: ri for ri in rnd.items}
        return [(items[i], q) for i, q in selection.items()]

    @staticmethod
    def current_selection(order):
        if order is None or order.status == OS.STORNIERT:
            return {}
        return {i.round_item_id: i.quantity for i in order.items if i.quantity}

    @staticmethod
    def submit(member, round_id, form):
        """Bestellung verbindlich einreichen oder aendern (eine je Runde und Mitglied).

        Rueckgabe 'created', 'changed' oder 'unchanged' (gleiche Auswahl, A-052).
        """
        if not member.is_active:
            raise MerchRoundError('Nur aktive Mitglieder können bestellen.')

        def work():
            rnd = MerchRoundService._lock(round_id)
            MerchRoundService._expect(rnd, RS.OFFEN, message='Die Runde ist nicht mehr offen. Bestellen geht nicht mehr.')
            selection = MerchRoundService.parse_selection(rnd, form)
            order = MerchRoundOrder.query.filter_by(round_id=rnd.id, member_id=member.id).populate_existing().with_for_update().first()
            if order is not None and order.status == OS.EINGEREICHT and MerchRoundService.current_selection(order) == selection:
                return 'unchanged'
            outcome = 'created' if order is None or order.status == OS.STORNIERT else 'changed'
            if order is None:
                order = MerchRoundOrder(round_id=rnd.id, member_id=member.id)
                db.session.add(order)
            items = {ri.id: ri for ri in rnd.items}
            order.items.clear()
            db.session.flush()
            for item_id in sorted(selection):
                order.items.append(MerchRoundOrderItem(round_item_id=item_id, quantity=selection[item_id],
                                                       submitted_price_rappen=items[item_id].provisional_price_rappen))
            order.status, order.cancelled_at, order.submitted_at = OS.EINGEREICHT, None, datetime.utcnow()
            MerchRoundService._recompute(order, rnd.subsidy_rappen)
            return outcome
        return MerchRoundService._run(work)

    @staticmethod
    def cancel_order(member, round_id):
        def work():
            rnd = MerchRoundService._lock(round_id)
            MerchRoundService._expect(rnd, RS.OFFEN, message='Die Runde ist nicht mehr offen. Stornieren geht nicht mehr.')
            order = MerchRoundOrder.query.filter_by(round_id=rnd.id, member_id=member.id).populate_existing().with_for_update().first()
            if order is None or order.status != OS.EINGEREICHT:
                return False
            order.status, order.cancelled_at = OS.STORNIERT, datetime.utcnow()
            return True
        return MerchRoundService._run(work)

    @staticmethod
    def member_orders(member):
        """Eigene Rundenbestellungen, neueste zuerst (ohne Entwuerfe)."""
        return (MerchRoundOrder.query.join(MerchRound).filter(MerchRoundOrder.member_id == member.id,
                                                              MerchRound.status != RS.ENTWURF)
                .order_by(MerchRound.opened_at.desc(), MerchRoundOrder.id.desc()).all())

    @staticmethod
    def member_status_text(order):
        """Kurzer Stand der eigenen Bestellung (Liste, Dashboard)."""
        if order.status == OS.STORNIERT:
            return 'Runde abgebrochen' if order.round.status == RS.ABGEBROCHEN else 'Storniert'
        if MerchRoundService.has_open_offer(order):
            return 'Ersatz bestätigen'
        if order.status == OS.EINGEREICHT:
            return 'Eingereicht, Preise folgen'
        if order.round.status == RS.GELIEFERT and MerchRoundService.is_order_done(order):
            return 'Abgeschlossen'
        claim = MerchRoundService.claim_for(order)
        if claim is not None and claim.refund_due_rappen:
            parts = ['Rückzahlung folgt']
        else:
            parts = ['Bezahlt' if MerchRoundService.is_paid(order) else 'Zahlung offen']
        if order.item_count:
            parts.append('übergeben' if order.handed_over_at is not None else 'Abholung offen')
        missing = sum(i.missing_quantity for i in order.items)
        if missing:
            parts.append(f'{missing} Artikel fehlt noch' if missing == 1 else f'{missing} Artikel fehlen noch')
        return ' · '.join(parts)

    @staticmethod
    def notify_opened(rnd):
        """Eine Push-Mitteilung an alle aktiven Mitglieder mit Push (N9). Fehler blockieren nie."""
        try:
            from backend.models.push_subscription import PushSubscription
            from backend.services.push_notifications import PushNotificationService
            until = f', bestellen bis {rnd.deadline:%d.%m.}' if rnd.deadline else ''
            payload = {
                'title': 'Merch-Runde offen',
                'body': f'{rnd.title}{until}',
                'icon': '/static/img/pwa/icon-192.png',
                'badge': '/static/img/pwa/badge-96.png',
                'tag': f'merch-round-{rnd.id}',
                'data': {'url': f'/member/merch/rounds/{rnd.id}', 'type': 'merch_round_open'},
            }
            subs = (PushSubscription.query.join(Member, Member.id == PushSubscription.member_id)
                    .filter(PushSubscription.is_active.is_(True), Member.is_active.is_(True)).all())
            sent = 0
            for sub in subs:
                res = PushNotificationService._send_with_cleanup(sub, payload)
                if isinstance(res, dict) and res.get('success'):
                    sent += 1
            return sent
        except Exception:
            db.session.rollback()
            return 0
