# Agente0 — Agente de búsqueda laboral (multiusuario)

Agente que apoya y automatiza la búsqueda laboral de **cualquier persona** que quiera usarlo. Mantiene el perfil del usuario, gestiona oportunidades, adapta el CV por vacante, asiste o ejecuta las postulaciones, registra el estado de cada proceso y aprende de los resultados reales. El usuario decide cuánto delega.

Estado: especificación y decisiones de diseño cerradas (D1 a D18). El flujo está construido y en uso con el usuario 1 (Fase 3); B20 y B22 siguen con decisiones provisorias del 2026-11-21, revisables. Pendientes en `docs/tracking/todos.md`; qué se construyó y cuándo, en `docs/tracking/done.md` y `docs/decisiones.md`.

Arquitectura (D1): agente sobre Claude Code, a demanda. Cada operación del menú es una skill, los datos viven en archivos locales por usuario y el navegador es la extensión de Chrome. No hay ejecución programada; los recordatorios se revisan al abrir el menú. El trabajo independiente se paraleliza con subagentes lanzados por el agente principal: uno por fuente al buscar y uno por vacante al postular, de a uno por portal y portales distintos a la vez (carriles, `python -m agente0 carriles`, B25 y B29).

Datos (D2): un archivo por entidad y por usuario (`md` para lo narrativo, JSON o CSV para lo estructurado), ID estable por postulación, instantáneas inmutables y CV base y respuestas tipo versionados en carpetas con fecha. Sin base de datos.

Aislamiento (D3): una instalación por persona. Este repo guarda solo skills y reglas; los datos de cada usuario viven en un directorio propio fuera del repo, indicado por la variable de entorno `AGENTE0_DATOS` (una carpeta = una persona; sugerida `Agente0_datos/<usuario>/`, una carpeta por persona junto al repo, no dentro; sin variable o dentro del repo, el agente no parte). Estructura y su creación: `python -m agente0 init` (ver `docs/contexto_completo.md` §9). El perfil del usuario 1 de partida está en `$AGENTE0_DATOS/origen/`. El agente no guarda credenciales en archivos: usa la sesión abierta del usuario en el navegador y, si un portal pide login, pausa. Se pide consentimiento antes de la primera acción externa en cada portal.

Navegador (D4): la extensión de Chrome sobre el Chrome real y la sesión del usuario. Ante CAPTCHA, login, 2FA, términos o campos imposibles, el agente pausa y pide intervención. Cada portal tiene un riesgo de bloqueo; los envíos van sin ráfagas y con límite diario por portal.

## Documentos

| Archivo | Para qué |
|---|---|
| `solo_lectura/flujo_agente_busqueda_laboral.md` | Requisitos: flujo v1.1 (diagrama, aprendizaje, autonomía). Fuente de verdad del comportamiento del agente |
| `docs/contexto_completo.md` | Diseño extenso del agente: operaciones, subflujo, aprendizaje, autonomía, entidades, pendientes, riesgos |
| `agente0/`, `tests/` | Código de apoyo para las skills (ruta de datos, estructura, ID de postulación, esquema de configuración, límites de tamaño de CV, registro de postulaciones, planilla de postulaciones, recordatorios, biblioteca de respuestas tipo, oportunidades, ranking, fuentes de búsqueda, compuerta de autonomía, edición de la configuración, simulación de configuración, conversión de renta, renta de mercado, registro de búsquedas, búsqueda por código en Get on Board, Chiletrabajos, Himalayas y Take a Luk con `python -m agente0 getonboard`, `chiletrabajos`, `himalayas` y `takealuk`, carriles por portal, resumen semanal, medición del aprendizaje y gasto de tokens por sesión) y sus pruebas de integración. Entorno: conda `revenAI`; `python -m pytest` |
| `$AGENTE0_DATOS/` (fuera del repo) | Datos de cada usuario (perfil, intereses, configuración, respuestas tipo, historial). Si el usuario trae material previo, queda en `$AGENTE0_DATOS/origen/` |
| `docs/onboarding.md` | Banco de preguntas del onboarding y operación "Actualizar perfil" |
| `docs/decisiones.md` | Decisiones tomadas y descartadas |
| `docs/tracking/todos.md`, `docs/tracking/done.md` | Plan secuencial (skill `/todos`) y registro de lo completado |
| `solo_lectura/` (local, no versionado) | Material previo del primer usuario (trabajo en ChatGPT, CV original). Insumo de diseño y de su perfil, no requisitos |

`solo_lectura/` no se edita, no se mueve, no se borra. Si el material previo contradice al flujo v1.1, manda el flujo.

## Multiusuario

- Ningún dato personal va en este archivo, en reglas, prompts ni código. Todo dato de un usuario vive en su perfil, y los perfiles no se mezclan.
- El primer usuario es el dueño del proyecto. Sus cifras, su historial y sus preferencias son de su perfil, no del agente.
- Este repo es público: los ejemplos de skills, docs, pruebas y mensajes de commit llevan valores inventados (fechas, montos, nombres, empresas), nunca los reales que se vieron en una sesión. La guardia `python -m agente0 privacidad` compara lo versionado con los datos privados del usuario (perfil, respuestas, planilla y la lista `$AGENTE0_DATOS/privacidad.txt` para lo que no esté ahí, como el empleador) y sale con error si encuentra algo; un hook de `.claude/settings.json` la corre antes de cada `git commit` y `git push` y los bloquea. Los hallazgos dicen archivo, línea y tipo, no el valor.
- No sacar aprendizajes ni respuestas de un usuario para otro salvo por el opt-in de D18: apagado por defecto y solo conteos agregados y anonimizados por categoría de respuesta y familia de cargo, nunca texto literal ni datos del usuario. El mecanismo no está construido; mientras tanto cada perfil aprende solo con lo suyo.

## Flujo

1. **Inicio**: ¿primera vez? Sí: onboarding (experiencia, intereses, configuración inicial con el nivel de autonomía). No: revisar recordatorios vencidos (`python -m agente0 recordatorio pendientes`, D15) y luego menú.
2. **Operaciones habituales** (seis):
   1. Actualizar perfil `(*)`: relato libre del usuario o preguntas de profundización, ver `docs/onboarding.md` §3.
   2. Actualizar postulaciones potenciales, que lleva al subflujo de postulación.
   3. Actualizar el estado de una postulación (con recompensa si hay un hito positivo). Las respuestas que llegan por correo se buscan con `revisar_correo` (solo lectura, bandeja y no deseado), también al partir la revisión semanal y en paralelo (un subagente) al partir cualquier postulación.
   4. Investigar mejoras del CV para ATS y actualizar el CV base `(*)`.
   5. Actualizar configuración `(*)`, incluida la autonomía.
   6. Editar respuestas tipo `(**)`.
3. **Subflujo de postulación**. Seguir `postular/SKILL.md` por etapas. Validar estado, empresa, renta, sesión, vigencia y requisitos visibles antes de adaptar el CV. Respetar la compuerta del portal para cada acción, auditar el CV y obtener revisión independiente cuando corresponda. Recalcular la compuerta y congelar la instantánea antes del clic. Confirmar solo con evidencia.

`(*)`: preguntar cada `X` días si se quiere actualizar (preguntar, nunca modificar solo). `(**)`: usar las respuestas tipo.

## Reglas que valen en todo nivel de autonomía

1. **Veracidad**: no inventar experiencia, renta, certificaciones, cargos, cifras ni resultados. Una palabra clave de la vacante no es una habilidad demostrada. Si falta evidencia, pedir al usuario.
2. **Autonomía = delegación (0–100 %), no permisos**. Ante CAPTCHA, fallas de login, términos de un sitio, campos imposibles o preguntas sin evidencia, pausar esa acción y pedir intervención, incluso al 100 %.
3. **Tres estados de envío**: formulario preparado, envío intentado, envío confirmado. "Postulado" solo con confirmación.
4. **Antiduplicación**: nunca reenviar una postulación ya completada sin instrucción expresa.
5. **Trazabilidad**: guardar una instantánea inmutable de lo enviado (CV, preguntas, texto literal de respuestas, evidencia) y bajo qué nivel de autonomía y aprobación.
6. **Aprendizaje**: un hito positivo (hoy, contacto para primera entrevista) crea **un solo** evento de recompensa, que se asocia a las versiones exactas de las respuestas enviadas. Es asociación, no causalidad. Sin castigo automático por silencio o rechazo. No cambia el perfil del usuario.
7. **Respuestas tipo versionadas**: el aprendizaje no modifica la respuesta base en silencio.
8. **Cambios de autonomía** aplican a lo pendiente y futuro; no autorizan envíos pasados.
9. **Datos sensibles**: aislar por usuario; credenciales de portales nunca en archivos del repositorio (usar `.env` o un gestor de secretos).
10. **Nombre de los CV que se suben a un portal**: el archivo se llama `cv_<nombre>_<apellido>_<cv_id>.pdf` (nombre y apellido del perfil en minúsculas). Nunca lleva el rol, la empresa ni la vacante, ni en el nombre del archivo, ni en la etiqueta que pida el portal, ni en la copia temporal que se haga para `file_upload`. El `cv_id` lo asigna `python -m agente0 cv id <carpeta del CV>` y la tabla que lo une con la vacante es la planilla de postulaciones (columna `cv_id`) y la instantánea, nunca el nombre. Es una regla del usuario que ya se incumplió una vez (Take a Luk, 2026-12-11): antes de `file_upload`, comprobar el nombre contra este patrón. Detalle en `.claude/skills/postular/formulario.md` §3.
11. **Máximo dos postulaciones activas por empresa**: si el usuario ya tiene dos postulaciones activas en una empresa (preparadas, intentadas, enviadas o en proceso; cualquier estado menos `FINALIZADA`), no se prepara ni se envía una tercera mientras sigan, aunque sea otra vacante o llegue por otro portal. Vale en todo nivel de autonomía. La vacante queda `POTENCIAL`, se informa y se retoma cuando una de las dos esté `FINALIZADA`; solo una instrucción expresa del usuario la levanta. En un lote, las vacantes de una misma empresa entran por prioridad hasta completar las dos. Si la empresa es confidencial o es una consultora de reclutamiento, comparar por cargo, ciudad y texto con las postulaciones previas y preguntar si no se puede descartar que sea la misma. El código lo aplica como condición siempre vigente `tope_por_empresa` en `autonomia evaluar` (bloquea la tercera por `slug_empresa`; el usuario la levanta con sus palabras: para una vacante con `juicios.tope_empresa_levantado`, o para una empresa en `compuerta.empresas_sin_tope`, que leen `ranking`, `carriles`, `autonomia evaluar` y `postulacion crear`). No ve las empresas confidenciales con otro nombre: esas las compara el agente.

Niveles de autonomía (D12): 0, 25, 50, 75 y 100 %; un valor intermedio se redondea hacia abajo. Las condiciones de auto-envío del usuario aplican al 75 %; al 100 % rigen solo las reglas siempre vigentes. Excepción a elección del usuario: con `compuerta.umbral_match_en_todo_nivel` el umbral de match bloquea el envío en todo nivel. Excepciones y tope de nivel por portal, límites diarios por riesgo de portal y aviso explícito antes de activar 100 %. Detalle en `docs/decisiones.md`.

## Decisiones de diseño

Las 18 de la Fase 1 (`D1` a `D18`) están cerradas y registradas en `docs/decisiones.md`, con su resumen en `docs/contexto_completo.md` §11. Una decisión cerrada se reabre solo por la condición que trae registrada. Las decisiones nuevas siguen la misma regla: presentar 2 opciones con tradeoffs, recomendar y esperar confirmación. No construir nada de la Fase 3 antes de cerrar las confirmaciones de las que depende (`[dep: ...]`).

## TO DO

Ver [`docs/tracking/todos.md`](docs/tracking/todos.md). Completados en [`docs/tracking/done.md`](docs/tracking/done.md).

## Cómo trabajar aquí

- Ir de menos a más: la versión mínima que haga el flujo con un usuario antes de construir para muchos. No construir infraestructura antes de validar que el agente produce entrevistas.
- Registrar decisiones en `docs/decisiones.md`. Datos nuevos de un usuario van a su perfil.
- Al trabajar con un usuario (por ejemplo preparar su CV o sus respuestas), leer antes su material de partida en `$AGENTE0_DATOS/origen/`, si lo hay: sus reglas de veracidad, contradicciones por confirmar y condiciones de auto-envío están ahí.
- Las preferencias personales de trabajo del dueño del proyecto van en `CLAUDE.local.md` (no versionado).
- **Autoeficiencia continua**: trabajar con contexto chico (lecturas parciales, llamadas agrupadas, subagentes solo si rinden, sin cargar referencias grandes si basta una página) y proponer `/clear` al volver de una pausa de más de una hora (por operación no rinde, B35). El gasto se valida **por tipo de proceso**, no solo por sesión: `python -m agente0 consumo procesos` (buscar por fuente, adaptar CV, postular por portal y tamaño de formulario, sueldos) y `consumo [N]`. Para que se pueda medir, la descripción de cada subagente parte con «Buscar», «Preparar postulación», «Adaptar CV», «Revisor», «Sueldos» o «Correo». Antes de cerrar, anotar en `docs/tracking/consumo.md` (sin datos del usuario ni empresas) y mejorar lo más caro: lo que no cambia el comportamiento se aplica y se informa; lo que lo cambia (modelo, compactación, frecuencia) se propone. El ahorro nunca recorta veracidad, compuerta, confirmaciones, instantáneas ni la guardia de privacidad.
