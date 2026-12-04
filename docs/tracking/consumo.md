# Consumo

En USD a precio de lista por modelo (no es lo que descuenta el plan; sirve para comparar). Se mide con `python -m agente0 consumo [N]` (sesiones) y `python -m agente0 consumo procesos` (por tipo).

## Costo por proceso (historial hasta el 25 nov)

| Proceso | Unidad | USD: mediana (rango) |
|---|---|---|
| Buscar vacantes | 1 fuente (26 casos) | 1,12 (0,32–2,42) |
| Buscar vacantes | corrida de 12 fuentes, ~2.400 resultados vistos | 18,7 (~0,77 por 100 vistos; ~0,22 por aviso leído) |
| Buscar vacantes | corrida de 10 fuentes con 2 días nuevos, ~540 vistos | 8,1 (~1,5 por 100 vistos) |
| Adaptar CV | 1 subagente (4 casos) | 0,94 (0,61–1,23) |
| Revisar CV | 1 subagente (6 casos) | 0,25 (0,20–1,04) |
| Preparar postulación | 1 subagente (11 casos) | 0,76 (0,27–3,52) |
| Postular | 1 envío confirmado, con sus subagentes (7 casos) | ~2,4 (0,47–7,7) |
| Sueldos | 1 rol y mercado (11 casos) | 0,53 (0,01–0,89) |

- El número de preguntas del formulario no explica el costo de postular con estos 7 casos. Los más caros son los que reconocieron un portal nuevo o corrigieron su perfil, y uno anterior al subagente por vacante, que carga trabajo de otras.
- Buscar tiene un costo fijo por fuente: cada subagente partía con ~39 k de contexto; desde el 1 dic (B32), ~23 k.

## Por vacante explorada y CV en el principal (historial hasta el 30 nov)

- Buscar (58 subagentes con registro, 9 sin él): 0,66 USD por 100 resultados vistos y 0,19 por aviso leído. Por fuente van de 0,19 a 5,73 por 100 vistos; la tabla sale con `consumo procesos` (`busqueda_por_fuente`).
- CV escrito por el agente principal (9 casos): mediana 0,41 (0,32–1,08), contra 0,86 en subagente propio (5 casos). No es comparable directo: al principal no se le cuenta lo leído antes ni el contexto que le queda.

## Rendimiento por fuente (20–30 nov, después de la primera pasada de cada una)

Costo: subagentes con registro de búsquedas, repartidos por resultados vistos cuando uno cubrió varias fuentes. Nuevas, Top y enviadas: según la primera fuente de cada oportunidad. El criterio «sobre ambos umbrales» no sirve para comparar: son 8 en total, ninguna registrada después del 22 nov.

| Fuente | USD | Nuevas | Entraron al Top | Enviadas | USD por entrada al Top |
|---|---|---|---|---|---|
| LinkedIn Jobs | 7,99 | 24 | 19 | 6 | 0,42 |
| Take a Luk (*) | 3,35 | 15 | 6 | 0 | 0,56 |
| Himalayas (*) | 4,11 | 4 | 3 | 3 | 1,37 |
| Chiletrabajos (*) | 5,25 | 6 | 3 | 1 | 1,75 |
| Get on Board (*) | 4,50 | 8 | 2 | 0 | 2,25 |
| Portales corporativos | 3,59 | 4 | 1 | 1 | 3,59 |
| Computrabajo | 5,03 | 5 | 1 | 0 | 5,03 |
| Laborum | 5,26 | 3 | 1 | 1 | 5,26 |
| Trabajando.com | 5,76 | 2 | 1 | 2 | 5,76 |
| Headhunters y executive search | 5,28 | 1 | 0 | 0 | — |
| BNE | 2,18 | 2 | 0 | 0 | — |
| Portales de empleo de empresas puntuales (2) | 1,81 | 0 | 0 | 0 | — |

(*) Por código desde el 28–29 nov; el USD histórico mezcla corridas manuales. Muestra chica (4 a 6 días por fuente) y LinkedIn aún arrastra rezago por su tope diario de páginas.

Navegador y web, USD estimados en 30 días (mediana de las últimas 3 corridas por fuente): hoy, cada 3 días, ~50. Propuesta descartada por el usuario el 1 dic (sigue cada 3 días), ~27: LinkedIn cada 3 días; Trabajando.com, Laborum, Computrabajo, portales corporativos y de empresas cada 7; headhunters cada 14. Es optimista: una corrida más espaciada lee más avisos.

## Sesiones

| Fecha | Etapas | USD | Mejora |
|---|---|---|---|
| 19–25 nov (línea base) | todo el historial | ~215 (~70 % agente principal) | cortar sesiones tras una tarea pesada |
| 25 nov (antes del cierre) | todos, actualizar_estado, guardar, medición por proceso y plan de eficiencia | 2,74 (sin subagentes; contexto máx 277 k) | comando por proceso con precios por modelo; falta evitar referencias grandes y partir el análisis en otra sesión |
| 26 nov (carriles) | preparar y postular: 4 subagentes en 2 carriles y 1 revisor, 2 envíos confirmados con ayuda del usuario; todos (la sesión partió el 25) | 7,97 (3,30 subagentes; principal contexto máx 237 k) | revisar el destino externo y los procesos en curso antes de lanzar (aplicado); no adaptar el CV si el formulario está tras una aceptación del usuario (aplicado con su aprobación) |
| 26 nov (`/postular100`) | todos y corrida completa: 10 subagentes de búsqueda, 8 de preparación y 5 revisores; 3 envíos confirmados (1 automático, 2 con aprobación); un corte por límite de uso a mitad | 25,69 al empezar el cierre (búsqueda 9,41; preparación 7,02; revisores 1,33; principal 7,92, contexto máx 359 k); ~8,6 por envío | ninguno de los 3 envíos salió de la búsqueda de ese día (2 días después de la anterior). Aplicado: leer exigencias del formulario antes del CV en los portales nuevos. Propuesto: buscar solo si la última búsqueda tiene 3 días o más, y postular en una sesión limpia |
| 27 nov (`/postular100`) | corrida completa con búsqueda al día siguiente: 10 subagentes de búsqueda, 7 de preparación o CV y sus revisores; 5 envíos confirmados y 1 sin verificar | 25,42 al cierre (búsqueda 9,93; postular 13,66; principal 8,54, contexto máx 392 k; 21 subagentes 16,88); ~5 por envío confirmado | solo 1 de los 5 envíos salió de la búsqueda de ese día. Aplicado: archivo de portal de Chiletrabajos y lecciones de Aira, Laborum y LinkedIn; pedir de una vez todo lo del usuario antes de preparar. Se mantiene la propuesta de buscar solo si pasaron 3 días |
| 27 nov (B30) | todos: comparación de 3 brazos en una fuente (Sonnet 1,25; Haiku 0,46; Sonnet esfuerzo bajo 0,46) | 3,58 al registrar (subagentes 2,17; principal 1,41, contexto máx 167 k) | Haiku descartado para buscar; esfuerzo bajo cuesta 36 % pero falta comprobar que no pierde vacantes. Cambio de modelo o esfuerzo: pendiente del usuario |
| 27–28 nov (B37, misma sesión que B30) | construir la búsqueda por código en Get on Board y 1 subagente de medición (0,71) | 6,29 acumulado de la sesión (subagentes 2,87; principal 3,42, contexto máx 252 k) | descubrir sin tokens: primera pasada 0,71 contra 1,25. Falta medir una corrida diaria; la sesión debió partirse tras B30 |
| 28 nov (B30, solo puntaje) | todos: 16 vacantes re-puntuadas a ciegas por 2 subagentes (Sonnet 0,61; esfuerzo bajo 0,29), descritos «Buscar» aunque no buscan | 1,90 al registrar (subagentes 0,89; principal 1,01, contexto máx 143 k) | esfuerzo bajo no concluyente (pierde 3 de 6 sobre el umbral, dentro del máximo de ruido visto); ahorro ~0,02 por vacante puntuada. Decidido: no cambiar. Excluir estos 2 subagentes de la mediana de buscar |
| 28 nov (B38, primera corrida real) | todos y 1 subagente «Buscar en Get on Board»: 378 avisos en la ventana, 19 conocidos, 10 leídos completos, 2 oportunidades bajo umbral, 17 vistas | 1,08 al registrar (subagente 0,68; principal 0,40, contexto máx 88 k) | la pasada de 30 días cuesta 0,68 contra una mediana de 1,12; 4 de los 10 avisos leídos se podían descartar por el título. Sin cambios hasta medir una corrida diaria |
| 28 nov (B39, sesión de construcción) | todos y 1 subagente «Buscar en Chiletrabajos» sobre copia: 194 avisos en la ventana, 10 conocidos, 6 leídos completos, 2 oportunidades bajo umbral, 8 vistas | 3,2 al terminar la prueba (subagente 0,75; principal 2,45, contexto máx 230 k) | por código cuesta 0,75 contra 0,95 y 1,19 de las dos corridas manuales anteriores del portal. Un término amplio trae ~8 de cada 10 líneas; sin cambios hasta medir uso real |
| 29 nov (B40, sesión de construcción) | todos y 2 subagentes sobre copia, primera pasada: «Buscar en Take a Luk» (1.054 avisos en la ventana, 20 conocidos, 22 leídos completos, 5 oportunidades bajo umbral, 17 vistas) y «Buscar en Himalayas» (3.433, 39 conocidos, 44 leídos, 3 oportunidades bajo umbral, 53 vistas) | subagentes 2,83 (0,98 y 1,85); principal ~4 al registrar, contexto máx 261 k | Take a Luk bajo las dos corridas manuales (1,04 y 1,41); Himalayas apenas bajo la más cara (0,92 y 1,97), con contexto de 348 k por el listado completo. Se paga una vez; falta la diaria. La sesión debió partirse entre construir y medir |
| 29 nov (`/postular100`, de noche) | corrida completa 2 días después de la anterior: 8 subagentes de búsqueda, 6 de preparación y 1 revisor para 3 CV; 1 envío confirmado en la noche y 1 a la mañana con la aprobación del usuario, 1 preparada, 3 sin formulario usable | 14,32 al registrar (búsqueda 7,06; postular 7,00; principal 2,88, contexto máx 242 k; 15 subagentes 11,44) | menos de la mitad de las corridas anteriores, pero ~7 por envío confirmado, sin contar la sesión de la mañana. El revisor en lote de 3 CV evitó dos arranques. Dos preparaciones se habrían evitado mirando el destino externo antes de lanzar (regla ya escrita que no se siguió) y un CV se adaptó antes de una acción que solo puede hacer el usuario. Se mantiene la propuesta de buscar solo si pasaron 3 días: ningún envío salió de la búsqueda de esta corrida |
| 30 nov (misma sesión, con el usuario presente) | 4 envíos más y 1 verificado: 3 subagentes de preparación y el resto en el agente principal | 22,04 acumulado (subagentes 13,02; principal 9,02, contexto máx 445 k; 17 subagentes); ~4 por envío confirmado de la sesión (5) | con las sesiones abiertas y el usuario respondiendo, salieron 4 envíos que de noche quedaron detenidos. El contexto principal creció por llenar formularios en la misma sesión larga: conviene `/clear` antes de la cola de la mañana |
| 30 nov (`/postular100`, mediodía, ~14 h después de la búsqueda anterior) | corrida sin envíos: 8 subagentes de búsqueda. Por código, primera corrida diaria: Get on Board 0,37, Chiletrabajos 0,33, Take a Luk 0,38, Himalayas 0,37 (1,45 las cuatro). Navegador y web: 5,01 (portales corporativos y headhunters 2,05, LinkedIn 1,17, Laborum y Trabajando.com 0,99, Computrabajo 0,80). 4 vacantes nuevas, ninguna sobre ambos umbrales | 8,39 antes del cierre (subagentes 6,46; principal ~2,0, contexto máx 178 k) | las fuentes por código cuestan un tercio de la mediana (corrida favorable: pocas horas de avisos nuevos). Lo caro y sin resultado fue portales corporativos y headhunters. Aprobado ese día: a diario solo las cuatro por código; navegador y web si pasaron 3 días |
| 30 nov (`/postular` de una vacante, noche) | todos: sin subagentes ni envíos; el usuario ya había postulado por su cuenta y solo se verificó y registró | 1,67 al registrar (principal, contexto máx 145 k; postular 1,16, registro 0,51) | lo caro fue buscar en el código cómo registrar un envío ajeno al agente; quedó escrito en `decisiones.md`. Revisar «Mis postulaciones» antes de preparar (lección en el archivo del portal) |
| 30 nov (B38, revisión de cobertura) | todos: sin subagentes; contraste por script de la búsqueda de la API de Get on Board contra el recorrido por categorías (71 pedidos, sin modelo por búsqueda) | 0,55 al cerrar (principal, contexto máx 94 k) | el contexto inicial (55 k) es la base del gasto de una sesión corta (ver B32); sin cambios |
| 30 nov (B31) | todos: sin subagentes; cruce del registro de búsquedas y del CV del principal en `consumo procesos`, con pruebas, y cierre con `/guardar` | ~1,5 al registrar (principal, contexto máx 181 k) | la regla de detección se ajustó dos veces mirando el historial; sin cambios |
| 1 dic (B32) | todos: sin subagentes; desglose del contexto inicial, 7 llamadas de prueba (~0,5 aparte) y ajustes | ~1,5 al registrar (principal, contexto máx ~134 k) | inicio sin interfaz de 37,1 k a ~28 k; `CLAUDE.md` de 5,3 k a 4,5 k |
| 1 dic (B32, medición interactiva) | todos y guardar: sin subagentes; medición del inicio con los transcripts y anotación | ~0,4 al registrar (principal, contexto inicial 38 k, máx ~70 k) | inicio interactivo de 54,6 k a 37,8 k; sin cambios |
| 1 dic (B32, subagente) | todos: 1 subagente de prueba sin herramientas, comparado con 10 del 30 nov, y cierre de B32 | ~0,4 al registrar (subagente 0,06; principal contexto inicial 38 k, máx ~62 k) | subagente de 39,0 k a 22,7 k; sin cambios |
| 1 dic (B33 y B34) | todos y guardar: sin subagentes; B33 aplazado, tabla de rendimiento por fuente y propuesta de frecuencia | ~0,9 al registrar (principal, contexto inicial 38 k, máx 111 k) | la propuesta de frecuencia (~50 a ~27 USD en 30 días) espera aprobación; nada aplicado |
| 1 dic (reordenar TO DO) | todos y guardar: sin subagentes; B33 pasa al final de su sección | ~0,3 al registrar (principal, contexto inicial 38 k, máx ~55 k) | sin cambios |
| 1 dic (cierre B34) | todos y guardar: sin subagentes; decisión de frecuencia y cierre de B34 | ~0,4 al registrar (principal, contexto inicial 38 k, máx ~73 k) | sin cambios |
| 1 dic (/postular100) | postular100: 4 búsquedas por código (Get on Board, Chiletrabajos, Take a Luk, Himalayas) y 5 preparaciones, una por vacante | ~11,6 al registrar (subagentes ~9,8; principal 1,75, contexto inicial 34 k, máx 162 k) | cada preparación ~1,8 con ~70 turnos y contexto 180 a 190 k, lo más caro; se repitieron turnos buscando dónde dejar el PDF para `file_upload` y se detuvo un subagente por una autorización que el principal podía pedir antes. Aplicado: lugar probado de la copia del PDF y la autorización previa de Chiletrabajos quedan en las skills. Himalayas devolvió 964 líneas dominadas por avisos de entrenamiento de IA por hora sin fit; propuesta, sin aplicar: ignorar esa empresa en el listado |
| 2 dic (B35) | todos: sin subagentes; línea base de envíos por contexto con los transcripts y `consumo envios` con su prueba | ~0,7 al registrar (principal, contexto inicial 36 k, máx ~90 k) | línea base de 12 envíos: 1,68 USD y 35 turnos por envío en el principal; el contexto explica poco (~0,009 USD por turno cada 100 k). Falta medir 5 envíos en sesión limpia; sin cambios |
| 2 dic (/postular100, fuentes nuevas) | postular100: 7 búsquedas (4 por código, con una caída, LinkedIn y 3 portales corporativos nuevos), 4 preparaciones (2 detenidas antes de adaptar por sesión o por pedir aprobación) y 2 revisores | ~17,3 al registrar (subagentes ~11,7 en 16; principal ~5,6 con 150 turnos, contexto inicial 34 k, máx 301 k) | lo más caro: la búsqueda de LinkedIn (~1,8, 47 turnos) y la de un portal corporativo con 30 páginas de listado (~1,6, 60 turnos), y las preparaciones (~1,5 a 1,8); el principal llegó a 301 k por el ida y vuelta con el usuario y dos envíos hechos en el principal (aprobación, instantánea, clic y confirmación). Propuesta, sin aplicar: los portales corporativos nuevos rinden poco (un aviso afín cada ~100) y se revisan siempre por pedido del usuario, así que conviene medir su rendimiento tras unas corridas |
| 3–4 dic (/postular100) | postular100: 9 búsquedas (Get on Board, Chiletrabajos, Himalayas por código; Take a Luk cayó en `listar`; 3 portales «siempre»; Computrabajo; Laborum y Trabajando.com; portales corporativos con 2 de empresa; headhunters) y 7 preparaciones, 3 reanudadas tras un corte por límite de uso; 0 envíos | ~17,3 al registrar (subagentes ~14,1 en 17; principal ~3,2, contexto inicial 34 k, máx 212 k) | cada preparación de ~1,6 a 1,7 llegó a un tope que solo el usuario puede levantar (login, reemplazo de CV del portal, renta, preguntas abiertas); 2 paradas por login se habrían visto antes con la sonda de sesión (BCI, destino externo de LinkedIn) y 1 duplicada (republicación en Computrabajo) con revisar «Mis postulaciones» antes de lanzar. Aplicado: lecciones en `portales/`. Propuesta, sin aplicar: antes de lanzar cada subagente, revisar sesión, destino externo y duplicado por cargo y localidad (no solo por ID) |
