"""G1 exception plans and financial clarification, never active payment demands."""
from datetime import datetime
from uuid import uuid4
from flask import current_app
from itsdangerous import URLSafeTimedSerializer, BadData

from backend.extensions import db
from backend.models.event import BillPaidBy
from backend.models.accounting import ClaimType, ClaimStatus
from backend.models.billbro_correction_draft import BillBroCorrectionDraft
from backend.services.area_permissions import AreaPermissionService as Permissions
from backend.services.billbro_correction import CorrectionError, digest, record
from backend.services.billbro_drafts import BillBroDraftService
from backend.services.billbro_shares import BillBroShareService
from backend.services.claim_payment_evidence import ClaimPaymentEvidence
from backend.services.accounting import AccountingValidationError
from backend.services.money import MoneyService


class BillBroCreditorChangeService(BillBroDraftService):
    WORKFLOW = 'creditor_change'
    OPEN_STATUSES = ('pending', 'reviewed')

    @staticmethod
    def serializer():
        return URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt='billbro-creditor-plan-v1')

    @staticmethod
    def review_serializer():
        return URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt='billbro-creditor-review-v1')

    @staticmethod
    def require_actor(event, actor):
        if not event or not event.is_visible_to(actor) or not (
                Permissions.can_manage_event(actor, event) or Permissions.has_scope(actor, 'accounting_read')):
            raise CorrectionError('Keine Berechtigung für diesen Ausgleichsentwurf.')

    @staticmethod
    def require_finance(event, actor):
        if not event.is_visible_to(actor) or not Permissions.has_scope(actor, 'accounting_write'):
            raise CorrectionError('Nur die berechtigte Finanzrolle darf den Klärungsstand bestätigen oder zurückgeben.')

    @classmethod
    def pending_state(cls, event_id):
        return [dict(id=d.id, version=digest(record(d))) for d in BillBroCorrectionDraft.query.filter_by(event_id=event_id, workflow=cls.WORKFLOW)
                .filter(BillBroCorrectionDraft.status.in_(cls.OPEN_STATUSES)).order_by(BillBroCorrectionDraft.id)]

    @staticmethod
    def get_plan(event_id, draft_id, lock=False):
        q = BillBroCorrectionDraft.query.filter_by(id=draft_id, event_id=event_id, workflow='creditor_change').populate_existing()
        plan = (q.with_for_update() if lock else q).first()
        if not plan:
            raise CorrectionError('Ausgleichsentwurf nicht gefunden.')
        return plan

    @staticmethod
    def note(value, label, required=False):
        text = (value or '').strip()
        if len(text) > 1000 or (required and not text):
            raise CorrectionError(f'{label}: Vermerk mit 1 bis 1000 Zeichen erforderlich.')
        return text

    @classmethod
    def proposal(cls, form, previous_invoice, parts):
        try:
            mode = BillPaidBy(form.get('paid_by'))
            payer = int(form.get('payer_member_id') or 0) if mode == BillPaidBy.MITGLIED else None
            actual_source = form.get('restaurant_paid_by', 'unknown')
            if actual_source not in ('unknown', 'club', 'member'):
                raise ValueError()
            actual_payer = int(form.get('restaurant_payer_member_id') or 0) if actual_source == 'member' else None
            raw = (form.get('restaurant_paid_amount') or '').strip()
            actual_amount = MoneyService.parse_positive_rappen(raw) if raw else None
            if actual_source == 'unknown' and (actual_amount is not None or form.get('restaurant_payer_member_id')):
                raise ValueError()
            allowed = {p.member_id for p in parts if p.id > 0}
            if any(k.startswith(('covered_', 'clarified_', 'resolution_')) and
                   k not in {f'{prefix}_{mid}' for mid in allowed for prefix in ('covered', 'clarified', 'resolution')}
                   for k in form):
                raise ValueError()
            resolutions = {}
            for mid in sorted(allowed):
                raw = (form.get(f'covered_{mid}') or '').strip()
                amount = MoneyService.parse_nonnegative_rappen(raw) if raw else None
                clarified = form.get(f'clarified_{mid}') == 'yes'
                note = cls.note(form.get(f'resolution_{mid}'), 'Ausgleich je Person')
                if (amount is not None and (not clarified or not note)) or (amount is None and clarified):
                    raise CorrectionError('Anrechnung nur mit ausdrücklicher Klärung, Betrag (auch 0) und Vermerk. Leer bleibt unbekannt.')
                resolutions[str(mid)] = dict(covered=amount, clarified=clarified, note=note)
        except (ValueError, TypeError) as exc:
            if isinstance(exc, CorrectionError):
                raise
            raise CorrectionError('Zahlweg, Personen und Beträge gültig und rappengenau wählen.') from None
        return dict(paid_by=mode.value, payer=payer,
                    reason=cls.note(form.get('reason'), 'Korrekturgrund', True),
                    restaurant_source=actual_source, restaurant_payer=actual_payer,
                    restaurant_amount=actual_amount,
                    restaurant_note=cls.note(form.get('restaurant_note'), 'Restaurantzahlung'),
                    intercreditor_note=cls.note(form.get('intercreditor_note'), 'Ausgleich zwischen Empfängern'),
                    resolutions=resolutions)

    @classmethod
    def display(cls, event, parts, claims, years, proposed, state):
        from backend.services.billbro_creditor_lifecycle import BillBroCreditorLifecycle
        if BillBroCreditorLifecycle.active_activations(event.id):
            raise CorrectionError('Aktiven G1-Ausgleich zuerst mit Finanzfreigabe zurücknehmen.')
        if BillBroCreditorLifecycle.pending_balances(event.id):
            raise CorrectionError('Offene Rückforderungen und Rückzahlungen aus der Rücknahme zuerst tatsächlich abgleichen.')
        real = [p for p in parts if p.id > 0]
        attending = {p.member_id: p for p in real if p.billbro_attending}
        if event.bill_paid_by is None or type(event.gesamtbetrag_rappen) is not int or not event.rechnungsbetrag_rappen:
            raise CorrectionError('Vollständige bestehende Abrechnung erforderlich.')
        shares = {mid: BillBroShareService.stored_share(event, part) for mid, part in attending.items()}
        if any(type(s) is not int or s < 0 for s in shares.values()) or sum(shares.values()) != event.gesamtbetrag_rappen:
            raise CorrectionError('Bestehende Einzelanteile sind unvollständig oder nicht summengleich. Zuerst klären.')
        old_payer = event.bill_payer_member_id if event.bill_paid_by == BillPaidBy.MITGLIED else None
        if event.bill_paid_by == BillPaidBy.MITGLIED and old_payer not in attending:
            raise CorrectionError('Bisherige auslegende Person ist nicht eindeutig.')
        target_payer = proposed['payer']
        if proposed['paid_by'] == BillPaidBy.MITGLIED.value and (
                target_payer not in attending or not attending[target_payer].member.is_active or
                not event.is_visible_to(attending[target_payer].member)):
            raise CorrectionError('Neue auslegende Person muss aktiv, anwesend und für das Event berechtigt sein.')
        if (proposed['paid_by'], target_payer) == (event.bill_paid_by.value, old_payer):
            raise CorrectionError('Kein Zahlweg- oder Gläubigerwechsel gewählt.')
        expected = {mid: share for mid, share in shares.items() if share > 0 and mid != old_payer}
        expected.update({c.member_id: 0 for c in claims if c.expected_rappen == 0 and
                         c.member_id in {p.member_id for p in real} and shares.get(c.member_id, 0) == 0})
        if len(claims) != len(expected) or len({c.member_id for c in claims}) != len(claims) or any(
                c.claim_type != ClaimType.ESSENSANTEIL or c.expected_rappen != expected.get(c.member_id) or
                c.creditor_member_id != old_payer or c.merch_order_id is not None for c in claims):
            raise CorrectionError('Forderungen und Abrechnung stimmen nicht überein. Zuerst klären.')
        if proposed['restaurant_source'] == 'member' and proposed['restaurant_payer'] not in attending:
            raise CorrectionError('Tatsächliche auslegende Person muss aus der bestehenden Runde stammen.')
        by_member = {c.member_id: c for c in claims}
        issues, rows = [], []
        for part in real:
            mid = part.member_id
            claim = by_member.get(mid)
            own_share = target_payer == mid
            nominal = shares.get(mid, 0)
            target_amount = 0 if own_share else nominal
            resolution = proposed['resolutions'][str(mid)]
            covered = resolution['covered']
            if covered is not None and not 0 <= covered <= target_amount:
                raise CorrectionError(f'Anrechnung für {part.member.display_name} muss zwischen 0 und neuem Forderungsbetrag liegen.')
            bank = None
            if old_payer is None and claim:
                try:
                    ClaimPaymentEvidence.validate(claim)
                    bank_ok = True
                except AccountingValidationError:
                    bank_ok = False
                    issues.append(f'Vereinszahlungsnachweis für {part.member.display_name} klären.')
                net = claim.net_paid_rappen
                expected_status = (ClaimStatus.BEGLICHEN if net >= claim.expected_rappen else
                                   ClaimStatus.TEILWEISE if net else ClaimStatus.OFFEN)
                if claim.status != expected_status:
                    issues.append(f'Zahlungsstatus oder Erlass für {part.member.display_name} gesondert klären.')
                bank = dict(gross=claim.paid_rappen, refunded=claim.refunded_rappen,
                            net=claim.net_paid_rappen, verified=bank_ok)
            if target_amount > 0 and covered is None:
                issues.append(f'Anrechnung für {part.member.display_name} ist noch unbekannt.')
            if (nominal > 0 or (bank and bank['net'])) and not resolution['note']:
                issues.append(f'Ausgleichsvermerk für {part.member.display_name} fehlt (einschliesslich Eigenanteil).')
            rows.append(dict(member_id=mid, name=part.member.display_name, nominal=nominal,
                             before_claim=claim.expected_rappen if claim else 0,
                             bank=bank, private_unknown=old_payer is not None,
                             legacy_private_counter=claim.paid_rappen if old_payer is not None and claim else None,
                             target_claim=target_amount, own_share=own_share, covered=covered,
                             remaining=0 if target_amount == 0 else (target_amount - covered if covered is not None else None),
                             note=resolution['note']))
        if proposed['restaurant_source'] == 'unknown' or proposed['restaurant_amount'] != event.gesamtbetrag_rappen or not proposed['restaurant_note']:
            issues.append('Tatsächliche Restaurantzahlung einschliesslich Gesamtbetrag und Vermerk klären.')
        if not proposed['intercreditor_note']:
            issues.append('Realen Ausgleich zwischen bisherigen und neuen Empfängern dokumentieren.')
        if (old_payer is None or target_payer is None) and not any(y.year == event.datum.year for y in years):
            issues.append('Geschäftsjahr des Events fehlt.')
        if any(not y.is_open for y in years):
            issues.append('Betroffenes Geschäftsjahr ist nicht offen; vor Finanzbestätigung mit Grund wieder öffnen.')
        names = {p.member_id: p.member.display_name for p in real}
        return dict(proposed=proposed, old_invoice=event.rechnungsbetrag_rappen,
                    total=event.gesamtbetrag_rappen, old_creditor=names.get(old_payer, 'Verein'),
                    target_creditor=names.get(target_payer, 'Verein'), rows=rows, issues=issues,
                    restaurant_payer=names.get(proposed['restaurant_payer'], 'Verein') if proposed['restaurant_source'] != 'unknown' else 'Unbekannt',
                    private_outlay=(proposed['restaurant_amount'] if target_payer is None and proposed['restaurant_source'] == 'member' else None))

    @classmethod
    def preview(cls, event_id, actor, form):
        event, parts, claims, years, state = cls.load(event_id, actor)
        cls.require_preparer(event, actor)
        proposed = cls.proposal(form, event.rechnungsbetrag_rappen, parts)
        view = cls.display(event, parts, claims, years, proposed, state)
        view['token'] = cls.serializer().dumps(dict(actor=actor.id, generation=actor.auth_generation,
            event=event_id, before=digest(state), proposed=proposed,
            pending=cls.pending_state(event_id), nonce=uuid4().hex))
        return view

    @classmethod
    def retry_preview(cls, event_id, actor, token):
        """Keep the reviewable proposal after a failed INSERT/commit, without storing inputs."""
        try:
            payload = cls.serializer().loads(token, max_age=1800)
        except (BadData, TypeError):
            raise CorrectionError('Vorschau erneut vorbereiten.') from None
        if (payload.get('actor'), payload.get('generation'), payload.get('event')) != (actor.id, actor.auth_generation, event_id):
            raise CorrectionError('Vorschau gehört nicht zu diesem Zugang.')
        event, parts, claims, years, state = cls.load(event_id, actor)
        cls.require_preparer(event, actor)
        if digest(state) != payload['before'] or cls.pending_state(event_id) != payload['pending']:
            raise CorrectionError('Ausgangsstand geändert. Neu vorbereiten.')
        view = cls.display(event, parts, claims, years, payload['proposed'], state)
        view['token'] = token
        return view

    @classmethod
    def review_preview(cls, event_id, draft_id, actor):
        event, parts, claims, years, state = cls.load(event_id, actor)
        cls.require_finance(event, actor)
        plan = cls.get_plan(event_id, draft_id)
        if plan.status != 'pending' or digest(plan.before_json) != digest(state):
            raise CorrectionError('Entwurf nicht offen oder Ausgangsstand geändert. Neu vorbereiten.')
        view = cls.display(event, parts, claims, years, plan.proposal_json, state)
        if not view['issues']:
            view['review_token'] = cls.review_serializer().dumps(dict(actor=actor.id, generation=actor.auth_generation,
                event=event_id, draft=draft_id, before=digest(state), draft_hash=digest(record(plan)), nonce=uuid4().hex))
        return view

    @classmethod
    def review(cls, event_id, draft_id, actor, token, reason):
        try:
            try:
                payload = cls.review_serializer().loads(token, max_age=1800)
            except (BadData, TypeError):
                raise CorrectionError('Prüfvorschau ungültig oder abgelaufen. Erneut prüfen.') from None
            if (payload.get('actor'), payload.get('generation'), payload.get('event'), payload.get('draft')) != (actor.id, actor.auth_generation, event_id, draft_id):
                raise CorrectionError('Prüfvorschau gehört nicht zu diesem Zugang oder Entwurf.')
            event, parts, claims, years, state = cls.load(event_id, actor, lock=True)
            cls.require_finance(event, actor)
            plan = cls.get_plan(event_id, draft_id, lock=True)
            if plan.status == 'reviewed' and plan.review_hash == digest(token):
                db.session.rollback()
                return False
            if (plan.status != 'pending' or digest(state) != payload['before'] or
                    digest(record(plan)) != payload['draft_hash'] or digest(plan.before_json) != digest(state)):
                raise CorrectionError('Zahlungs-, Entwurfs- oder Prüfstand geändert. Erneut vorbereiten.')
            view = cls.display(event, parts, claims, years, plan.proposal_json, state)
            if view['issues']:
                raise CorrectionError('Offene Ausgleichsfragen zuerst klären.')
            plan.status_reason = cls.note(reason, 'Finanzprüfvermerk', True)
            plan.status = 'reviewed'
            plan.status_actor_id, plan.status_at = actor.id, datetime.utcnow()
            plan.review_actor_id, plan.reviewed_at, plan.review_note = actor.id, plan.status_at, plan.status_reason
            plan.review_hash = digest(token)
            db.session.commit()
            return True
        except CorrectionError:
            db.session.rollback()
            raise
        except Exception:
            db.session.rollback()
            raise CorrectionError('Klärungsstand nicht bestätigt. Abrechnung und Zahlungen bleiben erhalten.') from None

    @classmethod
    def return_plan(cls, event_id, draft_id, actor, reason):
        try:
            event = cls.load(event_id, actor, lock=True)[0]
            cls.require_finance(event, actor)
            plan = cls.get_plan(event_id, draft_id, lock=True)
            if plan.status != 'pending':
                raise CorrectionError('Nur offene Entwürfe können zurückgegeben werden.')
            note = cls.note(reason, 'Rückgabegrund', True)
            plan.status, plan.status_actor_id, plan.status_at = 'withdrawn', actor.id, datetime.utcnow()
            plan.status_reason = 'Zur Bearbeitung zurückgegeben: ' + note
            if len(plan.status_reason) > 1000:
                raise CorrectionError('Rückgabegrund ist zu lang.')
            db.session.commit()
        except CorrectionError:
            db.session.rollback()
            raise
        except Exception:
            db.session.rollback()
            raise CorrectionError('Rückgabe nicht gespeichert. Aktuellen Stand prüfen.') from None
