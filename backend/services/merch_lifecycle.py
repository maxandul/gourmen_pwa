"""Reconcile completion inside the mutation transaction, never on reads."""
from datetime import datetime
from uuid import uuid4
from backend.extensions import db
from backend.models.merch_v2 import (MerchRound, MerchRoundStatus as Status,
    MerchRoundSupplierInvoice as Invoice, MerchInvoiceLine as Line)
from backend.models.accounting import MemberClaim
from backend.services.merch_finance import MerchFinanceService as Finance
from backend.services.merch_fulfillment import MerchFulfillmentService as Goods
from backend.services.merch_replacements import MerchReplacementService as Replacements


class MerchLifecycleService:
    @staticmethod
    def claim_round(claim_id, lock=False):
        # Only discover the round before taking claim locks; year is already locked.
        claim = db.session.get(MemberClaim, claim_id)
        if not claim or not claim.merch_v2_order_id:
            return None
        rid = claim.merch_v2_order.round_id
        query = MerchRound.query.filter_by(id=rid).populate_existing()
        r = (query.with_for_update() if lock else query).one()
        if lock:
            Invoice.query.filter_by(round_id=rid).order_by(Invoice.id).populate_existing().with_for_update().all()
        return r

    @classmethod
    def blockers(cls, r):
        Finance.validate(r)
        proposals = Replacements.validate(r)
        result = []
        if any(p.status in Replacements.OPEN for p in proposals):
            result.append('Ersatzangebot / Zustimmung / Übernahme offen')
        quantities, states = Goods.order_states(r, r.orders)
        if not states:
            result.append('Keine definitive Bestellung')
        if any(not s['complete'] for s in states.values()):
            result.append('Übergabe oder Mitgliederzahlung / Rückzahlung offen')
        for order in r.orders:
            if order.member_amount_due_rappen is None:
                continue
            for item in order.order_items:
                if sum(l.quantity for l in Line.query.filter_by(order_item_id=item.id)) != item.quantity:
                    result.append('Rechnungszuordnung der Bestellmengen offen')
                    break
        for inv in Invoice.query.filter_by(round_id=r.id):
            if inv.original_total_rappen is None:
                result.append('Lieferantenbeleg noch nicht finanziell zugeordnet')
            elif inv.open_rappen or inv.refund_due_rappen:
                result.append('Lieferantenzahlung / Rückfluss offen')
        return list(dict.fromkeys(result))

    @classmethod
    def sync(cls, r, actor):
        if not r or r.status not in (*Goods.STATUSES, Status.CLOSED):
            return
        blocked = cls.blockers(r)
        if (r.status == Status.CLOSED) == (not blocked):
            return
        before = Finance.snapshot(r)
        if blocked:
            r.status = Status.ORDERED_AT_SUPPLIER
            Goods.sync_delivery(r)
            kind = 'round_followup'
        else:
            r.status = Status.CLOSED
            if r.closed_at is None:
                r.closed_at = datetime.utcnow()
            kind = 'round_complete'
        r.version += 1
        db.session.flush()
        a = Finance.action(r, actor, kind, uuid4().hex, dict(blockers=blocked), before)
        a.after_json = Finance.snapshot(r)
        db.session.flush()
