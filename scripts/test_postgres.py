"""Run integration tests against a new, disposable PostgreSQL 16 Docker container."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]


def docker(*args, **kwargs):
    return subprocess.run(['docker', *args], check=True, **kwargs)


def main():
    import psycopg
    name = 'datachat-test-' + uuid4().hex[:12]
    password = secrets.token_hex(20)
    # Pass the disposable test password through the environment, never command arguments.
    env = dict(os.environ, POSTGRES_PASSWORD=password)
    try:
        docker('info', capture_output=True, timeout=20)
    except (FileNotFoundError, subprocess.SubprocessError):
        print('Inicia Docker Desktop para ejecutar la integracion con PostgreSQL real.')
        return 1
    started = False
    try:
        docker('run', '--detach', '--name', name, '--label', 'app=datachat-integration-test',
               '--publish', '127.0.0.1::5432', '--env', 'POSTGRES_PASSWORD',
               '--env', 'POSTGRES_DB=datachat_test', 'postgres:16', env=env, capture_output=True)
        started = True
        info = json.loads(docker('inspect', name, capture_output=True, text=True).stdout)[0]
        port = info['NetworkSettings']['Ports']['5432/tcp'][0]['HostPort']
        url = f'postgresql://postgres:{password}@127.0.0.1:{port}/datachat_test'
        deadline = time.monotonic() + 60
        while True:
            try:
                conn = psycopg.connect(url, autocommit=True, connect_timeout=2)
                break
            except psycopg.OperationalError:
                if time.monotonic() >= deadline:
                    print('PostgreSQL de pruebas no inicio a tiempo.')
                    return 1
                time.sleep(1)
        with conn:
            with conn.cursor() as cur:
                for filename in ('000_test_auth.sql', '001_schema.sql'):
                    cur.execute((ROOT / 'database' / filename).read_text(encoding='utf-8'), prepare=False)
        result = subprocess.run([sys.executable, '-m', 'pytest', '-q'], cwd=ROOT / 'backend',
                                env=dict(os.environ, TEST_DATABASE_URL=url))
        return result.returncode
    except (subprocess.SubprocessError, psycopg.Error, KeyError, ValueError):
        print('No se pudo preparar la base desechable. Comprueba Docker e internet.')
        return 1
    finally:
        if started:
            subprocess.run(['docker', 'rm', '--force', '--volumes', name], capture_output=True)


if __name__ == '__main__':
    raise SystemExit(main())
