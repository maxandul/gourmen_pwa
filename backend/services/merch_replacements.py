"""Explicit member consent, supplier clarification and atomic financial adoption."""
from datetime import date, datetime
from uuid import uuid4
from flask import current_app
from itsdangerous import URLSafeTimedSerializer, BadData
from backend.extensions import db
from backend.models.merch_v2 import (MerchReplacement as Replacement, MerchRoundAction as Action,
    MerchVariantV2 as Variant, MerchOrderItemV2 as Item, MerchRoundItem as RoundItem,
    MerchInvoiceLine as Line, MerchInvoiceCredit as Credit)
from backend.models.accounting import MemberClaim, ClaimType, FiscalYear
from backend.services.merch_rounds import MerchRoundService as Rounds, MerchRoundError
from backend.services.merch_finance import MerchFinanceService as Finance
from backend.services.merch_fulfillment import MerchFulfillmentService as Goods
from backend.services.accounting import AccountingValidationError
from backend.services.money import MoneyService as Money
from backend.services.billbro_correction import record, digest


class MerchReplacementService:
    OPEN = ('offered', 'accepted', 'managed')
    LABELS = dict(offered='Zustimmung ausstehend', accepted='Mitglied hat zugestimmt',
        declined='Abgelehnt', managed='Lieferantenklärung bestätigt, Finanzübernahme offen',
        applied='Übernommen', withdrawn='Zurückgezogen')

    @staticmethod
    def rows(r):
        return Replacement.query.filter_by(round_id=r.id).order_by(Replacement.id).populate_existing().all()

    @staticmethod
    def serializer():
        return URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt='merch-replacement-v1')

    @staticmethod
    def require(actor, kind, proposal=None):
        Rounds.require(actor)
        if kind in ('accept', 'decline'):
            if not proposal or proposal.member_id != actor.id:
                raise MerchRoundError('Nur das betroffene Mitglied kann über diesen Ersatz entscheiden.')
        elif kind == 'apply':
            Finance.require(actor, write=True)
        else:
            Rounds.require(actor, manager=True)

    @classmethod
    def basis(cls, r, variant):
        # Lifecycle steps themselves must not invalidate explicit consent.
        snapshot = Finance.snapshot(r)
        snapshot.pop('replacements')
        snapshot['round']['round'] = dict(snapshot['round']['round'])
        for key in ('version', 'updated_at', 'status', 'closed_at'):
            snapshot['round']['round'].pop(key, None)
        return digest(dict(financial=snapshot, variant=record(variant),
            article=record(variant.article), supplier=record(variant.article.supplier)))

    @classmethod
    def validate(cls, r):
        rows = cls.rows(r)
        actions = Action.query.filter_by(round_id=r.id, action='replacement_offer').all()
        if {a.id for a in actions} != {p.created_action_id for p in rows}:
            raise MerchRoundError('Ersatzhistorie ist unvollständig.')
        for p in rows:
            a = db.session.get(Action, p.last_action_id)
            if (not a or a.round_id != r.id or a.payload_json.get('replacement') != p.id or
                    record(p) != next((v for v in a.after_json.get('replacements', []) if v['id'] == p.id), None)):
                raise MerchRoundError('Ersatzangebot weicht von seiner bestätigten Historie ab.')
        histories = Action.query.filter(Action.round_id == r.id,
            Action.action.like('replacement_%')).order_by(Action.id).all()
        if any(a.payload_json.get('replacement') not in {p.id for p in rows} for a in histories):
            raise MerchRoundError('Ersatzhistorie enthält eine nicht zugeordnete Aktion.')
        transitions = dict(replacement_offer=(None, 'offered'), replacement_accept=('offered', 'accepted'),
            replacement_decline=('offered', 'declined'), replacement_manage=('accepted', 'managed'),
            replacement_apply=('managed', 'applied'))
        for p in rows:
            own = [a for a in histories if a.payload_json.get('replacement') == p.id]
            previous = None
            for version, a in enumerate(own):
                saved = next((v for v in a.after_json.get('replacements', []) if v['id'] == p.id), None)
                prior, target = transitions.get(a.action, (None, None))
                valid = (previous in cls.OPEN) if a.action == 'replacement_withdraw' else prior == previous
                target = 'withdrawn' if a.action == 'replacement_withdraw' else target
                if (not valid or not target or not saved or saved['status'] != target or saved['version'] != version or
                        saved['proposal_json'] != p.proposal_json or saved['basis_hash'] != p.basis_hash or
                        any(saved[key] != getattr(p, key) for key in ('round_id','source_line_id','variant_id','member_id','created_action_id')) or
                        a.payload_json.get('input', {}).get('confirmed') != 'yes' or
                        (a.action in ('replacement_accept','replacement_decline') and a.actor_id != p.member_id)):
                    raise MerchRoundError('Ersatz-Zustimmungsverlauf fehlt oder ist widersprüchlich.')
                previous = target
            if not own or own[0].id != p.created_action_id or own[-1].id != p.last_action_id:
                raise MerchRoundError('Ersatz-Zustimmungsverlauf ist unvollständig.')
        return rows

    @classmethod
    def projection(cls, r, line, variant, old_quantity, quantity, price):
        Finance.validate(r)
        if (line.invoice.round_id != r.id or line.invoice.original_total_rappen is None or
                line.order_item.order.member_amount_due_rappen is None):
            raise MerchRoundError('Definitive Rechnungsposition dieser Runde erforderlich.')
        if (not variant.is_active or variant.article.is_archived or variant.article.supplier.is_archived or
                not 1 <= old_quantity <= line.quantity-line.cancelled_quantity or not 1 <= quantity <= 1000):
            raise MerchRoundError('Aktive Ersatzausführung und gültige Restmengen erforderlich.')
        changes = {str(line.id): old_quantity}
        # Real returns required before reducing the original commercial quantity.
        Finance.credit_projection(r, line.invoice, changes)
        order = line.order_item.order
        addition = dict(order_id=order.id, quantity=quantity, price=price)
        b = Finance.budgets(r, changes, addition)['orders'][order.id]
        if sum(v['gross'] for v in Finance.budgets(r, changes, addition)['orders'].values()) > Money.MAX_RAPPEN:
            raise MerchRoundError('Rundensumme überschreitet die Betragsgrenze.')
        c = MemberClaim.query.filter_by(merch_v2_order_id=order.id).first()
        net = c.net_paid_rappen if c else 0
        def amounts(gross, subsidy, due):
            return dict(gross=gross, subsidy=subsidy, due=due, paid=c.paid_rappen if c else 0,
                refunded=c.refunded_rappen if c else 0, net=net,
                additional=max(due-net, 0), refund=max(net-due, 0))
        return dict(source_line=line.id, source_item=line.order_item_id, order_id=order.id,
            old_product=line.order_item.round_item.variant.article.name,
            old_execution=line.order_item.round_item.variant.attributes,
            old_quantity=old_quantity, quantity=quantity, price=price,
            product=variant.article.name, execution=variant.attributes, supplier=variant.article.supplier.name,
            before=amounts(order.gross_amount_rappen, order.subsidy_amount_rappen, order.member_amount_due_rappen),
            after=amounts(b['gross'], b['subsidy'], b['due']))

    @classmethod
    def preview(cls, r, actor, form):
        cls.require(actor, 'offer')
        cls.validate(r)
        line = db.session.get(Line, Finance.integer(form.get('source_line_id', '')))
        variant = db.session.get(Variant, Finance.integer(form.get('variant_id', '')))
        if not line or not variant:
            raise MerchRoundError('Originalposition und konkrete Ersatzausführung wählen.')
        if any(p.status in cls.OPEN for p in cls.rows(r)):
            raise MerchRoundError('Offenes Ersatzangebot zuerst abschliessen oder zurückziehen.')
        reason = Rounds.text(form.get('reason'), 'Grund', 1000)
        proposal = cls.projection(r, line, variant, Finance.integer(form.get('old_quantity', '')),
            Finance.integer(form.get('quantity', '')), Money.parse_nonnegative_rappen(form.get('price')))
        proposal['reason'] = reason
        token = cls.serializer().dumps(dict(actor=actor.id, generation=actor.auth_generation,
            round=r.id, kind='offer', proposal=proposal, variant=variant.id,
            before=digest(Finance.snapshot(r)), basis=cls.basis(r, variant), nonce=uuid4().hex))
        return dict(proposal=proposal, token=token)

    @classmethod
    def token(cls, r, actor, kind, p):
        cls.require(actor, kind, p)
        return cls.serializer().dumps(dict(actor=actor.id, generation=actor.auth_generation,
            round=r.id, kind=kind, replacement=p.id, version=p.version,
            before=digest(Finance.snapshot(r)), nonce=uuid4().hex))

    @classmethod
    def decode(cls, actor, token):
        Rounds.require(actor)
        try:
            p = cls.serializer().loads(token, max_age=1800)
        except (BadData, TypeError):
            raise MerchRoundError('Ersatznachweis ungültig oder abgelaufen.') from None
        if (p.get('actor'), p.get('generation')) != (actor.id, actor.auth_generation):
            raise MerchRoundError('Ersatznachweis gehört nicht zu diesem Zugang.')
        return p

    @classmethod
    def command(cls, actor, token, form):
        try:
            signed = cls.decode(actor, token)
            kind = signed['kind']
            # Members can act only on their own offer, never load a finance-only page.
            r = Rounds.load(signed['round'], actor, lock=True)
            proposal = db.session.get(Replacement, signed.get('replacement')) if kind != 'offer' else None
            cls.require(actor, kind, proposal)
            if proposal and proposal.round_id != r.id:
                raise MerchRoundError('Ersatzangebot gehört zu einer anderen Runde.')
            # Ordered invoice/claim locks also apply to consent, before reading money.
            from backend.models.merch_v2 import MerchRoundSupplierInvoice as Invoice
            Invoice.query.filter_by(round_id=r.id).order_by(Invoice.id).populate_existing().with_for_update().all()
            MemberClaim.query.filter(MemberClaim.merch_v2_order_id.in_([o.id for o in r.orders])).order_by(MemberClaim.id).populate_existing().with_for_update().all()
            payload = dict(input={k: form.get(k, '') for k in ('confirmed', 'reason', 'supplier_agreed', 'supplier_date')})
            if proposal:
                payload['replacement'] = proposal.id
            old = Finance.existing(token)
            if old:
                expected = dict(old.payload_json)
                expected.pop('replacement', None)
                if expected != {k: v for k, v in payload.items() if k != 'replacement'}:
                    raise MerchRoundError('Bereits bestätigte Ersatzaktion hat andere Eingaben.')
                db.session.rollback()
                return old.id, False
            before = Finance.snapshot(r)
            if signed['before'] != digest(before):
                raise MerchRoundError('Waren-, Zahlungs- oder Ersatzstand geändert. Neu laden und prüfen.')
            Finance.validate(r)
            cls.validate(r)
            if form.get('confirmed') != 'yes':
                raise MerchRoundError('Diese Ersatzaktion ausdrücklich bestätigen.')
            if kind == 'offer':
                if any(p.status in cls.OPEN for p in cls.rows(r)):
                    raise MerchRoundError('Offenes Ersatzangebot zuerst abschliessen.')
                content = signed['proposal']
                variant = db.session.get(Variant, signed['variant'])
                if cls.basis(r, variant) != signed['basis']:
                    raise MerchRoundError('Katalog-/Preisstand geändert. Ersatz neu vorbereiten.')
                a = Finance.action(r, actor, 'replacement_offer', token, payload, before)
                proposal = Replacement(round_id=r.id, source_line_id=content['source_line'],
                    variant_id=variant.id, member_id=db.session.get(Line, content['source_line']).order_item.order.member_id,
                    status='offered', version=0, proposal_json=content, basis_hash=signed['basis'],
                    created_action_id=a.id, last_action_id=a.id)
                db.session.add(proposal)
                db.session.flush()
                payload = dict(payload, replacement=proposal.id)
                a.payload_json = payload
            else:
                if proposal.version != signed['version']:
                    raise MerchRoundError('Ersatzangebot wurde inzwischen bearbeitet.')
                if kind != 'withdraw' and cls.basis(r, proposal.variant) != proposal.basis_hash:
                    raise MerchRoundError('Ersatzangebot ist veraltet. Neues Angebot und erneute Zustimmung erforderlich.')
                allowed = dict(accept=('offered',), decline=('offered',), manage=('accepted',),
                    apply=('managed',), withdraw=cls.OPEN)
                if kind not in allowed or proposal.status not in allowed[kind]:
                    raise MerchRoundError('Dieser Ersatzschritt ist jetzt nicht möglich.')
                a = Finance.action(r, actor, 'replacement_'+kind, token, payload, before)
                if kind in ('manage', 'withdraw'):
                    Rounds.text(form.get('reason'), 'Klärungs- / Rückzugsvermerk', 1000)
                    # Persist exact raw input for retry equality; the validation does not rewrite it.
                if kind == 'manage':
                    if form.get('supplier_agreed') != 'yes':
                        raise MerchRoundError('Tatsächliche Lieferantenklärung zu Storno und Ersatz bestätigen.')
                    day = date.fromisoformat(form.get('supplier_date', ''))
                    if not max(r.ordered_at.date(), proposal.source_line.invoice.invoice_date) <= day <= date.today():
                        raise MerchRoundError('Klärungsdatum muss ab Bestellung/Rechnung bis heute liegen.')
                if kind == 'apply':
                    cls.apply(r, proposal, a, actor)
                proposal.status = dict(accept='accepted', decline='declined', manage='managed',
                    apply='applied', withdraw='withdrawn')[kind]
                proposal.version += 1
                proposal.last_action_id = a.id
            r.version += 1
            db.session.flush()
            a.after_json = Finance.snapshot(r)
            if kind == 'apply':
                after = dict(a.after_json)
                after['finance_credit'] = dict(invoice_id=proposal.source_line.invoice_id, approved_by=actor.id)
                a.after_json = after
            db.session.flush()
            cls.validate(r)
            from backend.services.merch_lifecycle import MerchLifecycleService
            MerchLifecycleService.sync(r, actor)
            db.session.commit()
            return a.id, True
        except (MerchRoundError, ValueError, AccountingValidationError) as exc:
            db.session.rollback()
            raise MerchRoundError(str(exc)) from None
        except Exception:
            db.session.rollback()
            raise MerchRoundError('Ersatzaktion nicht gespeichert. Bestehende Bestellung und Zahlungen bleiben erhalten.') from None

    @classmethod
    def apply(cls, r, proposal, action, actor):
        content = proposal.proposal_json
        line = proposal.source_line
        projected = cls.projection(r, line, proposal.variant, content['old_quantity'], content['quantity'], content['price'])
        if any(projected[k] != content[k] for k in projected):
            raise MerchRoundError('Ersatzfolgen haben sich geändert. Erneute Zustimmung erforderlich.')
        line.cancelled_quantity += content['old_quantity']
        line.order_item.cancelled_quantity += content['old_quantity']
        ri = RoundItem.query.filter_by(round_id=r.id, variant_id=proposal.variant_id).first()
        if not ri:
            ri = RoundItem(round=r, variant_id=proposal.variant_id,
                list_price_snapshot_rappen=content['price'], effective_supplier_price_rappen=content['price'], member_price_rappen=content['price'])
            db.session.add(ri)
            db.session.flush()
        item = Item(order=line.order_item.order, round_item_id=ri.id, quantity=content['quantity'],
            unit_price_at_confirm_rappen=content['price'], unit_price_final_rappen=content['price'])
        db.session.add(item)
        db.session.flush()
        proposal.replacement_item_id = item.id
        proposal.status = 'applied'
        db.session.add(Credit(invoice_id=line.invoice_id, action_id=action.id,
            credit_date=date.today(), amount_rappen=content['old_quantity']*line.order_item.unit_price_final_rappen,
            reason=content['reason']))
        db.session.flush()
        budgets = Finance.budgets(r)
        for order in r.orders:
            if order.id not in budgets['orders']:
                continue
            b = budgets['orders'][order.id]
            order.gross_amount_rappen = b['gross']
            order.subsidy_amount_rappen = b['subsidy']
            order.member_amount_due_rappen = b['due']
            claim = MemberClaim.query.filter_by(merch_v2_order_id=order.id).first()
            if not claim and b['due']:
                year = FiscalYear.query.filter_by(year=r.created_at.year).one()
                claim = MemberClaim(member_id=order.member_id, claim_type=ClaimType.MERCH,
                    merch_v2_order_id=order.id, fiscal_year_id=year.id, expected_rappen=b['due'], paid_rappen=0,
                    note='Merch-Runde: '+r.title)
                db.session.add(claim)
            if claim:
                claim.expected_rappen = b['due']
                claim.sync_payment_status()
        from backend.models.merch_v2 import MerchRoundSupplierInvoice as Invoice
        for iid, b in budgets['invoices'].items():
            inv = db.session.get(Invoice, iid)
            inv.total_rappen, inv.member_part_rappen, inv.subsidy_part_rappen = b['total'], b['member'], b['subsidy']
            inv.revision += 1
            inv.version += 1
        db.session.flush()
        Goods.sync_delivery(r)
