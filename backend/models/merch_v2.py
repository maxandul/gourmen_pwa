"""Merch v2 model basis from c90082e, integrated by audit migration u218a20261110.

Legacy callers retain their class/import names and map to *_legacy tables.
Specs: docs/capabilities/merch.md Sektion 6.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlalchemy import UniqueConstraint

from backend.extensions import db


class MerchRoundStatus(Enum):
    DRAFT = 'DRAFT'
    OPEN = 'OPEN'
    LOCKED = 'LOCKED'
    ORDERED_AT_SUPPLIER = 'ORDERED_AT_SUPPLIER'
    DELIVERED = 'DELIVERED'
    CLOSED = 'CLOSED'
    CANCELLED = 'CANCELLED'


class MerchOrderStatus(Enum):
    DRAFT = 'DRAFT'
    CONFIRMED = 'CONFIRMED'
    INVOICED = 'INVOICED'
    PICKED_UP = 'PICKED_UP'
    PAID = 'PAID'
    CANCELLED = 'CANCELLED'


def _enum_values(enum_cls):
    return [e.value for e in enum_cls]


class MerchColor(db.Model):
    __tablename__ = 'merch_colors'

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(80), nullable=False, unique=True)
    label = db.Column(db.String(160), nullable=False)
    sort_order = db.Column(db.Integer, default=0, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    variants = db.relationship('MerchVariantV2', back_populates='color')


class MerchSize(db.Model):
    __tablename__ = 'merch_sizes'

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(80), nullable=False, unique=True)
    label = db.Column(db.String(160), nullable=False)
    sort_order = db.Column(db.Integer, default=0, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    variants = db.relationship('MerchVariantV2', back_populates='size')


class MerchSupplier(db.Model):
    __tablename__ = 'merch_suppliers'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    contact_email = db.Column(db.String(200))
    website_url = db.Column(db.String(500))
    notes = db.Column(db.Text)
    is_archived = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    articles = db.relationship('MerchArticleV2', back_populates='supplier')


class MerchArticleV2(db.Model):
    __tablename__ = 'merch_articles'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    supplier_id = db.Column(
        db.Integer,
        db.ForeignKey('merch_suppliers.id', ondelete='RESTRICT'),
        nullable=False,
        index=False,
    )
    list_price_rappen = db.Column(db.Integer, nullable=False)
    image_drive_file_id = db.Column(db.String(200))
    variant_schema = db.Column(db.JSON)
    is_archived = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    supplier = db.relationship('MerchSupplier', back_populates='articles')
    variants = db.relationship(
        'MerchVariantV2',
        back_populates='article',
        cascade='all, delete-orphan',
    )


class MerchVariantV2(db.Model):
    __tablename__ = 'merch_variants'
    __table_args__ = (
        UniqueConstraint(
            'article_id',
            'variant_key',
            name='uq_nv2_merch_variants_article_variant_key',
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    article_id = db.Column(
        db.Integer,
        db.ForeignKey('merch_articles.id', ondelete='RESTRICT'),
        nullable=False,
        index=False,
    )
    color_id = db.Column(
        db.Integer,
        db.ForeignKey('merch_colors.id', ondelete='RESTRICT'),
        nullable=True,
        index=False,
    )
    size_id = db.Column(
        db.Integer,
        db.ForeignKey('merch_sizes.id', ondelete='RESTRICT'),
        nullable=True,
        index=False,
    )
    variant_key = db.Column(db.String(128), nullable=False)
    attributes = db.Column(db.JSON, nullable=False)
    list_price_rappen = db.Column(db.Integer)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    article = db.relationship('MerchArticleV2', back_populates='variants')
    color = db.relationship('MerchColor', back_populates='variants')
    size = db.relationship('MerchSize', back_populates='variants')


class MerchRound(db.Model):
    __tablename__ = 'merch_rounds'

    version = db.Column(db.Integer, nullable=False, default=0, server_default='0')

    @property
    def status_display(self):
        return {MerchRoundStatus.DRAFT:'Vorbereitung',MerchRoundStatus.OPEN:'Bestellungen offen',
            MerchRoundStatus.LOCKED:'Bestellungen geschlossen',MerchRoundStatus.ORDERED_AT_SUPPLIER:'Beim Lieferanten bestellt, Preise definitiv',
            MerchRoundStatus.DELIVERED:'Lieferung erhalten',MerchRoundStatus.CLOSED:'Abgeschlossen',MerchRoundStatus.CANCELLED:'Storniert'}[self.status]

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(
        db.Enum(
            MerchRoundStatus,
            name='merchroundstatus',
            values_callable=_enum_values,
        ),
        default=MerchRoundStatus.DRAFT,
        nullable=False,
        index=False,
    )
    deadline_communicated = db.Column(db.Date)
    subsidy_per_member_rappen = db.Column(db.Integer, default=0, nullable=False)
    supplier_invoice_drive_file_id = db.Column(db.String(200))
    supplier_invoice_total_rappen = db.Column(db.Integer)
    supplier_invoice_completed_at = db.Column(db.DateTime)
    notes = db.Column(db.Text)
    cancellation_reason = db.Column(db.Text)
    marketing_chief_id = db.Column(
        db.Integer,
        db.ForeignKey('members.id', ondelete='RESTRICT'),
        nullable=False,
        index=False,
    )

    opened_at = db.Column(db.DateTime)
    locked_at = db.Column(db.DateTime)
    ordered_at = db.Column(db.DateTime)
    delivered_at = db.Column(db.DateTime)
    closed_at = db.Column(db.DateTime)
    cancelled_at = db.Column(db.DateTime)

    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    marketing_chief = db.relationship(
        'Member',
        foreign_keys=[marketing_chief_id],
    )
    round_items = db.relationship(
        'MerchRoundItem',
        back_populates='round',
        cascade='all, delete-orphan',
    )
    orders = db.relationship(
        'MerchOrderV2',
        back_populates='round',
        cascade='all, delete-orphan',
    )
    supplier_invoices = db.relationship(
        'MerchRoundSupplierInvoice',
        back_populates='round',
        cascade='all, delete-orphan',
        order_by='MerchRoundSupplierInvoice.created_at',
    )


class MerchRoundSupplierInvoice(db.Model):
    """Lieferantenbeleg(e) pro Bestellrunde (Drive-Referenz)."""

    __tablename__ = 'merch_round_supplier_invoices'

    supplier_id = db.Column(db.Integer, db.ForeignKey('merch_suppliers.id', ondelete='RESTRICT'))
    reference = db.Column(db.String(160))
    invoice_date = db.Column(db.Date)
    original_total_rappen = db.Column(db.Integer)
    total_rappen = db.Column(db.Integer)
    member_part_rappen = db.Column(db.Integer)
    subsidy_part_rappen = db.Column(db.Integer)
    version = db.Column(db.Integer, nullable=False, default=0, server_default='0')
    revision = db.Column(db.Integer, nullable=False, default=0, server_default='0')
    supplier = db.relationship('MerchSupplier')
    __table_args__ = (db.UniqueConstraint('round_id','supplier_id','reference',name='uq_merch_supplier_reference'),)

    @property
    def paid_rappen(self):
        return self._cash('supplier_payment')

    @property
    def refunded_rappen(self):
        return self._cash('supplier_refund')

    def _cash(self,kind):
        from backend.models.bank_payment_allocation import BankPaymentAllocation
        return db.session.query(db.func.coalesce(db.func.sum(BankPaymentAllocation.amount_rappen),0)).join(
            MerchFinanceAllocation,MerchFinanceAllocation.allocation_id==BankPaymentAllocation.id).filter(
            MerchFinanceAllocation.invoice_id==self.id,MerchFinanceAllocation.kind==kind,
            BankPaymentAllocation.reversal_id.is_(None)).scalar()

    @property
    def net_paid_rappen(self): return self.paid_rappen-self.refunded_rappen
    @property
    def open_rappen(self): return max((self.total_rappen or 0)-self.net_paid_rappen,0)
    @property
    def refund_due_rappen(self): return max(self.net_paid_rappen-(self.total_rappen or 0),0)


    id = db.Column(db.Integer, primary_key=True)
    round_id = db.Column(
        db.Integer,
        db.ForeignKey('merch_rounds.id', ondelete='RESTRICT'),
        nullable=False,
        index=False,
    )
    drive_file_id = db.Column(db.String(200), nullable=True)
    original_filename = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    round = db.relationship('MerchRound', back_populates='supplier_invoices')


class MerchRoundItem(db.Model):
    __tablename__ = 'merch_round_items'
    __table_args__ = (
        UniqueConstraint('round_id', 'variant_id', name='uq_round_variant'),
    )

    id = db.Column(db.Integer, primary_key=True)
    round_id = db.Column(
        db.Integer,
        db.ForeignKey('merch_rounds.id', ondelete='RESTRICT'),
        nullable=False,
        index=False,
    )
    variant_id = db.Column(
        db.Integer,
        db.ForeignKey('merch_variants.id', ondelete='RESTRICT'),
        nullable=False,
        index=False,
    )
    list_price_snapshot_rappen = db.Column(db.Integer, nullable=False)
    effective_supplier_price_rappen = db.Column(db.Integer)
    member_price_rappen = db.Column(db.Integer)

    round = db.relationship('MerchRound', back_populates='round_items')
    variant = db.relationship('MerchVariantV2')


class MerchOrderV2(db.Model):
    __tablename__ = 'merch_orders'
    __table_args__ = (
        UniqueConstraint('round_id', 'member_id', name='uq_round_member'),
    )

    id = db.Column(db.Integer, primary_key=True)
    round_id = db.Column(
        db.Integer,
        db.ForeignKey('merch_rounds.id', ondelete='RESTRICT'),
        nullable=False,
        index=False,
    )
    member_id = db.Column(
        db.Integer,
        db.ForeignKey('members.id', ondelete='RESTRICT'),
        nullable=False,
        index=False,
    )
    status = db.Column(
        db.Enum(
            MerchOrderStatus,
            name='merchorderv2status',
            values_callable=_enum_values,
        ),
        default=MerchOrderStatus.DRAFT,
        nullable=False,
        index=False,
    )

    gross_amount_rappen = db.Column(db.Integer)
    subsidy_amount_rappen = db.Column(db.Integer)
    member_amount_due_rappen = db.Column(db.Integer)

    confirmed_at = db.Column(db.DateTime)
    invoiced_at = db.Column(db.DateTime)
    picked_up_at = db.Column(db.DateTime)
    picked_up_by_member_id = db.Column(db.Integer, db.ForeignKey('members.id'))
    paid_at = db.Column(db.DateTime)
    paid_by_member_id = db.Column(db.Integer, db.ForeignKey('members.id'))
    cancelled_at = db.Column(db.DateTime)
    cancellation_reason = db.Column(db.Text)

    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    round = db.relationship('MerchRound', back_populates='orders')
    member = db.relationship(
        'Member',
        foreign_keys=[member_id],
        backref=db.backref('merch_v2_orders', lazy='dynamic'),
    )
    picked_up_by_member = db.relationship(
        'Member',
        foreign_keys=[picked_up_by_member_id],
    )
    paid_by_member = db.relationship(
        'Member',
        foreign_keys=[paid_by_member_id],
    )
    order_items = db.relationship(
        'MerchOrderItemV2',
        back_populates='order',
        cascade='all, delete-orphan',
    )


class MerchOrderItemV2(db.Model):
    __tablename__ = 'merch_order_items'

    cancelled_quantity = db.Column(db.Integer, nullable=False, default=0, server_default='0')
    # Replacements may repeat an already ordered execution; original lines stay intact.

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(
        db.Integer,
        db.ForeignKey('merch_orders.id', ondelete='RESTRICT'),
        nullable=False,
        index=False,
    )
    round_item_id = db.Column(
        db.Integer,
        db.ForeignKey('merch_round_items.id', ondelete='RESTRICT'),
        nullable=False,
        index=False,
    )
    quantity = db.Column(db.Integer, nullable=False)
    unit_price_at_confirm_rappen = db.Column(db.Integer, nullable=False)
    unit_price_final_rappen = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    order = db.relationship('MerchOrderV2', back_populates='order_items')
    round_item = db.relationship('MerchRoundItem')



class MerchRoundAction(db.Model):
    __tablename__ = 'merch_round_actions'
    id = db.Column(db.Integer, primary_key=True)
    round_id = db.Column(db.Integer, db.ForeignKey('merch_rounds.id', ondelete='RESTRICT'))
    actor_id = db.Column(db.Integer, db.ForeignKey('members.id', ondelete='RESTRICT'), nullable=False)
    action = db.Column(db.String(32), nullable=False)
    request_hash = db.Column(db.String(64), nullable=False, unique=True)
    payload_json = db.Column(db.JSON, nullable=False)
    before_json = db.Column(db.JSON, nullable=False)
    after_json = db.Column(db.JSON, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class MerchInvoiceLine(db.Model):
    __tablename__ = 'merch_invoice_lines'
    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey('merch_round_supplier_invoices.id', ondelete='RESTRICT'), nullable=False)
    order_item_id = db.Column(db.Integer, db.ForeignKey('merch_order_items.id', ondelete='RESTRICT'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    cancelled_quantity = db.Column(db.Integer, nullable=False, default=0, server_default='0')
    invoice = db.relationship('MerchRoundSupplierInvoice',backref='lines')
    order_item = db.relationship('MerchOrderItemV2')
    __table_args__ = (db.CheckConstraint('quantity > 0 AND cancelled_quantity >= 0 AND cancelled_quantity <= quantity',name='ck_merch_invoice_quantity'),)


class MerchInvoiceCredit(db.Model):
    __tablename__ = 'merch_invoice_credits'
    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey('merch_round_supplier_invoices.id',ondelete='RESTRICT'),nullable=False)
    action_id = db.Column(db.Integer,db.ForeignKey('merch_round_actions.id',ondelete='RESTRICT'),nullable=False,unique=True)
    credit_date = db.Column(db.Date,nullable=False)
    amount_rappen = db.Column(db.Integer,nullable=False)
    reason = db.Column(db.String(1000),nullable=False)
    __table_args__ = (db.CheckConstraint('amount_rappen >= 0',name='ck_merch_credit_amount'),)


class MerchFinanceAllocation(db.Model):
    __tablename__ = 'merch_finance_allocations'
    id = db.Column(db.Integer,primary_key=True)
    invoice_id = db.Column(db.Integer,db.ForeignKey('merch_round_supplier_invoices.id',ondelete='RESTRICT'))
    claim_id = db.Column(db.Integer,db.ForeignKey('member_claims.id',ondelete='RESTRICT'))
    allocation_id = db.Column(db.Integer,db.ForeignKey('bank_payment_allocations.id',ondelete='RESTRICT'),nullable=False,unique=True)
    action_id = db.Column(db.Integer,db.ForeignKey('merch_round_actions.id',ondelete='RESTRICT'),nullable=False)
    kind = db.Column(db.String(24),nullable=False)
    revision = db.Column(db.Integer,nullable=False,default=0)
    basis_json = db.Column(db.JSON,nullable=False)
    invoice = db.relationship('MerchRoundSupplierInvoice')
    claim = db.relationship('MemberClaim')
    action = db.relationship('MerchRoundAction')
    allocation = db.relationship('BankPaymentAllocation',backref=db.backref('merch_finance',uselist=False))
    __table_args__ = (db.CheckConstraint("(kind IN ('supplier_payment','supplier_refund') AND invoice_id IS NOT NULL AND claim_id IS NULL) OR (kind='member_refund' AND invoice_id IS NULL AND claim_id IS NOT NULL)",name='ck_merch_finance_source'),)


class MerchFulfillmentMovement(db.Model):
    __tablename__ = 'merch_fulfillment_movements'
    id = db.Column(db.Integer, primary_key=True)
    order_item_id = db.Column(db.Integer, db.ForeignKey('merch_order_items.id', ondelete='RESTRICT'), nullable=False)
    kind = db.Column(db.String(24), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    occurred_on = db.Column(db.Date, nullable=False)
    reason = db.Column(db.String(1000), nullable=False)
    actor_id = db.Column(db.Integer, db.ForeignKey('members.id', ondelete='RESTRICT'), nullable=False)
    action_id = db.Column(db.Integer, db.ForeignKey('merch_round_actions.id', ondelete='RESTRICT'), nullable=False, unique=True)
    void_of_id = db.Column(db.Integer, db.ForeignKey('merch_fulfillment_movements.id', ondelete='RESTRICT'), unique=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    order_item = db.relationship('MerchOrderItemV2')
    actor = db.relationship('Member')
    action = db.relationship('MerchRoundAction')
    __table_args__ = (
        db.Index('ix_merch_fulfillment_item', 'order_item_id'),
        db.CheckConstraint("(kind IN ('receipt','handover','member_return','supplier_return') AND quantity > 0 AND void_of_id IS NULL) OR (kind = 'void' AND quantity = 0 AND void_of_id IS NOT NULL)", name='ck_merch_fulfillment_kind'),
        db.CheckConstraint('void_of_id IS NULL OR void_of_id <> id', name='ck_merch_fulfillment_not_self'))


class MerchReplacement(db.Model):
    """Immutable offer plus versioned consent and distinct adoption steps."""
    __tablename__ = 'merch_replacements'
    id = db.Column(db.Integer, primary_key=True)
    round_id = db.Column(db.Integer, db.ForeignKey('merch_rounds.id', ondelete='RESTRICT'), nullable=False)
    source_line_id = db.Column(db.Integer, db.ForeignKey('merch_invoice_lines.id', ondelete='RESTRICT'), nullable=False)
    variant_id = db.Column(db.Integer, db.ForeignKey('merch_variants.id', ondelete='RESTRICT'), nullable=False)
    member_id = db.Column(db.Integer, db.ForeignKey('members.id', ondelete='RESTRICT'), nullable=False)
    status = db.Column(db.String(24), nullable=False, default='offered')
    version = db.Column(db.Integer, nullable=False, default=0)
    proposal_json = db.Column(db.JSON, nullable=False)
    basis_hash = db.Column(db.String(64), nullable=False)
    created_action_id = db.Column(db.Integer, db.ForeignKey('merch_round_actions.id', ondelete='RESTRICT'), nullable=False, unique=True)
    last_action_id = db.Column(db.Integer, db.ForeignKey('merch_round_actions.id', ondelete='RESTRICT'), nullable=False, unique=True)
    replacement_item_id = db.Column(db.Integer, db.ForeignKey('merch_order_items.id', ondelete='RESTRICT'), unique=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    source_line = db.relationship('MerchInvoiceLine')
    variant = db.relationship('MerchVariantV2')
    last_action = db.relationship('MerchRoundAction', foreign_keys=[last_action_id])
    __table_args__ = (
        db.Index('ix_merch_replacement_round', 'round_id'),
        db.CheckConstraint("status IN ('offered','accepted','declined','managed','applied','withdrawn')", name='ck_merch_replacement_status'),
        db.CheckConstraint('version >= 0', name='ck_merch_replacement_version'),
        db.CheckConstraint("(status = 'applied' AND replacement_item_id IS NOT NULL) OR (status <> 'applied' AND replacement_item_id IS NULL)", name='ck_merch_replacement_item'))
