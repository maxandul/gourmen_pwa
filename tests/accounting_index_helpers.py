"""Compare read-only index projection with authoritative full claims/models."""
from backend.extensions import db
from backend.models.accounting import MemberClaim, BankStatementImport
from backend.services.accounting import AccountingService
from backend.services.accounting_index import AccountingIndexService


def assert_index_claim_balances_match():
    expected=AccountingService.get_claims_overview()
    totals={group['member'].id:(group['open_rappen'],group['paid_rappen']) for group in expected}
    expected_ids=[claim.id for group in expected for claim in group['claims']]
    found=[]
    first=AccountingIndexService.claims(None)
    for number in range(1,first.pages+1):
        page=first if number==1 else AccountingIndexService.claims(number)
        assert sum(len(group['claims']) for group in page.items)<=25
        for group in page.items:
            assert (group['open_rappen'],group['paid_rappen'])==totals[group['member'].id]
            for row in group['claims']:
                original=db.session.get(MemberClaim,row.id)
                assert (row.net_paid_rappen,row.open_rappen,row.is_open,row.status_display)==(
                    original.net_paid_rappen,original.open_rappen,original.is_open,original.status_display)
                found.append(row.id)
    assert found==expected_ids

    # Real finance fixtures include active/reversed allocations and booked/pending rows.
    imports=AccountingIndexService.imports(None)
    for number in range(1,imports.pages+1):
        page=imports if number==1 else AccountingIndexService.imports(number)
        for row in page.items:
            original=db.session.get(BankStatementImport,row.id)
            assert (row.pending_count,row.booked_count,row.can_delete)==(
                original.pending_count,original.booked_count,original.can_delete)
