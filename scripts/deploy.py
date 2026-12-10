"""Deploy the exact tested commit and wait for Render to report it live."""
import json, os, time
from urllib.request import Request, urlopen
from urllib.error import URLError

def required(k):
    value=os.getenv(k,'').strip()
    if not value: raise SystemExit(f'Configura {k} en GitHub antes del despliegue.')
    return value

def request(url,token=None,data=None):
    headers={'Accept':'application/json'}
    if token: headers['Authorization']='Bearer '+token
    if data is not None: headers['Content-Type']='application/json'
    with urlopen(Request(url,headers=headers,data=json.dumps(data).encode() if data is not None else None),timeout=45) as response:
        return json.load(response)

def main():
    token=required('RENDER_API_KEY'); sid=required('RENDER_SERVICE_ID'); sha=required('DEPLOY_COMMIT'); public=required('PUBLIC_URL').rstrip('/')
    if not public.startswith('https://'): raise SystemExit('PUBLIC_URL debe ser HTTPS.')
    endpoint=f'https://api.render.com/v1/services/{sid}/deploys'
    deploy=request(endpoint,token,{'commitId':sha}); did=deploy['id']
    print('Despliegue solicitado:',did,flush=True)
    deadline=time.monotonic()+19*60
    while time.monotonic()<deadline:
        try: current=request(endpoint+'/'+did,token)
        except URLError:
            time.sleep(15);continue
        state=current['status']; print('Estado:',state,flush=True)
        if state=='live':
            if current.get('commit',{}).get('id')!=sha: raise SystemExit('Render no reportó el commit solicitado.')
            break
        if state in {'build_failed','update_failed','canceled','cancelled','deactivated','pre_deploy_failed'}: raise SystemExit('El despliegue no se completó: '+state)
        time.sleep(15)
    else: raise SystemExit('Tiempo de espera agotado en Render.')
    for _ in range(12):
        try:
            health=request(public+'/api/health')
            if health.get('status')=='ok' and health.get('version')==sha:
                print('Aplicación disponible y commit verificado.');return
        except (URLError,ValueError): pass
        time.sleep(10)
    raise SystemExit('No se pudo verificar la versión pública.')
if __name__=='__main__': main()
