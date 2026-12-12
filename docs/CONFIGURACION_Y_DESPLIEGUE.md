# Configuración y despliegue de DataChat AI

## 1. Supabase

1. Ingresa en https://supabase.com y crea un proyecto nuevo dedicado a DataChat AI.
2. En SQL Editor, abre una consulta nueva y copia íntegramente `database/001_schema.sql`. Ejecútalo una sola vez. Si necesitas repetirlo, utiliza una base de datos nueva o prepara una migración; no borres tablas de producción.
3. Comprueba las tablas del esquema `datachat`. Este esquema es privado: **no lo agregues a los esquemas expuestos por la Data API**. El backend accede directamente mediante PostgreSQL.
4. En Authentication, habilita Email/password y el registro de cuentas. No habilites Google ni otros proveedores. Mantén la confirmación por correo si dispones de correo de pruebas. Configura el Site URL y los redirects permitidos para la URL local o pública, según corresponda. En un proyecto académico, el envío de correos del proveedor puede tener restricciones; configura SMTP si lo necesitas. Usa cuentas de demostración.
5. En la configuración del proyecto copia la Project URL y la clave publishable o anon. No uses la clave service_role en el frontend. La variable `SUPABASE_ANON_KEY` admite la clave publishable o anon compatible con Auth.
6. En Connect, selecciona Session pooler (puerto 5432), que permite conexiones IPv4. Copia la URI y reemplaza la contraseña. Usa `sslmode=require` como mínimo; codifica caracteres especiales de la contraseña en la URI. Preferiblemente usa un rol dedicado, como se indica a continuación.

Ejemplo de formato (no es una credencial real):

```text
postgresql://datachat_backend.REFERENCIA:CONTRASENA_CODIFICADA@HOST_POOLER:5432/postgres?sslmode=require
```

### Rol de conexión recomendado

En el SQL Editor, crea un rol de inicio de sesión exclusivo del backend, sin permisos administrativos. Sustituye el marcador de contraseña en una sesión privada; nunca lo copies al repositorio. Si el proveedor exige una configuración de roles específica, consulta sus permisos y el formato de conexión.

```sql
CREATE ROLE datachat_backend LOGIN NOINHERIT PASSWORD 'REEMPLAZAR_CON_UN_SECRETO_LARGO';
GRANT authenticated TO datachat_backend;
```

Usa ese rol en la URL. El backend ejecuta `SET LOCAL ROLE authenticated` y establece el identificador del usuario verificado durante cada transacción. Las políticas RLS aplican el aislamiento y las claves foráneas compuestas impiden relacionar registros de distintas cuentas. No concedas BYPASSRLS ni superusuario al rol del backend. No compartas la URL. Si utilizas temporalmente la conexión de administración para una prueba local, reemplázala por el rol dedicado antes de publicar.

## 2. Gemini API

1. Abre https://aistudio.google.com/apikey y configura una clave para tu proyecto.
2. Copia el valor en `GEMINI_API_KEY` dentro de `.env`.
3. Configura `GEMINI_MODEL` con un modelo de texto disponible para tu cuenta que soporte `generateContent` y salida JSON. El proyecto incluye un valor inicial configurable; verifica disponibilidad, cuotas y condiciones en https://ai.google.dev/gemini-api/docs/models. No se necesita instalar un SDK.
4. La clave permanece únicamente en el backend. No se deben enviar datos reales sensibles en las instrucciones del chat.

## 3. Ejecución local

Sigue los comandos del README. Para probar la interfaz completa se necesitan las credenciales anteriores. Comprueba `/api/health` en el puerto del backend. Este endpoint confirma que el servidor está activo y reporta la versión, no que Supabase o Gemini estén disponibles.

Cuando inicies sesión por primera vez, abre Tablas y carga los datos de ejemplo. Los registros se crean una vez por usuario y son ficticios. Después sigue la guía de pruebas.

## 4. Publicar el código en GitHub

Crea un repositorio nuevo y público, por ejemplo `DataChat-AI`, sin archivos iniciales si vas a subir esta carpeta. Desde la raíz del proyecto:

```bash
git init -b main
git add .
git status
git commit -m "Implementar DataChat AI"
git remote add origin https://github.com/TU_USUARIO/DataChat-AI.git
git push -u origin main
```

Comprueba antes del commit que `.env` y las claves no se hayan incluido. `frontend/package-lock.json` está incluido: súbelo también para reproducir la instalación con `npm ci`. El primer workflow puede fallar en la fase de despliegue hasta que configures Render y los secretos; es esperado durante la configuración inicial.

## 5. Crear el servicio de Render

1. Ingresa en https://render.com y conecta GitHub.
2. Crea un Web Service desde tu repositorio público (o un Blueprint usando `render.yaml`). Usa la rama `main`, runtime Python y el directorio raíz del repositorio.
3. Si lo configuras manualmente, usa estos comandos:

```bash
# Build Command
pip install -r backend/requirements.txt && cd frontend && npm ci --include=dev && npm run build
# Start Command
cd backend && uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

4. Configura `PYTHON_VERSION` (3.12.10), `NODE_VERSION` (22.16.0), `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `DATABASE_URL`, `GEMINI_API_KEY` y `GEMINI_MODEL` en Environment. No publiques los secretos.
5. Health Check Path: `/api/health`. Desactiva Auto-Deploy (Off) para que el workflow sea quien active los despliegues posteriores. La creación inicial del servicio puede producir un primer despliegue de configuración; la evidencia académica debe mostrar un despliegue posterior disparado por el pipeline.
6. Obtén el ID del servicio (`srv-...`) y la URL HTTPS real. Añade la URL pública a la configuración de Authentication en Supabase.
7. En Render crea una API key con el alcance mínimo que permita activar y consultar los despliegues del servicio. Conserva el valor como secreto.

## 6. Configurar GitHub Actions

En el repositorio, Settings → Secrets and variables → Actions, configura:

| Tipo | Nombre | Valor |
| --- | --- | --- |
| Secret | RENDER_API_KEY | Clave de la API de Render |
| Workflow (`env`) | RENDER_SERVICE_ID | ID del servicio |
| Workflow (`env`) | PUBLIC_URL | URL HTTPS pública, sin `/api/health` |

En Actions, abre `Pruebas y despliegue` y ejecuta Run workflow en `main`, o realiza un cambio y súbelo. El workflow comprueba PostgreSQL y la compilación; solo si todo pasa solicita el despliegue del SHA probado. Espera el estado `live` y verifica que `/api/health` corresponda al mismo SHA. Si faltan secretos, el job falla explícitamente. Las pull requests solo ejecutan pruebas.

## 7. Verificar la publicación

- Abre la URL desde un navegador sin el servidor local.
- Registra una cuenta e inicia sesión.
- Carga datos de ejemplo y realiza una consulta y una modificación confirmada.
- Comprueba los cambios en Tablas e Historial.
- Guarda capturas del workflow exitoso, del despliegue y del funcionamiento real.
- Actualiza README con la URL del repositorio y del servicio. Cada integrante publica su artículo y conserva el enlace.

Render y Supabase pueden tener límites de recursos, suspensión por inactividad, límites de correo y cuotas. Comprueba las condiciones de tus cuentas antes de la exposición.

## Referencias oficiales

- Supabase, conexión PostgreSQL: https://supabase.com/docs/guides/database/connecting-to-postgres
- Supabase, RLS: https://supabase.com/docs/guides/database/postgres/row-level-security
- Gemini, modelos: https://ai.google.dev/gemini-api/docs/models
- Render, despliegues: https://render.com/docs/deploys
- Render, API de despliegue: https://api-docs.render.com/reference/create-deploy
- Render, especificación Blueprint: https://render.com/docs/blueprint-spec
