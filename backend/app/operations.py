from typing import Literal, Any
from pydantic import BaseModel, ConfigDict, Field, model_validator
from decimal import Decimal, InvalidOperation
from datetime import date

FIELDS = {
    'productos': {'id':'int','nombre':'text','categoria':'text','precio':'money','stock':'int','fecha_registro':'date'},
    'clientes': {'id':'int','nombre':'text','correo':'text','telefono':'text','fecha_registro':'date'},
    'ventas': {'id':'int','cliente_id':'int','producto_id':'int','cantidad':'int','precio_unitario':'money','total':'money','fecha_venta':'date'},
}
WRITABLE = {'productos': {'nombre','categoria','precio','stock'}, 'clientes': {'nombre','correo','telefono'}, 'ventas': {'cliente_id','producto_id','cantidad'}}
REQUIRED = {'productos': {'nombre','precio','stock'}, 'clientes': {'nombre'}, 'ventas': {'cliente_id','producto_id','cantidad'}}
REPORTS = {'ventas_por_cliente','producto_mas_vendido','producto_mas_vendido_mes'}

def typed(table, column, value):
    kind = FIELDS[table][column]
    if value is None or isinstance(value, bool): raise ValueError('Valor no válido')
    if kind == 'text':
        if not isinstance(value,str) or not value.strip() or len(value)>200: raise ValueError('Texto inválido')
        return value.strip()
    if kind == 'int':
        if not isinstance(value,int) or value<0 or value>1_000_000_000: raise ValueError('Número entero inválido')
        if column in {'id','cliente_id','producto_id','cantidad'} and value==0: raise ValueError('Debe ser mayor que cero')
        return value
    if kind == 'date':
        if not isinstance(value,str): raise ValueError('Fecha inválida')
        return date.fromisoformat(value).isoformat()
    try:
        n=Decimal(str(value))
        if not n.is_finite() or n<0 or n>100_000_000 or n.as_tuple().exponent < -2: raise ValueError('Importe inválido')
        return str(n)
    except (InvalidOperation, TypeError): raise ValueError('Importe inválido') from None

class Filter(BaseModel):
    model_config=ConfigDict(extra='forbid')
    column: str
    operator: Literal['eq','lt','lte','gt','gte','contains']='eq'
    value: Any

class Operation(BaseModel):
    model_config=ConfigDict(extra='forbid')
    action: Literal['select','insert','update','delete','stock_add','report','clarify']
    table: Literal['productos','clientes','ventas'] | None = None
    filters: list[Filter]=Field(default_factory=list,max_length=4)
    values: dict[str,Any]=Field(default_factory=dict,max_length=6)
    report: Literal['ventas_por_cliente','producto_mas_vendido','producto_mas_vendido_mes'] | None=None
    message: str | None=Field(default=None,max_length=500)

    @model_validator(mode='after')
    def validate_operation(self):
        a,t=self.action,self.table
        if a=='clarify':
            if not self.message or t or self.values or self.filters or self.report: raise ValueError('Aclaración inválida')
            return self
        if a=='report':
            if self.report not in REPORTS or t or self.values or self.filters: raise ValueError('Reporte inválido')
            return self
        if not t or self.report: raise ValueError('Tabla requerida')
        for f in self.filters:
            if f.column not in FIELDS[t]: raise ValueError('Columna no autorizada')
            if f.operator=='contains' and FIELDS[t][f.column]!='text': raise ValueError('Filtro inválido')
            f.value=typed(t,f.column,f.value)
        if a=='select':
            if self.values: raise ValueError('Consulta con valores inesperados')
            return self
        if a=='insert':
            if self.filters or not REQUIRED[t] <= self.values.keys(): raise ValueError('Faltan campos obligatorios')
        else:
            if len(self.filters)!=1 or self.filters[0].column!='id' or self.filters[0].operator!='eq': raise ValueError('Para modificar o eliminar se requiere un ID exacto')
        if a=='delete':
            if self.values: raise ValueError('Eliminación inválida')
            return self
        if a=='stock_add':
            if t!='productos' or set(self.values)!={'stock'}: raise ValueError('Operación de stock inválida')
            self.values['stock']=typed(t,'stock',self.values['stock'])
            if self.values['stock']==0: raise ValueError('Cantidad debe ser positiva')
            return self
        allowed=WRITABLE[t] - ({'producto_id'} if a=='update' and t=='ventas' else set())
        if not self.values or not self.values.keys() <= allowed: raise ValueError('Campos no autorizados')
        self.values={k:typed(t,k,v) for k,v in self.values.items()}
        return self

def columns(table): return ', '.join(FIELDS[table])

def build(op: Operation):
    """SQL identifiers only from validated allowlists; all data via placeholders."""
    a,t=op.action,op.table
    if a=='report':
        if op.report=='ventas_por_cliente':
            return 'SELECT c.id, c.nombre, COUNT(v.id) AS ventas, COALESCE(SUM(v.total),0) AS total FROM datachat.clientes c LEFT JOIN datachat.ventas v ON v.cliente_id=c.id AND v.usuario_id=c.usuario_id GROUP BY c.id,c.nombre ORDER BY total DESC LIMIT 100', []
        condition=" WHERE v.fecha_venta >= date_trunc('month', CURRENT_DATE) AND v.fecha_venta < date_trunc('month', CURRENT_DATE) + interval '1 month'" if op.report=='producto_mas_vendido_mes' else ''
        return 'SELECT p.id,p.nombre,SUM(v.cantidad) AS unidades FROM datachat.ventas v JOIN datachat.productos p ON p.id=v.producto_id AND p.usuario_id=v.usuario_id'+condition+' GROUP BY p.id,p.nombre ORDER BY unidades DESC,p.id LIMIT 1', []
    if a=='select':
        clauses=[]; args=[]; operators={'eq':'=','lt':'<','lte':'<=','gt':'>','gte':'>=','contains':'ILIKE'}
        for f in op.filters:
            col=f.column+'::date' if FIELDS[t][f.column]=='date' else f.column
            cast='::numeric' if FIELDS[t][f.column]=='money' else ('::date' if FIELDS[t][f.column]=='date' else '')
            clauses.append(f'{col} {operators[f.operator]} %s{cast}')
            args.append('%'+f.value.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'%' if f.operator=='contains' else f.value)
        where=' WHERE '+' AND '.join(clauses) if clauses else ''
        return f'SELECT {columns(t)} FROM datachat.{t}{where} ORDER BY id LIMIT 100',args
    if a=='insert':
        keys=list(op.values); placeholders=['%s::numeric' if FIELDS[t][k]=='money' else '%s' for k in keys]
        return f'INSERT INTO datachat.{t} ({", ".join(keys)}) VALUES ({", ".join(placeholders)}) RETURNING {columns(t)}',list(op.values.values())
    rid=op.filters[0].value
    if a=='delete': return f'DELETE FROM datachat.{t} WHERE id = %s RETURNING {columns(t)}',[rid]
    if a=='stock_add': return f'UPDATE datachat.productos SET stock = stock + %s WHERE id = %s RETURNING {columns(t)}',[op.values['stock'],rid]
    if a=='update':
        sets=', '.join(k+' = %s'+('::numeric' if FIELDS[t][k]=='money' else '') for k in op.values)
        return f'UPDATE datachat.{t} SET {sets} WHERE id = %s RETURNING {columns(t)}',list(op.values.values())+[rid]
    raise ValueError('Operación no ejecutable')
