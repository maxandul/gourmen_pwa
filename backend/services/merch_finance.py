"""Position-backed invoices, commercial credits and separate actual cash flows."""
from datetime import date
from uuid import uuid4
from types import SimpleNamespace
from flask import current_app
from itsdangerous import URLSafeTimedSerializer,BadData
from backend.extensions import db
from backend.models.merch_v2 import (MerchRound,MerchOrderV2,MerchOrderItemV2,MerchRoundSupplierInvoice as Invoice,
    MerchInvoiceLine as Line,MerchInvoiceCredit as Credit,MerchFinanceAllocation as Link,MerchRoundAction as Action,MerchRoundStatus)
from backend.models.accounting import (MemberClaim,ClaimType,ClaimStatus,Account,AccountKind,Booking,BookingDirection,FiscalYear)
from backend.models.bank_payment_allocation import BankPaymentAllocation
from backend.services.merch_rounds import MerchRoundService as Rounds,MerchRoundError
from backend.services.area_permissions import AreaPermissionService as Permissions
from backend.services.accounting import AccountingService,AccountingValidationError
from backend.services.bank_import import BankImportService
from backend.services.payment_allocations import PaymentAllocationService
from backend.services.money import MoneyService as Money
from backend.services.billbro_correction import record,digest


class MerchFinanceError(MerchRoundError): pass


class MerchFinanceService:
    @staticmethod
    def serializer(): return URLSafeTimedSerializer(current_app.config['SECRET_KEY'],salt='merch-finance-v1')

    @staticmethod
    def require(actor,write=False,create=False):
        allowed=Permissions.has_scope(actor,'accounting_write' if (write or create) else 'accounting_read')
        if not write: allowed=allowed or Rounds.manage(actor)
        if not allowed: raise MerchFinanceError('Keine Berechtigung für diese Merch-Finanzaktion.')

    @classmethod
    def load(cls,rid,actor,lock=False):
        cls.require(actor)
        r=Rounds.load(rid,actor,lock=lock)
        if r.status not in (MerchRoundStatus.ORDERED_AT_SUPPLIER,MerchRoundStatus.DELIVERED,MerchRoundStatus.CLOSED):
            raise MerchFinanceError('Definitive Mitgliederpreise sind Voraussetzung.')
        if lock:
            Invoice.query.filter_by(round_id=rid).order_by(Invoice.id).populate_existing().with_for_update().all()
            MemberClaim.query.filter(MemberClaim.merch_v2_order_id.in_([o.id for o in r.orders])).order_by(MemberClaim.id).populate_existing().with_for_update().all()
        return r

    @classmethod
    def snapshot(cls,r):
        invoices=Invoice.query.filter_by(round_id=r.id).order_by(Invoice.id).populate_existing().all()
        claims=MemberClaim.query.filter(MemberClaim.merch_v2_order_id.in_([o.id for o in r.orders])).order_by(MemberClaim.id).populate_existing().all()
        links=Link.query.filter(db.or_(Link.invoice_id.in_([i.id for i in invoices]),Link.claim_id.in_([c.id for c in claims]))).order_by(Link.id).populate_existing().all()
        allocations=BankPaymentAllocation.query.filter(db.or_(BankPaymentAllocation.id.in_([l.allocation_id for l in links]),BankPaymentAllocation.claim_id.in_([c.id for c in claims]))).order_by(BankPaymentAllocation.id).populate_existing().all()
        bookings=[a.effective_booking for a in allocations if a.effective_booking]
        years=FiscalYear.query.filter(FiscalYear.id.in_([b.fiscal_year_id for b in bookings])).order_by(FiscalYear.id).populate_existing().all()
        return dict(round=Rounds.snapshot(r),invoices=[record(i) for i in invoices],lines=[record(l) for l in Line.query.filter(Line.invoice_id.in_([i.id for i in invoices])).order_by(Line.id)],
            credits=[record(c) for c in Credit.query.filter(Credit.invoice_id.in_([i.id for i in invoices])).order_by(Credit.id)],links=[record(l) for l in links],
            allocations=[record(a) for a in allocations],bookings=[record(b) for b in bookings],transactions=[record(a.transaction) for a in allocations],years=[record(y) for y in years],
            movements=cls.goods_snapshot(r),replacements=cls.replacement_snapshot(r))

    @staticmethod
    def replacement_snapshot(r):
        from backend.models.merch_v2 import MerchReplacement
        return [record(p) for p in MerchReplacement.query.filter_by(round_id=r.id).order_by(MerchReplacement.id).populate_existing()]

    @staticmethod
    def goods_snapshot(r):
        from backend.services.merch_fulfillment import MerchFulfillmentService as Goods
        return [record(m) for m in Goods.rows(r)]

    @classmethod
    def token(cls,r,actor,action,source=None,tx=None,position=None):
        cls.require(actor,write=action not in ('invoice',),create=action=='invoice')
        return cls.serializer().dumps(dict(actor=actor.id,generation=actor.auth_generation,round=r.id,action=action,source=source,position=position,
            before=digest(cls.snapshot(r)),tx=record(tx) if tx else None,nonce=uuid4().hex))

    @classmethod
    def decode(cls,actor,action,token):
        cls.require(actor,write=action!='invoice',create=action=='invoice')
        try: p=cls.serializer().loads(token,max_age=1800)
        except (BadData,TypeError): raise MerchFinanceError('Finanznachweis ungültig oder abgelaufen.') from None
        if (p.get('actor'),p.get('generation'),p.get('action'))!=(actor.id,actor.auth_generation,action):
            raise MerchFinanceError('Finanznachweis gehört nicht zu diesem Zugang oder dieser Aktion.')
        return p

    @staticmethod
    def integer(raw):
        raw=str(raw)
        if not raw.isascii() or not raw.isdigit() or len(raw)>10: raise MerchFinanceError('Menge als ganze nichtnegative Zahl eingeben.')
        return int(raw)

    @staticmethod
    def apportioned(total,weights):
        denominator=sum(weights.values())
        if not denominator: return {key:0 for key in weights}
        result={key:total*w//denominator for key,w in weights.items()}
        order=sorted(weights,key=lambda k:(-(total*weights[k]%denominator),k))
        for key in order[:total-sum(result.values())]: result[key]+=1
        return result

    @classmethod
    def budgets(cls,r,changes=None,addition=None,pending_invoice=None):
        changes=changes or {}
        invoices=Invoice.query.filter_by(round_id=r.id).order_by(Invoice.id).all()
        lines=Line.query.filter(Line.invoice_id.in_([i.id for i in invoices])).order_by(Line.id).all()
        if pending_invoice:
            pending=SimpleNamespace(id=pending_invoice['id'],supplier_id=pending_invoice['supplier_id'],original_total_rappen=0)
            invoices=[i for i in invoices if i.id!=pending.id]+[pending]
            lines=lines+[SimpleNamespace(id=-int(key),invoice_id=pending.id,invoice=pending,
                order_item_id=int(key),quantity=q,cancelled_quantity=0) for key,q in pending_invoice['chosen'].items()]
        items={i.id:i for o in r.orders if o.gross_amount_rappen is not None for i in o.order_items}
        by_item={key:[] for key in items}
        for line in lines:
            if line.order_item_id not in items or line.invoice.supplier_id!=items[line.order_item_id].round_item.variant.article.supplier_id:
                raise MerchFinanceError('Rechnungsposition passt nicht zur Runde oder zum Lieferanten.')
            by_item[line.order_item_id].append(line)
        net_quantities={}
        for key,item in items.items():
            assigned=sum(l.quantity for l in by_item[key]);cancelled=sum(l.cancelled_quantity for l in by_item[key])
            if assigned>item.quantity or cancelled!=item.cancelled_quantity or not 0<=item.cancelled_quantity<=item.quantity:
                raise MerchFinanceError('Rechnungs- und Stornomengen sind widersprüchlich.')
            extra=0
            for line in by_item[key]:
                delta=changes.get(str(line.id),0)
                if type(delta) is not int or not 0<=delta<=line.quantity-line.cancelled_quantity:
                    raise MerchFinanceError('Gutschrift überschreitet verbleibende Rechnungsmenge.')
                extra+=delta
            if type(item.unit_price_final_rappen) is not int or not 0<=item.unit_price_final_rappen<=Money.MAX_RAPPEN:
                raise MerchFinanceError('Definitiver Ausführungspreis fehlt oder ist ungültig.')
            net_quantities[key]=item.quantity-cancelled-extra
        order_budgets={};line_subsidies={}
        for o in r.orders:
            if o.gross_amount_rappen is None: continue
            weights={i.id:net_quantities[i.id]*i.unit_price_final_rappen for i in o.order_items}
            if addition and addition['order_id']==o.id:
                weights[-1]=addition['quantity']*addition['price']
            gross=sum(weights.values());subsidy=min(r.subsidy_per_member_rappen,gross)
            if not 0<=subsidy<=gross<=Money.MAX_RAPPEN: raise MerchFinanceError('Warenwert oder Zuschuss ungültig.')
            line_subsidies.update(cls.apportioned(subsidy,weights))
            order_budgets[o.id]=dict(gross=gross,subsidy=subsidy,due=gross-subsidy)
        invoice_budgets={i.id:dict(total=0,member=0,subsidy=0) for i in invoices if i.original_total_rappen is not None}
        position_budgets={}
        for key,item in items.items():
            cumulative=0;previous_subsidy=0
            for line in by_item[key]:
                if line.invoice_id not in invoice_budgets: raise MerchFinanceError('Rechnungsposition ohne Finanzzuordnung.')
                quantity=line.quantity-line.cancelled_quantity-changes.get(str(line.id),0)
                cumulative+=quantity
                target=line_subsidies[key]*cumulative//net_quantities[key] if net_quantities[key] else 0
                subsidy=target-previous_subsidy;previous_subsidy=target
                gross=quantity*item.unit_price_final_rappen
                position_budgets[line.id]=dict(total=gross,member=gross-subsidy,subsidy=subsidy)
                b=invoice_budgets[line.invoice_id];b['total']+=gross;b['subsidy']+=subsidy;b['member']+=gross-subsidy
        return dict(orders=order_budgets,invoices=invoice_budgets,positions=position_budgets)

    @staticmethod
    def validate_link(link):
        a=link.allocation
        if a.reversal_id: return
        b,tx=a.booking,a.transaction
        outgoing=link.kind!='supplier_refund'
        codes=('6650','6660') if link.kind=='supplier_payment' else ('3620',) if link.kind=='supplier_refund' else ('6710',)
        member=link.claim.member_id if link.kind=='member_refund' and link.claim else None
        rid=link.claim.merch_v2_order.round_id if link.kind=='member_refund' and link.claim else link.invoice.round_id if link.invoice else None
        source=link.claim_id if link.kind=='member_refund' else link.invoice_id
        if (not link.action or link.action.round_id!=rid or link.action.action!=link.kind or
                link.action.payload_json.get('source')!=source or not any(old==record(link) for old in link.action.after_json.get('links',[]))):
            raise MerchFinanceError('Merch-Zuordnung weicht von ihrer bestätigten Historie ab.')
        original=next((old for old in link.action.after_json.get('bookings',[]) if b and old['id']==b.id),None)
        if not original or b.account_id!=original['account_id']:
            raise MerchFinanceError('Merch-Buchungskonto wurde nachträglich geändert.')
        if (a.kind!='booking' or not b or b.reversal_id or b.account.code not in codes or
                tx.direction!=(BookingDirection.OUT if outgoing else BookingDirection.IN) or b.direction!=tx.direction or
                a.member_id!=member or b.member_id!=member or b.event_id is not None or
                b.amount_rappen!=a.amount_rappen or b.payment_ref!=tx.line_key or b.booking_date!=tx.booked_date or
                b.fiscal_year.year!=tx.booked_date.year or not link.action):
            raise MerchFinanceError('Merch-Banknachweis ist nicht eindeutig. Zuerst gezielt abgleichen.')

    @classmethod
    def validate_member_refunds(cls,claim):
        for link in Link.query.filter_by(claim_id=claim.id):
            if link.kind!='member_refund': raise MerchFinanceError('Fremde Zuordnung an Merch-Forderung.')
            cls.validate_link(link)

    @classmethod
    def validate(cls,r):
        from backend.services.claim_payment_evidence import ClaimPaymentEvidence
        from backend.services.merch_fulfillment import MerchFulfillmentService as Goods
        Goods.validate(r)
        budgets=cls.budgets(r)
        for o in r.orders:
            if o.id not in budgets['orders']: continue
            b=budgets['orders'][o.id]
            if (o.gross_amount_rappen,o.subsidy_amount_rappen,o.member_amount_due_rappen)!=(b['gross'],b['subsidy'],b['due']):
                raise MerchFinanceError('Bestellwerte stimmen nicht mit verbleibenden Positionen überein.')
            claims=MemberClaim.query.filter_by(merch_v2_order_id=o.id).all()
            if len(claims)>(1) or (b['due'] and not claims): raise MerchFinanceError('Mitgliederforderung fehlt oder ist nicht eindeutig.')
            for c in claims:
                if c.expected_rappen!=b['due'] or c.member_id!=o.member_id or c.claim_type!=ClaimType.MERCH or not c.is_club_claim or c.status==ClaimStatus.ERLASSEN:
                    raise MerchFinanceError('Mitgliederforderung weicht vom bestätigten Rest ab.')
                ClaimPaymentEvidence.validate(c)
        for inv in Invoice.query.filter_by(round_id=r.id):
            if inv.original_total_rappen is None: continue
            b=budgets['invoices'][inv.id]
            original=sum(l.quantity*l.order_item.unit_price_final_rappen for l in inv.lines)
            credits=db.session.query(db.func.coalesce(db.func.sum(Credit.amount_rappen),0)).filter_by(invoice_id=inv.id).scalar()
            if not inv.supplier_id or not inv.reference or not inv.invoice_date or original!=inv.original_total_rappen or original-credits!=inv.total_rappen or (inv.total_rappen,inv.member_part_rappen,inv.subsidy_part_rappen)!=(b['total'],b['member'],b['subsidy']) or inv.net_paid_rappen<0:
                raise MerchFinanceError('Rechnung, Gutschriften oder Zahlungsstand sind widersprüchlich.')
            for link in Link.query.filter_by(invoice_id=inv.id): cls.validate_link(link)
        return budgets

    @classmethod
    def action(cls,r,actor,action,token,payload,before):
        a=Action(round_id=r.id,actor_id=actor.id,action=action,request_hash=digest(token),payload_json=payload,before_json=before,after_json={})
        db.session.add(a);db.session.flush();return a

    @staticmethod
    def existing(token,payload=None):
        a=Action.query.filter_by(request_hash=digest(token)).first()
        if a and payload is not None and a.payload_json!=payload: raise MerchFinanceError('Bereits bestätigte Aktion mit anderen Eingaben. Neu vorbereiten.')
        return a

    @classmethod
    def unclassified(cls, inv):
        if (any(getattr(inv, key) is not None for key in ('original_total_rappen','total_rappen',
                'member_part_rappen','subsidy_part_rappen')) or inv.lines or
                Credit.query.filter_by(invoice_id=inv.id).first() or Link.query.filter_by(invoice_id=inv.id).first()):
            raise MerchFinanceError('Beleg ist bereits finanziell verwendet. Bestehende Rechnung gezielt klären.')
        histories=Action.query.filter(Action.round_id==inv.round_id,Action.action.in_(('invoice','invoice_classify'))).all()
        if any((a.action=='invoice_classify' and a.payload_json.get('invoice')==inv.id) or
                any(row.get('id')==inv.id and row.get('original_total_rappen') is not None
                    for row in a.after_json.get('invoices',[])) for a in histories):
            raise MerchFinanceError('Frühere finanzielle Zuordnung vorhanden. Belegstand zuerst gezielt klären.')

    @classmethod
    def invoice_projection(cls, r, form, source=None):
        """Pure input/budget projection shared by fresh and existing invoices."""
        cls.validate(r)
        if source:
            if source.round_id!=r.id:
                raise MerchFinanceError('Beleg gehört zu einer anderen Runde.')
            cls.unclassified(source)
        supplier_id=cls.integer(form.get('supplier_id',''))
        day=date.fromisoformat(form.get('invoice_date',''))
        reference=Rounds.text(form.get('reference'),'Rechnungsreferenz',160)
        if source and ((source.supplier_id is not None and source.supplier_id!=supplier_id) or
                (bool(source.reference) and source.reference!=reference) or
                (source.invoice_date is not None and source.invoice_date!=day)):
            raise MerchFinanceError('Bekannte Lieferanten-, Referenz- oder Datumsangaben unverändert übernehmen.')
        duplicate=Invoice.query.filter_by(round_id=r.id,supplier_id=supplier_id,reference=reference).first()
        if duplicate and (not source or duplicate.id!=source.id):
            raise MerchFinanceError('Diese Rechnungsreferenz ist bereits vorhanden. Vorhandenen Beleg zuordnen statt doppelt erfassen.')
        items={i.id:i for o in r.orders if o.gross_amount_rappen is not None for i in o.order_items}
        if any(k.startswith('invoice_qty_') and k not in {f'invoice_qty_{key}' for key in items} for k in form):
            raise MerchFinanceError('Fremde Rechnungsposition.')
        chosen={str(key):cls.integer(form.get(f'invoice_qty_{key}','0')) for key in items}
        chosen={key:q for key,q in chosen.items() if q}
        if not chosen:
            raise MerchFinanceError('Mindestens eine Rechnungsposition zuordnen.')
        rows=[]
        for key,q in chosen.items():
            item=items[int(key)]
            allocated=db.session.query(db.func.coalesce(db.func.sum(Line.quantity),0)).filter_by(order_item_id=item.id).scalar()
            if item.round_item.variant.article.supplier_id!=supplier_id or q>item.quantity-allocated:
                raise MerchFinanceError('Rechnungsmenge bereits zugeordnet oder falscher Lieferant.')
            rows.append(dict(item=item.id,member=item.order.member.display_name,article=item.round_item.variant.article.name,
                execution=item.round_item.variant.attributes,quantity=q,price=item.unit_price_final_rappen,
                total=q*item.unit_price_final_rappen))
        iid=source.id if source else -1
        budget=cls.budgets(r,pending_invoice=dict(id=iid,supplier_id=supplier_id,chosen=chosen))['invoices'][iid]
        if budget['total']!=sum(row['total'] for row in rows) or budget['member']+budget['subsidy']!=budget['total']:
            raise MerchFinanceError('Rechnungsaufteilung ist nicht summengleich.')
        proposal=dict(supplier_id=supplier_id,reference=reference,invoice_date=day.isoformat(),chosen=chosen)
        return dict(proposal=proposal,rows=rows,budget=budget,
            supplier=items[int(next(iter(chosen)))].round_item.variant.article.supplier.name)

    @classmethod
    def stage_invoice(cls,r,proposal,source=None):
        """Caller owns locks, signed state, history and single commit boundary."""
        inv=source or Invoice(round_id=r.id)
        if source:
            cls.unclassified(source)
            inv.version+=1
        inv.supplier_id=proposal['supplier_id'];inv.reference=proposal['reference']
        inv.invoice_date=date.fromisoformat(proposal['invoice_date'])
        inv.original_total_rappen=sum(db.session.get(MerchOrderItemV2,int(key)).unit_price_final_rappen*q
            for key,q in proposal['chosen'].items())
        inv.total_rappen=inv.original_total_rappen;inv.member_part_rappen=0;inv.subsidy_part_rappen=0
        db.session.add(inv);db.session.flush()
        for key,q in proposal['chosen'].items():
            db.session.add(Line(invoice_id=inv.id,order_item_id=int(key),quantity=q))
        db.session.flush();budget=cls.budgets(r)['invoices'][inv.id]
        inv.member_part_rappen=budget['member'];inv.subsidy_part_rappen=budget['subsidy']
        return inv

    @classmethod
    def create_invoice(cls,actor,token,form):
        try:
            p=cls.decode(actor,'invoice',token);r=cls.load(p['round'],actor,lock=True)
            raw={key:value for key,value in Rounds.raw(form).items() if key!='finance_token'}
            old=cls.existing(token,raw)
            if old: db.session.rollback();return old.id,False
            before=cls.snapshot(r)
            if p['before']!=digest(before): raise MerchFinanceError('Runden- oder Finanzstand geändert. Erneut prüfen.')
            cls.validate(r)
            view=cls.invoice_projection(r,form)
            cls.stage_invoice(r,view['proposal'])
            r.version+=1;db.session.flush()
            a=cls.action(r,actor,'invoice',token,raw,before);a.after_json=cls.snapshot(r)
            from backend.services.merch_lifecycle import MerchLifecycleService
            MerchLifecycleService.sync(r,actor)
            db.session.commit();return a.id,True
        except (MerchRoundError,ValueError,AccountingValidationError) as exc:
            db.session.rollback();raise MerchFinanceError(str(exc)) from None
        except Exception:
            db.session.rollback();raise MerchFinanceError('Rechnung nicht gespeichert. Bestehende Werte bleiben erhalten.') from None

    @classmethod
    def credit_preview(cls,actor,invoice_id,form):
        cls.require(actor,write=True)
        inv=db.session.get(Invoice,invoice_id)
        if not inv or inv.original_total_rappen is None: raise MerchFinanceError('Finanziell zugeordnete Rechnung fehlt.')
        r=cls.load(inv.round_id,actor);cls.validate(r)
        if form.get('supplier_agreed')!='yes': raise MerchFinanceError('Tatsächliche Zustimmung des Lieferanten bestätigen.')
        reason=Rounds.text(form.get('reason'),'Gutschriftgrund',1000)
        credit_date=date.fromisoformat(form.get('credit_date',''))
        if credit_date<inv.invoice_date: raise MerchFinanceError('Gutschrift liegt vor der Rechnung.')
        allowed={f'credit_qty_{l.id}' for l in inv.lines}
        if any(k.startswith('credit_qty_') and k not in allowed for k in form): raise MerchFinanceError('Fremde Gutschriftposition.')
        changes={str(l.id):cls.integer(form.get(f'credit_qty_{l.id}','0')) for l in inv.lines}
        if not any(changes.values()): raise MerchFinanceError('Mindestens eine bestätigte Stornomenge erforderlich.')
        view=cls.credit_projection(r,inv,changes)
        proposal=dict(changes=changes,reason=reason,credit_date=credit_date.isoformat())
        view['token']=cls.serializer().dumps(dict(actor=actor.id,generation=actor.auth_generation,round=r.id,action='credit',source=invoice_id,
            before=digest(cls.snapshot(r)),proposal=proposal,nonce=uuid4().hex))
        return view

    @classmethod
    def credit_projection(cls,r,inv,changes):
        from backend.services.merch_fulfillment import MerchFulfillmentService as Goods
        quantities=Goods.validate(r)
        for item_id,q in quantities.items():
            cancelled=sum(changes.get(str(l.id),0) for l in inv.lines if l.order_item_id==item_id)
            if q['remaining']-cancelled<q['received']:
                raise MerchFinanceError('Bereits erhaltene Ware vor Gutschrift zuerst tatsächlich retournieren und die Retoure erfassen.')
        budgets=cls.budgets(r,changes)
        amount=sum(changes.get(str(l.id),0)*l.order_item.unit_price_final_rappen for l in inv.lines)
        rows=[]
        for o in r.orders:
            if o.id not in budgets['orders']:continue
            b=budgets['orders'][o.id];c=MemberClaim.query.filter_by(merch_v2_order_id=o.id).first()
            rows.append(dict(name=o.member.display_name,gross=b['gross'],subsidy=b['subsidy'],due=b['due'],paid=c.paid_rappen if c else 0,
                refund=max((c.net_paid_rappen if c else 0)-b['due'],0)))
        return dict(rows=rows,amount=amount,budgets=budgets,refund=max(inv.net_paid_rappen-budgets['invoices'][inv.id]['total'],0),invoice=inv)

    @classmethod
    def credit_retry(cls,actor,token):
        p=cls.decode(actor,'credit',token);r=cls.load(p['round'],actor)
        if digest(cls.snapshot(r))!=p['before']: raise MerchFinanceError('Finanzstand geändert. Neue Gutschriftvorschau erforderlich.')
        inv=db.session.get(Invoice,p['source']);cls.validate(r)
        view=cls.credit_projection(r,inv,p['proposal']['changes']);view['token']=token;view['proposal']=p['proposal'];return view

    @classmethod
    def credit(cls,actor,token):
        try:
            p=cls.decode(actor,'credit',token);r=cls.load(p['round'],actor,lock=True)
            old=cls.existing(token)
            if old: db.session.rollback();return old.id,False
            before=cls.snapshot(r)
            if digest(before)!=p['before']: raise MerchFinanceError('Finanzstand geändert. Neue Gutschriftvorschau erforderlich.')
            cls.validate(r);inv=db.session.get(Invoice,p['source']);proposal=p['proposal']
            view=cls.credit_projection(r,inv,proposal['changes'])
            for line in inv.lines:
                quantity=proposal['changes'].get(str(line.id),0)
                line.cancelled_quantity+=quantity;line.order_item.cancelled_quantity+=quantity
            for oid,b in view['budgets']['orders'].items():
                o=db.session.get(MerchOrderV2,oid);o.gross_amount_rappen=b['gross'];o.subsidy_amount_rappen=b['subsidy'];o.member_amount_due_rappen=b['due']
                c=MemberClaim.query.filter_by(merch_v2_order_id=oid).first()
                if c:c.expected_rappen=b['due'];c.sync_payment_status()
            for iid,b in view['budgets']['invoices'].items():
                i=db.session.get(Invoice,iid);i.total_rappen=b['total'];i.member_part_rappen=b['member'];i.subsidy_part_rappen=b['subsidy'];i.revision+=1;i.version+=1
            r.version+=1;db.session.flush()
            a=cls.action(r,actor,'credit',token,proposal,before)
            db.session.add(Credit(invoice_id=inv.id,action_id=a.id,credit_date=date.fromisoformat(proposal['credit_date']),amount_rappen=view['amount'],reason=proposal['reason']))
            from backend.services.merch_fulfillment import MerchFulfillmentService as Goods
            db.session.flush();Goods.sync_delivery(r)
            after=cls.snapshot(r);after['finance_credit']=dict(invoice_id=inv.id,approved_by=actor.id);a.after_json=after
            from backend.services.merch_lifecycle import MerchLifecycleService
            MerchLifecycleService.sync(r,actor)
            db.session.commit();return a.id,True
        except (MerchRoundError,ValueError,AccountingValidationError) as exc:
            db.session.rollback();raise MerchFinanceError(str(exc)) from None
        except Exception:
            db.session.rollback();raise MerchFinanceError('Gutschrift nicht gespeichert. Rechnung und Zahlungen bleiben erhalten.') from None

    @staticmethod
    def refund_approval(claim):
        a=Action.query.filter(Action.round_id==claim.merch_v2_order.round_id,Action.action.in_(('credit','replacement_apply'))).order_by(Action.id.desc()).first()
        if not a or not a.after_json.get('finance_credit') or not any(c['id']==claim.id and c['expected_rappen']==claim.expected_rappen for c in a.after_json['round']['claims']):
            raise MerchFinanceError('Aktuelle bestätigte Merch-Gutschrift fehlt.')
        return a

    @classmethod
    def options(cls,actor,tx):
        if not Permissions.has_scope(actor,'accounting_write') or not tx.is_pending or tx.is_collective:return {}
        result={kind:[] for kind in ('supplier_payment','supplier_refund','member_refund')}
        for inv in Invoice.query.filter(Invoice.original_total_rappen.isnot(None)).order_by(Invoice.id):
            kind='supplier_refund' if tx.is_income else 'supplier_payment'
            amount=inv.refund_due_rappen if tx.is_income else inv.open_rappen
            active_expenses=[l for l in Link.query.filter_by(invoice_id=inv.id,kind='supplier_payment') if not l.allocation.reversal_id]
            positional=any(l.basis_json.get('position') is not None for l in active_expenses)
            general=any(l.basis_json.get('position') is None for l in active_expenses)
            if amount>0 and (tx.is_income or not positional):
                result[kind].append(dict(label=f'{inv.round.title} · {inv.supplier.name} · {inv.reference} · CHF {amount/100:.2f} offen',token=cls.token(inv.round,actor,kind,inv.id,tx)))
            if not tx.is_income and amount>0 and not general:
                budgets=cls.budgets(inv.round)['positions']
                for line in inv.lines:
                    used=sum(l.allocation.amount_rappen for l in active_expenses if l.basis_json.get('position')==line.id)
                    remaining=max(budgets[line.id]['total']-used,0)
                    if remaining:
                        result[kind].append(dict(label=f'{inv.round.title} · {inv.reference} · Position {line.order_item.order.member.display_name}: {line.order_item.round_item.variant.article.name} · CHF {min(amount,remaining)/100:.2f} offen',
                            token=cls.token(inv.round,actor,kind,inv.id,tx,position=line.id)))
        if not tx.is_income:
            for c in MemberClaim.query.filter(MemberClaim.merch_v2_order_id.isnot(None)).order_by(MemberClaim.id):
                if c.refund_due_rappen>0:
                    try:cls.refund_approval(c)
                    except MerchFinanceError:continue
                    result['member_refund'].append(dict(label=f'{c.member.display_name} · {c.merch_v2_order.round.title} · CHF {c.refund_due_rappen/100:.2f}',token=cls.token(c.merch_v2_order.round,actor,'member_refund',c.id,tx)))
        return result

    @classmethod
    def cash(cls,actor,token,kind,amount):
        try:
            p=cls.decode(actor,kind,token)
            if kind not in ('supplier_payment','supplier_refund','member_refund') or not p.get('tx'): raise MerchFinanceError('Ungültige Bankaktion.')
            tx=BankImportService.get_transaction(p['tx']['id'],lock=True)
            AccountingService.validate_booking_amount(amount)
            payload=dict(amount=amount,kind=kind,source=p['source'],position=p.get('position'))
            old=cls.existing(token,payload)
            if old:db.session.rollback();return old.id,False
            if record(tx)!=p['tx']: raise MerchFinanceError('Bankstand geändert. Neu laden.')
            year=AccountingService.get_or_create_fiscal_year(tx.booked_date.year,commit=False)
            if not AccountingService.lock_fiscal_years(year.id)[year.id].is_open: raise MerchFinanceError('Zahlungsjahr ist nicht offen.')
            r=cls.load(p['round'],actor,lock=True)
            before=cls.snapshot(r)
            if digest(before)!=p['before']: raise MerchFinanceError('Merch-Finanzstand geändert. Neu laden.')
            cls.validate(r)
            inv=None;claim=None;basis={};member=None
            if kind=='member_refund':
                claim=db.session.get(MemberClaim,p['source'])
                if not claim or not claim.merch_v2_order or claim.merch_v2_order.round_id!=r.id or amount>claim.refund_due_rappen or tx.is_income:
                    raise MerchFinanceError('Mitgliederrückzahlung überschreitet offenen Rest oder Quelle ist unzulässig.')
                cls.refund_approval(claim);member=claim.member_id
                dates=[a.transaction.booked_date for a in BankPaymentAllocation.query.filter_by(claim_id=claim.id,kind='claim',reversal_id=None)]
                if not dates or tx.booked_date<max(dates): raise MerchFinanceError('Rückzahlung liegt vor den zugehörigen Eingängen.')
                portions=[('6710',amount)]
            else:
                inv=db.session.get(Invoice,p['source'])
                if not inv or inv.round_id!=r.id or inv.original_total_rappen is None: raise MerchFinanceError('Rechnung gehört nicht zur Runde.')
                basis=dict(total=inv.total_rappen,member=inv.member_part_rappen,subsidy=inv.subsidy_part_rappen,revision=inv.revision)
                if kind=='supplier_refund':
                    if not tx.is_income or amount>inv.refund_due_rappen: raise MerchFinanceError('Lieferantenrückfluss überschreitet offenen Rest.')
                    dates=[l.allocation.transaction.booked_date for l in Link.query.filter_by(invoice_id=inv.id,kind='supplier_payment') if not l.allocation.reversal_id]
                    if not dates or tx.booked_date<max(dates): raise MerchFinanceError('Lieferantenrückfluss liegt vor zugehörigen Ausgängen.')
                    portions=[('3620',amount)]
                else:
                    if tx.is_income or amount>inv.open_rappen or not inv.total_rappen: raise MerchFinanceError('Lieferantenzahlung überschreitet offenen Rest.')
                    active=[l for l in Link.query.filter_by(invoice_id=inv.id,kind=kind) if not l.allocation.reversal_id]
                    position=p.get('position')
                    if any((l.basis_json.get('position') is None)!=(position is None) for l in active):
                        raise MerchFinanceError('Rechnungs- und positionsgebundene Zahlungen nicht ungeprüft mischen. Bestehende Zuordnung zuerst klären.')
                    if position is not None:
                        line=db.session.get(Line,position)
                        if not line or line.invoice_id!=inv.id:raise MerchFinanceError('Zahlungsposition gehört nicht zur Rechnung.')
                        budget=cls.budgets(r)['positions'][position]
                        used=sum(l.allocation.amount_rappen for l in active if l.basis_json.get('position')==position)
                        if amount>max(budget['total']-used,0):raise MerchFinanceError('Betrag überschreitet offenen Positionsrest.')
                        basis.update(budget);basis['position']=position
                    else:basis['position']=None
                    prior=[l for l in active if l.revision==inv.revision and l.basis_json.get('position')==position]
                    paid=sum(l.allocation.amount_rappen for l in prior);paid_member=sum(l.allocation.amount_rappen for l in prior if l.allocation.booking.account.code=='6650')
                    target=(paid+amount)*basis['member']//basis['total']
                    part=max(0,min(amount,target-paid_member));portions=[('6650',part),('6660',amount-part)]
            a=cls.action(r,actor,kind,token,payload,before)
            for code,value in portions:
                if not value:continue
                account=Account.query.filter_by(code=code,is_active=True,kind=AccountKind.INCOME if tx.is_income else AccountKind.EXPENSE).first()
                if not account:raise MerchFinanceError('Passendes aktives Konto '+code+' fehlt.')
                row=PaymentAllocationService.allocate(tx.id,expected_version=tx.allocation_version,kind='booking',amount_rappen=value,actor=actor,account_id=account.id,member_id=member,commit=False)
                db.session.add(Link(invoice_id=inv.id if inv else None,claim_id=claim.id if claim else None,allocation_id=row.id,action_id=a.id,kind=kind,revision=inv.revision if inv else 0,basis_json=basis))
            if inv:inv.version+=1
            r.version+=1;db.session.flush()
            if claim:claim.sync_payment_status()
            a.after_json=cls.snapshot(r)
            from backend.services.merch_lifecycle import MerchLifecycleService
            MerchLifecycleService.sync(r,actor)
            db.session.commit();return a.id,True
        except (MerchRoundError,ValueError,AccountingValidationError) as exc:
            db.session.rollback();raise MerchFinanceError(str(exc)) from None
        except Exception:
            db.session.rollback();raise MerchFinanceError('Merch-Bankabgleich nicht gespeichert. Bestehende Werte bleiben erhalten.') from None

    @classmethod
    def validate_reversal(cls,rows):
        links=[a.merch_finance for a in rows if a.merch_finance]
        round_ids={l.invoice.round_id if l.invoice else l.claim.merch_v2_order.round_id for l in links}
        round_ids.update(a.claim.merch_v2_order.round_id for a in rows if a.claim and a.claim.merch_v2_order_id)
        for rid in sorted(round_ids):
            MerchRound.query.filter_by(id=rid).populate_existing().with_for_update().one()
        Invoice.query.filter(Invoice.round_id.in_(round_ids)).order_by(Invoice.id).populate_existing().with_for_update().all()
        for iid in sorted({l.invoice_id for l in links if l.invoice_id}):
            inv=Invoice.query.filter_by(id=iid).populate_existing().with_for_update().one()
            removed_paid=sum(l.allocation.amount_rappen for l in links if l.invoice_id==iid and l.kind=='supplier_payment')
            removed_refund=sum(l.allocation.amount_rappen for l in links if l.invoice_id==iid and l.kind=='supplier_refund')
            if inv.net_paid_rappen-removed_paid+removed_refund<0: raise MerchFinanceError('Lieferantenrückflüsse zuerst gezielt berichtigen; Nettoausgang würde negativ.')
        for link in links:cls.validate_link(link)
