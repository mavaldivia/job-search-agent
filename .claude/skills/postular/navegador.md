## 2. Navegador y sesión

Usa tu pestaña asignada o abre una nueva para la URL oficial. Solo lectura durante esta comprobación. No pulses botones que puedan guardar, enviar o crear una cuenta.

1. Revalidar la vigencia (botón de postular visible, sin aviso de cierre), con `find` o `get_page_text`. Si cerró, parar y reportarlo. Registrar CERRADO solo fuera del prechequeo.
2. Validar la sesión (el encabezado muestra al usuario, no "Sign in"), con `find` o `get_page_text`. Si se exige sesión y no hay, dejar la pestaña abierta en la vacante, reportarlo al principal o pedir al usuario que inicie sesión a mano. Nunca entrar por él.
3. Cookies, términos, alta, RUT, preguntas obligatorias sin respaldo o cambios de perfil que requieran permiso se dejan al usuario. Comprueba también el destino externo y pide consentimiento antes de acceder. Si algo falta, reporta fit, brecha y acción requerida. Si el portal reemplaza el único CV, por debajo de 100 % efectivo pide autorización antes de adaptar. Si exige el archivo para ver más preguntas, revisa primero todo lo visible.
4. Al preparar la vacante, una vez terminado el prechequeo, actualiza la vigencia verificada con `oportunidad registrar` sobre el mismo enlace oficial. Ante dudas o un posible envío previo detente. Repite `autonomia evaluar` al cambiar los juicios.

### Lectura económica del navegador

La navegación es lo que más tokens gasta, y casi todo es evitable: una captura completa o un `read_page` de la página entera cuestan mucho más que leer un campo. Orden de herramientas, de menor a mayor costo; usar la primera que alcance:

1. `get_page_text`: leer la vacante, el texto de las preguntas, la vista previa y el mensaje de confirmación. No muestra el valor de los campos.
2. `find`: ubicar un botón, un campo o un aviso concreto (devuelve hasta 20 referencias) en vez de leer la página. Devuelve también elementos ocultos (Computrabajo trae un «Postulado» con clase `hide` junto a «Postularme»): para vigencia, sesión o antiduplicación, confirmar con `javascript_tool` que el elemento está visible (`offsetParent` o `getClientRects().length`) antes de concluir.
3. `read_page` con `ref_id` del formulario o diálogo y `filter: interactive`. `filter: all` solo para ver preguntas ocultas o modales, y acotado con `ref_id`, `depth` o `max_chars`; nunca de la página entera.
4. Escribir con `form_input` por `ref`; leer el resultado con `javascript_tool` (`value`, largo, `checked`, texto del contador o del aviso de error). Esa lectura es la verificación de cada campo: no tomar captura para "ver cómo quedó" lo que se puede leer.
5. Clic con `ref` (o `scroll_to` con `ref`) en vez de coordenadas.
6. Captura, solo si lo visual es lo que importa: la evidencia de la confirmación (§4.5), la vista previa con el CV adjunto, un control personalizado cuyo estado no se refleja en el DOM (por ejemplo los de Aira) o decidir si hay CAPTCHA o login. Con `scale: 0.5` (cuesta un cuarto) o `zoom` sobre la `region` del campo, no a pantalla completa.

Además: encadenar con `browser_batch` los pasos que se pueden prever (llenar varios campos y leer sus valores en una sola ida), no repetir una lectura de una página que no cambió y recordar que las `ref` se pierden al navegar o al reacomodarse el formulario.

Para ensayar lecturas de solo lectura generadas por el CLI en una pestaña ya identificada, ver [piloto B49](lecturas_lote.md). Comparar el costo de transferir el script, ejecutarlo y leer la respuesta con el del recorrido habitual.
