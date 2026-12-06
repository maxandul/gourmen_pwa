"""Bounded read-only lists for the accounting widget; full service APIs stay intact."""
from dataclasses import dataclass
from types import SimpleNamespace
from sqlalchemy.orm import joinedload
from backend.extensions import db
from backend.models.accounting import (Account, Booking, BookingDirection, Receipt, RevisionComment,
    MemberClaim, ClaimStatus, BankStatementImport, BankTransaction, BankTransactionStatus)
from backend.models.member import Member
from backend.models.bank_payment_allocation import BankPaymentAllocation
from backend.models.claim_refund_payment import ClaimRefundPayment
from backend.models.merch_v2 import MerchFinanceAllocation, MerchOrderV2
from backend.services.accounting import AccountingService


@dataclass
class IndexPage:
    items: list
    total: int
    page: int
    per_page: int = 25

    @property
    def pages(self): return max(1, (self.total + self.per_page - 1) // self.per_page)
    @property
    def has_prev(self): return self.page > 1
    @property
    def has_next(self): return self.page < self.pages
    @property
    def prev_num(self): return self.page - 1
    @property
    def next_num(self): return self.page + 1


@dataclass
class ClaimListItem:
    """Use original amount properties against batch refunds, never mutate ORM state."""
    claim: object
    refunded_rappen: int

    def __getattr__(self, name): return getattr(self.claim, name)
    net_paid_rappen = MemberClaim.net_paid_rappen
    open_rappen = MemberClaim.open_rappen
    is_open = MemberClaim.is_open
    status_display = MemberClaim.status_display


@dataclass
class ImportListItem:
    statement: BankStatementImport
    pending_count: int
    booked_count: int
    can_delete: bool

    def __getattr__(self, name): return getattr(self.statement, name)


class AccountingIndexService:
    @staticmethod
    def number(raw, total):
        try: number = int(raw)
        except (TypeError, ValueError): number = 1
        return min(max(1, number), max(1, (total + 24) // 25))

    @classmethod
    def page(cls, query, raw):
        total = query.order_by(None).count()
        number = cls.number(raw, total)
        return IndexPage(query.offset((number-1)*25).limit(25).all(), total, number)

    @classmethod
    def journal(cls, fy, raw, account_id=None, direction=None):
        query = Booking.query.filter_by(fiscal_year_id=fy, reversal_id=None)
        if account_id: query = query.filter_by(account_id=account_id)
        if direction: query = query.filter_by(direction=BookingDirection(direction))
        page = cls.page(query.options(joinedload(Booking.account))
            .order_by(Booking.booking_date.desc(), Booking.id.desc()), raw)
        ids = [row.id for row in page.items]
        page.receipt_booking_ids = {row[0] for row in db.session.query(Receipt.booking_id).filter(
            Receipt.booking_id.in_(ids)).distinct()} if ids else set()
        return page

    @classmethod
    def receipts(cls, raw, booked=None, event_id=None):
        query = Receipt.query
        if booked is True: query = query.filter(Receipt.booking_id.isnot(None))
        elif booked is False: query = query.filter(Receipt.booking_id.is_(None))
        if event_id: query = query.filter_by(suggested_event_id=event_id)
        return cls.page(query.options(joinedload(Receipt.uploader), joinedload(Receipt.suggested_account),
            joinedload(Receipt.suggested_event)).order_by(Receipt.uploaded_at.desc(), Receipt.id.desc()), raw)

    @classmethod
    def comments(cls, fy, raw):
        query = RevisionComment.query.outerjoin(Booking, RevisionComment.booking_id == Booking.id).filter(
            db.or_(RevisionComment.fiscal_year_id == fy, Booking.fiscal_year_id == fy))
        return cls.page(query.options(joinedload(RevisionComment.author), joinedload(RevisionComment.booking),
            joinedload(RevisionComment.revision)).order_by(RevisionComment.created_at.desc(), RevisionComment.id.desc()), raw)

    @classmethod
    def contributions(cls, fy, raw):
        query = Booking.query.join(Account).filter(Booking.fiscal_year_id == fy, Booking.reversal_id.is_(None),
            Booking.direction == BookingDirection.IN, Account.code.in_(AccountingService.MEMBER_CONTRIBUTION_CODES))
        return cls.page(query.options(joinedload(Booking.member)).order_by(Booking.booking_date, Booking.id), raw)

    @classmethod
    def imports(cls, raw):
        page = cls.page(BankStatementImport.query.options(joinedload(BankStatementImport.importer))
            .order_by(BankStatementImport.imported_at.desc(), BankStatementImport.id.desc()), raw)
        ids = [row.id for row in page.items]
        counts = {}
        linked = set()
        if ids:
            for iid, status, count in db.session.query(BankTransaction.import_id, BankTransaction.status, db.func.count(BankTransaction.id)).filter(
                    BankTransaction.import_id.in_(ids)).group_by(BankTransaction.import_id, BankTransaction.status):
                counts[(iid, status)] = count
            linked = {row[0] for row in db.session.query(BankTransaction.import_id).join(BankPaymentAllocation,
                BankPaymentAllocation.bank_transaction_id == BankTransaction.id).filter(BankTransaction.import_id.in_(ids)).distinct()}
        page.items = [ImportListItem(row, counts.get((row.id, BankTransactionStatus.PENDING), 0),
            counts.get((row.id, BankTransactionStatus.BOOKED), 0),
            not counts.get((row.id, BankTransactionStatus.BOOKED), 0) and row.id not in linked) for row in page.items]
        return page

    @staticmethod
    def club_claims():
        return MemberClaim.query.filter(MemberClaim.is_current, MemberClaim.creditor_member_id.is_(None))

    @classmethod
    def claims(cls, raw):
        query = cls.club_claims()
        claim_ids = db.select(MemberClaim.id).where(MemberClaim.is_current, MemberClaim.creditor_member_id.is_(None))
        refunds = {}
        for model, extra in [(ClaimRefundPayment, None), (MerchFinanceAllocation, 'member_refund')]:
            q = db.session.query(model.claim_id, db.func.sum(BankPaymentAllocation.amount_rappen)).join(
                BankPaymentAllocation, BankPaymentAllocation.id == model.allocation_id).filter(
                model.claim_id.in_(claim_ids), BankPaymentAllocation.reversal_id.is_(None))
            if extra: q = q.filter(model.kind == extra)
            refunds[model] = dict(q.group_by(model.claim_id).all())
        def returned(row):
            return refunds[ClaimRefundPayment].get(row.id, 0) + (
                refunds[MerchFinanceAllocation].get(row.id, 0) if row.merch_v2_order_id else 0)
        rows = query.join(Member, Member.id == MemberClaim.member_id).with_entities(
            MemberClaim.id, MemberClaim.member_id, MemberClaim.expected_rappen, MemberClaim.paid_rappen,
            MemberClaim.settlement_credit_rappen, MemberClaim.status, MemberClaim.merch_v2_order_id,
            Member.nachname).order_by(MemberClaim.created_at, MemberClaim.id).all()
        groups = {}
        for row in rows:
            values = SimpleNamespace(**row._mapping, is_current=True)
            item = ClaimListItem(values, returned(row))
            entry = groups.setdefault(row.member_id, dict(open_rappen=0, paid_rappen=0, claims=[], name=row.nachname))
            if item.is_open: entry['open_rappen'] += item.open_rappen
            if item.status != ClaimStatus.ERLASSEN: entry['paid_rappen'] += min(item.net_paid_rappen, item.expected_rappen)
            entry['claims'].append(row.id)
        ordered = sorted(groups.items(), key=lambda pair: (-pair[1]['open_rappen'], pair[1]['name']))
        ids = [cid for _, group in ordered for cid in group['claims']]
        page = IndexPage([], len(ids), cls.number(raw, len(ids)))
        selected = ids[(page.page-1)*25:page.page*25]
        if not selected: return page
        details = {c.id: c for c in query.filter(MemberClaim.id.in_(selected)).options(
            joinedload(MemberClaim.member), joinedload(MemberClaim.event), joinedload(MemberClaim.fiscal_year),
            joinedload(MemberClaim.merch_v2_order).joinedload(MerchOrderV2.round)).all()}
        visible = {}
        for cid in selected:
            claim = details[cid]
            entry = visible.setdefault(claim.member_id, dict(member=claim.member,
                open_rappen=groups[claim.member_id]['open_rappen'], paid_rappen=groups[claim.member_id]['paid_rappen'], claims=[]))
            entry['claims'].append(ClaimListItem(claim, returned(claim)))
        page.items = list(visible.values())
        return page
