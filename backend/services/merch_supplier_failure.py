"""One reviewed commercial supplier failure across all invoices of a round."""
from datetime import date
from uuid import uuid4
from flask import current_app
from itsdangerous import URLSafeTimedSerializer, BadData
from backend.extensions import db
from backend.models.merch_v2 import (MerchInvoiceLine as Line, MerchInvoiceCredit as Credit,
    MerchOrderV2, MerchRoundSupplierInvoice as Invoice)
from backend.models.accounting import MemberClaim
from backend.services.merch_finance import MerchFinanceService as Finance
from backend.services.merch_rounds import MerchRoundService as Rounds, MerchRoundError
from backend.services.merch_replacements import MerchReplacementService as Replacements
from backend.services.merch_lifecycle import MerchLifecycleService as Lifecycle
from backend.services.accounting import AccountingValidationError
from backend.services.billbro_correction import digest


class MerchSupplierFailureService:
    @staticmethod
    def serializer():
        return URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt='merch-supplier-failure-v1')

    @classmethod
    def projection(cls, r, supplier_id):
        Finance.validate(r)
        if any(p.status in Replacements.OPEN for p in Replacements.validate(r)):
            raise MerchRoundError('Offene Ersatzangebote zuerst klären oder zurückziehen.')
        items = [i for o in r.orders if o.gross_amount_rappen is not None for i in o.order_items
            if i.round_item.variant.article.supplier_id == supplier_id]
        if not items or not any(i.quantity > i.cancelled_quantity for i in items):
            raise MerchRoundError('Keine verbleibende Bestellung dieses Lieferanten in dieser Runde.')
        lines = Line.query.filter(Line.order_item_id.in_([i.id for i in items])).order_by(Line.id).all()
        if any(sum(l.quantity for l in lines if l.order_item_id == i.id) != i.quantity for i in items):
            raise MerchRoundError('Vor Lieferantenausfall alle Originalmengen Rechnungen zuordnen.')
        changes = {str(l.id): l.quantity-l.cancelled_quantity for l in lines}
        from backend.services.merch_fulfillment import MerchFulfillmentService as Goods
        quantities=Goods.validate(r)
        for item in items:
            removed=sum(changes[str(l.id)] for l in lines if l.order_item_id==item.id)
            if quantities[item.id]['remaining']-removed < quantities[item.id]['received']:
                raise MerchRoundError('Bereits erhaltene Ware vor Gesamtausfall tatsächlich retournieren.')
        ids = sorted({l.invoice_id for l in lines if changes[str(l.id)]})
        views = [Finance.credit_projection(r, db.session.get(Invoice, iid), changes) for iid in ids]
        budgets = views[0]['budgets']
        affected = {i.order_id for i in items}
        members = []
        for order in sorted(r.orders, key=lambda o:o.id):
            if order.id not in affected:
                continue
            b = budgets['orders'][order.id]
            c = MemberClaim.query.filter_by(merch_v2_order_id=order.id).first()
            net = c.net_paid_rappen if c else 0
            members.append(dict(name=order.member.display_name, order_id=order.id,
                before=dict(gross=order.gross_amount_rappen,subsidy=order.subsidy_amount_rappen,due=order.member_amount_due_rappen),
                after=b, paid=c.paid_rappen if c else 0, refunded=c.refunded_rappen if c else 0,
                net=net, additional=max(b['due']-net,0), refund=max(net-b['due'],0)))
        return dict(members=members, invoices=[dict(id=v['invoice'].id, reference=v['invoice'].reference,
            amount=v['amount'], refund=v['refund'], before=v['invoice'].total_rappen,
            after=budgets['invoices'][v['invoice'].id]['total']) for v in views],
            changes=changes, budgets=budgets)

    @classmethod
    def preview(cls, r, actor, form):
        Finance.require(actor, write=True)
        if form.get('supplier_agreed') != 'yes':
            raise MerchRoundError('Tatsächliche Zustimmung des Lieferanten zum gesamten Ausfall bestätigen.')
        supplier = Finance.integer(form.get('supplier_id',''))
        reason = Rounds.text(form.get('reason'), 'Klärungsvermerk', 1000)
        day = date.fromisoformat(form.get('credit_date',''))
        view = cls.projection(r,supplier)
        dates = [db.session.get(Invoice, inv['id']).invoice_date for inv in view['invoices']]
        if not max(dates+[r.ordered_at.date()]) <= day <= date.today():
            raise MerchRoundError('Klärungsdatum muss ab Bestellung/Rechnungen bis heute liegen.')
        proposal = dict(supplier=supplier,reason=reason,credit_date=day.isoformat())
        view['token'] = cls.serializer().dumps(dict(actor=actor.id,generation=actor.auth_generation,
            round=r.id,before=digest(Finance.snapshot(r)),proposal=proposal,nonce=uuid4().hex))
        view['proposal'] = proposal
        return view

    @classmethod
    def decode(cls, actor, token):
        Finance.require(actor, write=True)
        try:
            p=cls.serializer().loads(token,max_age=1800)
        except (BadData,TypeError):
            raise MerchRoundError('Ausfallnachweis ungültig oder abgelaufen.') from None
        if (p.get('actor'),p.get('generation')) != (actor.id,actor.auth_generation):
            raise MerchRoundError('Ausfallnachweis gehört nicht zu diesem Zugang.')
        return p

    @classmethod
    def retry(cls, actor, token):
        p=cls.decode(actor,token);r=Finance.load(p['round'],actor)
        if p['before'] != digest(Finance.snapshot(r)):
            raise MerchRoundError('Ausfallvorschau veraltet. Erneut prüfen.')
        view=cls.projection(r,p['proposal']['supplier']);view.update(token=token,proposal=p['proposal'])
        return view

    @classmethod
    def confirm(cls, actor, token):
        try:
            p=cls.decode(actor,token);r=Finance.load(p['round'],actor,lock=True)
            old=Finance.existing(token)
            if old:
                db.session.rollback();return old.id,False
            before=Finance.snapshot(r)
            if p['before'] != digest(before):
                raise MerchRoundError('Waren- oder Zahlungsstand geändert. Ausfallvorschau erneuern.')
            proposal=p['proposal'];view=cls.projection(r,proposal['supplier'])
            parent=Finance.action(r,actor,'supplier_failure',token,proposal,before)
            children=[]
            for v in view['invoices']:
                inv=db.session.get(Invoice,v['id'])
                a=Finance.action(r,actor,'credit',token+':'+str(inv.id),
                    dict(supplier_failure_action=parent.id,reason=proposal['reason'],credit_date=proposal['credit_date'],
                         changes={str(l.id):view['changes'][str(l.id)] for l in inv.lines}),before)
                children.append((a,inv.id))
                db.session.add(Credit(invoice_id=inv.id,action_id=a.id,credit_date=date.fromisoformat(proposal['credit_date']),
                    amount_rappen=v['amount'],reason=proposal['reason']))
            for key,quantity in view['changes'].items():
                line=db.session.get(Line,int(key));line.cancelled_quantity+=quantity;line.order_item.cancelled_quantity+=quantity
            for oid,b in view['budgets']['orders'].items():
                order=db.session.get(MerchOrderV2,oid)
                order.gross_amount_rappen,order.subsidy_amount_rappen,order.member_amount_due_rappen=b['gross'],b['subsidy'],b['due']
                claim=MemberClaim.query.filter_by(merch_v2_order_id=oid).first()
                if claim:claim.expected_rappen=b['due'];claim.sync_payment_status()
            for iid,b in view['budgets']['invoices'].items():
                inv=db.session.get(Invoice,iid)
                inv.total_rappen,inv.member_part_rappen,inv.subsidy_part_rappen=b['total'],b['member'],b['subsidy']
                inv.revision+=1;inv.version+=1
            r.version+=1;db.session.flush()
            from backend.services.merch_fulfillment import MerchFulfillmentService as Goods
            Goods.sync_delivery(r)
            after=Finance.snapshot(r)
            for a,iid in children:a.after_json=dict(after,finance_credit=dict(invoice_id=iid,approved_by=actor.id))
            parent.after_json=after
            db.session.flush();Lifecycle.sync(r,actor)
            db.session.commit();return parent.id,True
        except (MerchRoundError,ValueError,AccountingValidationError) as exc:
            db.session.rollback();raise MerchRoundError(str(exc)) from None
        except Exception:
            db.session.rollback();raise MerchRoundError('Lieferantenausfall nicht gespeichert. Keine Bestellung wurde teilweise storniert.') from None
