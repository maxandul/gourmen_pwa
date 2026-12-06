"""Bind an existing supplier document to exact positions without replacing its identity."""
from uuid import uuid4
from flask import current_app
from itsdangerous import URLSafeTimedSerializer, BadData
from backend.extensions import db
from backend.models.merch_v2 import MerchRoundSupplierInvoice as Invoice
from backend.services.merch_finance import MerchFinanceService as Finance, MerchFinanceError
from backend.services.merch_rounds import MerchRoundError
from backend.services.merch_lifecycle import MerchLifecycleService as Lifecycle
from backend.services.accounting import AccountingValidationError
from backend.services.billbro_correction import digest


class MerchInvoiceClassificationService:
    @staticmethod
    def serializer():
        return URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt='merch-invoice-classification-v1')

    @staticmethod
    def source(r, invoice_id):
        inv=db.session.get(Invoice,invoice_id)
        if not inv or inv.round_id!=r.id:
            raise MerchFinanceError('Beleg gehört nicht zu dieser Runde.')
        return inv

    @staticmethod
    def form(proposal):
        return dict(supplier_id=str(proposal['supplier_id']),reference=proposal['reference'],
            invoice_date=proposal['invoice_date'],**{f'invoice_qty_{key}':str(q) for key,q in proposal['chosen'].items()})

    @classmethod
    def preview(cls,r,actor,invoice_id,form):
        Finance.require(actor,create=True)
        inv=cls.source(r,invoice_id)
        view=Finance.invoice_projection(r,form,inv)
        # No document metadata in readable signed client payloads.
        values={key:form.get(key,'') for key in ('supplier_id','reference','invoice_date')}
        values.update({key:form.get(key,'') for key in form if key.startswith('invoice_qty_')})
        view['token']=cls.serializer().dumps(dict(actor=actor.id,generation=actor.auth_generation,
            round=r.id,invoice=inv.id,before=digest(Finance.snapshot(r)),proposal=view['proposal'],
            budget=view['budget'],values=values,nonce=uuid4().hex))
        return view

    @classmethod
    def decode(cls,actor,token):
        Finance.require(actor,create=True)
        try:p=cls.serializer().loads(token,max_age=1800)
        except (BadData,TypeError):
            raise MerchFinanceError('Zuordnungsvorschau ungültig oder abgelaufen.') from None
        if (p.get('actor'),p.get('generation'))!=(actor.id,actor.auth_generation):
            raise MerchFinanceError('Zuordnungsnachweis gehört nicht zu diesem Zugang.')
        return p

    @classmethod
    def retry(cls,actor,token):
        p=cls.decode(actor,token);r=Finance.load(p['round'],actor)
        if p['before']!=digest(Finance.snapshot(r)):
            raise MerchFinanceError('Beleg-, Waren- oder Zahlungsstand geändert. Neue Vorschau erforderlich.')
        view=Finance.invoice_projection(r,cls.form(p['proposal']),cls.source(r,p['invoice']))
        view.update(token=token,values=p['values'])
        return view

    @classmethod
    def confirm(cls,actor,token,form):
        try:
            p=cls.decode(actor,token);r=Finance.load(p['round'],actor,lock=True)
            if form.get('confirmed')!='yes':
                raise MerchFinanceError('Finanzielle Zuordnung dieses vorhandenen Belegs ausdrücklich bestätigen.')
            old=Finance.existing(token)
            if old:
                db.session.rollback();return old.id,False
            before=Finance.snapshot(r)
            if p['before']!=digest(before):
                raise MerchFinanceError('Beleg-, Waren- oder Zahlungsstand geändert. Neue Vorschau erforderlich.')
            inv=cls.source(r,p['invoice'])
            view=Finance.invoice_projection(r,cls.form(p['proposal']),inv)
            if view['budget']!=p['budget']:
                raise MerchFinanceError('Rechnungsaufteilung geändert. Neue Vorschau erforderlich.')
            Finance.stage_invoice(r,p['proposal'],inv)
            r.version+=1;db.session.flush()
            a=Finance.action(r,actor,'invoice_classify',token,dict(invoice=inv.id,proposal=p['proposal']),before)
            a.after_json=Finance.snapshot(r)
            db.session.flush();Lifecycle.sync(r,actor)
            db.session.commit();return a.id,True
        except (MerchRoundError,ValueError,AccountingValidationError) as exc:
            db.session.rollback();raise MerchFinanceError(str(exc)) from None
        except Exception:
            db.session.rollback()
            raise MerchFinanceError('Belegzuordnung nicht gespeichert. Vorhandener Beleg und Zahlungen bleiben erhalten.') from None
