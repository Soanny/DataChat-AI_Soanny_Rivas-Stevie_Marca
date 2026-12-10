# Estado de DataChat AI

## Implementado

- Interfaz React/TypeScript: registro, inicio de sesión, chat, tablas e historial.
- Backend FastAPI con Supabase Auth, interpretación de instrucciones mediante Gemini y operaciones parametrizadas sobre PostgreSQL.
- Consultas, inserciones, actualizaciones, eliminaciones y reportes limitados al esquema de ventas documentado.
- Confirmación y cancelación de modificaciones, aislamiento por cuenta, integridad referencial y control transaccional del stock.
- Preparación e inicio en Windows con `preparar.ps1` e `iniciar.ps1`.
- Inicialización no destructiva del esquema en una base Supabase nueva y verificación de configuración/servicios.
- Dependencias frontend con archivo de bloqueo y Vite 6.4.6.
- Automatización GitHub Actions + Render para desplegar el commit que supera las comprobaciones.

## Verificado en esta revisión

- Backend: **44 pruebas aprobadas y 1 omitida**, correspondiente a integración PostgreSQL.
- Compilación frontend: **correcta**, incluye comprobación de tipos con TypeScript y build Vite.
- Auditoría npm tras actualizar Vite: **0 vulnerabilidades reportadas**.
- Servidor FastAPI real: health correcto, entrega del HTML y recursos compilados JS/CSS, e historial protegido con HTTP 401 sin sesión.
- Sintaxis de los scripts Python y PowerShell: correcta.
- Pruebas de interpretación: respuesta válida, salida inválida, operación no permitida, ausencia de confirmación/ID y error de cuota del proveedor.
- Las pruebas API y de interpretación usan dobles controlados; no prueban cuentas ni cuotas externas.

## Configuración externa necesaria para la verificación completa

En la carpeta revisada no había credenciales de DataChat. Se creó `.env` a partir del ejemplo, sin sobrescribir configuraciones existentes. Faltan los valores reales de `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `DATABASE_URL` y `GEMINI_API_KEY`.

El motor Docker no estuvo disponible, por lo que no se ejecutó la prueba PostgreSQL en esta revisión. Se incluye `scripts/test_postgres.py` para ejecutarla en una base desechable cuando Docker esté iniciado. GitHub Actions también prepara PostgreSQL para esa prueba.

Con las credenciales configuradas, ejecutar el esquema en Supabase, `scripts/check_config.py --online` y el recorrido de registro, consulta, modificación confirmada e historial. No se ha certificado ese recorrido real ni un despliegue externo en esta revisión.

## Revisión del 10/12/2026

- Pruebas backend: 44 aprobadas, 1 omitida (integración PostgreSQL). Build frontend correcto.
- Supabase Auth responde correctamente con las credenciales de `.env` y el registro por correo está habilitado.
- `gemini-2.5-flash` ya no está disponible para cuentas nuevas (HTTP 404). Se cambió el modelo por defecto a `gemini-3.5-flash` en `.env`, `.env.example`, `render.yaml`, `interpret.py` y `check_config.py`; se comprobó que interpreta correctamente una consulta real.
- `DATABASE_URL` en `.env` aún contiene el marcador `[YOUR-DATABASE-PASSWORD]`. Reemplazarlo por la contraseña real (sin corchetes y codificada) y ejecutar `database/001_schema.sql` en Supabase si aún no se hizo.

## Alcance

La aplicación usa productos, clientes y ventas; no permite conectar cualquier base ni ejecutar SQL arbitrario. Los reportes son tres consultas definidas. Las instrucciones son independientes y las modificaciones requieren un ID exacto. Se muestran hasta 100 filas y 100 entradas de historial. Las confirmaciones vencen en cinco minutos. El control de frecuencia está en memoria para un solo proceso.

El artículo, video, publicación del repositorio y entrega de enlaces quedan a cargo del usuario. La configuración inicial de cuentas y secretos de despliegue también requiere sus datos reales.
