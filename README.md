# DataChat AI

Chatbot web para consultar y manipular una base de datos PostgreSQL mediante lenguaje natural. El usuario escribe instrucciones en español y el sistema las convierte en operaciones SQL seguras sobre productos, clientes y ventas.

Proyecto del curso **Base de Datos II**.

**Integrantes:** Soanny Rivas · Stevie Marca

- **Aplicación:** https://datachat-ai-w659.onrender.com
- **Repositorio:** https://github.com/Soanny/DataChat-AI_Soanny_Rivas-Stevie_Marca

## Funcionalidades

- Acceso directo en modo demostración, sin registro; inicio de sesión opcional para trabajar con datos propios.
- Registro e inicio de sesión con correo y contraseña.
- Consultas, inserciones, actualizaciones y eliminaciones desde el chat.
- Confirmación previa de toda operación que modifica datos.
- Reportes con JOIN y agregaciones (ventas por cliente, producto más vendido y producto más vendido del mes).
- Registro de ventas con actualización automática del stock.
- Vista de tablas e historial de operaciones.
- Datos aislados por usuario mediante Row Level Security.

## Tecnologías

| Capa | Tecnología |
| --- | --- |
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Lenguaje natural | Gemini API (gemini-3.5-flash) |
| Base de datos | PostgreSQL (Supabase) |
| Autenticación | Supabase Auth |
| CI/CD | GitHub Actions |
| Hosting | Render |

## Arquitectura

```mermaid
flowchart LR
    U[Usuario] <--> F[React + TypeScript]
    F <--> B[FastAPI]
    B <--> G[Gemini API]
    B <--> A[Supabase Auth]
    B <--> D[(PostgreSQL)]
```

1. El usuario escribe una instrucción en el chat.
2. Gemini la interpreta y devuelve una operación estructurada en JSON (nunca SQL directo).
3. FastAPI valida la operación y genera SQL parametrizado.
4. Las modificaciones se muestran al usuario para que las confirme antes de ejecutarse.
5. El resultado se muestra en pantalla y queda guardado en el historial.

## Base de datos

- `productos`: nombre, categoría, precio, stock.
- `clientes`: nombre, correo, teléfono.
- `ventas`: cliente, producto, cantidad, precio unitario y total calculado.
- `historial`: instrucciones, SQL ejecutado y resultado.

Incluye claves foráneas, restricciones `CHECK`, un trigger transaccional que descuenta el stock en cada venta y políticas RLS por usuario. El esquema completo está en [`database/001_schema.sql`](database/001_schema.sql).

## Ejemplos de instrucciones

| Operación | Instrucción |
| --- | --- |
| SELECT | Muéstrame los productos que cuestan menos de 100 soles |
| JOIN | Muéstrame las ventas por cliente |
| INSERT | Registra un producto llamado teclado mecánico con precio de 80 soles y 20 unidades |
| UPDATE | Cambia el precio del producto con ID 5 a 150 soles |
| DELETE | Elimina el producto con ID 8 |
| Transacción | Registra una venta de dos unidades del producto con ID 5 al cliente con ID 3 |

## Ejecución local

Requisitos: Python 3.12, Node.js 22, un proyecto en Supabase y una clave de Gemini API.

```bash
cp .env.example .env          # completar las variables
pip install -r backend/requirements.txt
cd frontend && npm ci && npm run build && cd ..
cd backend && uvicorn app.main:app --port 8000
```

Para cargar los datos de demostración (30 productos, 25 clientes y 90 ventas), ejecutar una vez `python scripts/seed_demo.py`; el script no duplica registros si se vuelve a ejecutar.

La aplicación queda disponible en http://localhost:8000. En Windows también se pueden usar `preparar.ps1` e `iniciar.ps1`.

## Pruebas

```bash
pip install -r backend/requirements-dev.txt
cd backend && python -m pytest -q
```

## Despliegue automatizado

El workflow [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml) se ejecuta en cada push a `main`:

1. Levanta PostgreSQL y ejecuta las pruebas del backend.
2. Compila el frontend y verifica el servidor.
3. Despliega en Render el commit probado y comprueba que la versión pública corresponda a ese commit.

## Documentación

- [Configuración y despliegue](docs/CONFIGURACION_Y_DESPLIEGUE.md)
- [Guía de uso y pruebas](docs/GUIA_DE_USO_Y_PRUEBAS.md)
- [Ejecución en Windows](ARRANQUE_RAPIDO.md)
