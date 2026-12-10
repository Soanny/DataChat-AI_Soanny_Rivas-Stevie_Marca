from fastapi.testclient import TestClient
from app import main
from app.operations import Operation
import httpx
import pytest

client=TestClient(main.app)
UID='11111111-1111-4111-8111-111111111111'
@pytest.fixture(autouse=True)
def clear():
    main.app.dependency_overrides.clear(); main.buckets.clear()
    yield
    main.app.dependency_overrides.clear(); main.buckets.clear()

def test_health(): assert client.get('/api/health').json()['status']=='ok'
def test_guest_access():
    me=client.get('/api/me').json()
    assert me['guest'] is True and me['id']==main.DEMO_USER_ID and 'rate_key' not in me

def test_guest_uses_demo_account(monkeypatch):
    seen=[]
    monkeypatch.setattr(main.db,'table',lambda uid,name: seen.append(uid) or {'rows':[]})
    assert client.get('/api/tables/productos').status_code==200 and seen==[main.DEMO_USER_ID]

def test_guest_cannot_reload_demo(): assert client.post('/api/demo',json={}).status_code==403

def test_invalid_token(monkeypatch):
    async def fake(*args,**kw): return httpx.Response(401)
    monkeypatch.setattr(main,'auth_request',fake)
    assert client.get('/api/me',headers={'Authorization':'Bearer invalid'}).status_code==401

def test_login(monkeypatch):
    async def fake(method,path,body=None,token=None):
        assert path=='token?grant_type=password' and body['email']=='a@example.test'
        return httpx.Response(200,json={'access_token':'test-token','expires_in':3600,'refresh_token':'secret'})
    monkeypatch.setattr(main,'auth_request',fake)
    result=client.post('/api/auth/login',json={'email':'a@example.test','password':'pass12345'})
    assert result.json()=={'access_token':'test-token','expires_in':3600}

def test_registration(monkeypatch):
    async def fake(method,path,body=None,token=None):
        assert path=='signup' and body['data']['name']=='Prueba'
        return httpx.Response(200,json={})
    monkeypatch.setattr(main,'auth_request',fake)
    assert client.post('/api/auth/register',json={'name':'Prueba','email':'a@example.test','password':'pass12345'}).status_code==200

def test_chat_dispatch(monkeypatch):
    main.app.dependency_overrides[main.user]=lambda:{'id':UID,'rate_key':UID,'guest':False}
    async def fake(msg): return Operation(action='select',table='productos')
    def execute(uid,msg,op):
        assert uid==UID and op.table=='productos';return {'kind':'result','rows':[{'id':1}]}
    monkeypatch.setattr(main,'interpret',fake);monkeypatch.setattr(main.db,'submit',execute)
    assert client.post('/api/chat',json={'message':'Muéstrame productos'}).json()['rows']==[{'id':1}]

def test_confirm_dispatch(monkeypatch):
    main.app.dependency_overrides[main.user]=lambda:{'id':UID,'rate_key':UID,'guest':False}
    def fake(uid,key,accept):
        assert uid==UID and key==UID and not accept;return {'kind':'cancelled'}
    monkeypatch.setattr(main.db,'confirm',fake)
    assert client.post('/api/confirm',json={'id':UID,'accept':False}).json()['kind']=='cancelled'

def test_rate_limit():
    main.limit('test',1)
    with pytest.raises(main.HTTPException) as e: main.limit('test',1)
    assert e.value.status_code==429


def test_registration_rejects_blank_name():
    result=client.post('/api/auth/register',json={'name':'  ','email':'a@example.test','password':'pass12345'})
    assert result.status_code==422


def test_email_normalization(monkeypatch):
    async def fake(method,path,body=None,token=None):
        assert body['email']=='a@example.test'
        assert body['password']==' pass12345 '
        return httpx.Response(200,json={'access_token':'test-token'})
    monkeypatch.setattr(main,'auth_request',fake)
    result=client.post('/api/auth/login',json={'email':' A@EXAMPLE.TEST ','password':' pass12345 '})
    assert result.status_code==200


def test_interpreter_unavailable(monkeypatch):
    main.app.dependency_overrides[main.user]=lambda:{'id':UID,'rate_key':UID,'guest':False}
    async def fail(message):
        raise RuntimeError('private-provider-details')
    monkeypatch.setattr(main,'interpret',fail)
    response=client.post('/api/chat',json={'message':'Mostrar productos'})
    assert response.status_code==503
    assert 'private-provider-details' not in response.text


def test_no_database_details_exposed(monkeypatch):
    main.app.dependency_overrides[main.user]=lambda:{'id':UID,'rate_key':UID,'guest':False}
    def fail(*args):
        raise RuntimeError('postgresql://private-secret@provider/database')
    monkeypatch.setattr(main.db,'table',fail)
    response=client.get('/api/tables/productos')
    assert response.status_code==503
    assert 'private-secret' not in response.text
