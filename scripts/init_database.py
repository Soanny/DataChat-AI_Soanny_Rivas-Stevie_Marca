"""Initialize a new Supabase database without dropping or replacing existing data."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from app.config import setting


def main():
    import psycopg
    if not setting('DATABASE_URL'):
        print('Completa DATABASE_URL en .env. No se realizaron cambios.')
        return 1
    try:
        with psycopg.connect(setting('DATABASE_URL'), connect_timeout=8, autocommit=True, prepare_threshold=None) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT to_regclass('auth.users'), to_regprocedure('auth.uid()')")
                if not all(cur.fetchone()):
                    print('Esta base no tiene Supabase Auth. Usa una base Supabase dedicada.')
                    return 1
                cur.execute("SELECT EXISTS(SELECT 1 FROM pg_namespace WHERE nspname = 'datachat')")
                if cur.fetchone()[0]:
                    print('El esquema datachat ya existe. No se modificaron datos. Ejecuta scripts/check_config.py --online.')
                    return 1
                cur.execute((ROOT / 'database' / '001_schema.sql').read_text(encoding='utf-8'), prepare=False)
        print('Esquema DataChat creado. Ahora puedes registrar una cuenta desde la aplicacion.')
        return 0
    except psycopg.Error as exc:
        # Never print the URI, host, credentials, SQL detail or provider response.
        print('No se pudo inicializar la base. Comprueba conexion y permisos de creacion. SQLSTATE:', exc.sqlstate or 'conexion')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
