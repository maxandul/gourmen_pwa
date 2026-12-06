"""One evaluated basis across ranking, personal summary and progression, retaining leavers."""
from datetime import datetime
import pytest
from backend.extensions import db
from backend.models.event import Event, EventType
from backend.models.member import Member
from backend.models.participation import Participation
from backend.services.ggl_rules import GGLService
from tests.services.test_audit_failure_boundary import seed


@pytest.mark.parametrize('year',[2025,2026])
def test_departed_players_with_results_stay_in_all_views(app,seed,year):
    with app.app_context():
        player=Member(vorname='Departed',nachname='Result',email='departed@example.test',
                      passwort_hash='unused',is_active=False)
        empty=Member(vorname='Departed',nachname='Empty',email='empty@example.test',
                     passwort_hash='unused',is_active=False)
        db.session.add_all([player,empty]);db.session.flush()
        event=Event(organisator_id=seed[0],season=year,datum=datetime(year,3,1),
                    event_typ=EventType.MONATSESSEN,published=True,rechnungsbetrag_rappen=10000)
        db.session.add(event);db.session.flush()
        db.session.add(Participation(member_id=player.id,event_id=event.id,teilnahme=True,
            guess_bill_amount_rappen=10000,points=1,rank=1,diff_amount_rappen=0))
        db.session.commit()
        table={r['member_id']:r for r in GGLService.get_season_ranking(year)}
        assert player.id in table and empty.id not in table and seed[0] in table
        stats=GGLService.get_member_season_stats(player.id,year)
        assert stats['participation_count']==table[player.id]['participation_count']==1
        assert stats['total_points']==table[player.id]['total_points']==1
        race=GGLService.get_season_progression_data(year)
        assert race['progression_data'][player.id]['cumulative_points']==[1]
        assert not player.is_active


@pytest.mark.parametrize('invalid',['type','invoice','guess','points','difference','attendance'])
def test_partial_or_non_ggl_rows_do_not_pollute_any_result_view(app,seed,invalid):
    with app.app_context():
        event=db.session.get(Event,seed[1]);event.season=2026;event.rechnungsbetrag_rappen=10000
        event.published=True
        p=Participation.query.one();p.billbro_attendance=True;p.guess_bill_amount_rappen=10000
        p.points=1;p.diff_amount_rappen=0
        if invalid=='type':event.event_typ=EventType.VORSTANDSSITZUNG
        if invalid=='invoice':event.rechnungsbetrag_rappen=None
        if invalid=='guess':p.guess_bill_amount_rappen=0
        if invalid=='points':p.points=None
        if invalid=='difference':p.diff_amount_rappen=None
        if invalid=='attendance':p.billbro_attendance=False
        db.session.commit()
        before=(p.points,p.diff_amount_rappen,p.guess_bill_amount_rappen)
        row=GGLService.get_season_ranking(2026)[0]
        stats=GGLService.get_member_season_stats(seed[0],2026)
        assert row['participation_count']==stats['participation_count']==0
        assert row['total_points']==stats['total_points']==0
        assert not GGLService.get_season_progression_data(2026)['events']
        assert (p.points,p.diff_amount_rappen,p.guess_bill_amount_rappen)==before
        assert stats['total_events_in_season']==(0 if invalid=='type' else 1)
