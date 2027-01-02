# Agente0 · Pendientes de la revisión de Codex

Propuesta del 21 de diciembre de 2026. Complementa el [plan principal](todos.md) y conserva los identificadores B43–B52 de la revisión en el orden recomendado de ejecución.

**Objetivo experimental.** Reducir entre 30 % y 50 % el consumo por corrida comparable, manteniendo la cobertura de búsqueda, la calidad de las postulaciones y la trazabilidad. El ahorro está por validar.

**Límites.** Mantener la veracidad, el consentimiento, las aprobaciones, los límites por portal, la revisión del CV, la evidencia de envío y el aislamiento de datos. Respetar la [decisión del 21 de diciembre](../decisiones.md) sobre volumen, autonomía y CV hasta el cierre de la segunda ventana de medición, previsto para el 13 de enero de 2027.

## 1. Corregir el ranking y la medición · Prioridad crítica

- [x] **B43 · Unificar el límite de postulaciones activas por empresa**
  - El ranking y la simulación admiten una segunda vacante. Con dos activas, las siguientes quedan en espera hasta que se libere un cupo. Los carriles reservan por prioridad entre portales y la creación comprueba el tope con acceso exclusivo por usuario.
  - `python -m agente0 ranking revisar-descartes` lista los descartes de la regla anterior con los filtros y umbrales de hoy, sin cambiar estados. La vigencia y los posibles duplicados se revisan por separado antes de decidir un rescate.
  - **Criterio de cierre.** Probar cero, una y dos activas, una finalización y una excepción expresa. Con una activa se puede evaluar la segunda y se conserva la preferencia de aprobación al 75 %. La tercera queda `POTENCIAL` hasta que se libere un cupo. Listar los descartes históricos afectados para revalidarlos sin reabrirlos ni postular automáticamente.

- [x] **B44 · Atribuir el consumo a cada envío confirmado**
  - `consumo envios` cruza eventos e instantáneas, vincula el gasto del principal y los subagentes por oportunidad y separa el consumo compartido del que queda sin atribuir. `consumo procesos` usa el mismo recuento y excluye los costos desconocidos de las medianas. [Método y validación](consumo.md#consumo-por-envío-confirmado-b44).
  - **Criterio de cierre.** Cada confirmación con evidencia cuenta una vez, incluso si se reanuda una sesión. Un intento sin confirmar queda fuera. Probar envíos simultáneos, reintentos y confirmaciones delegadas. El desglose de consumo debe cuadrar con el total de la corrida.

## 2. Reducir el trabajo repetitivo · Prioridad alta

- [x] **B45 · Ofrecer salidas compactas del CLI** [dep: B44]
  - Se añadieron vistas opcionales para oportunidades, respuestas, ranking y configuración, lectura exacta de respuestas por ID y versión y `busqueda conocida-lote`. Las instrucciones de búsqueda y postulación ya utilizan estas vistas. [Mediciones y comparación del lote](consumo.md#vistas-compactas-del-cli-b45).
  - **Criterio de cierre.** Mantener compatibles los comandos actuales. Comparar bytes y tokens para el mismo conjunto de datos. Verificar que el lote devuelve las mismas coincidencias que las consultas individuales y distingue enlaces idénticos de posibles duplicados.

- [x] **B46 · Cargar instrucciones y contexto por etapa** [dep: B45]
  - Las guías de búsqueda y postulación se cargan por etapa, rol y portal. La guía de CV espera a que se resuelvan los bloqueos visibles. [Comparación de instrucciones y línea base](consumo.md#instrucciones-por-etapa-b46).
  - **Criterio de cierre.** Comparar contexto inicial y consumo total por tarea. Una vacante bloqueada antes del CV debe poder detenerse sin leer la guía de adaptación. Comprobar que las reglas obligatorias siguen disponibles en cada etapa.

- [x] **B47 · Detectar bloqueos antes de lanzar un subagente por vacante** [dep: B43, B46]
  - `carriles prechequeo` revisa datos locales, renta y observaciones de hoy antes de delegar. Las dos variantes al 100 % usan el resultado por portal. [Pruebas y medición](consumo.md#prechequeo-de-carriles-b47).
  - **Criterio de cierre.** Distinguir vacantes listas, pendientes del usuario, bloqueadas y descartadas con motivo. Medir lanzamientos evitados y costo del prechequeo. Un bloqueo temporal conserva la vacante y la compuerta vuelve a evaluarse antes del envío.

- [ ] **B48 · Extender la búsqueda por código a más portales** [dep: B47]
  - **Avance del 22 de diciembre.** El [piloto local](../../.claude/skills/actualizar_postulaciones_potenciales/lote_navegador.md) procesa páginas ya obtenidas en el navegador. Conservó los 125 IDs de la muestra reconstruida. [Medición y límites](consumo.md#listados-del-navegador-b48). Falta validar la transferencia directa, paginación en el portal y costo total en búsquedas reales con las mismas capturas, incluidos avisos que nunca llegaron a evaluarse.
  - **Avance del 23 de diciembre.** Comparación opcional de IDs página por página antes del filtro, con diferencias y motivos de omisión. Una captura que difiera de la referencia no se puede cerrar hasta revisarla. Lista para la comparación real.
  - **Validación del 23 de diciembre.** Reproducción de dos capturas históricas de los listados originales de Laborum y Trabajando.com: 23/23 IDs conservados, incluidas las tarjetas que el agente no llegó a evaluar. [Resultados](consumo.md#reproducción-de-capturas-reales-b48-y-b49). Falta comprobar la transferencia directa, la paginación y el costo completo en el navegador del usuario, cuyo servicio de acceso no estaba disponible.
  - Probar primero Laborum y Trabajando, luego LinkedIn, según los métodos permitidos por cada portal. Reutilizar `agente0/descubrimiento.py` para paginar, extraer, deduplicar y registrar. Reservar al modelo la evaluación de afinidad y los casos ambiguos.
  - **Criterio de cierre.** Comparar ambas rutas sobre los mismos listados, términos y fechas. Revisar cada vacante relevante omitida, medir tokens por oportunidad nueva calificada y comprobar que se respetan pausas, límites y cortes.

- [ ] **B49 · Reutilizar funciones de navegación por portal** [dep: B48]
  - **Avance del 23 de diciembre.** [Piloto de lecturas agrupadas](../../.claude/skills/postular/lecturas_lote.md) con pruebas locales de inventario, verificación, confirmaciones y listado de LinkedIn. Detecta cambios de vacante incluso cuando se conserva la ruta. [Medición](consumo.md#lecturas-agrupadas-del-navegador-b49): 78 % menos tokens en la respuesta del verificador frente a una lectura manual agrupada, pero la transferencia del script a través del modelo añade más consumo. Se mantiene la ruta habitual mientras falta validar el ahorro neto y la cobertura en el navegador real.
  - **Validación del 23 de diciembre.** El generador de listados de solo lectura cubre también Laborum y Trabajando.com. Sobre las dos capturas históricas reproducidas en Chromium conservó todos los IDs y el DOM. La salida se redujo 38,7 %; incluyendo el script en cada llamada aumentó el texto transferido. [Resultados](consumo.md#reproducción-de-capturas-reales-b48-y-b49).
  - Extraer los pasos repetidos de lectura de listados, detección de formularios, validación de campos y reconocimiento de confirmaciones. Devolver al modelo solo los campos pertinentes y agrupar las lecturas independientes.
  - **Criterio de cierre.** Reducir turnos y volumen de respuestas en recorridos equivalentes. Si cambia la página o la confirmación es ambigua, detener la acción y conservar el estado correcto sin repetir el envío.

## 3. Recuperar trabajo y medir resultados · Prioridad media

- [x] **B50 · Reanudar postulaciones interrumpidas sin duplicar acciones** [dep: B49]
  - **Validación local del 23 de diciembre.** La asignación de IDs de CV y las escrituras de la planilla quedan serializadas por usuario. `postulacion guardar-avance` conserva la preparación, las respuestas, la versión y huellas del CV y los pendientes. `postulacion reanudar` consulta primero el estado real y exige comprobar cualquier intento antes de volver a enviar. [Procedimiento](../../.claude/skills/postular/reanudacion.md) y [pruebas](consumo.md#reanudación-de-postulaciones-b50). La ruta funciona con la navegación habitual mientras se contrasta B49 en uso real.
  - Guardar por oportunidad el último paso verificado, las respuestas aprobadas, la versión del CV y lo pendiente. Revalidar la sesión y el formulario al retomar. Proteger la asignación de IDs de CV y la escritura de la planilla ante operaciones simultáneas.
  - **Criterio de cierre.** Simular una interrupción antes y después del clic de envío. Un `ENVIO_INTENTADO` exige verificación antes de cualquier reintento. Probar que dos carriles concurrentes conservan IDs únicos y todas las filas.

- [x] **B51 · Reutilizar bloques auditados de CV por familia de cargo** [dep: B50]
  - **Cierre del 23 de diciembre.** Comparación controlada con Sonnet 5.6 en dos vacantes comparables, cuatro adaptaciones completas y sus revisiones independientes. Los cuatro PDF se verificaron y los cuatro CV fueron aprobados por veracidad. La ruta experimental reutilizó 18 fragmentos, con costo de lista USD 1,149612 frente a USD 0,738921 de la habitual (+55,6 % sin contar el registro inicial). La revisión encontró seis requisitos cubiertos en la ruta experimental frente a diez en la habitual. Se conserva el procedimiento habitual y se deja el mecanismo de reutilización como piloto local. [Resultados del A/B](consumo.md#comparación-completa-b51).
  - El [piloto](../../.claude/skills/adaptar_cv/bloques_auditados.md) conserva versiones, huellas, referencias compactas y expansión literal. La vista compacta redujo los tokens de recuperación de cuatro bloques de 1.139 a 379. Se comprobó la vigencia de la evidencia y se mejoró la validación de los límites de sección en inglés. [Medición local](consumo.md#reproducción-de-un-fragmento-auditado-b51).
  - Versionar los bloques dentro de los datos privados de cada usuario y vincularlos a la evidencia del perfil. Adaptar solo lo necesario para cada vacante e invalidar los bloques cuya evidencia cambie.
  - **Criterio de cierre.** Comparar consumo y calidad con la adaptación completa en las mismas vacantes. Verificar sustento de las afirmaciones, revisión independiente cuando corresponda, límites de formato, PDF final e instantánea.

- [x] **B52 · Medir el rendimiento por fuente y primer contacto** [dep: B44, B51]
  - `python -m agente0 medicion rendimiento` cruza los registros de oportunidades, búsquedas, envíos confirmados y contactos con el consumo y las horas declaradas. Las consultas y evaluaciones nuevas admiten `familia`, y se puede complementar el histórico con `medicion/familias.json` privado. Se comprobó el reporte con registros reales y casos locales de varias fuentes, costo faltante y grupos inmaduros. [Método](consumo.md#rendimiento-por-fuente-familia-y-primer-contacto-b52).
  - Cruzar `agente0/consumo.py` con `agente0/medicion.py`. Mostrar por portal y familia de cargo las oportunidades únicas, las que cumplen umbrales, los envíos confirmados, los primeros contactos y el esfuerzo del usuario.
  - **Criterio de cierre.** Informar tokens por oportunidad calificada, por envío y por primer contacto, junto con el tamaño de muestra. Evitar contar dos veces vacantes con varias fuentes. Marcar las ventanas inmaduras o con datos insuficientes y dejar sin calcular las tasas sin denominador.

## Cómo comprobar el ahorro

1. Tras B44, fijar una línea base con `python -m agente0 consumo procesos` y `python -m agente0 consumo envios`. Separar las corridas completas de las que reutilizan el ranking.
2. Comparar un cambio a la vez sobre los mismos insumos, sin repetir envíos reales. Medir turnos, tokens de entrada, lectura y escritura de caché, salida y costo equivalente. Los USD de lista sirven para comparar y no indican el cobro del plan.
3. Registrar en [consumo.md](consumo.md) resultados agregados, cobertura, errores y limitaciones. Conservar los casos individuales en los datos privados. Cerrar cada tarea con sus pruebas y la evidencia de aceptación.
