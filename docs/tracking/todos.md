## TO DO

**Convención de priorización**: cada ítem pendiente lleva `(I:x C:y H:z → score)` — Impacto, Complejidad de desarrollo, Habilitación, escala 1–10. `score = √(I × H) / C`. **Todas las secciones son secuenciales**: el orden de los ítems es el orden de ejecución y se respeta con `[dep: ...]`; el score es solo referencia y no se reordena.

**Convención de labores** (en todo el archivo): cada ítem lleva, cuando corresponde, sub-líneas `Claude:` (lo que hago yo) y `Usuario:` (lo que decide o ejecuta él: decisiones, accesos, confirmaciones). Si uno de los dos no tiene labor en ese ítem, no se escribe esa línea.

**Convención de dependencias**: `[dep: D1, D2]` indica ítems que deben estar `[x]` en `done.md` antes de empezar. Los IDs `D#`, `U#` y `B#` se conservan al mover el ítem a `done.md`, bajo la subsección de su fase (mismo nombre).

**Regla de decisiones**: cada ítem `D#` se resuelve presentando 2 opciones con tradeoffs y una recomendación, y esperando la confirmación del usuario 1. Al cerrarlo se registra en `docs/decisiones.md`, se actualiza `docs/contexto_completo.md` §11 y, si cambia una regla, `CLAUDE.md`.

**Orden general**: Fase 1 (decisiones de diseño) → Fase 2 (datos del usuario 1, que puede avanzar en paralelo a Fase 1 mientras no tenga `[dep: ...]`) → Fase 3 (construcción mínima con el usuario 1 como primer usuario). Los `D#` cubren las 18 decisiones pendientes de `docs/contexto_completo.md` §11, más forma de ejecución, onboarding y carta.

> Contexto: requisitos en [`solo_lectura/flujo_agente_busqueda_laboral.md`](../../solo_lectura/flujo_agente_busqueda_laboral.md); diseño en [`docs/contexto_completo.md`](../contexto_completo.md); datos del usuario 1 en `$AGENTE0_DATOS/origen/` (material de partida); decisiones en [`docs/decisiones.md`](../decisiones.md).

### Fase 1 — Decisiones de diseño

> Cerrada (2026-11-15): D1 a D18 resueltas, ver `done.md` y `decisiones.md`.

### Fase 2 — Datos del usuario 1

> Cerrada (2026-11-16): U4 a U6 resueltas, ver `done.md` y `decisiones.md`. Los datos de perfil (antes U1 a U3) se confirmaron en el onboarding (B2); los IDs U1 a U3 no se reutilizan.

### Fase 3 — Construcción mínima con el usuario 1

> Objetivo: la versión mínima que haga el flujo completo con un usuario, subiendo la autonomía de forma gradual, antes de abrir el agente a más personas. Cada ítem espera a las decisiones y confirmaciones de las que depende.

- [ ] **B12 · Postulaciones con autonomía alta del usuario 1** [dep: B11, B9]: Subir su nivel de forma gradual hasta el que confirmó en U4, con revisión semanal de lo enviado. El nivel estuvo en 50 % desde el 2026-11-19 (el usuario lo bajó de 75 a 50 %) y el 2026-11-22 lo subió otra vez a 75 %: las vacantes del Top salen solas dentro de los límites diarios por portal y de las condiciones, y LinkedIn sigue con tope de 50 %. Desde el 2026-11-20 el Top diario es de 15 y el umbral de match ya no es condición de auto-envío (decisión del usuario 1 al cerrar B18). (I:9 C:3 H:7 → 2.65)
  - Claude: hecho el 2026-11-21: resumen semanal y registro de las horas de esfuerzo (`resumen semanal`, `resumen revisado`, skill `revision_semanal`). Primera revisión corrida el 2026-11-22 (11 envíos, 0 contactos; el usuario no declaró horas, así que no se registró). Primer día a 75 % (2026-11-22): primer envío automático (Teamtailor, `POSTULADO`); un envío por Aira (a aprobación por el tope de LinkedIn) hecho con el OK del usuario; una vacante de Take a Luk descartada por renta bruta bajo el mínimo y plazo vencido; BNE sin sesión; Himalayas pide crear cuenta. Pruebas de la lectura económica del navegador en `postular` (2026-11-23, ver `decisiones.md`): una vacante de Computrabajo enviada y confirmada, y una de Himalayas hacia el Greenhouse de una empresa, llevada hasta el formulario y descartada por el usuario sin enviar; falta una prueba de punta a punta con formulario y otra con carriles, y medir el gasto en tokens. Sesión del 2026-11-24: búsqueda en 10 fuentes con subagentes (5 vacantes nuevas, bajo umbral; 3 portales cortaron por tope), una postulación por LinkedIn (tope de 50 %, aprobada por el usuario: primera prueba punta a punta con formulario y subagente de preparación) y una segunda por Trabajando.com a una vacante ya postulada por LinkedIn, por instrucción expresa del usuario (el CV del perfil del portal traía afirmaciones sin respaldo y se corrigió con su aprobación). Primera medición de gasto por etapa en `docs/decisiones.md` (2026-11-24). Sesión del 2026-11-26: prueba con carriles reales hecha y gasto medido (ver `decisiones.md`): 2 envíos confirmados con ayuda del usuario, una vacante que ya tenía postulación y una dejada para después. Desde ese día el CV se adapta después de lo que solo puede hacer el usuario en el formulario. Más tarde ese día: primera corrida `/postular100` (100 % solo por corrida), 3 envíos confirmados y una preparada que espera aceptar términos (ver `decisiones.md` y `consumo.md`). El 2026-11-27, segunda corrida `/postular100`: 5 envíos confirmados y 1 sin verificar (ver `decisiones.md` y `consumo.md`). Pendiente: seguir operando a 75 % y cerrar con la segunda revisión semanal (desde el 2026-11-29).
  - Usuario: subir el nivel de forma gradual y correr `/revision_semanal` cada semana (declarando sus horas).
- [ ] **B13 · Medición y revisión del aprendizaje** [dep: B12, D17]: Medir entrevistas por hora de esfuerzo y tasa de contacto en ventanas de 4 a 6 semanas; revisar si las recomendaciones de respuestas aportan. Medición construida el 2026-11-21 (`medicion ventanas | respuestas`, parámetros en el bloque `medicion` de la configuración); hoy hay 3 envíos y 0 contactos: todo sale «sin conclusión» y «pocos datos». (I:8 C:3 H:6 → 2.31)
  - Claude: hecho el código y las pruebas. Pendiente: presentar el reporte cuando haya 4 a 6 semanas de envíos y al menos 5 contactos por ventana.
  - Usuario: informar los resultados de cada proceso y sus horas semanales.
- [ ] **B14 · Segundo usuario** [dep: B13, D3, D18]: Incorporar a una segunda persona con su propio perfil y verificar el aislamiento de datos y del aprendizaje. Aislamiento ya probado con pruebas de integración el 2026-11-21 (`tests/test_aislamiento.py`): ninguna operación de un usuario toca la carpeta de otro, el aprendizaje y la deduplicación no cruzan, y un usuario nuevo parte con autonomía 0. (I:8 C:4 H:7 → 1.87)
  - Claude: hecho el aislamiento. Pendiente: ejecutar el onboarding del segundo usuario con la persona elegida.
  - Usuario: elegir a la persona.
- [ ] **B23 · Indeed y lo que quedó de la ampliación de términos** [dep: B21]: avance del 2026-11-21 (una corrida acotada dentro de los topes): leídas las vistas «no leídas» de LinkedIn, Trabajando.com, Computrabajo y Laborum, y buscados 2 términos nuevos en LinkedIn (2 de 3 páginas y 10 de 10 lecturas del día, sin señal de bloqueo). Quedan: Indeed (verificación de Cloudflare que el agente no salta, la resuelve el usuario), 38 de los 40 términos de LinkedIn sin su primera página (3 páginas por día), las 16 vacantes plausibles que Jooble descubrió y no se pueden abrir sin pasar su verificación de Cloudflare (entre ellas una muy afín de un retailer grande), y las dos vacantes de Himalayas que quedaron descartadas por estar fuera de ventana. (I:3 C:3 H:5 → 1.29)
  - Claude: seguir las corridas de LinkedIn de a 3 páginas por día y repasar lo que el usuario desbloquee.
  - Usuario: resolver la verificación anti-bot de Indeed y de Jooble en su Chrome, y revisar lo que aparezca.
- [ ] **B28 · Carril de BNE con sesión**: la preparación de punta a punta del carril de BNE sigue sin probar: en las dos corridas de B25 no había sesión del usuario en ese portal y el usuario 1 la dejó para después el 2026-11-22. Con sesión, validarla en el Chrome de la extensión, correr `python -m agente0 carriles` y preparar o postular las vacantes de ese carril según la compuerta (a 50 % todo envío va a su aprobación). (I:3 C:2 H:5 → 1.94)
  - Claude: validar la sesión de BNE, lanzar el carril y llevar cada vacante hasta la aprobación o el envío. Intento del 2026-11-23: el usuario creó la cuenta con ClaveÚnica y BNE respondió que no se activó; se deja fuera hasta que la active. Luego el usuario pudo entrar con ClaveÚnica (perfil al 66 %, sin experiencia, estudios ni idiomas), pero guardar una experiencia laboral desde el Chrome de la extensión responde `POST /api/postulante/<id>/experienciaLaboral` con 500 (probado dos veces el mismo día); BNE envía el perfil del portal, así que no se postula a las dos vacantes del carril de BNE hasta que el perfil se pueda completar.
  - Usuario: iniciar sesión a mano en BNE en el Chrome que controla la extensión, cuando quiera retomarlo.

### Eficiencia — gasto por tipo de proceso

> Objetivo: bajar el costo por proceso sin perder calidad. Línea base en `docs/tracking/consumo.md`. Cada prueba fija su criterio antes de correr y nada cambia de modelo o de comportamiento sin la aprobación del usuario 1.

- [ ] **B30 · Comparación Haiku / Sonnet al buscar en una fuente** (aprobada el 2026-11-25): misma fuente, mismo tramo de fechas, cada subagente sobre su propia copia de los datos para que lo registrado por uno no figure como conocido para el otro. Brazos: Sonnet (como hoy), Haiku y, si el usuario lo quiere, Sonnet con esfuerzo bajo. Criterio para cambiar: no pierde ninguna vacante que Sonnet dejó sobre el umbral, respeta cupos y topes, no inventa datos de los avisos y cuesta menos de la mitad. (I:8 C:3 H:7 → 2.49)
  - Claude: hecho el 2026-11-27 con tres brazos (ver `decisiones.md`): Haiku no pasa; Sonnet con esfuerzo bajo cuesta 36 %, pero ningún brazo dejó vacantes sobre el umbral y el criterio principal quedó sin comprobar. Las copias de prueba siguen en la carpeta `_pruebas_b30` junto a los datos, fuera del repo; borrarlas al cerrar el ítem.
  - Usuario: tercer brazo aprobado. Pendiente: decidir entre comparar solo el puntaje antes de cambiar (recomendado) o adoptar ya el esfuerzo bajo en las fuentes web de riesgo bajo.
- [ ] **B38 · Medir la búsqueda por código en Get on Board en uso real** [dep: B37]: la primera corrida sobre los datos reales vuelve a listar los 30 días una vez; las siguientes muestran solo lo nuevo, y ese gasto diario no está medido. Criterio: una corrida diaria cuesta claramente menos que la mediana por fuente (1,12) y no aparece ninguna vacante afín del portal que el listado no traiga. (I:6 C:2 H:7 → 3.24)
  - Claude: usar `getonboard` en la próxima búsqueda con un subagente «Buscar en Get on Board», medir la primera corrida y al menos una diaria, y anotarlo en `consumo.md`; si no baja, revisar qué se lee de cada aviso.
  - Usuario: avisar si ve en el portal una vacante afín que no haya salido.
- [ ] **B39 · Búsqueda por código en Chiletrabajos** [dep: B37]: mismo esquema (el código baja, filtra por fecha y descarta lo conocido; el modelo elige, lee y puntúa), partiendo por la fuente web sin sesión de más volumen. Sin API conocida: se lee el HTML, y un corte registrado indica que la paginación topa en 120 resultados, así que hay que ver cómo cubrir la ventana. Comparar costo y cobertura contra las corridas registradas. (I:7 C:4 H:6 → 1.62)
  - Claude: reconocer el listado, sacar de `agente0/getonboard.py` lo común (listar, leer, registrar), escribir el módulo con sus pruebas de integración, actualizar la skill y medir sobre una copia.
  - Usuario: aprobar que se use en las búsquedas reales según el resultado.
- [ ] **B40 · Búsqueda por código en Himalayas y Take a Luk** [dep: B39]: las otras dos fuentes web sin sesión. Revisar primero si tienen API pública; en Take a Luk hay cortes registrados porque el sitio muestra como máximo 15 avisos por búsqueda. Si en alguna no se puede cubrir la ventana por código, se deja como está y se anota el motivo. (I:6 C:4 H:4 → 1.22)
  - Claude: igual que en B39, una fuente a la vez.
- [ ] **B31 · Medir por vacante explorada y el CV hecho en el principal**: `consumo procesos` hoy no cruza el registro de búsquedas (costo por resultado visto y por aviso leído) ni separa el CV adaptado sin subagente. (I:5 C:2 H:7 → 2.96)
  - Claude: agregar ambos al comando con sus pruebas.
- [ ] **B32 · Reducir el contexto inicial**: cada sesión parte con ~54 k y cada subagente con ~37 k (19 % y 29 % de su gasto). Falta saber cuánto es de conectores y skills que este proyecto no usa y cuánto de las instrucciones. (I:7 C:2 H:5 → 2.96)
  - Claude: desglosar, mover a `done.md` el historial del párrafo de estado de `CLAUDE.md` y medir antes y después.
  - Usuario: correr `/context` en una sesión nueva y desactivar los conectores que no use en este proyecto.
- [ ] **B33 · Comparación Haiku / Sonnet en investigación web sin sesión** (sueldos, fuentes y términos): mismo rol y mercado en ambos. Criterio: rangos consistentes, fuentes que existen y dicen lo citado, y menor costo. (I:4 C:2 H:4 → 2.00)
  - Claude: correr la comparación cuando venza un rango o toque renovar términos, abriendo las fuentes citadas.
  - Usuario: aprobar el cambio de modelo si cumple.
- [ ] **B34 · Rediseñar la búsqueda según lo que rinde** [dep: B30, B31]: frecuencia por fuente según vacantes sobre el umbral por dólar, y separar descubrir (modelo barato, si B30 lo permite) de puntuar contra el perfil (Sonnet, sin navegador). (I:7 C:4 H:5 → 1.48)
  - Claude: tabla de rendimiento por fuente y propuesta con su costo estimado. Separar descubrir de puntuar ya está hecho para Get on Board (B37, 2026-11-28); la réplica en las otras fuentes web sin sesión quedó en B39 y B40.
  - Usuario: aprobar qué fuentes bajan de frecuencia.
- [ ] **B35 · Una operación por sesión**: comparar el costo de postular en una sesión limpia contra una larga y, si rinde, que el agente proponga `/clear` al terminar cada operación del menú. (I:8 C:2 H:5 → 3.16)
  - Claude: medir las próximas postulaciones y ajustar las skills si se confirma.
  - Usuario: hacer `/clear` cuando se le proponga y no retomar sesiones tras pausas largas.
- [ ] **B36 · Compactación anticipada** [dep: B35]: probar `CLAUDE_CODE_AUTO_COMPACT_WINDOW` en 200 k solo si las sesiones siguen pasando de ahí. Ahorro bruto máximo estimado ~9 %; riesgo de perder detalle a mitad de una postulación. (I:3 C:2 H:3 → 1.50)
  - Claude: configurarlo en `.claude/settings.json`, nunca activo en la primera prueba durante un envío real, y comparar.
  - Usuario: aprobar la prueba.
