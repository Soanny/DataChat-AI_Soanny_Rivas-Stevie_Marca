# Ejecutar DataChat AI en Windows

Esta carpeta contiene la aplicación real: React + FastAPI + PostgreSQL/Supabase + Gemini. El chat consulta y modifica registros guardados en PostgreSQL; no utiliza respuestas ni resultados simulados.

## Primera preparación

Abre PowerShell en esta carpeta. Necesitas Python 3.12, Node.js 22 o superior y acceso a internet.

```powershell
.\preparar.ps1
```

Instala las dependencias, compila la interfaz, ejecuta las pruebas y crea `.env` solo si no existe. No reemplaza configuraciones anteriores.

## Conectar los servicios

Completa estas variables en el archivo `.env` de esta carpeta:

| Variable | Dato necesario |
| --- | --- |
| `SUPABASE_URL` | URL HTTPS de tu proyecto Supabase |
| `SUPABASE_ANON_KEY` | Clave publishable/anon del mismo proyecto |
| `DATABASE_URL` | URI PostgreSQL del pooler de sesión, con contraseña y SSL |
| `GEMINI_API_KEY` | Clave de Gemini API |
| `GEMINI_MODEL` | Modelo disponible para tu cuenta; valor inicial `gemini-3.5-flash` |

En un proyecto Supabase nuevo, ejecuta `database/001_schema.sql` desde SQL Editor. Para inicializar desde la terminal, una conexión administrativa de ese mismo proyecto permite ejecutar:

```powershell
.\.venv\Scripts\python.exe scripts\init_database.py
```

El inicializador se detiene si el esquema ya existe y no borra registros. Si utilizas un rol limitado sin permisos para crear el esquema, usa SQL Editor. Después configura el rol de conexión del backend según `docs/CONFIGURACION_Y_DESPLIEGUE.md`.

Comprueba la configuración y el acceso a los servicios:

```powershell
.\.venv\Scripts\python.exe scripts\check_config.py --online
```

El verificador no muestra las claves. La consulta del modelo comprueba su disponibilidad, no su cuota de generación.

## Abrir la aplicación

```powershell
.\iniciar.ps1
```

Abre `http://127.0.0.1:8000`. El mismo servidor entrega el frontend compilado y la API. Para cerrar el servidor, pulsa Ctrl+C en la terminal.

1. Crea una cuenta y confirma el correo si Supabase lo solicita.
2. Inicia sesión y entra a **Tablas**.
3. Pulsa **Cargar datos de ejemplo**. Se guardan registros ficticios reales en PostgreSQL, una vez por cuenta.
4. Abre **Chat** y escribe `Muéstrame todos los productos`.
5. Escribe `Registra un producto llamado Cámara con precio de 150 soles y 5 unidades`.
6. Revisa y confirma la operación. Comprueba el registro en **Tablas** y la operación en **Historial**.
7. Usa los IDs de tus tablas para actualizar o eliminar registros.

## Pruebas

```powershell
Push-Location backend
..\.venv\Scripts\python.exe -m pytest -q
Pop-Location
```

Las pruebas de interpretación y API usan dobles controlados para no consumir servicios externos. La prueba SQL se omite si no existe una base PostgreSQL de pruebas. Para ejecutarla en un contenedor desechable, inicia Docker Desktop y ejecuta:

```powershell
.\.venv\Scripts\python.exe scripts\test_postgres.py
```

Este comando crea una base PostgreSQL 16 independiente, ejecuta el esquema y las pruebas, y elimina únicamente su contenedor y sus volúmenes de prueba al terminar. No utiliza la base de Supabase. En GitHub Actions, la prueba PostgreSQL se ejecuta con el servicio definido en el workflow.

## Despliegue automatizado

El repositorio incluye `.github/workflows/ci-cd.yml`, `render.yaml` y `scripts/deploy.py`. El flujo prueba PostgreSQL, compila la interfaz y, si las comprobaciones pasan, despliega en Render el mismo commit. Requiere configurar en GitHub `RENDER_API_KEY`, `RENDER_SERVICE_ID` y `PUBLIC_URL`, además de los servicios reales en Render. Los pasos están en `docs/CONFIGURACION_Y_DESPLIEGUE.md`.
