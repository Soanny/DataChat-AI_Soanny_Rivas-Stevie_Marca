import os
import pytest
from app import db
from app.operations import Operation

pytestmark=pytest.mark.skipif(not os.getenv('TEST_DATABASE_URL'),reason='Requiere PostgreSQL local de pruebas y scripts 000 + 001')
A='11111111-1111-4111-8111-111111111111'; B='22222222-2222-4222-8222-222222222222'

def test_integration(monkeypatch):
    monkeypatch.setenv('DATABASE_URL',os.environ['TEST_DATABASE_URL'])
    def submit(op,uid=A): return db.submit(uid,'prueba',Operation.model_validate(op))
    def mutate(op):
        pending=submit(op); assert pending['kind']=='confirm';return db.confirm(A,pending['id'],True)
    assert db.demo(A) is True and db.demo(A) is False
    assert db.table(B,'productos')['rows']==[]
    p=mutate({'action':'insert','table':'productos','values':{'nombre':'Prueba','precio':10,'stock':5}})['rows'][0]['id']
    c=mutate({'action':'insert','table':'clientes','values':{'nombre':'Persona ficticia'}})['rows'][0]['id']
    def filt(i): return [{'column':'id','value':i}]
    pending=submit({'action':'update','table':'productos','filters':filt(p),'values':{'precio':15}})
    with pytest.raises(db.NotFound): db.confirm(B,pending['id'],True)
    assert db.confirm(A,pending['id'],True)['kind']=='result'
    with pytest.raises(db.NotFound): db.confirm(A,pending['id'],True)
    pending=submit({'action':'delete','table':'productos','filters':filt(p)})
    assert db.confirm(A,pending['id'],False)['kind']=='cancelled'
    assert submit({'action':'select','table':'productos','filters':filt(p)})['rows'][0]['precio']=='15.00'
    sale=mutate({'action':'insert','table':'ventas','values':{'cliente_id':c,'producto_id':p,'cantidad':2}})['rows'][0]
    assert sale['total']=='30.00'
    assert submit({'action':'select','table':'productos','filters':filt(p)})['rows'][0]['stock']==3
    failed=mutate({'action':'insert','table':'ventas','values':{'cliente_id':c,'producto_id':p,'cantidad':999}});assert failed['kind']=='error'
    assert submit({'action':'select','table':'productos','filters':filt(p)})['rows'][0]['stock']==3
    assert mutate({'action':'update','table':'ventas','filters':filt(sale['id']),'values':{'cantidad':3}})['kind']=='result'
    assert submit({'action':'select','table':'productos','filters':filt(p)})['rows'][0]['stock']==2
    assert mutate({'action':'delete','table':'productos','filters':filt(p)})['kind']=='error'
    assert submit({'action':'report','report':'ventas_por_cliente'})['rows']
    assert mutate({'action':'delete','table':'ventas','filters':filt(sale['id'])})['kind']=='result'
    assert submit({'action':'select','table':'productos','filters':filt(p)})['rows'][0]['stock']==5
    assert mutate({'action':'delete','table':'productos','filters':filt(p)})['kind']=='result'
    assert db.history(A) and db.history(B)==[]
