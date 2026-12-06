"""Reverse G1 by explicit compensation, never by deleting actual cash flows."""
from uuid import uuid4
from flask import current_app
from itsdangerous import URLSafeTimedSerializer, BadData
from backend.extensions import db
from backend.models.accounting import MemberClaim, ClaimType, ClaimStatus
from backend.models.event import BillPaidBy
from backend.models.billbro_correction import BillBroCorrection
from backend.models.billbro_correction_draft import BillBroCorrectionDraft
from backend.models.billbro_creditor_reversal import BillBroCreditorReversal
from backend.models.billbro_settlement import BillBroSettlementObligation, BillBroSettlementPayment
from backend.services.billbro_creditor_change import BillBroCreditorChangeService
from backend.services.billbro_correction import CorrectionError, digest, record
from backend.services.billbro_creditor_lifecycle import BillBroCreditorLifecycle as Lifecycle
from backend.services.billbro_settlement_payments import BillBroSettlementPaymentService
from backend.services.claim_payment_evidence import ClaimPaymentEvidence
from backend.services.accounting import AccountingValidationError
from backend.services.money import MoneyService
from backend.services.private_reminders import PrivateReminderService


class BillBroCreditorReversalService(BillBroCreditorChangeService):
    @staticmethod
    def reversal_serializer():
        return URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt='billbro-creditor-reversal-v1')

    @classmethod
    def context(cls, event_id, activation_id, actor, lock=False):
        event, parts, claims, years, state = cls.load(event_id, actor, lock=lock)
        cls.require_finance(event, actor)
        activation = BillBroCorrection.query.filter_by(id=activation_id, event_id=event_id).populate_existing().first()
        if not activation or not activation.after_json.get('creditor_activation'):
            raise CorrectionError('Gültige G1-Aktivierung nicht gefunden.')
        # Restore and retire identities are checked against the immutable original snapshots.
        meta = activation.after_json['creditor_activation']
        state['reversal_drafts'] = [record(d) for d in BillBroCorrectionDraft.query.filter_by(event_id=event_id).order_by(BillBroCorrectionDraft.id)]
        state['activation'] = record(activation)
        state['creditor_reversals'] = [record(r) for r in BillBroCreditorReversal.query.join(
            BillBroCorrection, BillBroCorrection.id == BillBroCreditorReversal.activation_id).filter(BillBroCorrection.event_id == event_id).order_by(BillBroCreditorReversal.id)]
        old_q = MemberClaim.query.filter(MemberClaim.id.in_(meta['retired_claim_ids'])).order_by(MemberClaim.id).populate_existing()
        old = (old_q.with_for_update() if lock else old_q).all()
        new_q = MemberClaim.query.filter(MemberClaim.id.in_(meta['new_claim_ids'])).order_by(MemberClaim.id).populate_existing()
        new = (new_q.with_for_update() if lock else new_q).all()
        oq = BillBroSettlementObligation.query.filter_by(correction_id=activation_id).order_by(BillBroSettlementObligation.id).populate_existing()
        obligations = (oq.with_for_update() if lock else oq).all()
        return event, parts, years, state, activation, old, new, obligations

    @classmethod
    def check(cls, context):
        event, parts, years, state, activation, old, new, obligations = context
        active = Lifecycle.active_activations(event.id)
        if len(active) != 1 or active[0].id != activation.id:
            raise CorrectionError('Diese Aktivierung ist nicht mehr eindeutig aktiv.')
        if not years or not any(y.year == event.datum.year for y in years) or any(not y.is_open for y in years):
            raise CorrectionError('Betroffene Geschäftsjahre müssen für die Rücknahme offen sein.')
        meta = activation.after_json['creditor_activation']
        old_payer = activation.before_json['event']['bill_payer_member_id']
        if old_payer is not None:
            from backend.models.member import Member
            payer = db.session.get(Member, old_payer)
            if not payer or not payer.is_active or not event.is_visible_to(payer):
                raise CorrectionError('Ursprüngliche auslegende Person muss aktiv und für das Event berechtigt sein.')
        originals = {c['id']: c for c in activation.before_json['claims']}
        if len(old) != len(meta['retired_claim_ids']) or len(new) != len(meta['new_claim_ids']):
            raise CorrectionError('Vollständige alte und neue Forderungshistorie erforderlich.')
        actual_current = {c.id for c in MemberClaim.query.filter(MemberClaim.event_id == event.id, MemberClaim.is_current, MemberClaim.claim_type == ClaimType.ESSENSANTEIL)}
        if actual_current != {c.id for c in new}:
            raise CorrectionError('Aktiver Forderungsbestand weicht von der Aktivierung ab.')
        for claim in old:
            original = originals.get(claim.id)
            retained = meta['allocation']['retained'][str(claim.member_id)] if claim.is_club_claim else 0
            if claim.retained_rappen != retained:
                raise CorrectionError('Behaltene Vereinsanteile wurden verändert.')
            if not original or claim.superseded_by_correction_id != activation.id or any(
                    getattr(claim, key) != original[key] for key in ('expected_rappen', 'creditor_member_id', 'member_id', 'settlement_credit_rappen')):
                raise CorrectionError('Ursprüngliche Forderung wurde verändert. Zuerst gezielt klären.')
        expected_new = {c['id']: c for c in activation.after_json['claims'] + activation.after_json['settlement_claims']}
        for claim in new:
            original = expected_new.get(claim.id)
            if not original or not claim.is_current or claim.source_correction_id != activation.id or claim.status == ClaimStatus.ERLASSEN or any(
                    getattr(claim, key) != original[key] for key in ('expected_rappen', 'creditor_member_id', 'member_id', 'settlement_credit_rappen', 'billbro_component')):
                raise CorrectionError('Neue Forderung wurde verändert. Zuerst gezielt klären.')
        effective_event = activation.after_json['event']
        if any(getattr(event,key) != effective_event[key] for key in ('rechnungsbetrag_rappen','gesamtbetrag_rappen','bill_payer_member_id')) or event.bill_paid_by.value != effective_event['bill_paid_by']:
            raise CorrectionError('Abrechnung weicht von der Aktivierung ab.')
        if [record(p) for p in parts if p.id > 0] != activation.after_json['participations']:
            raise CorrectionError('Teilnahmestand wurde verändert. Zuerst gezielt klären.')
        try:
            for claim in old + new:
                if claim.is_club_claim:
                    ClaimPaymentEvidence.validate(claim)
            for obligation in obligations:
                BillBroSettlementPaymentService.validate_evidence(obligation)
        except AccountingValidationError as exc:
            raise CorrectionError(str(exc)) from None
        expected_obligations = activation.after_json['settlement_obligations']
        if [record(o) for o in obligations] != [o for o in expected_obligations if o['correction_id'] == activation.id]:
            raise CorrectionError('Auslagenbestand wurde verändert.')

    @classmethod
    def proposal(cls, form, context):
        event, parts, years, state, activation, old, new, obligations = context
        note = cls.note(form.get('reason'), 'Rücknahmegrund', True)
        allowed = {f'{prefix}_{p.member_id}' for p in parts if p.id > 0 for prefix in ('restored_covered','resolution','clarified')}
        if any(k.startswith(('restored_covered_', 'resolution_', 'clarified_')) and k not in allowed for k in form):
            raise CorrectionError('Unbekannte Person in der Rücknahme.')
        resolutions = {}
        old_by_member = {c.member_id: c for c in old}
        for part in parts:
            if part.id <= 0:
                continue
            mid = part.member_id
            if form.get(f'clarified_{mid}') != 'yes':
                raise CorrectionError('Privaten Ausgleich je Beteiligtem ausdrücklich klären.')
            text = cls.note(form.get(f'resolution_{mid}'), 'Ausgleich je Person', True)
            claim = old_by_member.get(mid)
            raw = (form.get(f'restored_covered_{mid}') or '').strip()
            if claim and not claim.is_club_claim:
                try:
                    credit = MoneyService.parse_nonnegative_rappen(raw)
                except ValueError:
                    raise CorrectionError('Wieder geltende private Anrechnung ausdrücklich als Betrag (auch 0) erfassen.') from None
                if credit > claim.expected_rappen:
                    raise CorrectionError('Anrechnung überschreitet den ursprünglichen Anteil.')
            else:
                if raw not in ('', '0', '0.00'):
                    raise CorrectionError('Vereinsanteile und Eigenanteil ohne neue private Anrechnung wiederherstellen.')
                credit = 0
            resolutions[str(mid)] = dict(credit=credit, note=text)
        return dict(reason=note, resolutions=resolutions)

    @staticmethod
    def project(context, proposal):
        event, parts, years, state, activation, old, new, obligations = context
        rows = [dict(member_id=c.member_id, name=c.member.display_name, expected=c.expected_rappen,
            club=c.is_club_claim, credit=proposal['resolutions'][str(c.member_id)]['credit'],
            cash=c.net_paid_rappen if c.is_club_claim else None,
            remaining=max(c.expected_rappen-(c.net_paid_rappen if c.is_club_claim else proposal['resolutions'][str(c.member_id)]['credit']),0)) for c in old]
        recoveries = [dict(member_id=o.payee_member_id, name=o.payee.display_name, amount=o.paid_rappen) for o in obligations if o.paid_rappen > 0]
        return dict(rows=rows, recoveries=recoveries, refund=sum(c.net_paid_rappen for c in new if c.is_club_claim),
            cancelled=sum(o.open_rappen for o in obligations), proposal=proposal,
            restored_private=activation.before_json['event']['bill_paid_by'] == 'mitglied')

    @classmethod
    def preview(cls, event_id, activation_id, actor, form):
        context = cls.context(event_id, activation_id, actor)
        cls.check(context)
        proposal = cls.proposal(form, context)
        view = cls.project(context, proposal)
        view['token'] = cls.reversal_serializer().dumps(dict(actor=actor.id, generation=actor.auth_generation,
            event=event_id, activation=activation_id, before=digest(context[3]), proposal=proposal, nonce=uuid4().hex))
        return view

    @classmethod
    def decode(cls, event_id, activation_id, actor, token):
        try:
            payload = cls.reversal_serializer().loads(token, max_age=1800)
        except (BadData, TypeError):
            raise CorrectionError('Rücknahmevorschau ungültig oder abgelaufen.') from None
        if (payload.get('actor'),payload.get('generation'),payload.get('event'),payload.get('activation')) != (actor.id,actor.auth_generation,event_id,activation_id):
            raise CorrectionError('Rücknahmenachweis gehört nicht zu diesem Zugang oder Anlass.')
        return payload

    @classmethod
    def retry_preview(cls, event_id, activation_id, actor, token):
        payload = cls.decode(event_id,activation_id,actor,token)
        context = cls.context(event_id,activation_id,actor)
        cls.check(context)
        if digest(context[3]) != payload['before']:
            raise CorrectionError('Finanzstand geändert. Rücknahme erneut vorbereiten.')
        view = cls.project(context,payload['proposal']); view['token'] = token
        return view

    @classmethod
    def reverse(cls,event_id,activation_id,actor,token):
        try:
            payload = cls.decode(event_id,activation_id,actor,token)
            context = cls.context(event_id,activation_id,actor,lock=True)
            event,parts,years,before,activation,old,new,obligations = context
            existing = BillBroCorrection.query.filter_by(request_hash=digest(token)).first()
            if existing:
                result=existing.id; db.session.rollback(); return result,False
            if digest(before) != payload['before']:
                raise CorrectionError('Finanzstand geändert. Rücknahme erneut vorbereiten.')
            cls.check(context)
            proposal = payload['proposal']
            financial = cls.project(context,proposal)
            history = BillBroCorrection(event_id=event_id, actor_id=actor.id, reason=proposal['reason'],
                request_hash=digest(token),before_json=before,after_json={})
            db.session.add(history); db.session.flush()
            for claim in new:
                claim.superseded_by_correction_id=history.id
                claim.retained_rappen=0
            for claim in old:
                old_reminder_state = PrivateReminderService.state(claim)
                claim.superseded_by_correction_id=None
                claim.retained_rappen=0
                claim.settlement_credit_rappen=proposal['resolutions'][str(claim.member_id)]['credit']
                if claim.is_club_claim:
                    claim.sync_payment_status()
                elif old_reminder_state != PrivateReminderService.state(claim):
                    claim.private_reminder_hidden=False
                    claim.private_reminder_changed=True
                    claim.private_reminder_version += 1
            recovery_ids=[]
            year=next(y for y in years if y.year==event.datum.year)
            for recovery in financial['recoveries']:
                claim=MemberClaim(member_id=recovery['member_id'],event_id=event_id,claim_type=ClaimType.SONSTIGES,
                    expected_rappen=recovery['amount'],paid_rappen=0,fiscal_year_id=year.id,
                    source_correction_id=history.id,billbro_component='settlement',
                    note='Rückforderung ausgezahlter Essensauslage nach Zahlweg-Rücknahme (3620)')
                db.session.add(claim); db.session.flush(); recovery_ids.append(claim.id)
            original=activation.before_json['event']
            event.bill_paid_by=BillPaidBy(original['bill_paid_by'])
            event.bill_payer_member_id=original['bill_payer_member_id']
            db.session.add(BillBroCreditorReversal(activation_id=activation.id,correction_id=history.id))
            db.session.flush()
            after=cls.load(event_id,actor)[4]
            protected=[p.allocation_id for o in obligations for p in BillBroSettlementPayment.query.filter_by(obligation_id=o.id) if not p.allocation.reversal_id]
            after['creditor_reversal']=dict(activation_id=activation.id,restored_claim_ids=[c.id for c in old],
                retired_claim_ids=[c.id for c in new],recovery_claim_ids=recovery_ids,
                cancelled_obligation_ids=[o.id for o in obligations],protected_allocation_ids=protected,
                proposal=proposal,financial=financial)
            after['finance_approval']=dict(reversed_activation_id=activation.id,approved_by=actor.id)
            history.after_json=after
            db.session.commit()
            return history.id,True
        except CorrectionError:
            db.session.rollback(); raise
        except Exception:
            db.session.rollback()
            raise CorrectionError('Rücknahme nicht gespeichert. Abrechnung und reale Zahlungen bleiben erhalten.') from None
