"""Apply a first reviewed G1 transition atomically, preserving cash evidence."""
from datetime import datetime
from uuid import uuid4
from flask import current_app
from itsdangerous import URLSafeTimedSerializer, BadData
from backend.extensions import db
from backend.models.accounting import MemberClaim, ClaimType, BookingDirection
from backend.models.event import BillPaidBy
from backend.models.bank_payment_allocation import BankPaymentAllocation
from backend.models.billbro_correction import BillBroCorrection
from backend.models.billbro_settlement import BillBroSettlementObligation
from backend.services.billbro_creditor_change import BillBroCreditorChangeService
from backend.services.billbro_correction import CorrectionError, digest, record
from backend.services.money import MoneyService
from backend.services.private_reminders import PrivateReminderService


class BillBroCreditorActivationService(BillBroCreditorChangeService):
    @staticmethod
    def activation_serializer():
        return URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt='billbro-creditor-activation-v1')

    @staticmethod
    def bank_rows(event_id, direction, code):
        rows = BankPaymentAllocation.query.filter_by(kind='booking', reversal_id=None).order_by(BankPaymentAllocation.id).all()
        return [r for r in rows if r.booking and r.booking.event_id == event_id and
                r.booking.account.code == code and not r.booking.reversal_id and
                r.transaction.direction == direction and r.booking.direction == direction and
                r.amount_rappen == r.booking.amount_rappen and r.booking.payment_ref == r.transaction.line_key and
                r.booking.booking_date == r.transaction.booked_date and
                r.booking.fiscal_year.year == r.transaction.booked_date.year and
                r.booking.member_id == r.member_id and r.amount_rappen <= r.transaction.amount_rappen and
                not r.claim_refund_payment and not r.refund_payment and not r.settlement_payment]

    @classmethod
    def check_plan(cls, event, parts, claims, years, state, plan):
        if plan.status != 'reviewed' or not plan.review_hash or not plan.review_note or plan.review_actor_id is None:
            raise CorrectionError('Zuerst den vollständigen Klärungsstand finanziell bestätigen.')
        if digest(plan.before_json) != digest(state):
            raise CorrectionError('Abrechnung oder Zahlungsstand seit Klärung geändert. Neuen Entwurf vorbereiten.')
        from backend.services.billbro_creditor_lifecycle import BillBroCreditorLifecycle
        if BillBroCreditorLifecycle.active_activations(event.id):
            raise CorrectionError('Weitere G1-Umstrukturierung benötigt einen eigenen Ausgleichsvertrag. Bestehende Historie bleibt erhalten.')
        view = cls.display(event, parts, claims, years, plan.proposal_json, state)
        if view['issues']:
            raise CorrectionError('Offene Klärungspunkte verhindern die Aktivierung.')
        if not any(y.year == event.datum.year for y in years) or any(not y.is_open for y in years):
            raise CorrectionError('Betroffene Geschäftsjahre müssen vorhanden und offen sein.')
        return view

    @classmethod
    def activation_form(cls, form, view, event):
        note = cls.note(form.get('activation_note'), 'Aktivierungsvermerk', True)
        allowed = {f'{prefix}_{r["member_id"]}' for r in view['rows'] for prefix in ('retained', 'income_credit')}
        if any(k.startswith(('retained_', 'income_credit_')) and k not in allowed for k in form):
            raise CorrectionError('Unbekannte Person in der Finanzzuordnung.')
        retained, income = {}, {}
        try:
            for row in view['rows']:
                mid = row['member_id']
                amount = MoneyService.parse_nonnegative_rappen(form.get(f'retained_{mid}', '0'))
                ceiling = min(row['covered'] or 0, row['bank']['net']) if row['bank'] else 0
                if amount > max(ceiling, 0) or (view['proposed']['payer'] is None and amount):
                    raise CorrectionError('Behaltene Vereinsanteile dürfen nur aus belegtem Nettoeingang und bestätigter Anrechnung stammen.')
                retained[str(mid)] = amount
                raw = (form.get(f'income_credit_{mid}') or '').strip()
                income[str(mid)] = int(raw) if raw else None
            ids = form.getlist('restaurant_booking_ids') if hasattr(form, 'getlist') else form.get('restaurant_booking_ids', [])
            restaurant_ids = sorted({int(i) for i in ids})
        except (ValueError, TypeError) as exc:
            if isinstance(exc, CorrectionError): raise
            raise CorrectionError('Herkunft der Anrechnung und Banknachweise gültig wählen.') from None
        return dict(note=note, retained=retained, income=income, restaurant_ids=restaurant_ids)

    @classmethod
    def project(cls, event, view, allocation):
        proposed = view['proposed']
        target_private = proposed['payer'] is not None
        club_restaurant = proposed['restaurant_source'] == 'club'
        expense_rows = {r.id: r for r in cls.bank_rows(event.id, BookingDirection.OUT, '6100')}
        if club_restaurant:
            if not allocation['restaurant_ids'] or any(i not in expense_rows for i in allocation['restaurant_ids']) or sum(
                    expense_rows[i].amount_rappen for i in allocation['restaurant_ids']) != view['total']:
                raise CorrectionError('Tatsächliche Vereins-Restaurantzahlung vollständig mit 6100-Bankausgängen belegen.')
        elif allocation['restaurant_ids']:
            raise CorrectionError('Private Restaurantzahlung nicht als Vereinsausgang zuordnen.')
        income_rows = {r.id: r for r in cls.bank_rows(event.id, BookingDirection.IN, '3310')}
        for row in view['rows']:
            root = allocation['income'][str(row['member_id'])]
            needs_root = not target_private and club_restaurant and (row['covered'] or 0) > 0
            if needs_root:
                source = income_rows.get(root)
                if not source or source.member_id != row['member_id'] or source.amount_rappen != row['covered']:
                    raise CorrectionError('Anrechnung bei Vereins-Restaurantzahlung braucht einen gleich hohen, bereits verbuchten 3310-Eingang dieser Person.')
            elif root is not None:
                raise CorrectionError('Dieser Ausgleich verwendet keinen zusätzlichen 3310-Eingang.')
        held = sum(allocation['retained'].values())
        external = sum((r['covered'] or 0) for r in view['rows'])
        obligation = (held if not club_restaurant else 0) if target_private else (view['total'] - external if not club_restaurant else 0)
        payee = proposed['payer'] if target_private else proposed['restaurant_payer']
        extra_claim = view['total'] - held if target_private and club_restaurant else 0
        result = dict(view=view, allocation=allocation, obligation=obligation, payee=payee,
                      extra_claim=extra_claim,
                      old_refunds=sum(max(r['bank']['net'] - allocation['retained'][str(r['member_id'])], 0) for r in view['rows'] if r['bank']),
                      new_due=sum(r['remaining'] for r in view['rows']),
                      bank_sources=[record(expense_rows[i]) for i in allocation['restaurant_ids']] +
                                   [record(income_rows[i]) for i in allocation['income'].values() if i is not None])
        return result

    @classmethod
    def activation_preview(cls, event_id, draft_id, actor, form):
        event, parts, claims, years, state = cls.load(event_id, actor)
        cls.require_finance(event, actor)
        plan = cls.get_plan(event_id, draft_id)
        view = cls.check_plan(event, parts, claims, years, state, plan)
        allocation = cls.activation_form(form, view, event)
        result = cls.project(event, view, allocation)
        result['activation_token'] = cls.activation_serializer().dumps(dict(actor=actor.id, generation=actor.auth_generation,
            event=event_id, draft=draft_id, before=digest(state), draft_hash=digest(record(plan)),
            allocation=allocation, nonce=uuid4().hex))
        return result

    @classmethod
    def retry_activation_preview(cls, event_id, draft_id, actor, token):
        try:
            payload = cls.activation_serializer().loads(token, max_age=1800)
        except (BadData, TypeError):
            raise CorrectionError('Aktivierungsvorschau ungültig oder abgelaufen.') from None
        if (payload.get('actor'), payload.get('generation'), payload.get('event'), payload.get('draft')) != (actor.id, actor.auth_generation, event_id, draft_id):
            raise CorrectionError('Aktivierungsnachweis gehört nicht zu diesem Zugang oder Entwurf.')
        event, parts, claims, years, state = cls.load(event_id, actor)
        cls.require_finance(event, actor)
        plan = cls.get_plan(event_id, draft_id)
        if payload['before'] != digest(state) or payload['draft_hash'] != digest(record(plan)):
            raise CorrectionError('Zahlungs-, Entwurfs- oder Prüfstand geändert. Erneut vorbereiten.')
        view = cls.check_plan(event, parts, claims, years, state, plan)
        result = cls.project(event, view, payload['allocation'])
        result['activation_token'] = token
        return result

    @classmethod
    def activate(cls, event_id, draft_id, actor, token):
        try:
            try:
                payload = cls.activation_serializer().loads(token, max_age=1800)
            except (BadData, TypeError):
                raise CorrectionError('Aktivierungsvorschau ungültig oder abgelaufen.') from None
            if (payload.get('actor'), payload.get('generation'), payload.get('event'), payload.get('draft')) != (actor.id, actor.auth_generation, event_id, draft_id):
                raise CorrectionError('Aktivierungsnachweis gehört nicht zu diesem Zugang oder Entwurf.')
            event, parts, claims, years, before = cls.load(event_id, actor, lock=True)
            cls.require_finance(event, actor)
            plan = cls.get_plan(event_id, draft_id, lock=True)
            request_hash = digest(token)
            existing = BillBroCorrection.query.filter_by(request_hash=request_hash).first()
            if existing:
                result = existing.id; db.session.rollback(); return result, False
            if payload['before'] != digest(before) or payload['draft_hash'] != digest(record(plan)):
                raise CorrectionError('Zahlungs-, Entwurfs- oder Prüfstand geändert. Erneut vorbereiten.')
            view = cls.check_plan(event, parts, claims, years, before, plan)
            financial = cls.project(event, view, payload['allocation'])
            history = BillBroCorrection(event_id=event.id, actor_id=actor.id, reason=plan.proposal_json['reason'],
                                       request_hash=request_hash, before_json=before, after_json={})
            db.session.add(history); db.session.flush()
            by_member = {c.member_id: c for c in claims}
            for claim in claims:
                claim.superseded_by_correction_id = history.id
                claim.retained_rappen = payload['allocation']['retained'][str(claim.member_id)] if claim.is_club_claim else 0
            new_ids = []
            year = next(y for y in years if y.year == event.datum.year)
            for row in view['rows']:
                if row['target_claim'] <= 0:
                    continue
                claim = MemberClaim(member_id=row['member_id'], creditor_member_id=plan.proposal_json['payer'],
                    event_id=event.id, claim_type=ClaimType.ESSENSANTEIL, expected_rappen=row['target_claim'],
                    paid_rappen=0, settlement_credit_rappen=row['covered'] or 0,
                    fiscal_year_id=year.id if plan.proposal_json['payer'] is None else None,
                    source_correction_id=history.id, note=f'Essensanteil {event.display_date} · G1-Ausgleich')
                PrivateReminderService.copy_for_correction(by_member.get(row['member_id']), claim)
                db.session.add(claim); db.session.flush(); claim.sync_payment_status(); new_ids.append(claim.id)
            if financial['extra_claim'] > 0:
                claim = MemberClaim(member_id=financial['payee'], creditor_member_id=None, event_id=event.id,
                    claim_type=ClaimType.ESSENSANTEIL, expected_rappen=financial['extra_claim'], paid_rappen=0,
                    fiscal_year_id=year.id, source_correction_id=history.id, billbro_component='settlement',
                    note='G1-Ausgleich: Restaurantzahlung durch den Verein')
                db.session.add(claim); db.session.flush(); new_ids.append(claim.id)
            if financial['obligation'] > 0:
                db.session.add(BillBroSettlementObligation(correction_id=history.id, event_id=event.id,
                    payee_member_id=financial['payee'], amount_rappen=financial['obligation'],
                    note='G1: privater Essensauslagen-/Empfängerausgleich · ' + payload['allocation']['note'][:900]))
            event.bill_paid_by = BillPaidBy(plan.proposal_json['paid_by'])
            event.bill_payer_member_id = plan.proposal_json['payer']
            plan.status, plan.status_actor_id, plan.status_at = 'applied', actor.id, datetime.utcnow()
            plan.status_reason = 'Zahlwegwechsel aktiviert; reale Bankbewegungen erhalten.'
            db.session.flush()
            after = cls.load(event_id, actor)[4]
            after['creditor_activation'] = dict(draft_id=plan.id, retired_claim_ids=[c.id for c in claims],
                new_claim_ids=new_ids, allocation=payload['allocation'], financial=financial,
                reviewed_by=plan.review_actor_id, reviewed_at=plan.reviewed_at.isoformat(),
                review_note=plan.review_note, activated_by=actor.id)
            after['finance_approval'] = dict(draft_id=plan.id, approved_by=actor.id)
            history.after_json = after
            db.session.commit()
            return history.id, True
        except CorrectionError:
            db.session.rollback(); raise
        except Exception:
            db.session.rollback()
            raise CorrectionError('Zahlwegwechsel nicht gespeichert. Bisherige Abrechnung und Banknachweise bleiben erhalten.') from None
