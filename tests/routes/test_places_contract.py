"""A-108: bounded synthetic provider calls through real authenticated JSON routes."""
from unittest.mock import Mock
import logging
import requests
import pytest
from backend.services.places import PlacesService, PlacesUnavailable
from tests.services.test_audit_failure_boundary import seed
from tests.services.test_merch_rounds import login


@pytest.mark.parametrize('kind', ['autocomplete','details'])
@pytest.mark.parametrize('outcome,expected', [('ok',200),('empty',200),('connect_timeout',504),
    ('read_timeout',504),('http_error',503),('connection_error',503),('json_error',503),
    ('provider_error',503),('bad_payload',503)])
def test_routes_distinguish_empty_provider_failures_and_timeouts(app,client,seed,monkeypatch,caplog,kind,outcome,expected):
    marker='synthetic-private-places-marker'
    login(client,seed[0])
    app.config['GOOGLE_MAPS_API_KEY']=marker
    payload={'status':'OK','predictions':[{'place_id':'synthetic','description':'Cafe'}],
             'result':{'name':'Cafe','place_id':'synthetic'}}
    response=Mock(status_code=200)
    response.json.return_value=payload
    get=Mock(return_value=response)
    if outcome=='empty':
        response.json.return_value={'status':'ZERO_RESULTS'}
        if kind=='details':expected=404
    elif outcome in ['connect_timeout','read_timeout','connection_error']:
        get.side_effect={'connect_timeout':requests.ConnectTimeout,'read_timeout':requests.ReadTimeout,
                         'connection_error':requests.ConnectionError}[outcome](marker)
    elif outcome=='http_error':response.raise_for_status.side_effect=requests.HTTPError(marker)
    elif outcome=='json_error':response.json.side_effect=ValueError(marker)
    elif outcome=='provider_error':response.json.return_value={'status':'REQUEST_DENIED','error_message':marker}
    elif outcome=='bad_payload':response.json.return_value={'status':'OK','predictions':{},'result':None}
    monkeypatch.setattr('backend.services.places.requests.get',get)
    key='query' if kind=='autocomplete' else 'place_id'
    with caplog.at_level(logging.INFO):
        result=client.get('/events/places/'+kind,query_string={key:marker,'session_token':marker})
    assert result.status_code==expected and result.is_json
    if expected in [503,504]:
        assert result.json=={'error':'places_timeout' if expected==504 else 'places_unavailable'}
    elif outcome=='empty' and kind=='autocomplete':assert result.json==[]
    elif outcome=='ok':assert result.json==payload['predictions' if kind=='autocomplete' else 'result']
    assert get.call_args.kwargs['timeout']==(3.05,8)
    assert get.call_args.kwargs['params']['key']==marker
    assert get.call_args.kwargs['params']['sessiontoken']==marker
    assert marker not in result.text and marker not in caplog.text
    assert marker not in '\n'.join(str(record.__dict__) for record in caplog.records)


@pytest.mark.parametrize('kind', ['autocomplete','details'])
def test_missing_input_never_calls_provider_and_anonymous_remains_blocked(app,client,seed,monkeypatch,kind):
    get=Mock(side_effect=AssertionError('No request without input'))
    monkeypatch.setattr('backend.services.places.requests.get',get)
    assert client.get('/events/places/'+kind).status_code==302
    login(client,seed[0])
    result=client.get('/events/places/'+kind)
    assert result.status_code==(200 if kind=='autocomplete' else 400)
    get.assert_not_called()


@pytest.mark.parametrize('method,empty', [('autocomplete',[]),('get_place_details',None)])
def test_legacy_return_contract_and_explicit_failure_api(app,monkeypatch,method,empty):
    app.config['GOOGLE_MAPS_API_KEY']='synthetic'
    monkeypatch.setattr('backend.services.places.requests.get',Mock(side_effect=requests.ReadTimeout('synthetic')))
    with app.app_context():
        assert getattr(PlacesService,method)('synthetic')==empty
        with pytest.raises(PlacesUnavailable,match='places_timeout'):
            getattr(PlacesService,method)('synthetic',raise_on_error=True)
