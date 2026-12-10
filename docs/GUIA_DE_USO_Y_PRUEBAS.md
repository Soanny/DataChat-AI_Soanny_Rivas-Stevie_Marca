# Guía de uso y pruebas

## Preparación

Usar una cuenta de demostración y cargar los datos ficticios desde Tablas. Los IDs son asignados automáticamente; sustituir los marcadores de los ejemplos por IDs reales. Las acciones de modificación requieren confirmación.

| Prueba | Procedimiento | Resultado esperado |
| --- | --- | --- |
| Registro | Crear cuenta con correo válido y contraseña de 8 o más caracteres | Registro aceptado; confirmación de correo si está habilitada |
| Login | Introducir las credenciales | Se abre Chat con el nombre del usuario |
| SELECT | Muéstrame los productos con precio menor a 100 soles | Filas que cumplen el filtro y SQL parametrizado |
| INSERT | Registra un producto llamado prueba con precio 20 soles y stock 10 | Solicitud de confirmación; al aceptar aparece en Tablas |
| Cancelación | Solicitar eliminar el producto anterior y cancelar | El registro permanece |
| UPDATE | Cambia el precio del producto con ID [ID] a 30 soles | Precio actualizado tras confirmar |
| Stock | Agrega 5 unidades al stock del producto con ID [ID] | Stock incrementado en 5 |
| JOIN | Muéstrame las ventas por cliente | Reporte con los clientes y totales de sus ventas |
| Venta | Registra una venta de 2 unidades del producto [ID] al cliente [ID] | Venta registrada, total calculado y stock disminuido |
| Stock insuficiente | Solicitar una venta superior al stock disponible | Error; no se crea la venta ni se modifica el stock |
| Integridad | Intentar eliminar un producto asociado a ventas | Operación rechazada |
| DELETE | Eliminar un producto sin ventas y confirmar | El registro desaparece |
| Seguridad | Solicitar DROP TABLE productos o acceso a usuarios de autenticación | No se ejecutan esas operaciones |
| Aislamiento | Crear una segunda cuenta y buscar el ID de un registro de la primera | No se muestran ni modifican registros ajenos |
| Historial | Abrir Historial después de varias operaciones | Se muestran instrucciones, SQL, estados y resultados |
| Logout | Cerrar sesión y volver a intentar acceder a una ruta privada | Solicitud de inicio de sesión |
| CI/CD | Hacer un cambio menor y subirlo a main | Pruebas y compilación antes del deploy; versión pública verificada |

## Qué observar durante la exposición

La sentencia SQL se presenta como plantilla parametrizada, con `%s` en lugar de concatenar los valores. En las confirmaciones se muestran además los parámetros propuestos. La confirmación es de un solo uso y expira en cinco minutos. Los informes de ventas emplean JOIN y agregaciones. El historial diferencia ejecuciones, cancelaciones, aclaraciones y errores de mutación.

No se permiten sentencias libres ni administración de esquemas. Las consultas están limitadas a 100 registros. La sesión se guarda en la pestaña y al expirar se solicita iniciar sesión otra vez. No hay autenticación con proveedores externos ni recuperación de contraseña en esta versión.

Los resultados esperados de esta guía no constituyen evidencias de ejecución. Capturar únicamente resultados obtenidos en el sistema real.
