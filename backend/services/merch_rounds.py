"""Documented Merch v2 rounds, exact subsidy pricing and bank-backed member claims."""
from datetime import datetime
from uuid import uuid4
from flask import current_app
from itsdangerous import URLSafeTimedSerializer, BadData
from backend.extensions import db
from backend.models.merch_v2 import (MerchSupplier, MerchArticleV2, MerchVariantV2, MerchRound,
    MerchRoundItem, MerchOrderV2, MerchOrderItemV2, MerchRoundStatus as Status,
    MerchOrderStatus as OrderStatus, MerchRoundAction)
from backend.models.accounting import MemberClaim, ClaimType, FiscalYear
from backend.services.area_permissions import AreaPermissionService as Permissions
from backend.services.accounting import AccountingService
from backend.services.money import MoneyService as Money
from backend.services.billbro_correction import record, digest


class MerchRoundError(ValueError):
    pass


class MerchRoundService:
    @staticmethod
    def serializer():
        return URLSafeTimedSerializer(current_app.config['SECRET_KEY'],salt='merch-v2-round-v1')

    @staticmethod
    def manage(actor): return Permissions.has_scope(actor,'merch_manage')

    @classmethod
    def require(cls,actor,manager=False):
        if not actor or not actor.is_active or (manager and not cls.manage(actor)):
            raise MerchRoundError('Keine Berechtigung für diese Merch-Aktion.')

    @classmethod
    def load(cls,rid,actor,lock=False):
        cls.require(actor)
        query=MerchRound.query.filter_by(id=rid).populate_existing()
        r=(query.with_for_update() if lock else query).first()
        if not r: raise MerchRoundError('Bestellrunde nicht gefunden.')
        if r.status==Status.DRAFT and not (cls.manage(actor) or Permissions.has_scope(actor,'accounting_read')):
            raise MerchRoundError('Bestellrunde ist noch nicht veröffentlicht.')
        return r

    @staticmethod
    def snapshot(r):
        orders=MerchOrderV2.query.filter_by(round_id=r.id).order_by(MerchOrderV2.id).populate_existing().all()
        return dict(round=record(r),years=[record(y) for y in FiscalYear.query.filter_by(year=r.created_at.year).order_by(FiscalYear.id)],items=[dict(row=record(i),variant=record(i.variant),article=record(i.variant.article),supplier=record(i.variant.article.supplier)) for i in sorted(r.round_items,key=lambda i:i.id)],
            orders=[record(o) for o in orders],lines=[record(i) for o in orders for i in sorted(o.order_items,key=lambda i:i.id)],
            claims=[record(c) for c in MemberClaim.query.filter(MemberClaim.merch_v2_order_id.in_([o.id for o in orders])).order_by(MemberClaim.id)])

    @classmethod
    def token(cls,rid,action,actor):
        cls.require(actor,manager=action not in ('order','cancel'))
        r=cls.load(rid,actor) if rid else None
        return cls.serializer().dumps(dict(actor=actor.id,generation=actor.auth_generation,round=rid,
            action=action,version=r.version if r else None,nonce=uuid4().hex))

    @classmethod
    def decode(cls,rid,action,actor,token):
        cls.require(actor,manager=action not in ('order','cancel'))
        try: payload=cls.serializer().loads(token,max_age=1800)
        except (BadData,TypeError): raise MerchRoundError('Aktionsvorschau ungültig oder abgelaufen. Neu laden.') from None
        if (payload.get('actor'),payload.get('generation'),payload.get('round'),payload.get('action'))!=(actor.id,actor.auth_generation,rid,action):
            raise MerchRoundError('Aktionsnachweis gehört nicht zu diesem Zugang oder dieser Runde.')
        return payload

    @classmethod
    def retry_token(cls,rid,action,actor,token):
        payload=cls.decode(rid,action,actor,token)
        r=cls.load(rid,actor) if rid else None
        existing=MerchRoundAction.query.filter_by(request_hash=digest(token)).first()
        if existing or not r or r.version==payload['version']:
            return token
        raise MerchRoundError('Rundenstand geändert; neuer Aktionsnachweis erforderlich.')

    @staticmethod
    def text(value,label,maxlen=200):
        value=(value or '').strip()
        if not value or len(value)>maxlen: raise MerchRoundError(f'{label}: 1 bis {maxlen} Zeichen erforderlich.')
        return value

    @staticmethod
    def raw(form):
        return {k:form.getlist(k) if hasattr(form,'getlist') else [form[k]] for k in sorted(form) if k not in ('csrf_token','form_token')}

    @staticmethod
    def history(r,actor,action,token,payload,before,after):
        db.session.add(MerchRoundAction(round_id=r.id if r else None,actor_id=actor.id,action=action,
            request_hash=digest(token),payload_json=payload,before_json=before,after_json=after))

    @classmethod
    def command(cls,rid,action,actor,token,form):
        try:
            signed=cls.decode(rid,action,actor,token)
            data=cls.raw(form)
            r=cls.load(rid,actor,lock=True) if rid else None
            old=MerchRoundAction.query.filter_by(request_hash=digest(token)).first()
            if old:
                if old.payload_json!=data: raise MerchRoundError('Bereits verwendete Aktion hat andere Eingaben. Neu laden.')
                result=old.round_id;db.session.rollback();return result,False
            if r and r.version!=signed['version']: raise MerchRoundError('Runde oder Bestellungen inzwischen geändert. Eingaben prüfen und erneut bestätigen.')
            before=cls.snapshot(r) if r else {}
            if action=='create' and not r:
                r=MerchRound(title=cls.text(form.get('title'),'Titel'),marketing_chief_id=actor.id,
                    subsidy_per_member_rappen=Money.parse_nonnegative_rappen(form.get('subsidy')))
                db.session.add(r);db.session.flush()
            elif action=='catalogue' and not r:
                supplier_name=cls.text(form.get('supplier'),'Lieferant')
                supplier=MerchSupplier.query.filter_by(name=supplier_name,is_archived=False).first()
                if not supplier:
                    supplier=MerchSupplier(name=supplier_name);db.session.add(supplier);db.session.flush()
                article_id=form.get('article_id')
                if article_id:
                    article=db.session.get(MerchArticleV2,int(article_id))
                    if not article or article.is_archived or article.supplier_id!=supplier.id:
                        raise MerchRoundError('Artikel und Lieferant passen nicht zusammen.')
                else:
                    article=MerchArticleV2(name=cls.text(form.get('article'),'Artikel'),supplier_id=supplier.id,
                        list_price_rappen=Money.parse_nonnegative_rappen(form.get('price')))
                    db.session.add(article);db.session.flush()
                label=cls.text(form.get('label'),'Ausführung',120)
                variant=MerchVariantV2(article_id=article.id,variant_key=digest(label),attributes={'label':label},
                    list_price_rappen=Money.parse_nonnegative_rappen(form.get('price')))
                db.session.add(variant);db.session.flush()
                cls.history(None,actor,action,token,data,before,dict(variant=record(variant),article=record(article)))
                db.session.commit();return None,True
            elif action=='sortiment' and r and r.status==Status.DRAFT:
                ids=form.getlist('variant_ids') if hasattr(form,'getlist') else form.get('variant_ids',[])
                ids=[int(i) for i in ids]
                if not ids or len(ids)!=len(set(ids)): raise MerchRoundError('Sortiment ohne doppelte Ausführungen auswählen.')
                if r.orders: raise MerchRoundError('Runde enthält bereits Bestellungen.')
                variants=MerchVariantV2.query.filter(MerchVariantV2.id.in_(ids)).all()
                if len(variants)!=len(ids) or any(not v.is_active or v.article.is_archived or v.article.supplier.is_archived for v in variants):
                    raise MerchRoundError('Nur aktive v2-Ausführungen auswählen.')
                r.round_items.clear();db.session.flush()
                for v in variants:
                    price=v.list_price_rappen if v.list_price_rappen is not None else v.article.list_price_rappen
                    if type(price) is not int or not 0<=price<=Money.MAX_RAPPEN: raise MerchRoundError('Ungültiger Richtpreis im Sortiment.')
                    r.round_items.append(MerchRoundItem(variant_id=v.id,list_price_snapshot_rappen=price))
            elif action=='open' and r and r.status==Status.DRAFT:
                if not r.round_items or any(not i.variant.is_active or i.variant.article.is_archived or i.variant.article.supplier.is_archived for i in r.round_items):
                    raise MerchRoundError('Zuerst ein aktives Sortiment vorbereiten.')
                r.status=Status.OPEN;r.opened_at=datetime.utcnow()
            elif action=='lock' and r and r.status==Status.OPEN:
                if not any(o.status==OrderStatus.CONFIRMED for o in r.orders): raise MerchRoundError('Noch keine verbindlichen Bestellungen vorhanden.')
                r.status=Status.LOCKED;r.locked_at=datetime.utcnow()
            elif action=='cancel' and r and r.status==Status.OPEN:
                order=MerchOrderV2.query.filter_by(round_id=r.id,member_id=actor.id).first()
                if not order or order.status!=OrderStatus.CONFIRMED: raise MerchRoundError('Keine eigene offene Bestellung zum Stornieren.')
                order.status=OrderStatus.CANCELLED;order.cancelled_at=datetime.utcnow()
                order.cancellation_reason='Durch Mitglied während offener Runde storniert'
            elif action=='order' and r and r.status==Status.OPEN:
                allowed={f'quantity_{i.id}' for i in r.round_items}
                if any(k.startswith('quantity_') and k not in allowed for k in form): raise MerchRoundError('Fremde Ausführung in der Bestellung.')
                quantities={}
                for i in r.round_items:
                    raw=str(form.get(f'quantity_{i.id}','0'))
                    if not raw.isascii() or not raw.isdigit() or not 0<=int(raw)<=1000: raise MerchRoundError('Menge als ganze Zahl von 0 bis 1000 eingeben.')
                    if int(raw):
                        if not i.variant.is_active or i.variant.article.is_archived or i.variant.article.supplier.is_archived:
                            raise MerchRoundError('Ausführung ist nicht mehr bestellbar. Bestehende Bestellung zuerst klären.')
                        quantities[i.id]=int(raw)
                if not quantities: raise MerchRoundError('Mindestens eine Ausführung bestellen.')
                order=MerchOrderV2.query.filter_by(round_id=r.id,member_id=actor.id).first()
                if not order:
                    order=MerchOrderV2(round_id=r.id,member_id=actor.id);db.session.add(order);db.session.flush()
                if order.status not in (OrderStatus.DRAFT,OrderStatus.CONFIRMED,OrderStatus.CANCELLED): raise MerchRoundError('Bestellung ist bereits festgeschrieben.')
                order.order_items.clear();db.session.flush()
                for i in r.round_items:
                    if i.id in quantities: order.order_items.append(MerchOrderItemV2(round_item_id=i.id,quantity=quantities[i.id],unit_price_at_confirm_rappen=i.list_price_snapshot_rappen))
                estimate=sum(i.list_price_snapshot_rappen*quantities.get(i.id,0) for i in r.round_items)
                if estimate>Money.MAX_RAPPEN: raise MerchRoundError('Bestellung überschreitet die Betragsgrenze.')
                order.status=OrderStatus.CONFIRMED;order.confirmed_at=datetime.utcnow();order.cancelled_at=None;order.cancellation_reason=None
            else: raise MerchRoundError('Diese Aktion ist im aktuellen Rundenstatus nicht möglich.')
            r.version+=1;db.session.flush()
            cls.history(r,actor,action,token,data,before,cls.snapshot(r))
            db.session.commit();return r.id,True
        except (MerchRoundError,ValueError) as exc:
            db.session.rollback();raise MerchRoundError(str(exc)) from None
        except Exception:
            db.session.rollback();raise MerchRoundError('Merch-Aktion nicht gespeichert. Bisherige Bestellungen bleiben erhalten.') from None

    @classmethod
    def projection(cls,r,prices):
        if r.status!=Status.LOCKED: raise MerchRoundError('Runde zuerst für Bestellungen schliessen.')
        if set(prices)!={str(i.id) for i in r.round_items}: raise MerchRoundError('Effektive Preise für alle Ausführungen erforderlich.')
        if any(type(p) is not int or not 0<=p<=Money.MAX_RAPPEN for p in prices.values()): raise MerchRoundError('Ungültige effektive Preise.')
        if type(r.subsidy_per_member_rappen) is not int or not 0<=r.subsidy_per_member_rappen<=Money.MAX_RAPPEN:
            raise MerchRoundError('Zuschuss der Runde ist ungültig.')
        rows=[]
        for o in sorted(r.orders,key=lambda o:o.id):
            if o.status==OrderStatus.CANCELLED: continue
            if o.status!=OrderStatus.CONFIRMED or not o.order_items: raise MerchRoundError('Bestellung ist nicht verbindlich oder leer.')
            if any(str(i.round_item_id) not in prices or type(i.quantity) is not int or not 1<=i.quantity<=1000 for i in o.order_items):
                raise MerchRoundError('Bestellposition oder Menge passt nicht zur Runde.')
            gross=sum(i.quantity*prices[str(i.round_item_id)] for i in o.order_items)
            subsidy=min(r.subsidy_per_member_rappen,gross)
            if not 0<=gross<=Money.MAX_RAPPEN: raise MerchRoundError('Warenwert überschreitet den unterstützten Bereich.')
            rows.append(dict(order_id=o.id,member_id=o.member_id,name=o.member.display_name,gross=gross,subsidy=subsidy,due=gross-subsidy))
        if not rows or sum(o['gross'] for o in rows)>Money.MAX_RAPPEN: raise MerchRoundError('Rundensumme ungültig oder zu gross.')
        return dict(rows=rows,gross=sum(o['gross'] for o in rows),subsidy=sum(o['subsidy'] for o in rows),due=sum(o['due'] for o in rows),prices=prices)

    @classmethod
    def pricing_preview(cls,rid,actor,form):
        cls.require(actor,manager=True);r=cls.load(rid,actor)
        if form.get('supplier_order_confirmed')!='yes': raise MerchRoundError('Tatsächliche Bestellung beim Lieferanten ausdrücklich bestätigen.')
        allowed={f'price_{i.id}' for i in r.round_items}
        if any(k.startswith('price_') and k not in allowed for k in form): raise MerchRoundError('Fremder Preis in der Runde.')
        prices={str(i.id):Money.parse_nonnegative_rappen(form.get(f'price_{i.id}')) for i in r.round_items}
        view=cls.projection(r,prices)
        view['token']=cls.serializer().dumps(dict(actor=actor.id,generation=actor.auth_generation,round=rid,action='prices',
            before=digest(cls.snapshot(r)),prices=prices,nonce=uuid4().hex))
        return view

    @classmethod
    def pricing_retry(cls,rid,actor,token):
        payload=cls.decode(rid,'prices',actor,token);r=cls.load(rid,actor)
        if payload['before']!=digest(cls.snapshot(r)): raise MerchRoundError('Finanzstand geändert. Vorschau erneuern.')
        view=cls.projection(r,payload['prices']);view['token']=token;return view

    @classmethod
    def finalize(cls,rid,actor,token):
        try:
            payload=cls.decode(rid,'prices',actor,token);r=cls.load(rid,actor,lock=True)
            old=MerchRoundAction.query.filter_by(request_hash=digest(token)).first()
            if old:
                result=r.id;db.session.rollback();return result,False
            before=cls.snapshot(r)
            if payload['before']!=digest(before): raise MerchRoundError('Runde oder Preisstand geändert. Finanzvorschau erneuern.')
            view=cls.projection(r,payload['prices'])
            year=AccountingService.get_or_create_fiscal_year(r.created_at.year,commit=False)
            year=AccountingService.lock_fiscal_years(year.id)[year.id]
            if not year.is_open: raise MerchRoundError('Geschäftsjahr der Runde ist nicht offen.')
            if MemberClaim.query.filter(MemberClaim.merch_v2_order_id.in_([o.id for o in r.orders])).first(): raise MerchRoundError('Bestehende Forderungen zuerst gezielt klären.')
            for row in view['rows']:
                o=db.session.get(MerchOrderV2,row['order_id'])
                o.gross_amount_rappen=row['gross'];o.subsidy_amount_rappen=row['subsidy'];o.member_amount_due_rappen=row['due']
                o.status=OrderStatus.INVOICED;o.invoiced_at=datetime.utcnow()
                for i in o.order_items: i.unit_price_final_rappen=view['prices'][str(i.round_item_id)]
                if row['due']:
                    db.session.add(MemberClaim(member_id=o.member_id,claim_type=ClaimType.MERCH,merch_v2_order_id=o.id,
                        fiscal_year_id=year.id,expected_rappen=row['due'],paid_rappen=0,note='Merch-Runde: '+r.title))
            for i in r.round_items:
                i.effective_supplier_price_rappen=view['prices'][str(i.id)];i.member_price_rappen=i.effective_supplier_price_rappen
            r.status=Status.ORDERED_AT_SUPPLIER;r.ordered_at=datetime.utcnow();r.version+=1
            db.session.flush();cls.history(r,actor,'prices',token,dict(prices=view['prices']),before,cls.snapshot(r))
            db.session.commit();return r.id,True
        except (MerchRoundError,ValueError) as exc:
            db.session.rollback();raise MerchRoundError(str(exc)) from None
        except Exception:
            db.session.rollback();raise MerchRoundError('Effektive Preise nicht gespeichert. Bestellungen und Forderungen bleiben unverändert.') from None
