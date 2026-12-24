"""Merch-Bestellrunden (UX-6a, Steckbrief MERCH_DATENMODELL, bestaetigt 20.12.2026).

Eine Runde sammelt Bestellungen der Mitglieder zu einer Sammelbestellung beim
Lieferanten. Die Tabellen des alten Shops (merch_orders, merch_order_items)
bleiben unveraendert; das Sortiment (merch_articles, merch_variants) wird
weiterverwendet. Betraege in Rappen. Ablauf und Regeln: MerchRoundService.
"""
from datetime import datetime
from enum import Enum

from backend.extensions import db


class MerchRoundStatus(Enum):
    """Gespeicherter Status. Schritt 8 «Abgeschlossen» wird berechnet."""
    ENTWURF = 'ENTWURF'
    OFFEN = 'OFFEN'
    GESCHLOSSEN = 'GESCHLOSSEN'
    BESTELLT = 'BESTELLT'
    PREISE_FEST = 'PREISE_FEST'
    BELEG_ERLEDIGT = 'BELEG_ERLEDIGT'
    GELIEFERT = 'GELIEFERT'
    ABGEBROCHEN = 'ABGEBROCHEN'


class MerchRoundOrderStatus(Enum):
    EINGEREICHT = 'EINGEREICHT'
    STORNIERT = 'STORNIERT'
    VERRECHNET = 'VERRECHNET'


class MerchOrderChangeKind(Enum):
    """Lieferausnahme an einer Rundenbestellung (UX-6b)."""
    STORNO = 'STORNO'
    ERSATZ = 'ERSATZ'
    FEHLT = 'FEHLT'
    NACHLIEFERUNG = 'NACHLIEFERUNG'
    AUSFALL = 'AUSFALL'


class MerchOrderChangeState(Enum):
    ERLEDIGT = 'ERLEDIGT'
    ANGEBOTEN = 'ANGEBOTEN'
    ANGENOMMEN = 'ANGENOMMEN'
    ABGELEHNT = 'ABGELEHNT'
    ZURUECKGEZOGEN = 'ZURUECKGEZOGEN'


class MerchRound(db.Model):
    __tablename__ = 'merch_rounds'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text)
    supplier = db.Column(db.String(120))
    deadline = db.Column(db.Date)
    subsidy_rappen = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.Enum(MerchRoundStatus, name='merchroundstatus'), nullable=False,
                       default=MerchRoundStatus.ENTWURF, index=True)
    invoice_rappen = db.Column(db.Integer)
    cancel_reason = db.Column(db.String(500))
    created_by_id = db.Column(db.Integer, db.ForeignKey('members.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    opened_at = db.Column(db.DateTime)
    closed_at = db.Column(db.DateTime)
    ordered_at = db.Column(db.DateTime)
    priced_at = db.Column(db.DateTime)
    receipt_done_at = db.Column(db.DateTime)
    delivered_at = db.Column(db.DateTime)
    cancelled_at = db.Column(db.DateTime)

    created_by = db.relationship('Member', foreign_keys=[created_by_id])
    items = db.relationship('MerchRoundItem', backref='round', cascade='all, delete-orphan',
                            order_by='MerchRoundItem.id')
    orders = db.relationship('MerchRoundOrder', backref='round', cascade='all, delete-orphan',
                             order_by='MerchRoundOrder.id')

    def __repr__(self):
        return f'<MerchRound {self.id}: {self.title} {self.status.value}>'


class MerchRoundItem(db.Model):
    """Bestellbare Ausfuehrung einer Runde mit vorlaeufigem und effektivem Preis."""
    __tablename__ = 'merch_round_items'
    __table_args__ = (db.UniqueConstraint('round_id', 'variant_id', name='uq_merch_round_items_round_variant'),)

    id = db.Column(db.Integer, primary_key=True)
    round_id = db.Column(db.Integer, db.ForeignKey('merch_rounds.id', ondelete='CASCADE'), nullable=False, index=True)
    variant_id = db.Column(db.Integer, db.ForeignKey('merch_variants.id', ondelete='RESTRICT'), nullable=False, index=True)
    article_name = db.Column(db.String(200), nullable=False)
    color = db.Column(db.String(50), nullable=False)
    size = db.Column(db.String(20), nullable=False)
    provisional_price_rappen = db.Column(db.Integer, nullable=False)
    final_price_rappen = db.Column(db.Integer)

    variant = db.relationship('MerchVariant')

    @property
    def variant_label(self):
        return f'{self.color} · {self.size}'

    @property
    def label(self):
        return f'{self.article_name} {self.color} · {self.size}'

    @property
    def price_rappen(self):
        """Effektiver Preis, solange keiner festgelegt ist der vorlaeufige."""
        return self.final_price_rappen if self.final_price_rappen is not None else self.provisional_price_rappen


class MerchRoundOrder(db.Model):
    """Bestellung eines Mitglieds in einer Runde (hoechstens eine je Runde und Mitglied)."""
    __tablename__ = 'merch_round_orders'
    __table_args__ = (db.UniqueConstraint('round_id', 'member_id', name='uq_merch_round_orders_round_member'),)

    id = db.Column(db.Integer, primary_key=True)
    round_id = db.Column(db.Integer, db.ForeignKey('merch_rounds.id', ondelete='CASCADE'), nullable=False, index=True)
    member_id = db.Column(db.Integer, db.ForeignKey('members.id', ondelete='RESTRICT'), nullable=False, index=True)
    status = db.Column(db.Enum(MerchRoundOrderStatus, name='merchroundorderstatus'), nullable=False,
                       default=MerchRoundOrderStatus.EINGEREICHT, index=True)
    goods_rappen = db.Column(db.Integer, nullable=False, default=0)
    subsidy_rappen = db.Column(db.Integer, nullable=False, default=0)
    due_rappen = db.Column(db.Integer, nullable=False, default=0)
    submitted_at = db.Column(db.DateTime)
    cancelled_at = db.Column(db.DateTime)
    handed_over_at = db.Column(db.DateTime)
    handed_over_by_id = db.Column(db.Integer, db.ForeignKey('members.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    member = db.relationship('Member', foreign_keys=[member_id])
    handed_over_by = db.relationship('Member', foreign_keys=[handed_over_by_id])
    items = db.relationship('MerchRoundOrderItem', backref='order', cascade='all, delete-orphan',
                            order_by='MerchRoundOrderItem.id')
    changes = db.relationship('MerchRoundOrderChange', backref='order', order_by='MerchRoundOrderChange.id')

    @property
    def is_active(self):
        return self.status != MerchRoundOrderStatus.STORNIERT

    @property
    def item_count(self):
        return sum(item.quantity for item in self.items)


class MerchRoundOrderItem(db.Model):
    __tablename__ = 'merch_round_order_items'
    __table_args__ = (db.UniqueConstraint('order_id', 'round_item_id', name='uq_merch_round_order_items_order_item'),)

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('merch_round_orders.id', ondelete='CASCADE'), nullable=False, index=True)
    round_item_id = db.Column(db.Integer, db.ForeignKey('merch_round_items.id', ondelete='RESTRICT'), nullable=False, index=True)
    quantity = db.Column(db.Integer, nullable=False)
    submitted_price_rappen = db.Column(db.Integer, nullable=False)
    final_price_rappen = db.Column(db.Integer)
    missing_quantity = db.Column(db.Integer, nullable=False, default=0, server_default='0')

    round_item = db.relationship('MerchRoundItem')

    @property
    def price_rappen(self):
        return self.final_price_rappen if self.final_price_rappen is not None else self.submitted_price_rappen

    @property
    def total_rappen(self):
        return self.quantity * self.price_rappen


class MerchRoundOrderChange(db.Model):
    """Verlauf einer Rundenbestellung nach Rundenschluss (UX-6b): Storno, Ersatz, Fehlt,
    Nachlieferung, Ausfall. Ein Ersatz ist zuerst angeboten und wird vom Mitglied
    angenommen oder abgelehnt. Betraege vorher/nachher als Kopie (nachvollziehbar,
    auch wenn sich spaeter etwas aendert)."""
    __tablename__ = 'merch_round_order_changes'

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('merch_round_orders.id', ondelete='RESTRICT'), nullable=False, index=True)
    kind = db.Column(db.Enum(MerchOrderChangeKind, name='merchorderchangekind'), nullable=False)
    state = db.Column(db.Enum(MerchOrderChangeState, name='merchorderchangestate'), nullable=False, index=True)
    reason_kind = db.Column(db.String(30))
    reason = db.Column(db.String(500))
    message = db.Column(db.String(500))
    round_item_id = db.Column(db.Integer, db.ForeignKey('merch_round_items.id', ondelete='RESTRICT'), nullable=False)
    item_label = db.Column(db.String(300), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    replacement_variant_id = db.Column(db.Integer, db.ForeignKey('merch_variants.id', ondelete='RESTRICT'))
    replacement_label = db.Column(db.String(300))
    replacement_price_rappen = db.Column(db.Integer)
    goods_before_rappen = db.Column(db.Integer, nullable=False)
    goods_after_rappen = db.Column(db.Integer, nullable=False)
    due_before_rappen = db.Column(db.Integer, nullable=False)
    due_after_rappen = db.Column(db.Integer, nullable=False)
    paid_rappen = db.Column(db.Integer, nullable=False, default=0)
    created_by_id = db.Column(db.Integer, db.ForeignKey('members.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    decided_by_id = db.Column(db.Integer, db.ForeignKey('members.id', ondelete='SET NULL'), nullable=True)
    decided_at = db.Column(db.DateTime)

    round_item = db.relationship('MerchRoundItem')
    replacement_variant = db.relationship('MerchVariant')
    created_by = db.relationship('Member', foreign_keys=[created_by_id])
    decided_by = db.relationship('Member', foreign_keys=[decided_by_id])

    @property
    def is_open_offer(self):
        return self.kind == MerchOrderChangeKind.ERSATZ and self.state == MerchOrderChangeState.ANGEBOTEN

    @property
    def changes_money(self):
        return self.due_before_rappen != self.due_after_rappen
