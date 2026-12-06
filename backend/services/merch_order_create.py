"""Complete legacy order validation before any order/item write."""
import re
import hashlib
import json
import uuid
from collections import defaultdict
from datetime import datetime
from itertools import zip_longest
from flask import current_app
from itsdangerous import BadData, URLSafeSerializer
from backend.models.member import Member
from backend.models.merch_order_attempt import MerchOrderAttempt

from backend.extensions import db
from backend.models.merch_article import MerchArticle
from backend.models.merch_variant import MerchVariant
from backend.models.merch_order import MerchOrder, OrderStatus
from backend.models.merch_order_item import MerchOrderItem
from backend.services.merch_catalogue import catalogue_context
from backend.services.merch_variants import MerchVariantService
from backend.services.money import MoneyService


class OrderCreateError(ValueError):
    pass


class MerchOrderCreateService:
    @staticmethod
    def serializer():
        return URLSafeSerializer(current_app.config['SECRET_KEY'], salt='legacy-merch-attempt-v1')

    @classmethod
    def new_attempt(cls, actor):
        return cls.serializer().dumps({'member_id': actor.id, 'nonce': uuid.uuid4().hex})

    @classmethod
    def attempt_key(cls, actor, form):
        tokens = form.getlist('order_attempt')
        if len(tokens) != 1 or not tokens[0] or len(tokens[0]) > 512:
            raise OrderCreateError('Bestellversuch fehlt oder ist ungültig. Bitte das Formular erneut öffnen.')
        try:
            payload = cls.serializer().loads(tokens[0])
            if (not isinstance(payload, dict) or type(payload.get('member_id')) is not int
                    or payload['member_id'] != actor.id or not isinstance(payload.get('nonce'), str)
                    or not re.fullmatch(r'[0-9a-f]{32}', payload['nonce'])):
                raise ValueError()
        except (BadData, ValueError, TypeError):
            raise OrderCreateError('Dieser Bestellversuch gehört nicht zu deinem Formular. Bitte neu beginnen.') from None
        return hashlib.sha256(f"{actor.id}:{payload['nonce']}".encode()).hexdigest()

    @classmethod
    def form_attempt(cls, actor, form=None):
        if form is not None:
            try:
                cls.attempt_key(actor, form)
                return form.getlist('order_attempt')[0]
            except OrderCreateError:
                pass
        return cls.new_attempt(actor)

    @staticmethod
    def selection_hash(rows):
        quantities = defaultdict(int)
        for aid, items in rows.items():
            for item in items:
                raw = item['quantity'] or '0'
                if not re.fullmatch(r'[0-9]{1,10}', raw) or int(raw) > MoneyService.MAX_RAPPEN:
                    raise OrderCreateError('Menge muss eine nichtnegative ganze Zahl im gültigen Bereich sein.')
                qty = int(raw)
                if qty:
                    key = (aid, MerchVariantService.label(item['color']).casefold(),
                           MerchVariantService.label(item['size']).casefold())
                    quantities[key] += qty
        if not quantities or any(qty > MoneyService.MAX_RAPPEN for qty in quantities.values()):
            raise OrderCreateError('Bitte eine gültige Auswahl mit positiver Menge angeben.')
        data = [[*key, qty] for key, qty in sorted(quantities.items())]
        return hashlib.sha256(json.dumps(data, ensure_ascii=True, separators=(',', ':')).encode()).hexdigest()

    @staticmethod
    def posted_items(form):
        rows = {}
        invalid = False
        for key in form:
            if not key.startswith(('color_', 'size_', 'quantity_')):
                continue
            match = re.fullmatch(r'(?:color|size|quantity)_(.+)\[\]', key)
            if not match:
                invalid = True
                continue
            raw_id = match[1]
            aid = int(raw_id) if re.fullmatch(r'[1-9][0-9]{0,9}', raw_id) else raw_id
            valid_id = isinstance(aid, int) and aid <= MoneyService.MAX_RAPPEN
            if not valid_id:
                invalid = True
            colors, sizes, quantities = (form.getlist(f'{field}_{raw_id}[]') for field in ('color', 'size', 'quantity'))
            blank = colors and not sizes and not quantities and not any(colors)
            if not blank and not len(colors) == len(sizes) == len(quantities):
                invalid = True
            rows[aid] = [dict(color=color, size=size, quantity=quantity)
                for color, size, quantity in zip_longest(colors, sizes, quantities, fillvalue='')]
        return rows, invalid

    @classmethod
    def context(cls, form=None):
        context = catalogue_context()
        rows, _ = cls.posted_items(form) if form is not None else ({}, False)
        available = {article.id for article in context['articles']}
        context.update(existing_items={aid: selected for aid, selected in rows.items() if aid in available},
            unavailable_items=[item for aid, selected in rows.items() if aid not in available for item in selected])
        return context

    @classmethod
    def create(cls, actor, form):
        try:
            actor = Member.query.filter_by(id=actor.id).populate_existing().with_for_update(key_share=True).first()
            if not actor or not actor.is_active:
                raise OrderCreateError('Bestellung ist für dieses Konto nicht möglich.')
            key = cls.attempt_key(actor, form)
            rows, invalid = cls.posted_items(form)
            if invalid:
                raise OrderCreateError('Auswahl ist unvollständig. Bitte Farbe, Grösse und Menge jeder Zeile prüfen.')
            request_hash = cls.selection_hash(rows)
            saved = db.session.get(MerchOrderAttempt, key)
            if saved:
                if saved.member_id != actor.id or saved.request_hash != request_hash:
                    raise OrderCreateError('Dieser Bestellversuch wurde bereits mit einer anderen Auswahl gespeichert.')
                order = db.session.get(MerchOrder, saved.order_id)
                if not order or order.member_id != actor.id:
                    raise OrderCreateError('Gespeicherte Bestellung konnte nicht geöffnet werden.')
                db.session.commit()
                return order
            ids = [aid for aid in rows if isinstance(aid, int)]
            articles = {a.id: a for a in MerchArticle.query.filter(MerchArticle.id.in_(ids))
                .order_by(MerchArticle.id).populate_existing().with_for_update().all()}
            variants = MerchVariant.query.filter(MerchVariant.article_id.in_(ids), MerchVariant.is_active.is_(True))\
                .order_by(MerchVariant.id).populate_existing().with_for_update().all()
            choices = defaultdict(list)
            for variant in variants:
                choices[(variant.article_id, MerchVariantService.label(variant.color).casefold(),
                    MerchVariantService.label(variant.size).casefold())].append(variant)
            quantities = defaultdict(int)
            chosen = {}
            for aid, selected in rows.items():
                for item in selected:
                    raw = item['quantity'] or '0'
                    if not re.fullmatch(r'[0-9]{1,10}', raw) or int(raw) > MoneyService.MAX_RAPPEN:
                        raise OrderCreateError('Menge muss eine nichtnegative ganze Zahl im gültigen Bereich sein.')
                    quantity = int(raw)
                    if not quantity:
                        continue
                    article = articles.get(aid)
                    matches = choices[(aid, MerchVariantService.label(item['color']).casefold(),
                        MerchVariantService.label(item['size']).casefold())]
                    if not article or not article.is_active or len(matches) != 1:
                        raise OrderCreateError('Eine ausgewählte Ausführung ist nicht eindeutig oder nicht mehr verfügbar. Bitte alle Positionen prüfen.')
                    variant = matches[0]
                    member, supplier = variant.member_price_rappen, variant.supplier_price_rappen
                    if not (0 <= member <= supplier <= MoneyService.MAX_RAPPEN):
                        raise OrderCreateError('Katalogpreise dieser Ausführung müssen zuerst durch Merch-Verantwortliche geprüft werden.')
                    quantities[variant.id] += quantity
                    chosen[variant.id] = variant
            if not quantities:
                raise OrderCreateError('Bitte mindestens eine verfügbare Ausführung mit positiver Menge auswählen.')
            if any(quantity > MoneyService.MAX_RAPPEN for quantity in quantities.values()):
                raise OrderCreateError('Gesamtmenge einer Ausführung liegt ausserhalb des gültigen Bereichs.')
            member_total = sum(chosen[vid].member_price_rappen * qty for vid, qty in quantities.items())
            supplier_total = sum(chosen[vid].supplier_price_rappen * qty for vid, qty in quantities.items())
            if max(member_total, supplier_total) > MoneyService.MAX_RAPPEN:
                raise OrderCreateError('Bestellbetrag liegt ausserhalb des gültigen Bereichs.')
            order = MerchOrder(member_id=actor.id,
                order_number=f"ORD-{datetime.now():%Y%m%d}-{uuid.uuid4().hex[:8].upper()}",
                status=OrderStatus.BESTELLT, total_member_price_rappen=member_total,
                total_supplier_price_rappen=supplier_total, total_profit_rappen=member_total-supplier_total)
            db.session.add(order)
            db.session.flush()
            for vid, qty in quantities.items():
                variant = chosen[vid]
                item = MerchOrderItem(order_id=order.id, article_id=variant.article_id, variant_id=vid,
                    quantity=qty, unit_member_price_rappen=variant.member_price_rappen,
                    unit_supplier_price_rappen=variant.supplier_price_rappen)
                item.article = articles[variant.article_id]
                item.variant = variant
                item.capture_description()
                item.calculate_totals()
                db.session.add(item)
            db.session.add(MerchOrderAttempt(token_hash=key, member_id=actor.id,
                request_hash=request_hash, order_id=order.id))
            db.session.commit()
            return order
        except OrderCreateError:
            db.session.rollback()
            raise
        except Exception:
            db.session.rollback()
            raise OrderCreateError('Bestellung konnte nicht gespeichert werden. Deine Angaben bleiben erhalten.') from None
