"""Separate v2 round entry; legacy routes and identities remain available until cutover."""
from flask import Blueprint,render_template,request,redirect,url_for,flash,abort
from flask_login import login_required,current_user
from backend.extensions import db
from werkzeug.datastructures import MultiDict
from backend.models.merch_v2 import (MerchRound,MerchVariantV2,MerchArticleV2,MerchRoundStatus as Status,MerchOrderStatus)
from backend.models.accounting import MemberClaim
from backend.services.area_permissions import AreaPermissionService as Permissions
from backend.services.merch_rounds import MerchRoundService as Service,MerchRoundError

bp=Blueprint('merch_rounds',__name__)


def flags():
    return dict(can_manage=Service.manage(current_user),can_finance=Permissions.has_scope(current_user,'accounting_read'))


def home(error=None):
    context=flags()
    rounds=MerchRound.query.order_by(MerchRound.id.desc())
    if not (context['can_manage'] or context['can_finance']): rounds=rounds.filter(MerchRound.status!=Status.DRAFT)
    tokens={a:Service.token(0,a,current_user) for a in ('create','catalogue')} if context['can_manage'] else {}
    if error and request.form.get('action') in tokens:
        try: tokens[request.form['action']]=Service.retry_token(0,request.form['action'],current_user,request.form.get('form_token'))
        except MerchRoundError: pass
    return render_template('merch_rounds/index.html',rounds=rounds.all(),error=error,values=request.form,
        variants=MerchVariantV2.query.order_by(MerchVariantV2.id).all() if context['can_manage'] else [],
        articles=MerchArticleV2.query.order_by(MerchArticleV2.id).all() if context['can_manage'] else [],
        tokens=tokens,**context),400 if error else 200


@bp.route('/',methods=['GET','POST'])
@login_required
def index():
    if not current_user.is_active: abort(403)
    if request.method=='POST':
        if not Service.manage(current_user): abort(403)
        try:
            rid,_=Service.command(0,request.form.get('action'),current_user,request.form.get('form_token'),request.form)
            return redirect(url_for('merch_rounds.detail',rid=rid) if rid else url_for('merch_rounds.index'))
        except MerchRoundError as exc: return home(str(exc))
    return home()


@bp.route('/<int:rid>',methods=['GET','POST'])
@login_required
def detail(rid):
    context=flags()
    try: r=Service.load(rid,current_user)
    except MerchRoundError: abort(403)
    preview,error,values=None,None,request.form
    action=request.form.get('action')
    if request.method=='POST':
        if action not in ('order','cancel') and not context['can_manage']: abort(403)
        try:
            if action=='pricing_preview': preview=Service.pricing_preview(rid,current_user,request.form)
            elif action=='prices':
                Service.finalize(rid,current_user,request.form.get('pricing_token'))
                flash('Effektive Preise und Mitgliederanteile festgeschrieben. Bankeingänge werden getrennt abgeglichen.','success')
                return redirect(url_for('merch_rounds.detail',rid=rid))
            else:
                Service.command(rid,action,current_user,request.form.get('form_token'),request.form)
                return redirect(url_for('merch_rounds.detail',rid=rid))
        except (MerchRoundError,ValueError) as exc:
            error=str(exc)
            if action=='prices':
                try:
                    preview=Service.pricing_retry(rid,current_user,request.form.get('pricing_token'))
                    values=MultiDict({f'price_{key}':f'{value/100:.2f}' for key,value in preview['prices'].items()})
                    values['supplier_order_confirmed']='yes'
                except MerchRoundError: pass
    r=Service.load(rid,current_user)
    actions=[]
    if context['can_manage']:
        actions+=['sortiment','open'] if r.status==Status.DRAFT else ['lock'] if r.status==Status.OPEN else []
    if r.status==Status.OPEN: actions+=['order','cancel']
    orders=sorted(r.orders,key=lambda o:o.member_id)
    if not (context['can_manage'] or context['can_finance']): orders=[o for o in orders if o.member_id==current_user.id]
    own=next((o for o in r.orders if o.member_id==current_user.id),None)
    quantities={i.round_item_id:i.quantity for i in own.order_items} if own and own.status!=MerchOrderStatus.CANCELLED else {}
    claims={c.merch_v2_order_id:c for c in MemberClaim.query.filter(MemberClaim.merch_v2_order_id.in_([o.id for o in orders]))}
    totals=dict(gross=sum(o.gross_amount_rappen or 0 for o in r.orders),subsidy=sum(o.subsidy_amount_rappen or 0 for o in r.orders),due=sum(o.member_amount_due_rappen or 0 for o in r.orders)) if context['can_manage'] or context['can_finance'] else None
    tokens={a:Service.token(rid,a,current_user) for a in actions}
    if error and action in tokens:
        try: tokens[action]=Service.retry_token(rid,action,current_user,request.form.get('form_token'))
        except MerchRoundError: pass
    from backend.services.merch_fulfillment import MerchFulfillmentService as Goods
    from backend.services.accounting import AccountingValidationError
    goods_quantities,goods_states,goods_error={}, {}, None
    if r.status in (*Goods.STATUSES,Status.CLOSED):
        try: goods_quantities,goods_states=Goods.order_states(r,orders)
        except (MerchRoundError,AccountingValidationError) as exc: goods_error=str(exc)
    closure_blockers=[]
    if (context['can_manage'] or context['can_finance']) and r.status in (*Goods.STATUSES,Status.CLOSED):
        from backend.services.merch_lifecycle import MerchLifecycleService
        try:closure_blockers=MerchLifecycleService.blockers(r)
        except (MerchRoundError,AccountingValidationError) as exc:closure_blockers=[str(exc)]
    return render_template('merch_rounds/detail.html',r=r,orders=orders,own=own,quantities=quantities,claims=claims,totals=totals,
        goods_quantities=goods_quantities,goods_states=goods_states,goods_error=goods_error,closure_blockers=closure_blockers,
        variants=MerchVariantV2.query.order_by(MerchVariantV2.id).all() if context['can_manage'] else [],
        tokens=tokens,preview=preview,error=error,values=values,**context),400 if error else 200


@bp.route('/<int:rid>/finance',methods=['GET','POST'])
@login_required
def finance(rid):
    from backend.services.merch_finance import MerchFinanceService as Finance,MerchFinanceError
    from backend.models.merch_v2 import MerchRoundSupplierInvoice as Invoice,MerchInvoiceLine,MerchFinanceAllocation,MerchInvoiceCredit
    from backend.services.billbro_correction import digest
    try:r=Finance.load(rid,current_user)
    except MerchRoundError:abort(403)
    can_write=Permissions.has_scope(current_user,'accounting_write')
    can_create=can_write or Service.manage(current_user)
    values,preview,error=request.form,None,None
    if request.method=='POST':
        action=request.form.get('action')
        if (action=='invoice' and not can_create) or (action!='invoice' and not can_write):abort(403)
        try:
            if action in ('invoice','credit'):
                payload=Finance.decode(current_user,action,request.form.get('finance_token'))
                if payload['round']!=rid:raise MerchFinanceError('Finanznachweis gehört zu einer anderen Runde.')
            if action=='credit_preview':
                source=db.session.get(Invoice,request.form.get('invoice_id',type=int))
                if not source or source.round_id!=rid:raise MerchFinanceError('Rechnung gehört zu einer anderen Runde.')
            if action=='invoice':Finance.create_invoice(current_user,request.form.get('finance_token'),request.form)
            elif action=='credit_preview':preview=Finance.credit_preview(current_user,request.form.get('invoice_id',type=int),request.form)
            elif action=='credit':Finance.credit(current_user,request.form.get('finance_token'))
            else:raise MerchFinanceError('Unbekannte Merch-Finanzaktion.')
            if action!='credit_preview':return redirect(url_for('merch_rounds.finance',rid=rid))
        except (MerchRoundError,ValueError) as exc:
            error=str(exc)
            if action=='credit':
                try:
                    preview=Finance.credit_retry(current_user,request.form.get('finance_token'))
                    proposal=preview['proposal'];values=MultiDict({f'credit_qty_{key}':str(q) for key,q in proposal['changes'].items()})
                    values.update(dict(reason=proposal['reason'],credit_date=proposal['credit_date'],supplier_agreed='yes',invoice_id=str(preview['invoice'].id)))
                except MerchFinanceError:pass
    r=Finance.load(rid,current_user)
    invoice_token=Finance.token(r,current_user,'invoice') if can_create else None
    if error and request.form.get('action')=='invoice' and can_create:
        try:
            payload=Finance.decode(current_user,'invoice',request.form.get('finance_token'))
            if payload['round']==rid and (payload['before']==digest(Finance.snapshot(r)) or Finance.existing(request.form.get('finance_token'))):invoice_token=request.form['finance_token']
        except MerchFinanceError:pass
    invoices=Invoice.query.filter_by(round_id=rid).order_by(Invoice.id).all()
    lines=[i for o in r.orders if o.gross_amount_rappen is not None for i in o.order_items]
    assigned={i.id:sum(l.quantity for l in MerchInvoiceLine.query.filter_by(order_item_id=i.id)) for i in lines}
    links=MerchFinanceAllocation.query.filter(db.or_(MerchFinanceAllocation.invoice_id.in_([i.id for i in invoices]),MerchFinanceAllocation.claim_id.in_([c.id for c in MemberClaim.query.filter(MemberClaim.merch_v2_order_id.in_([o.id for o in r.orders]))]))).order_by(MerchFinanceAllocation.id).all()
    return render_template('merch_rounds/finance.html',r=r,invoices=invoices,lines=lines,assigned=assigned,
        suppliers={i.round_item.variant.article.supplier_id:i.round_item.variant.article.supplier for i in lines},
        claims=MemberClaim.query.filter(MemberClaim.merch_v2_order_id.in_([o.id for o in r.orders])).all(),
        links=links,credits=MerchInvoiceCredit.query.filter(MerchInvoiceCredit.invoice_id.in_([i.id for i in invoices])).order_by(MerchInvoiceCredit.id).all(),
        invoice_token=invoice_token,can_create=can_create,can_write=can_write,can_bank=Permissions.has_scope(current_user,'accounting_read'),
        values=values,preview=preview,error=error),400 if error else 200


@bp.route('/<int:rid>/goods',methods=['GET','POST'])
@login_required
def goods(rid):
    from datetime import date
    from backend.services.merch_fulfillment import MerchFulfillmentService as Goods,MerchFulfillmentError
    from backend.services.accounting import AccountingValidationError
    try:
        Goods.require(current_user)
        r=Service.load(rid,current_user)
        if r.status not in (*Goods.STATUSES,Status.CLOSED): abort(403)
    except MerchRoundError: abort(403)
    error=None
    if request.method=='POST':
        try:
            payload=Goods.decode(current_user,request.form.get('goods_token'))
            if payload['round']!=rid:raise MerchFulfillmentError('Warennachweis gehört zu einer anderen Runde.')
            Goods.move(current_user,request.form.get('goods_token'),request.form)
            return redirect(url_for('merch_rounds.goods',rid=rid))
        except (MerchRoundError,ValueError,AccountingValidationError) as exc:error=str(exc)
    r=Service.load(rid,current_user)
    quantities,states,integrity_error={}, {}, None
    try:quantities,states=Goods.order_states(r,r.orders)
    except (MerchRoundError,AccountingValidationError) as exc:integrity_error=str(exc)
    rows=Goods.rows(r);voided={m.void_of_id for m in rows if m.kind=='void'}
    forms=[]
    if not integrity_error:
        for o in r.orders:
            if o.member_amount_due_rappen is None:continue
            for item in o.order_items:
                q=quantities[item.id]
                limits={'receipt':q['awaiting_delivery'],'handover':q['available'],
                        'member_return':q['handed'],'supplier_return':q['available']}
                for kind,limit in limits.items():
                    if limit:forms.append(dict(item=item,kind=kind,limit=limit,target=None,token=Goods.token(r,current_user,kind,item.id)))
        for row in rows:
            if row.kind!='void' and row.id not in voided:
                forms.append(dict(item=row.order_item,kind='void',limit=0,target=row.id,token=Goods.token(r,current_user,'void',row.order_item_id,row.id)))
    retry=None
    if error:
        try:retry=Goods.retry_token(r,current_user,request.form.get('goods_token'))
        except MerchRoundError:pass
    for form in forms:
        form['retry']=bool(retry and (retry['item'],retry['kind'],retry['target'])==(form['item'].id,form['kind'],form['target']))
        if form['retry']:form['token']=request.form['goods_token']
    return render_template('merch_rounds/goods.html',r=r,quantities=quantities,states=states,rows=rows,voided=voided,
        forms=forms,labels=Goods.LABELS,today=date.today().isoformat(),values=request.form,error=error,
        integrity_error=integrity_error),400 if error or integrity_error else 200


@bp.route('/<int:rid>/replacements',methods=['GET','POST'])
@login_required
def replacements(rid):
    from datetime import date
    from backend.services.merch_replacements import MerchReplacementService as Replacements
    from backend.services.merch_finance import MerchFinanceService as Finance
    from backend.services.billbro_correction import digest
    from backend.services.accounting import AccountingValidationError
    from backend.models.merch_v2 import MerchInvoiceLine as Line,MerchRoundAction
    try:
        r=Service.load(rid,current_user)
        if r.status not in (Status.ORDERED_AT_SUPPLIER,Status.DELIVERED,Status.CLOSED):abort(403)
    except MerchRoundError:abort(403)
    can_manage=Service.manage(current_user)
    can_write=Permissions.has_scope(current_user,'accounting_write')
    can_read=can_manage or Permissions.has_scope(current_user,'accounting_read')
    error,preview=None,None
    if request.method=='POST':
        try:
            if request.form.get('action')=='preview':
                preview=Replacements.preview(r,current_user,request.form)
            else:
                signed=Replacements.decode(current_user,request.form.get('replacement_token'))
                if signed['round']!=rid:raise MerchRoundError('Ersatznachweis gehört zu einer anderen Runde.')
                Replacements.command(current_user,request.form.get('replacement_token'),request.form)
                return redirect(url_for('merch_rounds.replacements',rid=rid))
        except (MerchRoundError,ValueError,AccountingValidationError) as exc:
            error=str(exc)
            try:
                signed=Replacements.decode(current_user,request.form.get('replacement_token'))
                if signed['kind']=='offer' and signed['round']==rid and signed['before']==digest(Finance.snapshot(r)):
                    preview=dict(proposal=signed['proposal'],token=request.form['replacement_token'])
            except MerchRoundError:pass
    rows=Replacements.rows(r)
    if not can_read:rows=[p for p in rows if p.member_id==current_user.id]
    integrity_error=None
    try:Replacements.validate(r)
    except MerchRoundError as exc:integrity_error=str(exc)
    cards=[]
    for p in rows:
        actions=[]
        stale=Replacements.basis(r,p.variant)!=p.basis_hash if p.status in Replacements.OPEN else False
        if not integrity_error:
            if p.member_id==current_user.id and p.status=='offered' and not stale:actions+=['accept','decline']
            if can_manage and p.status in Replacements.OPEN:actions+=['withdraw']
            if can_manage and p.status=='accepted' and not stale:actions+=['manage']
            if can_write and p.status=='managed' and not stale:actions+=['apply']
        tokens={a:Replacements.token(r,current_user,a,p) for a in actions}
        if error:
            try:
                signed=Replacements.decode(current_user,request.form.get('replacement_token'))
                if signed.get('replacement')==p.id and signed['kind'] in tokens and signed['before']==digest(Finance.snapshot(r)):
                    tokens[signed['kind']]=request.form['replacement_token']
            except MerchRoundError:pass
        history=MerchRoundAction.query.filter_by(round_id=rid).order_by(MerchRoundAction.id).all()
        history=[a for a in history if a.action.startswith('replacement_') and a.payload_json.get('replacement')==p.id]
        cards.append(dict(row=p,stale=stale,tokens=tokens,history=history))
    lines=Line.query.join(Line.invoice).filter_by(round_id=rid).all() if can_manage else []
    return render_template('merch_rounds/replacements.html',r=r,cards=cards,labels=Replacements.LABELS,
        can_manage=can_manage,lines=lines,variants=MerchVariantV2.query.order_by(MerchVariantV2.id).all() if can_manage else [],
        preview=preview,error=error,integrity_error=integrity_error,today=date.today().isoformat(),values=request.form),400 if error or integrity_error else 200


@bp.route('/<int:rid>/supplier-failure',methods=['GET','POST'])
@login_required
def supplier_failure(rid):
    from datetime import date
    from backend.services.merch_finance import MerchFinanceService as Finance
    from backend.services.merch_supplier_failure import MerchSupplierFailureService as Failure
    from backend.services.accounting import AccountingValidationError
    if not Permissions.has_scope(current_user,'accounting_write'):abort(403)
    try:r=Finance.load(rid,current_user)
    except MerchRoundError:abort(403)
    error,preview=None,None
    if request.method=='POST':
        try:
            if request.form.get('action')=='preview':preview=Failure.preview(r,current_user,request.form)
            elif request.form.get('action')=='confirm':
                signed=Failure.decode(current_user,request.form.get('failure_token'))
                if signed['round']!=rid:raise MerchRoundError('Ausfallnachweis gehört zu einer anderen Runde.')
                if request.form.get('confirmed')!='yes':raise MerchRoundError('Gesamtausfall nach Prüfung ausdrücklich bestätigen.')
                Failure.confirm(current_user,request.form.get('failure_token'))
                return redirect(url_for('merch_rounds.finance',rid=rid))
            else:raise MerchRoundError('Unbekannte Ausfallaktion.')
        except (MerchRoundError,ValueError,AccountingValidationError) as exc:
            error=str(exc)
            if request.form.get('action')=='confirm':
                try:
                    signed=Failure.decode(current_user,request.form.get('failure_token'))
                    if signed['round']==rid:preview=Failure.retry(current_user,request.form.get('failure_token'))
                except (MerchRoundError,AccountingValidationError):pass
    suppliers={i.round_item.variant.article.supplier_id:i.round_item.variant.article.supplier
        for o in r.orders if o.gross_amount_rappen is not None for i in o.order_items}
    return render_template('merch_rounds/supplier_failure.html',r=r,suppliers=suppliers,preview=preview,
        error=error,values=request.form,today=date.today().isoformat()),400 if error else 200


@bp.route('/<int:rid>/finance/invoices/<int:iid>/classify',methods=['GET','POST'])
@login_required
def classify_invoice(rid,iid):
    from backend.services.merch_finance import MerchFinanceService as Finance
    from backend.services.merch_invoice_classification import MerchInvoiceClassificationService as Classification
    from backend.services.accounting import AccountingValidationError
    from backend.models.merch_v2 import MerchInvoiceLine
    try:
        Finance.require(current_user,create=True)
        r=Finance.load(rid,current_user)
        inv=Classification.source(r,iid)
    except MerchRoundError:abort(403)
    if request.method=='GET' and inv.original_total_rappen is not None:
        flash('Dieser Beleg ist bereits finanziell zugeordnet.','info')
        return redirect(url_for('merch_rounds.finance',rid=rid))
    preview,error=None,None
    values=MultiDict(dict(supplier_id=str(inv.supplier_id) if inv.supplier_id is not None else '',
        reference=inv.reference or '',invoice_date=inv.invoice_date.isoformat() if inv.invoice_date else ''))
    if request.method=='POST':
        values=request.form
        try:
            if request.form.get('action')=='preview':preview=Classification.preview(r,current_user,iid,request.form)
            elif request.form.get('action')=='confirm':
                p=Classification.decode(current_user,request.form.get('classification_token'))
                if (p['round'],p['invoice'])!=(rid,iid):raise MerchRoundError('Zuordnungsnachweis gehört zu einem anderen Beleg oder einer anderen Runde.')
                Classification.confirm(current_user,request.form.get('classification_token'),request.form)
                return redirect(url_for('merch_rounds.finance',rid=rid))
            else:raise MerchRoundError('Unbekannte Belegzuordnungsaktion.')
        except (MerchRoundError,ValueError,AccountingValidationError) as exc:
            error=str(exc)
            if request.form.get('action')=='confirm':
                try:
                    p=Classification.decode(current_user,request.form.get('classification_token'))
                    if (p['round'],p['invoice'])==(rid,iid):
                        preview=Classification.retry(current_user,request.form.get('classification_token'))
                        values=MultiDict(preview['values'])
                except (MerchRoundError,AccountingValidationError):pass
    items=[i for o in r.orders if o.gross_amount_rappen is not None for i in o.order_items]
    assigned={i.id:sum(l.quantity for l in MerchInvoiceLine.query.filter_by(order_item_id=i.id)) for i in items}
    return render_template('merch_rounds/classify_invoice.html',r=r,invoice_id=iid,items=items,assigned=assigned,
        suppliers={i.round_item.variant.article.supplier_id:i.round_item.variant.article.supplier for i in items},
        values=values,preview=preview,error=error),400 if error else 200
