"""Read the effective G1 lifecycle without discarding financial history."""
from backend.models.billbro_correction import BillBroCorrection
from backend.models.billbro_creditor_reversal import BillBroCreditorReversal
from backend.models.accounting import MemberClaim


class BillBroCreditorLifecycle:
    @staticmethod
    def active_activations(event_id):
        reversed_ids = {r.activation_id for r in BillBroCreditorReversal.query.join(
            BillBroCorrection, BillBroCorrection.id == BillBroCreditorReversal.activation_id).filter(BillBroCorrection.event_id == event_id)}
        return [h for h in BillBroCorrection.query.filter_by(event_id=event_id).order_by(BillBroCorrection.id)
                if h.id not in reversed_ids and h.after_json.get('creditor_activation')]

    @staticmethod
    def pending_balances(event_id):
        result = []
        for history in BillBroCorrection.query.filter_by(event_id=event_id):
            reversal = history.after_json.get('creditor_reversal')
            if not reversal:
                continue
            for claim in MemberClaim.query.filter(MemberClaim.id.in_(reversal['recovery_claim_ids'] + reversal['retired_claim_ids'])):
                if claim.open_rappen > 0 or claim.refund_due_rappen > 0:
                    result.append(claim)
        return result

    @classmethod
    def blocks_ordinary_correction(cls, event_id):
        return (bool(cls.active_activations(event_id) or cls.pending_balances(event_id)) or
                MemberClaim.query.filter(MemberClaim.event_id == event_id, MemberClaim.is_current,
                    MemberClaim.settlement_credit_rappen > 0).first() is not None)
