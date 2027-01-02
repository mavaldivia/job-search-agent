## 0. Preparación

0. Si el nivel vigente es 100, el último cambio de `configuracion/autonomia.jsonl` menciona `/postular100` o `/postula_sin_buscar100` y esta no es esa corrida, quedó interrumpida: volver primero a su campo `de` y avisar.

1. Lee `oportunidad ver <id>` y `postulacion reanudar <id>`. Solo sigue con una POTENCIAL nueva o una PREPARADA vigente. Si sale `verificar_envio`, sigue el cierre de `envio.md` sin presionar otro botón; si sale `detener` o `revisar_registro`, informa y detente. Con `revalidar`, lee `reanudacion.md` antes de utilizar el trabajo recuperado. Contrasta duplicados y el tope de empresa con el historial y el perfil (C12), incluidas consultoras y empresas confidenciales.
2. Revisa `publicacion.txt`, las reglas de origen y las secciones pertinentes del perfil (E6 a E13). Comprueba que el portal figure activo en `fuentes listar` y tenga consentimiento. Si falta, pide aprobación antes de incorporarlo o navegar.
3. Consulta el nivel y los límites de §1. Reutiliza el cuadre vigente del principal si los datos coinciden. Si falta, aplica `mercado.md` antes de navegar. Revalida si cambian la vacante o la renta.

## 1. Compuerta de autonomía (D12)

1. Armar los juicios que solo tú puedes dar, cada uno con su evidencia:
   - `seniority.valor`: el nivel del cargo tal como lo dice la publicación. Se compara con `compuerta.seniority_permitido` de `configuracion ver --seccion compuerta`.
   - `ubicacion.valor`: una de las `compuerta.ubicaciones_permitidas`, o la que corresponda si ninguna calza.
   - `cv_auditado.cumple`: la auditoría de veracidad de `cv/<fecha>/auditoria.md` quedó aprobada.
   - `respuestas_documentadas.cumple`: cada pregunta del formulario tiene respuesta en la biblioteca o dato confirmado del perfil. Lo que no esté (renta en otra moneda, preguntas abiertas nuevas) no cuenta como documentado hasta que el usuario apruebe ese texto en el chat.
   - `tope_empresa_levantado` (opcional): solo si el usuario, de forma expresa, pidió postular a una empresa que ya tiene dos activas (regla 11); va con sus palabras. Si el levantamiento vale de forma permanente para la empresa, se guarda en `compuerta.empresas_sin_tope` (empresa → sus palabras, con `configuracion editar`; el mapa se reemplaza completo) y ya no hace falta repetirlo. Sin ninguno de los dos, `tope_por_empresa` bloquea.
2. `python -m agente0 autonomia evaluar <id>` con `{"portal": "<nombre en fuentes>", "juicios": {...}}`. Devuelve `nivel_efectivo` (con el tope del portal), `acciones` (`cv`, `respuestas`, `formulario`, `envio`), `condiciones`, `bloqueos` y `motivos`. Mostrarle al usuario el nivel efectivo y, si es menor al configurado, por qué.
3. Repetirlo cuando cambie un juicio (por ejemplo, al leer el formulario y saber si hay preguntas sin respuesta). Antes de conocer el formulario, `cv_auditado` y `respuestas_documentadas` pueden ir sin juicio: el resultado `no_evaluada` sirve solo para ver el nivel y los límites.
4. **Bloqueos**: no se continúa con esta vacante hasta resolverlos. Vigencia no verificada hoy: revalidar en el portal. CV sin auditoría o respuesta sin documentar: pedir la decisión al usuario. Empresa excluida, tope de empresa sin excepción o ya postulada: parar. `umbral_match` como bloqueo (`compuerta.umbral_match_en_todo_nivel`): parar sin adaptar el CV; la vacante queda `POTENCIAL` y solo cambia si el usuario cambia su umbral o aparece evidencia nueva para puntuarla. Límite diario: dejar la vacante pendiente hasta mañana. Pausa entre envíos (`espera_segundos`): esperar o dejar la vacante en la cola; no saltarse la pausa.
5. **Qué hacer según `acciones`**:
   - `aprobar`: mostrar lo que se hará y esperar el OK del usuario.
   - `aprobar_nuevas` (respuestas al 50 %): usar sin preguntar las respuestas aprobadas de la biblioteca; mostrar para aprobación las armadas por ti, las nuevas y las sensibles (renta, datos personales).
   - `automatico`: hacerlo sin preguntar, siempre dentro de las pausas de D4.
6. **Cola de aprobación**: si `acciones.envio` es `aprobar` (por nivel, tope del portal, excepción o condición de preferencia incumplida al 75 %), dejar todo preparado, mostrar el resumen con los `motivos` y esperar el OK explícito. Guardar el avance según `reanudacion.md`. Si el usuario no aprueba ahora, la postulación queda `PREPARADA` y se retoma con `/postular <id>`. No hay segundo plano (D1).
