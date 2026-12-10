import json
from contextlib import contextmanager
from datetime import datetime, date
from decimal import Decimal
from uuid import uuid4
from .config import setting
from .operations import Operation, build, FIELDS

class NotFound(Exception): pass
class Conflict(Exception): pass

def safe_json(obj):
    return json.loads(json.dumps(obj,default=lambda x: str(x) if isinstance(x,(Decimal,date,datetime)) else str(x)))

@contextmanager
def transaction(uid):
    import psycopg
    from psycopg.rows import dict_row
    url=setting('DATABASE_URL')
    if not url: raise RuntimeError('Falta configurar DATABASE_URL.')
    with psycopg.connect(url, row_factory=dict_row,connect_timeout=8,prepare_threshold=None) as conn:
        with conn.cursor() as cur:
            cur.execute('SET LOCAL ROLE authenticated')
            cur.execute("SELECT set_config('request.jwt.claim.sub', %s, true), set_config('request.jwt.claims', %s, true)",(uid,json.dumps({'sub':uid,'role':'authenticated'})))
            cur.execute("SET LOCAL statement_timeout = '8s'")
            cur.execute("SET LOCAL lock_timeout = '4s'")
            yield cur

def record(cur,message,op,sql,status,result):
    cur.execute('INSERT INTO datachat.historial(instruccion,consulta_sql,tipo_operacion,estado,resultado) VALUES (%s,%s,%s,%s,%s::jsonb)',(message,sql,op,status,json.dumps(safe_json(result),ensure_ascii=False)))

def execute(cur,op):
    sql,params=build(op)
    cur.execute(sql,params)
    rows=safe_json(cur.fetchall())
    if op.action in {'update','delete','stock_add'} and not rows: raise NotFound('No se encontró un registro con ese ID en tu cuenta.')
    result={'kind':'result','sql':sql,'rows':rows,'count':len(rows),'action':op.action,'message':f'{len(rows)} registro(s) encontrado(s).' if op.action in {'select','report'} else f'Operación completada. {len(rows)} registro(s) afectado(s).'}
    if op.action=='select' and len(rows)==100: result['message']+=' Se muestran como máximo 100 registros.'
    return result

def submit(uid,message,op):
    with transaction(uid) as cur:
        if op.action=='clarify':
            result={'kind':'clarify','message':op.message}
            record(cur,message,op.action,None,'aclaracion',result)
            return result
        if op.action in {'select','report'}:
            result=execute(cur,op); record(cur,message,op.action,result['sql'],'ejecutado',result); return result
        sql,params=build(op)
        preview=[]
        if op.action!='insert':
            preview=execute(cur,Operation(action='select',table=op.table,filters=op.filters))['rows']
            if not preview: raise NotFound('No se encontró un registro con ese ID en tu cuenta.')
        cur.execute('DELETE FROM datachat.operaciones_pendientes WHERE expira <= now()')
        key=str(uuid4())
        cur.execute('INSERT INTO datachat.operaciones_pendientes(id,instruccion,operacion) VALUES (%s,%s,%s::jsonb)',(key,message,op.model_dump_json()))
        return {'kind':'confirm','id':key,'message':'Revisa los parámetros y confirma la operación. La solicitud vence en 5 minutos.','sql':sql,'parameters':safe_json(params),'rows':preview,'action':op.action}

def confirm(uid,key,accept):
    with transaction(uid) as cur:
        cur.execute('DELETE FROM datachat.operaciones_pendientes WHERE id=%s AND expira>now() RETURNING instruccion,operacion',(key,))
        row=cur.fetchone()
        if not row: raise NotFound('La operación ya fue procesada, venció o no existe.')
        op=Operation.model_validate(row['operacion']); message=row['instruccion']; sql,_=build(op)
        if not accept:
            result={'kind':'cancelled','message':'Operación cancelada. No se modificaron datos.'}
            record(cur,message,op.action,sql,'cancelado',result); return result
        # Savepoint: on constraint failure, keep the consumed confirmation and log error.
        cur.execute('SAVEPOINT mutation')
        try:
            result=execute(cur,op)
        except Exception as exc:
            cur.execute('ROLLBACK TO SAVEPOINT mutation')
            result={'kind':'error','message':database_message(exc)}
            record(cur,message,op.action,sql,'error',result); return result
        cur.execute('RELEASE SAVEPOINT mutation')
        record(cur,message,op.action,sql,'ejecutado',result)
        return result

def database_message(exc):
    if isinstance(exc,NotFound): return str(exc)
    code=getattr(exc,'sqlstate',None)
    if code=='23503': return 'La operación no respeta las relaciones entre productos, clientes y ventas.'
    if code in {'23514','22003','23502','22001'}: return 'Los valores no cumplen las restricciones de la base de datos.'
    if code=='P0001': return 'No se pudo registrar la venta: comprueba el stock y los registros relacionados.'
    if code in {'40001','40P01','55P03','57014'}: return 'La base de datos está ocupada. Intenta nuevamente.'
    return 'No se pudo completar la operación en la base de datos.'

def table(uid,name):
    if name not in FIELDS: raise NotFound('Tabla no disponible.')
    with transaction(uid) as cur: return execute(cur,Operation(action='select',table=name))

def history(uid):
    with transaction(uid) as cur:
        cur.execute('SELECT id,instruccion,consulta_sql,tipo_operacion,estado,resultado,fecha_hora FROM datachat.historial ORDER BY fecha_hora DESC,id DESC LIMIT 100')
        return safe_json(cur.fetchall())

def stats(uid):
    with transaction(uid) as cur:
        cur.execute('''SELECT (SELECT COUNT(*) FROM datachat.productos) AS productos,
          (SELECT COUNT(*) FROM datachat.clientes) AS clientes,
          (SELECT COUNT(*) FROM datachat.ventas) AS ventas,
          (SELECT COALESCE(SUM(total),0) FROM datachat.ventas) AS ingresos,
          (SELECT COUNT(*) FROM datachat.productos WHERE stock<=5) AS stock_bajo''')
        return safe_json(cur.fetchone())

def demo(uid):
    with transaction(uid) as cur:
        cur.execute('SELECT datachat.cargar_demo() AS created'); return cur.fetchone()['created']
