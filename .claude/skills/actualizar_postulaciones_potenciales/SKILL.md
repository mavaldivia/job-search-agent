---
name: actualizar_postulaciones_potenciales
description: Busca y verifica vacantes, puntúa «quiero» y «tengo» y actualiza el ranking de Agente0. Usar para actualizar las postulaciones potenciales o el ranking.
---

# Actualizar postulaciones potenciales

Rigen las reglas de `CLAUDE.md` en cada etapa. Trabaja solo en el perfil activo, por `python -m agente0`. Sin consentimiento previo por portal, detente. Ante login, 2FA, CAPTCHA, términos o bloqueo, corta esa fuente y avisa. Nunca escribas credenciales, crees cuentas, adaptes CV ni postules durante la búsqueda. Respeta pausas, cupos y cortes. Registra solo enlaces oficiales verificados y puntúa con evidencia.

## Carga por tarea

Lee solo el archivo que toca en esta carpeta.

- Principal de una corrida → `coordinar.md` antes de buscar y `ranking.md` al reunir los reportes. Para revisar el ranking existente, solo `ranking.md`.
- Una fuente → lee el perfil, intereses, reglas de origen y `configuracion ver --seccion priorizacion`. Get on Board, Chiletrabajos con términos aprobados, Himalayas y Take a Luk usan `codigo.md` (lectura y CLI, sin Chrome). Las demás usan `listados.md` (lectura y CLI más Chrome para navegador o WebSearch y WebFetch para web). Solo Laborum añade `laborum.md`.
- Cuando haya candidatas que evaluar → `puntuar.md` antes de calificarlas. Si no hay, cierra la consulta según tu ruta.
- Investigar o proponer fuentes nuevas → `fuentes.md` solo cuando corresponda.

El subagente trabaja una fuente por encargo, sin generar ranking, cambiar fuentes ni pedir aprobaciones. Reporta consultas, IDs nuevos, descartes, cortes con causa y dudas de duplicado al principal. Usa archivos temporales privados fuera del repo.

## Formato de las preguntas

- Cada pregunta de `AskUserQuestion` es autocontenida: lleva el ID o la vacante y qué pasa con cada opción, sin depender del texto anterior.
- En una tanda de varias preguntas, anteponer `[van X de Y preguntas]`. Una pregunta a la vez.
