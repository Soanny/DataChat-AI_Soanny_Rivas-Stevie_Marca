# Guía para el artículo individual

Título sugerido: Creación y despliegue automatizado de DataChat AI: consultas y manipulación de PostgreSQL mediante lenguaje natural.

Cada integrante debe redactar su propio artículo en Dev.to, Medium o HashNode a partir de su participación real en el proyecto. Ambos artículos deben cubrir el repositorio público, el chatbot funcional y la automatización del despliegue en la nube.

## Estructura sugerida

1. Introducción: problema de consultar bases de datos sin conocer SQL.
2. Objetivo: gestionar productos, clientes y ventas mediante instrucciones en lenguaje natural.
3. Tecnologías: React, TypeScript, FastAPI, Gemini API, PostgreSQL, Supabase, GitHub Actions y Render.
4. Arquitectura: comunicación de componentes y flujo de la solicitud.
5. Base de datos: tres tablas relacionadas, restricciones de integridad y trigger de stock.
6. Desarrollo: autenticación, interpretación estructurada, SQL parametrizado, confirmación y resultados reales.
7. Ejemplos: documentar una consulta SELECT y una operación que modifique datos; añadir capturas reales.
8. Automatización: explicar pruebas, compilación, despliegue del commit probado y verificación de la URL pública.
9. Publicación: incluir los enlaces reales del repositorio y la aplicación.
10. Conclusiones: aprendizajes, problemas encontrados y soluciones aplicadas.

## Evidencias que deben recogerse

- Pantalla de inicio de sesión y chatbot en funcionamiento.
- Resultado de una consulta y cambio comprobado en la tabla.
- Ejecución exitosa de GitHub Actions con el job de despliegue.
- Estado del servicio en Render y URL pública.
- Repositorio público con código, README y workflow.

No usar el diseño de referencia como captura del sistema en funcionamiento. No inventar enlaces, resultados o evidencias. No mostrar credenciales, claves o información personal en las capturas.

## Enfoques individuales posibles

- Integrante 1: desarrollo de la interfaz, flujo conversacional y validación de operaciones SQL.
- Integrante 2: diseño PostgreSQL, seguridad, pruebas y automatización del despliegue.

En ambos casos incluir todos los requisitos del docente. La distribución es una sugerencia, no una asignación de tareas ya realizada.

## Guion del video (máximo 5 minutos)

Publicar en YouTube, Facebook, TikTok u otra red pública de video, con visibilidad pública o "no listado" accesible por enlace.

| Tiempo | Contenido |
| --- | --- |
| 0:00 – 0:30 | Presentación del equipo, problema y objetivo de DataChat AI. |
| 0:30 – 1:15 | Arquitectura (diagrama del README) y estructura del repositorio público en GitHub. |
| 1:15 – 2:00 | Base de datos en Supabase: tablas `productos`, `clientes`, `ventas`, trigger de stock y RLS. |
| 2:00 – 3:00 | Automatización: hacer un cambio pequeño, `git push`, mostrar GitHub Actions (pruebas → build → deploy) y el despliegue en Render. |
| 3:00 – 4:30 | Aplicación pública: inicio de sesión, cargar datos de ejemplo, una consulta SELECT, un INSERT/UPDATE con confirmación, Tablas e Historial. |
| 4:30 – 5:00 | Conclusiones y enlaces (repositorio, aplicación y artículo). |

Grabar con OBS Studio o la grabadora de Windows (Win + Alt + R). Ocultar `.env`, claves y correos personales antes de grabar.

## Entrega

Enviar al grupo de Telegram los enlaces del artículo de cada integrante y del video. Crear un archivo de texto con todos los enlaces (repositorio, aplicación, artículos y video), comprimirlo en .zip y subirlo a la tarea.
