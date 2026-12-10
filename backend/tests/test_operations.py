import pytest
from pydantic import ValidationError
from app.operations import Operation,build

@pytest.mark.parametrize('data',[{'action':'delete','table':'productos'}, {'action':'update','table':'productos','filters':[{'column':'precio','value':5}],'values':{'stock':0}}, {'action':'select','table':'auth.users'}, {'action':'select','table':'productos','filters':[{'column':'usuario_id','value':'x'}]}, {'action':'insert','table':'productos','values':{'nombre':'x','precio':-1,'stock':2}}, {'action':'insert','table':'ventas','values':{'cliente_id':1,'producto_id':2,'cantidad':0}}, {'action':'insert','table':'clientes','values':{'nombre':'x','usuario_id':'x'}}, {'action':'update','table':'ventas','filters':[{'column':'id','value':1}],'values':{'producto_id':3}}, {'action':'drop','table':'productos'}, {'action':'stock_add','table':'productos','filters':[{'column':'id','value':1}],'values':{'stock':0}}, {'action':'select','table':'productos','filters':[{'column':'precio','value':'NaN'}]}, {'action':'select','table':'productos','filters':[{'column':'stock','value':True}]}, {'action':'insert','table':'productos','values':{'nombre':'x','precio':10,'stock':2,'id':4}}])
def test_rejected(data):
    with pytest.raises(ValidationError): Operation.model_validate(data)

def test_select():
    sql,params=build(Operation(action='select',table='productos',filters=[{'column':'precio','operator':'lt','value':100}]))
    assert 'precio < %s::numeric' in sql and params==['100'] and 'LIMIT 100' in sql

def test_parameterized():
    text="x'); DROP TABLE productos; --"
    sql,params=build(Operation(action='insert',table='clientes',values={'nombre':text}))
    assert text not in sql and params==[text]

def test_contains_escaped():
    _,params=build(Operation(action='select',table='productos',filters=[{'column':'nombre','operator':'contains','value':'a%_b'}]))
    assert params==[r'%a\%\_b%']

@pytest.mark.parametrize('report',['ventas_por_cliente','producto_mas_vendido','producto_mas_vendido_mes'])
def test_report(report):
    sql,params=build(Operation(action='report',report=report)); assert 'JOIN' in sql and 'usuario_id' in sql and params==[]

def test_update():
    sql,args=build(Operation(action='update',table='productos',filters=[{'column':'id','value':4}],values={'precio':150})); assert 'WHERE id = %s' in sql and args==['150',4]

def test_delete():
    sql,args=build(Operation(action='delete',table='clientes',filters=[{'column':'id','value':4}])); assert sql.startswith('DELETE FROM') and args==[4]
