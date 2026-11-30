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
- Buscar tiene un costo fijo por fuente: cada subagente parte con ~37 k de contexto.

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
