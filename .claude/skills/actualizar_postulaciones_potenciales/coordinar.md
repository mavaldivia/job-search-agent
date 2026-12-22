## 0. Preparación

1. Comprobar que `AGENTE0_DATOS` existe. Correr `configuracion ver --seccion priorizacion` y `ranking ultimo --compacto`. Para ver los aportes por criterio, usar `ranking ultimo`.
2. Leer `perfil/perfil.md` e `intereses.md` (cargos, seniority, geografía, mal fit, familias de CV) y, si existe, el material de `origen/`.
3. `fuentes listar` y `busqueda resumen` (qué fuentes nunca se han buscado y cuándo fue la última búsqueda de cada una). Si la lista está vacía: proponer una lista inicial según el país del usuario (tipo, método `web` o `navegador`, riesgo) y guardarla con `fuentes guardar` solo tras su aprobación. El repo no trae catálogo por país.
4. Antes de la primera acción externa en un portal, pedir consentimiento (D3). Los portales por navegador usan la sesión abierta del usuario: si piden login, 2FA o CAPTCHA, pausar esa fuente y avisar; no pedir ni escribir credenciales.

Reloj de términos (B22): si `python -m agente0 recordatorio ultima terminos` responde `sin_registro`, esta es la primera búsqueda con términos: al cerrar la corrida, `recordatorio operacion terminos` parte el reloj de 15 días. La renovación de los términos es de la skill `investigar_terminos`, no de esta.

**Frecuencia por fuente** (2026-11-30, ver `docs/decisiones.md`): las fuentes con búsqueda por código (Get on Board, Chiletrabajos, Himalayas y Take a Luk) se corren en cada corrida, y también las marcadas `siempre: true` en `fuentes.json` (`busqueda resumen` las trae), que el usuario pidió revisar en cada corrida; en cada pasada de estas últimas se cierra la consulta con su `cubre_desde` (fecha de corte), de modo que la siguiente parte desde ahí (`busqueda pendiente`). Las demás (navegador y web), solo si su `ultima_busqueda` (`busqueda resumen`) tiene 3 días o más, si nunca se han buscado o si el usuario pide la búsqueda completa. Las que se saltan se informan con su última fecha, y la vigencia de sus vacantes se revalida antes de postular.

## 7. Búsqueda por fuente

Lee el método y el riesgo de cada fuente. Antes de delegar, confirma el consentimiento, revisa `busqueda terminos` para Chiletrabajos y, si faltan, resuélvelo según `codigo.md`. Arranca `himalayas listar` en segundo plano cuando toque y entrega la ruta al terminar.

Un subagente por fuente que toque, hasta `compuerta.carriles_en_paralelo` simultáneos. Indica «Buscar <fuente>», método, límites, ruta privada y que lea `SKILL.md` y solo la ruta de esa fuente. Pestaña propia solo para navegador. Ante un corte, no reintentar una fuente bloqueada. El principal reúne los reportes y sigue `ranking.md`.
