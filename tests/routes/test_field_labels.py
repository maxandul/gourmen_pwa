"""A-017: actual server-rendered controls have unique visible label targets."""
from html.parser import HTMLParser
import pytest
from tests.routes.test_merch_read_only import catalogue
from tests.services.test_audit_failure_boundary import seed
from tests.services.test_merch_rounds import login

class Fields(HTMLParser):
    def __init__(self,text):
        super().__init__();self.nodes=[];self.feed(text)
    def handle_starttag(self,tag,attrs):self.nodes.append((tag,dict(attrs)))

def assert_labels(text,names):
    nodes=Fields(text).nodes
    for name in names:
        controls=[a for tag,a in nodes if tag in ('select','input') and a.get('name')==name]
        assert controls,name
        for control in controls:
            cid=control.get('id');assert cid,name
            assert len([a for tag,a in nodes if a.get('id')==cid])==1
            assert len([a for tag,a in nodes if tag=='label' and a.get('for')==cid])==1

@pytest.mark.parametrize('method',['get','post'])
@pytest.mark.parametrize('kind',['create','edit'])
def test_event_select_labels_use_actual_custom_ids_on_get_and_invalid_submit(app,client,seed,kind,method):
    login(client,seed[0]);path='/admin/events/new' if kind=='create' else f'/events/{seed[1]}/edit'
    response=getattr(client,method)(path,**({'data':{'event_typ':'MONATSESSEN','audience':'all','datum':'not-a-date'}} if method=='post' else {}))
    assert response.status_code==200
    assert_labels(response.text,['event_typ','audience'])

@pytest.mark.parametrize('path',['/member/merch','/member/merch/order','/member/merch/order/{order}/edit'])
def test_active_merch_entries_label_color_size_quantity(app,client,catalogue,path):
    response=client.get(path.format(order=catalogue[3]));assert response.status_code==200
    assert_labels(response.text,[f'{key}_{catalogue[0]}[]' for key in ('color','size','quantity')])
