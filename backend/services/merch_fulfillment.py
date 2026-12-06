"""Actual goods movements, independent of commercial credits and bank payments."""
from datetime import date, datetime
from uuid import uuid4

from flask import current_app
from itsdangerous import URLSafeTimedSerializer, BadData

from backend.extensions import db
from backend.models.merch_v2 import MerchFulfillmentMovement as Movement, MerchRoundStatus as Status, MerchRoundAction
from backend.models.accounting import MemberClaim, ClaimType, ClaimStatus
from backend.services.merch_rounds import MerchRoundService as Rounds, MerchRoundError
from backend.services.accounting import AccountingValidationError
from backend.services.billbro_correction import record, digest


class MerchFulfillmentError(MerchRoundError):
    pass


class MerchFulfillmentService:
    LABELS = {'receipt': 'Wareneingang', 'handover': 'Übergabe ans Mitglied',
              'member_return': 'Retoure vom Mitglied', 'supplier_return': 'Retoure an Lieferanten',
              'void': 'Fehlerkorrektur'}
    EFFECTS = {'receipt': (1, 0), 'handover': (0, 1),
               'member_return': (0, -1), 'supplier_return': (-1, 0)}
    STATUSES = (Status.ORDERED_AT_SUPPLIER, Status.DELIVERED)

    @staticmethod
    def rows(r):
        ids = [i.id for o in r.orders for i in o.order_items]
        return Movement.query.filter(Movement.order_item_id.in_(ids)).order_by(Movement.id).populate_existing().all()

    @classmethod
    def quantities(cls, r, *, omit=None, extra=None):
        """Project a correction/movement without changing persisted rows."""
        rows = cls.rows(r)
        voided = {m.void_of_id for m in rows if m.kind == 'void'}
        if omit is not None:
            voided.add(omit)
        result = {i.id: dict(remaining=i.quantity-i.cancelled_quantity, received=0, handed=0)
                  for o in r.orders if o.member_amount_due_rappen is not None for i in o.order_items}
        movements = [(m.order_item_id, m.kind, m.quantity) for m in rows if m.kind != 'void' and m.id not in voided]
        if extra:
            movements.append(extra)
        for iid, kind, quantity in movements:
            if iid not in result or kind not in cls.EFFECTS:
                raise MerchFulfillmentError('Warenjournal passt nicht zur definitiven Bestellung.')
            received, handed = cls.EFFECTS[kind]
            result[iid]['received'] += received*quantity
            result[iid]['handed'] += handed*quantity
        for q in result.values():
            if not 0 <= q['handed'] <= q['received'] <= q['remaining']:
                raise MerchFulfillmentError('Menge überschreitet den verfügbaren Rest. Eingang, Übergabe oder nötige Retoure zuerst prüfen.')
            q['awaiting_delivery'] = q['remaining']-q['received']
            q['available'] = q['received']-q['handed']
            q['awaiting_handover'] = q['remaining']-q['handed']
        return result

    @classmethod
    def validate(cls, r):
        rows = cls.rows(r)
        by_id = {m.id: m for m in rows}
        actions = MerchRoundAction.query.filter(MerchRoundAction.round_id == r.id,
            MerchRoundAction.action.in_(['goods_'+kind for kind in cls.LABELS])).all()
        if {a.id for a in actions} != {m.action_id for m in rows}:
            raise MerchFulfillmentError('Warenjournal ist gegenüber seiner Historie unvollständig.')
        seen = set()
        for m in rows:
            action = m.action
            if (not action or action.round_id != r.id or action.actor_id != m.actor_id or
                    action.action != 'goods_'+m.kind or
                    action.payload_json.get('item') != m.order_item_id or
                    not any(old == record(m) for old in action.after_json.get('movements', []))):
                raise MerchFulfillmentError('Warenjournal weicht von seiner bestätigten Historie ab.')
            if m.kind == 'void':
                target = by_id.get(m.void_of_id)
                if (not target or target.kind == 'void' or target.id >= m.id or target.id in seen or
                        target.order_item_id != m.order_item_id or m.quantity != 0 or m.occurred_on < target.occurred_on):
                    raise MerchFulfillmentError('Fehlerkorrektur hat keine eindeutige Originalbewegung.')
                seen.add(target.id)
            elif m.kind not in cls.EFFECTS or m.quantity <= 0 or m.void_of_id is not None:
                raise MerchFulfillmentError('Ungültige Warenbewegung.')
        return cls.quantities(r)

    @classmethod
    def order_states(cls, r, orders):
        quantities = cls.validate(r)
        result = {}
        for o in orders:
            if o.member_amount_due_rappen is None:
                continue
            claim = MemberClaim.query.filter_by(merch_v2_order_id=o.id).first()
            # Validate actual cash evidence, never infer settlement from an order flag.
            if claim:
                if (claim.expected_rappen != o.member_amount_due_rappen or claim.member_id != o.member_id or
                        claim.claim_type != ClaimType.MERCH or not claim.is_club_claim or claim.status == ClaimStatus.ERLASSEN):
                    raise MerchFulfillmentError('Mitgliederforderung passt nicht zur definitiven Bestellung.')
                from backend.services.claim_payment_evidence import ClaimPaymentEvidence
                ClaimPaymentEvidence.validate(claim)
            paid = (claim.open_rappen == 0 and claim.refund_due_rappen == 0) if claim else o.member_amount_due_rappen == 0
            handed = all(quantities[i.id]['awaiting_handover'] == 0 for i in o.order_items)
            result[o.id] = dict(paid=paid, handed=handed, complete=paid and handed)
        return quantities, result

    @classmethod
    def sync_delivery(cls, r):
        quantities = cls.quantities(r)
        if r.status not in cls.STATUSES:
            return
        delivered = any(q['remaining'] > 0 for q in quantities.values()) and all(q['awaiting_delivery'] == 0 for q in quantities.values())
        r.status = Status.DELIVERED if delivered else Status.ORDERED_AT_SUPPLIER
        if delivered and r.delivered_at is None:
            r.delivered_at = datetime.utcnow()

    @staticmethod
    def require(actor):
        if not actor.is_active or not Rounds.manage(actor):
            raise MerchFulfillmentError('Keine Berechtigung für die Merch-Mengenverwaltung.')

    @staticmethod
    def serializer():
        return URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt='merch-goods-v1')

    @classmethod
    def token(cls, r, actor, kind, item_id, target=None):
        from backend.services.merch_finance import MerchFinanceService as Finance
        cls.require(actor)
        if kind not in cls.LABELS:
            raise MerchFulfillmentError('Unbekannte Warenaktion.')
        return cls.serializer().dumps(dict(actor=actor.id, generation=actor.auth_generation, round=r.id,
            kind=kind, item=item_id, target=target, before=digest(Finance.snapshot(r)), nonce=uuid4().hex))

    @classmethod
    def decode(cls, actor, token):
        cls.require(actor)
        try:
            p = cls.serializer().loads(token, max_age=1800)
        except (BadData, TypeError):
            raise MerchFulfillmentError('Warennachweis ungültig oder abgelaufen.') from None
        if (p.get('actor'), p.get('generation')) != (actor.id, actor.auth_generation) or p.get('kind') not in cls.LABELS:
            raise MerchFulfillmentError('Warennachweis gehört nicht zu diesem Zugang oder dieser Aktion.')
        return p

    @classmethod
    def retry_token(cls, r, actor, token):
        from backend.services.merch_finance import MerchFinanceService as Finance
        p = cls.decode(actor, token)
        if p['round'] != r.id or (p['before'] != digest(Finance.snapshot(r)) and not Finance.existing(token)):
            raise MerchFulfillmentError('Waren- oder Finanzstand geändert. Neu laden.')
        return p

    @classmethod
    def move(cls, actor, token, form):
        from backend.services.merch_finance import MerchFinanceService as Finance
        try:
            p = cls.decode(actor, token)
            r = Finance.load(p['round'], actor, lock=True)
            payload = dict(item=p['item'], target=p['target'], kind=p['kind'],
                           input={k: form.get(k, '') for k in ('quantity', 'occurred_on', 'reason', 'actual_confirmed')})
            old = Finance.existing(token, payload)
            if old:
                db.session.rollback()
                return old.id, False
            if r.status not in (*cls.STATUSES,Status.CLOSED):
                raise MerchFulfillmentError('Warenbewegungen nur nach definitiver Bestellung und auch für begründete Nachbearbeitung erfassen.')
            before = Finance.snapshot(r)
            if digest(before) != p['before']:
                raise MerchFulfillmentError('Waren- oder Finanzstand geändert. Neu laden und prüfen.')
            Finance.validate(r)
            item = next((i for o in r.orders if o.member_amount_due_rappen is not None for i in o.order_items if i.id == p['item']), None)
            if not item:
                raise MerchFulfillmentError('Position gehört nicht zur definitiven Bestellung dieser Runde.')
            if form.get('actual_confirmed') != 'yes':
                raise MerchFulfillmentError('Tatsächlichen Vorgang ausdrücklich bestätigen.')
            reason = Rounds.text(form.get('reason'), 'Grund / Belegvermerk', 1000)
            day = date.fromisoformat(form.get('occurred_on', ''))
            rows = cls.rows(r)
            own = [m for m in rows if m.order_item_id == item.id]
            earliest = max([r.ordered_at.date()] + [m.occurred_on for m in own])
            if not earliest <= day <= date.today():
                raise MerchFulfillmentError('Datum muss ab Bestellung und letzter Positionsbewegung bis heute liegen.')
            target = None
            if p['kind'] == 'void':
                target = next((m for m in own if m.id == p['target'] and m.kind != 'void'), None)
                if not target or any(m.void_of_id == target.id for m in rows):
                    raise MerchFulfillmentError('Originalbewegung fehlt oder wurde bereits korrigiert.')
                quantity = Finance.integer(form.get('quantity', '0'))
                if quantity != 0:
                    raise MerchFulfillmentError('Fehlerkorrektur hat keine neue Warenmenge.')
                cls.quantities(r, omit=target.id)
            else:
                if p['target'] is not None:
                    raise MerchFulfillmentError('Originalbewegung nur bei Fehlerkorrektur angeben.')
                quantity = Finance.integer(form.get('quantity', ''))
                if quantity <= 0:
                    raise MerchFulfillmentError('Positive ganze Menge erforderlich.')
                cls.quantities(r, extra=(item.id, p['kind'], quantity))
            action = Finance.action(r, actor, 'goods_'+p['kind'], token, payload, before)
            db.session.add(Movement(order_item_id=item.id, kind=p['kind'], quantity=quantity,
                occurred_on=day, reason=reason, actor_id=actor.id, action_id=action.id,
                void_of_id=target.id if target else None))
            r.version += 1
            db.session.flush()
            cls.sync_delivery(r)
            action.after_json = Finance.snapshot(r)
            db.session.flush()
            cls.validate(r)
            from backend.services.merch_lifecycle import MerchLifecycleService
            MerchLifecycleService.sync(r,actor)
            db.session.commit()
            return action.id, True
        except (MerchRoundError, ValueError, AccountingValidationError) as exc:
            db.session.rollback()
            raise MerchFulfillmentError(str(exc)) from None
        except Exception:
            db.session.rollback()
            raise MerchFulfillmentError('Warenbewegung nicht gespeichert. Bestehende Mengen bleiben erhalten.') from None
