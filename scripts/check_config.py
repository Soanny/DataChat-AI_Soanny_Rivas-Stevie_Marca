"""Check required settings without printing credentials. Run from any directory."""
import argparse
import sys
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app.config import setting


def configuration_errors():
    errors = []
    for key in ('SUPABASE_URL', 'SUPABASE_ANON_KEY', 'DATABASE_URL', 'GEMINI_API_KEY'):
        value = setting(key)
        if not value or any(marker in value.upper() for marker in ('TU_PROYECTO', 'REEMPLAZAR', 'CONTRASENA_CODIFICADA', 'YOUR-DATABASE-PASSWORD')):
            errors.append(f'Falta completar {key} en .env.')
    if setting('SUPABASE_URL'):
        url = urlparse(setting('SUPABASE_URL'))
        if url.scheme != 'https' or not url.hostname or url.username or url.password:
            errors.append('SUPABASE_URL debe ser una URL HTTPS del proyecto, sin credenciales.')
    if setting('DATABASE_URL'):
        url = urlparse(setting('DATABASE_URL'))
        if url.scheme not in ('postgres', 'postgresql') or not url.hostname:
            errors.append('DATABASE_URL debe ser una URI PostgreSQL valida.')
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--online', action='store_true', help='Verificar tambien Supabase, PostgreSQL y el modelo Gemini.')
    args = parser.parse_args()
    errors = configuration_errors()
    if errors:
        for error in errors:
            print(error)
        return 1
    print('Configuracion local completa. No se muestran secretos.')
    if not args.online:
        return 0
    import httpx
    import psycopg
    checks = []
    try:
        response = httpx.get(setting('SUPABASE_URL').rstrip('/') + '/auth/v1/settings',
                             headers={'apikey': setting('SUPABASE_ANON_KEY')}, timeout=15)
        response.raise_for_status()
        data = response.json()
        enabled = data.get('external', {}).get('email', False)
        checks.append(('Supabase Auth (correo)', enabled))
    except (httpx.HTTPError, ValueError):
        checks.append(('Supabase Auth', False))
    try:
        with psycopg.connect(setting('DATABASE_URL'), connect_timeout=8, prepare_threshold=None) as conn:
            with conn.cursor() as cur:
                cur.execute('SET LOCAL ROLE authenticated')
                cur.execute("SELECT to_regclass('datachat.productos'), to_regclass('datachat.clientes'), to_regclass('datachat.ventas'), to_regclass('datachat.historial'), to_regclass('datachat.operaciones_pendientes'), to_regprocedure('datachat.cargar_demo()')")
                checks.append(('PostgreSQL, esquema y rol', all(cur.fetchone())))
    except psycopg.Error:
        checks.append(('PostgreSQL, esquema y rol', False))
    try:
        response = httpx.get('https://generativelanguage.googleapis.com/v1beta/models/' + setting('GEMINI_MODEL', 'gemini-3.5-flash'),
                             headers={'x-goog-api-key': setting('GEMINI_API_KEY')}, timeout=15)
        response.raise_for_status()
        checks.append(('Modelo Gemini disponible', 'generateContent' in response.json().get('supportedGenerationMethods', [])))
    except (httpx.HTTPError, ValueError):
        checks.append(('Modelo Gemini disponible', False))
    for label, ok in checks:
        print(f'{"OK" if ok else "ERROR"}: {label}')
    print('La disponibilidad del modelo no garantiza cuota para generar respuestas.')
    return 0 if all(ok for _, ok in checks) else 1


if __name__ == '__main__':
    raise SystemExit(main())
