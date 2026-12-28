## TO DO

**Convención de priorización**: cada ítem pendiente lleva `(I:x C:y H:z → score)` — Impacto, Complejidad de desarrollo, Habilitación, escala 1–10. `score = √(I × H) / C`. **Todas las secciones son secuenciales**: el orden de los ítems es el orden de ejecución y se respeta con `[dep: ...]`; el score es solo referencia y no se reordena.

**Sección main** (`/todos main`): Eficiencia

**Convención de labores** (en todo el archivo): cada ítem lleva, cuando corresponde, sub-líneas `Claude:` (lo que hago yo) y `Usuario:` (lo que decide o ejecuta él: decisiones, accesos, confirmaciones). Si uno de los dos no tiene labor en ese ítem, no se escribe esa línea.

**Convención de skills de apoyo**: cuando `/egm` (borrador y revisión de diseño con revisores sin el contexto de la conversación) o `/firecrawl` (web en vivo sin la sesión del usuario: buscar, leer, mapear) aportan a un ítem, lleva una sub-línea `Skills:` con cómo. Al ejecutar el ítem se usan, salvo que el usuario diga otra cosa; sin sub-línea es que ninguna aporta. Los ítems nuevos la incluyen si corresponde. Límites: `/firecrawl` no reemplaza al Chrome del usuario (D4: sesión, login, CAPTCHA y envíos), pide consentimiento y respeta los términos de cada portal, y en sus consultas no va ningún dato del perfil. `/egm` no reemplaza pruebas ni revisión de código.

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

- [ ] **B61 · Postular menos y mejor** [dep: B60]: enviar solo a vacantes con 60 o más en «quiero» y en «tengo», y en cada una escribirle a alguien de la empresa. (I:8 C:3 H:6 → 2.31)
  - Claude: simular el cambio de umbrales antes de aplicarlo y redactar el mensaje de cada contacto.
  - Usuario: aprobar los umbrales y cada mensaje antes de enviarlo.
- [ ] **B62 · Partir por la empresa actual del usuario**: priorizar las vacantes de su grupo y conversar con quien lidera el área, además del formulario. (I:8 C:2 H:6 → 3.46)
  - Claude: listar las áreas y vacantes afines y preparar qué contar en cada conversación.
  - Usuario: elegir a quién hablarle y tener la conversación.
- [ ] **B12 · Postulaciones con autonomía alta del usuario 1** [dep: B11, B9]: Subir su nivel de forma gradual hasta el que confirmó en U4, con revisión semanal de lo enviado. El nivel estuvo en 50 % desde el 2026-11-19 (el usuario lo bajó de 75 a 50 %) y el 2026-11-22 lo subió otra vez a 75 %: las vacantes del Top salen solas dentro de los límites diarios por portal y de las condiciones, y LinkedIn sigue con tope de 50 %. Desde el 2026-11-20 el Top diario es de 15 y el umbral de match ya no es condición de auto-envío (decisión del usuario 1 al cerrar B18). (I:9 C:3 H:7 → 2.65)
  - Claude: hecho el 2026-11-21: resumen semanal y registro de las horas de esfuerzo (`resumen semanal`, `resumen revisado`, skill `revision_semanal`). Primera revisión corrida el 2026-11-22 (11 envíos, 0 contactos; el usuario no declaró horas, así que no se registró). Primer día a 75 % (2026-11-22): primer envío automático (Teamtailor, `POSTULADO`); un envío por Aira (a aprobación por el tope de LinkedIn) hecho con el OK del usuario; una vacante de Take a Luk descartada por renta bruta bajo el mínimo y plazo vencido; BNE sin sesión; Himalayas pide crear cuenta. Pruebas de la lectura económica del navegador en `postular` (2026-11-23, ver `decisiones.md`): una vacante de Computrabajo enviada y confirmada, y una de Himalayas hacia el Greenhouse de una empresa, llevada hasta el formulario y descartada por el usuario sin enviar; falta una prueba de punta a punta con formulario y otra con carriles, y medir el gasto en tokens. Sesión del 2026-11-24: búsqueda en 10 fuentes con subagentes (5 vacantes nuevas, bajo umbral; 3 portales cortaron por tope), una postulación por LinkedIn (tope de 50 %, aprobada por el usuario: primera prueba punta a punta con formulario y subagente de preparación) y una segunda por Trabajando.com a una vacante ya postulada por LinkedIn, por instrucción expresa del usuario (el CV del perfil del portal traía afirmaciones sin respaldo y se corrigió con su aprobación). Primera medición de gasto por etapa en `docs/decisiones.md` (2026-11-24). Sesión del 2026-11-26: prueba con carriles reales hecha y gasto medido (ver `decisiones.md`): 2 envíos confirmados con ayuda del usuario, una vacante que ya tenía postulación y una dejada para después. Desde ese día el CV se adapta después de lo que solo puede hacer el usuario en el formulario. Más tarde ese día: primera corrida `/postular100` (100 % solo por corrida), 3 envíos confirmados y una preparada que espera aceptar términos (ver `decisiones.md` y `consumo.md`). El 2026-11-27, segunda corrida `/postular100`: 5 envíos confirmados y 1 sin verificar (ver `decisiones.md` y `consumo.md`). Segunda revisión semanal registrada el 2026-12-05 (período 2026-11-29 a 2026-12-05: 27 envíos, 14 automáticos y 13 aprobados; 1 primer contacto; 5 h declaradas por el usuario). Tercera revisión semanal registrada el 2026-12-07 (período 2026-12-06 a 2026-12-07: 2 envíos automáticos de la corrida `/postular100`, 0 aprobados, 0 contactos; 1 h declarada por el usuario). Cuarta revisión semanal registrada el 2026-12-12 (período 2026-12-08 a 2026-12-12: 9 envíos, 5 automáticos y 4 aprobados; 0 contactos; 1 por verificar; 1 h declarada por el usuario; la autonomía subió a 100 % el 12-09 por la corrida `/postular100` y volvió a 75 % el 12-10). Quinta revisión semanal registrada el 2026-12-21 (período 2026-12-13 a 2026-12-21: 5 envíos, 3 automáticos y 2 aprobados; 0 contactos; 1 por verificar y 4 preparadas en cola; 2,5 h declaradas por el usuario, aprox.; cuatro corridas a 100 % los días 12-13, 12-16, 12-17 y 12-20, todas de vuelta a 75 % al terminar). Pendiente: seguir operando a 75 % y la sexta revisión semanal (desde el 2026-12-22).
  - Usuario: subir el nivel de forma gradual y correr `/revision_semanal` cada semana (declarando sus horas).
  - Skills: `/firecrawl` (`firecrawl-scrape`) para comprobar la vigencia de vacantes de portales públicos sin abrir el Chrome del usuario, en la búsqueda y antes de preparar el envío; el envío sigue por el Chrome. Medir si baja el gasto de esa etapa en `consumo procesos` antes de dejarlo fijo.
- [ ] **B13 · Medición y revisión del aprendizaje** [dep: B12, D17]: Medir entrevistas por hora de esfuerzo y tasa de contacto en ventanas de 4 a 6 semanas; revisar si las recomendaciones de respuestas aportan. Medición construida el 2026-11-21 (`medicion ventanas | respuestas`, parámetros en el bloque `medicion` de la configuración); hoy hay 3 envíos y 0 contactos: todo sale «sin conclusión» y «pocos datos». (I:8 C:3 H:6 → 2.31)
  - Claude: hecho el código y las pruebas. Pendiente: presentar el reporte cuando haya 4 a 6 semanas de envíos y al menos 5 contactos por ventana.
  - Usuario: informar los resultados de cada proceso y sus horas semanales.
  - Skills: `/egm` (`egm-review-loop`) para revisar el reporte antes de presentarlo: que las conclusiones calcen con el tamaño de muestra y que no se lea asociación como causalidad (regla 6).
- [ ] **B14 · Segundo usuario** [dep: B13, D3, D18]: Incorporar a una segunda persona con su propio perfil y verificar el aislamiento de datos y del aprendizaje. Aislamiento ya probado con pruebas de integración el 2026-11-21 (`tests/test_aislamiento.py`): ninguna operación de un usuario toca la carpeta de otro, el aprendizaje y la deduplicación no cruzan, y un usuario nuevo parte con autonomía 0. (I:8 C:4 H:7 → 1.87)
  - Claude: hecho el aislamiento. Pendiente: ejecutar el onboarding del segundo usuario con la persona elegida.
  - Usuario: elegir a la persona.
  - Skills: `/egm` (`egm-draft` y luego `egm-review`) para dejar el plan del onboarding del segundo usuario y la verificación de aislamiento como una especificación corta, revisada antes de ejecutar (es diseño: D3 y D18).
- [ ] **B23 · Indeed y lo que quedó de la ampliación de términos** [dep: B21]: avance del 2026-11-21 (una corrida acotada dentro de los topes): leídas las vistas «no leídas» de LinkedIn, Trabajando.com, Computrabajo y Laborum, y buscados 2 términos nuevos en LinkedIn (2 de 3 páginas y 10 de 10 lecturas del día, sin señal de bloqueo). Quedan: Indeed (verificación de Cloudflare que el agente no salta, la resuelve el usuario), 38 de los 40 términos de LinkedIn sin su primera página (resuelto el 2026-12-05: LinkedIn siempre y 60 páginas por día), las 16 vacantes plausibles que Jooble descubrió y no se pueden abrir sin pasar su verificación de Cloudflare (entre ellas una muy afín de un retailer grande), y las dos vacantes de Himalayas que quedaron descartadas por estar fuera de ventana. (I:3 C:3 H:5 → 1.29)
  - Claude: LinkedIn corre en cada corrida con 60 páginas y 60 lecturas por día (2026-12-05); repasar lo que el usuario desbloquee.
  - Usuario: resolver la verificación anti-bot de Indeed y de Jooble en su Chrome, y revisar lo que aparezca.
  - Skills: `/firecrawl` (`firecrawl-job-postings`, `firecrawl-scrape`) para probar, solo de lectura, las 16 vacantes de Jooble y Indeed sin pasar por el Chrome del usuario, si los términos del sitio lo permiten y con su consentimiento antes. Si funciona y pasa a ser una fuente permanente, `/egm` para su diseño (D1: de menos a más).
- [ ] **B28 · Carril de BNE con sesión**: la preparación de punta a punta del carril de BNE sigue sin probar: en las dos corridas de B25 no había sesión del usuario en ese portal y el usuario 1 la dejó para después el 2026-11-22. Con sesión, validarla en el Chrome de la extensión, correr `python -m agente0 carriles` y preparar o postular las vacantes de ese carril según la compuerta (a 50 % todo envío va a su aprobación). (I:3 C:2 H:5 → 1.94)
  - Claude: validar la sesión de BNE, lanzar el carril y llevar cada vacante hasta la aprobación o el envío. Intento del 2026-11-23: el usuario creó la cuenta con ClaveÚnica y BNE respondió que no se activó; se deja fuera hasta que la active. Luego el usuario pudo entrar con ClaveÚnica (perfil al 66 %, sin experiencia, estudios ni idiomas), pero guardar una experiencia laboral desde el Chrome de la extensión responde `POST /api/postulante/<id>/experienciaLaboral` con 500 (probado dos veces el mismo día); BNE envía el perfil del portal, así que no se postula a las dos vacantes del carril de BNE hasta que el perfil se pueda completar.
  - Usuario: iniciar sesión a mano en BNE en el Chrome que controla la extensión, cuando quiera retomarlo.

### Eficiencia — gasto por tipo de proceso

> Objetivo: bajar el costo por proceso sin perder calidad. Línea base en `docs/tracking/consumo.md`. Cada prueba fija su criterio antes de correr y nada cambia de modelo o de comportamiento sin la aprobación del usuario 1.

- [ ] **B38 · Revisión de cobertura de la búsqueda por código en uso real** [dep: B37]: por ahora se asume que funciona bien y se sigue usando (usuario 1, 2026-11-30). El costo ya cumplió el criterio (corrida diaria de las cuatro fuentes entre 0,33 y 0,38 USD, contra una mediana de 1,12) y el contraste del 2026-11-30 en Get on Board no halló vacantes fuera del recorrido por categorías. Falta solo que en uso real no aparezca una vacante afín del portal que el listado no traiga. (I:6 C:2 H:7 → 3.24)
  - Claude: si aparece una, revisar por qué quedó fuera.
  - Usuario: avisar si ve en el portal una vacante afín que no haya salido.
  - Skills: `/firecrawl` (`firecrawl-map`, `firecrawl-scrape`) para listar las vacantes públicas de Get on Board y contrastarlas con lo que trajo la búsqueda por código; lo que falte se revisa por qué quedó fuera.
- [ ] **B33 · Comparación Haiku / Sonnet en investigación web sin sesión** (sueldos, fuentes y términos): mismo rol y mercado en ambos. Criterio: rangos consistentes, fuentes que existen y dicen lo citado, y menor costo. (I:4 C:2 H:4 → 2.00)
  - Claude: correr la comparación cuando venza un rango o toque renovar términos, abriendo las fuentes citadas. Acordado el 2026-12-01: esperar a la renovación de términos del 2026-12-05 y comparar ambos modelos sobre una misma familia de cargo (los rangos vencen el 2026-12-20). Criterio para términos: los avisos citados existen y usan el término, Haiku no pierde términos que Sonnet encuentre y cuesta menos.
  - Avance 2026-12-05: mitad de términos corrida (familia A, Chile): Haiku ~0,01 USD y Sonnet 0,69; los enlaces citados por ambos existen y coinciden (6 de 6 cada uno), pero Haiku pierde términos que Sonnet encuentra (ver `decisiones.md`, 2026-12-05). Sin cambio de modelo. Falta la mitad de sueldos (cuando venza un rango) y decidir si se repite la de términos con Haiku con fuentes fijas.
  - Usuario: aprobar el cambio de modelo si cumple.
  - Skills: `/firecrawl` (`firecrawl-search`, `firecrawl-market-research`) para abrir las fuentes que cite cada modelo y comprobar que existen y dicen lo citado, y para armar las «fuentes fijas» que se le dan a Haiku en la repetición de términos.

### Postulaciones

> Objetivo: sacar la cola de vacantes que las corridas de postulación dejaron sin enviar. El detalle con empresa, enlace y lo que falta de cada una vive en `$AGENTE0_DATOS/pendientes_postulaciones.md` (privado: este repo es público).

- [ ] **B58 · Actualizar las rutas de la BNE**: el buscador pasó a `bne.gob.cl` y las URL antiguas responden 404 (visto el 2026-12-28). (I:5 C:2 H:5 → 2.50)
  - Claude: actualizar la fuente y la guía del portal, y revisar que `busqueda conocida-lote` reconozca las URL nuevas sin duplicar oportunidades.
- [ ] **B59 · Aplicar en el ranking el levantamiento del tope por empresa**: el ranking deja en `en_espera_empresa` vacantes de empresas para las que el usuario ya levantó el tope, y se pueden pasar por alto. (I:5 C:2 H:5 → 2.50)
  - Claude: guardar el levantamiento en la configuración del usuario y que `ranking` y `autonomia evaluar` lo lean de ahí, con prueba.
  - Usuario: nada.

- [ ] **B64 · Cerrar los pasos que se pidieron por correo**: la revisión encontró formularios o datos pedidos en algunas postulaciones sin saber si se completaron. (I:6 C:2 H:4 → 2.45)
  - Claude: verificar en cada portal si siguen pendientes y anotar en `accionables` lo que falte. El detalle está en `$AGENTE0_DATOS/medicion/`.
  - Usuario: decidir si completa los que sigan abiertos.
- [ ] **B65 · Probar la revisión del correo en paralelo a una postulación** [dep: B63]: `revisar_correo` todavía no se ha corrido como skill. (I:5 C:2 H:5 → 2.50)
  - Claude: revisar en la próxima corrida que el subagente no interfiera con los carriles y medir su costo; ajustar la skill.
  - Usuario: lanzar la corrida.
- [ ] **B66 · Conocer el formulario del portal nuevo de BancoEstado**: la fuente pasó a Trabajando.com y no se ha visto cómo se postula ahí. (I:3 C:2 H:4 → 1.73)
  - Claude: en la primera vacante que pase el ranking, recorrer el formulario y anotar lo aprendido en `laborum_trabajando.md`.
  - Usuario: iniciar sesión si el portal la pide.

### Recordatorios

> Recordatorios de D15 que están vencidos, anotados como ítems el 2026-12-22. Al cerrar cada uno se registra su reloj (`python -m agente0 recordatorio operacion <caso>`).

- [ ] **B53 · Actualizar la experiencia del usuario 1**: última actualización el 2026-11-19 (ventana de 7 días). (I:7 C:2 H:6 → 3.24)
  - Claude: correr `/actualizar_perfil` y guardar solo lo que confirme.
  - Usuario: contar qué cambió desde la última revisión.
- [ ] **B54 · Revisar el CV base**: último uso el 2026-11-19 (ventana de 30 días). [dep: B53] (I:7 C:3 H:6 → 2.16)
  - Claude: correr `/investigar_cv` y proponer los cambios al CV base.
  - Usuario: aprobar los cambios.
  - Skills: `/firecrawl` para leer en vivo las buenas prácticas de CV.
- [ ] **B55 · Renovar los términos de búsqueda**: última renovación el 2026-12-07 (ventana de 15 días). (I:5 C:3 H:5 → 1.67)
  - Claude: correr `/investigar_terminos` y proponer términos nuevos y los que rinden poco.
  - Usuario: confirmar los términos.
  - Skills: `/firecrawl` (`firecrawl-search`) para ver cómo nombran los portales los cargos.
