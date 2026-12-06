"""A-018b: real bound profile/event errors, custom IDs and server-only gates."""
import pytest
from backend.extensions import db
from backend.models.event import Event
from backend.models.member import Member
from tests.routes.test_field_errors import linked,Nodes
from tests.routes.test_booking_values import setup
from tests.routes.test_event_location_edit import location_case,form_data
from tests.services.test_audit_failure_boundary import seed

@pytest.mark.parametrize('surface',['create','edit'])
@pytest.mark.parametrize('field,bad',[('event_typ','INVALID'),('audience','invalid'),('datum','not-a-date')])
def test_event_errors_link_custom_ids_and_leave_original_unchanged(app,client,location_case,surface,field,bad):
    with app.app_context():
        event=db.session.get(Event,location_case[1]);before=(event.datum,event.event_typ,event.audience,Event.query.count())
    data=form_data(client,location_case,**{field:bad})
    path='/admin/events/new' if surface=='create' else f'/events/{location_case[1]}/edit'
    response=client.post(path,data=data);assert response.status_code==200
    control,nodes=linked(response.text,field)
    expected={'event_typ':'event-typ-select','audience':'event-audience-select','datum':'datum'}[field]
    assert control['id']==expected
    assert any(tag=='label' and a.get('for')==expected for tag,a in nodes)
    with app.app_context():
        event=db.session.get(Event,location_case[1]);assert (event.datum,event.event_typ,event.audience,Event.query.count())==before

@pytest.mark.parametrize('surface',['create','edit'])
def test_hidden_place_error_names_visible_restaurant_correction_and_keeps_payload(app,client,location_case,surface):
    data=form_data(client,location_case,place_lat='not-a-number')
    path='/admin/events/new' if surface=='create' else f'/events/{location_case[1]}/edit'
    response=client.post(path,data=data);assert response.status_code==200
    nodes=Nodes(response.text).nodes
    restaurant=next(a for tag,a in nodes if tag=='input' and a.get('name')=='restaurant')
    assert restaurant['aria-invalid']=='true' and restaurant['value']==data['restaurant']
    refs=restaurant['aria-describedby'].split()
    assert {'event-restaurant-help','event-location-errors'}<=set(refs)
    for ref in refs:assert len([a for tag,a in nodes if a.get('id')==ref])==1
    assert any(a.get('id')=='event-location-errors' and a.get('role')=='alert' for tag,a in nodes)
    assert next(a for tag,a in nodes if tag=='input' and a.get('name')=='place_lat')['value']=='not-a-number'


def test_profile_errors_keep_prefix_and_bound_form_selected_over_stale_query(app,client,setup):
    response=client.post('/member/profile?tab=sensitive',data={
        'profile-active_tab':'profile','profile-vorname':'Retained name','profile-nachname':'Retained surname',
        'profile-email':'booker@example.com','profile-koerpergroesse':'bad'})
    assert response.status_code==200
    control,nodes=linked(response.text,'profile-koerpergroesse')
    assert control['id']=='profile-koerpergroesse' and control['value']=='bad'
    assert next(a for tag,a in nodes if a.get('name')=='profile-vorname')['value']=='Retained name'
    panel=next(a for tag,a in nodes if a.get('id')=='tabs-profile-panel-profile')
    assert 'hidden' not in panel
    assert next(a for tag,a in nodes if a.get('name')=='profile-active_tab')['value']=='profile'
    assert not any(a.get('name')=='sensitive-pass_nummer' for tag,a in nodes)
    with app.app_context():assert db.session.get(Member,setup[0]).vorname=='Synthetic'

@pytest.mark.parametrize('step_up',[False,True])
def test_sensitive_errors_keep_own_prefix_and_step_up_gate(app,client,setup,step_up,monkeypatch):
    import time
    from tests.conftest import auth_id
    from backend.routes.member import SensitiveDataForm
    # These optional sensitive fields are free text. Exercise the existing error
    # rendering branch without inventing a production date validator or encryption key.
    original=SensitiveDataForm.validate_on_submit
    def rejected(form):
        assert step_up, 'Step-up must precede any form validation'
        original(form)
        form.pass_ausgestellt.errors=['Synthetic validation error']
        return False
    monkeypatch.setattr(SensitiveDataForm,'validate_on_submit',rejected)
    if step_up:
        with client.session_transaction() as session:
            session['sensitive_access_until']=int(time.time())+600
            session['sensitive_access_member_id']=auth_id(client,setup[0])
    response=client.post('/member/profile?tab=profile',data={
        'sensitive-active_tab':'sensitive','sensitive-pass_ausgestellt':'not-a-date',
        'sensitive-pass_nummer':'Synthetic-pass'})
    if not step_up:
        assert response.status_code==302 and '/auth/step-up' in response.location
        return
    assert response.status_code==200
    control,nodes=linked(response.text,'sensitive-pass_ausgestellt')
    assert control['id']=='sensitive-pass_ausgestellt' and control['value']=='not-a-date'
    assert next(a for tag,a in nodes if a.get('name')=='sensitive-pass_nummer')['value']=='Synthetic-pass'
    assert next(a for tag,a in nodes if a.get('name')=='sensitive-active_tab')['value']=='sensitive'
    panel=next(a for tag,a in nodes if a.get('id')=='tabs-profile-panel-sensitive')
    assert 'hidden' not in panel
