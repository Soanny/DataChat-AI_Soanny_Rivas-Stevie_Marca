# DataChat AI

Proyecto del curso Base de Datos II. Aplicación web que permite consultar y manipular una base de datos de ventas mediante instrucciones en lenguaje natural. El usuario puede realizar operaciones sin escribir SQL, y revisar la sentencia parametrizada y los resultados de la ejecución.

## Funcionalidades

- Registro e inicio de sesión mediante correo electrónico y contraseña.
- Consultas, inserciones, actualizaciones y eliminaciones desde el chat.
- Confirmación de modificaciones y cancelación de operaciones.
- Visualización de productos, clientes y ventas.
- Historial persistente de las operaciones.
- Datos ficticios de ejemplo, separados por cuenta.

## Tecnologías

React, TypeScript y Vite para el frontend; Python y FastAPI para la API REST; Gemini API para interpretar las instrucciones; PostgreSQL y Supabase Auth para la persistencia y las cuentas. GitHub Actions y Render para el despliegue.

## Arquitectura

```mermaid
flowchart LR
    U[Usuario] <--> F[React y TypeScript]
    F <--> B[FastAPI]
    B <--> G[Gemini API]
    B <--> A[Supabase Auth]
    B <--> D[(PostgreSQL en Supabase)]
```

Gemini recibe la instrucción y una descripción de las tablas, no acceso a PostgreSQL ni sus credenciales. Devuelve una operación estructurada. FastAPI valida campos, permisos y parámetros, construye SQL parametrizado y ejecuta con un rol limitado. Las escrituras necesitan confirmación y los cambios quedan registrados. Las ventas actualizan el stock mediante un trigger transaccional.

## Inicio rápido en Windows

Consulta [ARRANQUE_RAPIDO.md](ARRANQUE_RAPIDO.md). Ejecuta `preparar.ps1`, completa `.env`, inicializa el esquema Supabase y ejecuta `iniciar.ps1`. La configuración y los servicios se comprueban con `scripts/check_config.py --online`.

## Instalación local

Requisitos: Python 3.12, Node.js 22, npm, Git, un proyecto Supabase y una clave de Gemini API.

1. Sigue [CONFIGURACION_Y_DESPLIEGUE.md](docs/CONFIGURACION_Y_DESPLIEGUE.md) para preparar Supabase y Gemini.
2. Copia `.env.example` a `.env` en la raíz y completa sus valores. En Windows PowerShell: `Copy-Item .env.example .env`. En Linux/macOS: `cp .env.example .env`.
3. En una terminal desde la raíz:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r backend/requirements.txt
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

4. En otra terminal desde la raíz:

```bash
cd frontend
npm install
npm run dev
```

5. Abre la dirección que muestra Vite (normalmente http://localhost:5173). Crea una cuenta, confirma el correo si corresponde e inicia sesión. En Tablas, pulsa **Cargar datos de ejemplo**. Después vuelve a Chat.

Para servir todo desde un solo servicio, ejecuta `npm run build` en `frontend/`, luego inicia FastAPI desde `backend/` y abre http://localhost:8000.

## Ejemplos para probar el chatbot

| Operación | Instrucción |
| --- | --- |
| SELECT | Muéstrame los productos que cuestan menos de 100 soles. |
| SELECT con JOIN | Muéstrame las ventas por cliente. |
| INSERT | Registra un producto llamado teclado mecánico con precio de 80 soles y 20 unidades. |
| UPDATE | Cambia el precio del producto con ID 5 a 150 soles. |
| DELETE | Elimina el producto con ID 8. |
| Transacción | Registra una venta de dos unidades del producto con ID 5 al cliente con ID 3. |

Usa los IDs reales de tu cuenta, visibles en Tablas. Las modificaciones requieren confirmación. Si no se puede identificar un registro, escribe su ID. Cada consulta es independiente; una aclaración debe incluir la instrucción completa. Se admiten filtros simples y tres reportes definidos, no SQL arbitrario ni consultas analíticas ilimitadas.

## Pruebas

```bash
pip install -r backend/requirements-dev.txt
cd backend
python -m pytest -q
```

Las pruebas unitarias y de API no necesitan credenciales externas. La prueba de integración requiere PostgreSQL de pruebas inicializado con `database/000_test_auth.sql` y `database/001_schema.sql`, y `TEST_DATABASE_URL`. GitHub Actions prepara ese servicio automáticamente. No uses la base de producción para esa prueba. Revisa [ESTADO_ACTUAL.md](ESTADO_ACTUAL.md) para distinguir pruebas ejecutadas de pendientes.

## Repositorio y despliegue

El flujo de GitHub Actions instala dependencias, ejecuta pruebas sobre PostgreSQL, compila el frontend y comprueba el servidor. Solo después solicita a Render el despliegue del commit probado; espera el estado `live` y verifica el SHA de la versión pública.

Consulta [CONFIGURACION_Y_DESPLIEGUE.md](docs/CONFIGURACION_Y_DESPLIEGUE.md) para publicar el repositorio, configurar los secretos y desplegar por primera vez.

- Repositorio público: pendiente de publicación.
- URL de la aplicación: pendiente de despliegue.
- Artículos individuales: pendientes de publicación.

## Documentación

- [Configuración y despliegue](docs/CONFIGURACION_Y_DESPLIEGUE.md)
- [Guía de uso y pruebas](docs/GUIA_DE_USO_Y_PRUEBAS.md)
- [Guía para el artículo](docs/GUIA_ARTICULO.md)
- [Estado actual](ESTADO_ACTUAL.md)

No publicar `.env`, contraseñas ni claves de acceso. La aplicación es una demostración académica: utiliza información ficticia y no datos personales reales.
