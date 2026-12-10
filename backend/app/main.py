from pathlib import Path
from collections import defaultdict, deque
from threading import Lock
from time import monotonic
from uuid import UUID
import httpx
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, ConfigDict, field_validator
from .config import setting
from . import db
from .interpret import interpret

app=FastAPI(title='DataChat AI',version='1.0.0',docs_url=None,redoc_url=None,openapi_url=None)
bearer=HTTPBearer(auto_error=False)
buckets=defaultdict(deque); mutex=Lock()

def limit(key,maximum,seconds=60):
    now=monotonic()
    with mutex:
        if len(buckets)>5000:
            for k in list(buckets):
                if not buckets[k] or now-buckets[k][-1]>120: del buckets[k]
        if key not in buckets and len(buckets)>=5000: raise HTTPException(429,'Servicio ocupado. Intenta nuevamente.')
        q=buckets[key]
        while q and now-q[0]>=seconds: q.popleft()
        if len(q)>=maximum: raise HTTPException(429,'Demasiadas solicitudes. Intenta en un minuto.')
        q.append(now)

async def auth_request(method,path,body=None,token=None):
    url=setting('SUPABASE_URL'); key=setting('SUPABASE_ANON_KEY')
    if not url or not key: raise HTTPException(503,'Falta configurar Supabase.')
    headers={'apikey':key,'Content-Type':'application/json'}
    if token: headers['Authorization']='Bearer '+token
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            return await client.request(method,url.rstrip('/')+'/auth/v1/'+path,headers=headers,json=body)
    except httpx.HTTPError: raise HTTPException(503,'El servicio de autenticación no está disponible.') from None

DEMO_USER_ID=setting('DEMO_USER_ID','00000000-0000-4000-8000-00000000da7a')

def guest_user(): return {'id':DEMO_USER_ID,'email':'','name':'Invitado','guest':True}

async def user(request: Request, credentials: HTTPAuthorizationCredentials | None=Depends(bearer)):
    if not credentials:
        current=guest_user(); current['rate_key']='ip:'+str(request.client.host if request.client else 'unknown'); return current
    result=await auth_request('GET','user',token=credentials.credentials)
    if result.status_code>=500: raise HTTPException(503,'Autenticación no disponible.')
    if result.status_code!=200: raise HTTPException(401,'Tu sesión expiró. Inicia sesión nuevamente.')
    try:
        data=result.json(); uid=str(UUID(data['id']))
    except (KeyError,ValueError,TypeError): raise HTTPException(401,'Sesión inválida.') from None
    return {'id':uid,'email':data.get('email',''),'name':(data.get('user_metadata') or {}).get('name','Usuario'),'guest':False,'rate_key':uid}

class Credentials(BaseModel):
    model_config=ConfigDict(extra='forbid')
    email: str=Field(min_length=3,max_length=254,pattern=r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
    password: str=Field(min_length=8,max_length=128)
    @field_validator('email', mode='before')
    @classmethod
    def normalize_email(cls, value):
        return value.strip().lower() if isinstance(value,str) else value
class Registration(Credentials):
    name: str=Field(min_length=2,max_length=100)
    @field_validator('name', mode='before')
    @classmethod
    def normalize_name(cls, value):
        return value.strip() if isinstance(value,str) else value
class Message(BaseModel):
    message: str=Field(min_length=1,max_length=1000)
class Decision(BaseModel):
    id: UUID
    accept: bool

@app.get('/api/health')
def health(): return {'status':'ok','version':setting('RENDER_GIT_COMMIT','local')}

@app.post('/api/auth/register')
async def register(body:Registration,request:Request):
    limit('auth:'+str(request.client.host if request.client else 'unknown'),12)
    res=await auth_request('POST','signup',{'email':body.email.lower(),'password':body.password,'data':{'name':body.name.strip()}})
    if res.status_code==429: raise HTTPException(429,'Espera antes de volver a intentarlo.')
    if res.status_code>=500: raise HTTPException(503,'Registro no disponible.')
    if res.status_code>=400: raise HTTPException(400,'No se pudo registrar la cuenta. Revisa los datos o utiliza el inicio de sesión.')
    return {'message':'Si el correo es válido, revisa tu bandeja para confirmar la cuenta si es necesario. Luego inicia sesión.'}

@app.post('/api/auth/login')
async def login(body:Credentials,request:Request):
    limit('auth:'+str(request.client.host if request.client else 'unknown'),12)
    res=await auth_request('POST','token?grant_type=password',{'email':body.email.lower(),'password':body.password})
    if res.status_code==429: raise HTTPException(429,'Espera antes de volver a intentarlo.')
    if res.status_code>=500: raise HTTPException(503,'Inicio de sesión no disponible.')
    if res.status_code!=200: raise HTTPException(401,'Credenciales incorrectas o correo sin confirmar.')
    data=res.json(); return {'access_token':data['access_token'],'expires_in':data.get('expires_in',3600)}

@app.get('/api/me')
async def me(current=Depends(user)): return {k:v for k,v in current.items() if k!='rate_key'}

@app.get('/api/stats')
async def stats(current=Depends(user)):
    limit('read:'+current['rate_key'],60)
    return await call_db(db.stats,current['id'])

@app.post('/api/auth/logout')
async def logout(credentials:HTTPAuthorizationCredentials | None=Depends(bearer)):
    if credentials: await auth_request('POST','logout?scope=local',token=credentials.credentials)
    return {'message':'Sesión cerrada.'}

async def call_db(fn,*args):
    try: return await run_in_threadpool(fn,*args)
    except db.NotFound as e: raise HTTPException(404,str(e)) from None
    except Exception as e: raise HTTPException(503,db.database_message(e)) from None

@app.post('/api/chat')
async def chat(body:Message,current=Depends(user)):
    limit('chat:'+current['rate_key'],12)
    if not body.message.strip(): raise HTTPException(400,'Escribe una instrucción.')
    try: op=await interpret(body.message.strip())
    except (httpx.HTTPError,RuntimeError,ValueError): raise HTTPException(503,'El servicio de interpretación no está disponible. Revisa la configuración o intenta nuevamente.') from None
    return await call_db(db.submit,current['id'],body.message.strip(),op)

@app.post('/api/confirm')
async def confirm(body:Decision,current=Depends(user)):
    limit('confirm:'+current['rate_key'],30)
    return await call_db(db.confirm,current['id'],str(body.id),body.accept)

@app.get('/api/tables/{name}')
async def tables(name:str,current=Depends(user)):
    limit('read:'+current['rate_key'],60)
    return await call_db(db.table,current['id'],name)

@app.get('/api/history')
async def history(current=Depends(user)):
    limit('read:'+current['rate_key'],60)
    return await call_db(db.history,current['id'])

@app.post('/api/demo')
async def demo(current=Depends(user)):
    if current['guest']: raise HTTPException(403,'El modo invitado ya incluye datos de demostración.')
    limit('demo:'+current['rate_key'],5)
    created=await call_db(db.demo,current['id'])
    return {'message':'Datos ficticios de demostración cargados.' if created else 'Ya cargaste los datos de demostración.'}

DIST=Path(__file__).resolve().parents[2]/'frontend'/'dist'
if (DIST/'index.html').exists():
    app.mount('/assets',StaticFiles(directory=DIST/'assets'),name='assets')
    @app.get("/logo.svg")
    def logo(): return FileResponse(DIST/"logo.svg")
    @app.get('/')
    def index(): return FileResponse(DIST/'index.html')
    @app.get('/{path:path}')
    def spa(path:str):
        if path.startswith('api/') or '.' in path: raise HTTPException(404,'No encontrado.')
        return FileResponse(DIST/'index.html')
else:
    @app.get('/')
    def index(): return {'message':'API DataChat AI. Compila el frontend o inicia Vite para ver la interfaz.'}
