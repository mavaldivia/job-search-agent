# Teamtailor

Lecciones de postular en portales de empleo de empresas hechos con esta plataforma. Léelo después de `SKILL.md` si el formulario es de Teamtailor.

- **Privacidad implícita**: algunos avisos no traen casilla y el envío acepta la política de privacidad; pedir el permiso antes de enviar. El CV queda en los servidores apenas se selecciona.
- **Banner de cookies sobre «Enviar solicitud»**: el clic cae en el banner y no envía, sin error. Rechazar las cookies innecesarias antes de enviar.
- **Verificar la subida** por el nombre del archivo visible: `files.length` vuelve a 0 tras `file_upload`.

- **Teamtailor (portales de empleo de empresas)**: «Enviar solicitud» abre el formulario en un diálogo de la misma página; `read_page` con filtro `all` lista los campos (no lo leas entero: el selector de países pesa decenas de miles de caracteres; usa `ref_id` del formulario con `filter: interactive`) y `form_input` los llena. Las preguntas de renta son una barra con paso de 500 (CLP y USD) cuyo valor real es el de la barra, no el del número que se ve: tras escribirlo, leer con `javascript_tool` el `input[type=range]` y comprobar que quedó el monto aprobado; si el paso lo mueve (por ejemplo 2.300 a 2.500), pedir al usuario que elija entre los dos valores permitidos antes de enviar. El CV se sube con `file_upload` sobre el campo de archivo (una copia con el nombre `cv_<nombre>_<apellido>_<cv_id>.pdf`, sin rol ni empresa, mismo hash) y el formulario trae casillas de privacidad obligatorias, que se marcan solo con el permiso expreso del usuario. Confirmación: página «Gracias por la solicitud». La oferta de «Conectar» posterior es crear una cuenta: no se toca.
- **Portal de empresa con preguntas propias** (visto el 2026-12-02): las respuestas Sí/No y de nivel son radios (`a[i][boolean]` con `true`/`false`, `a[i][choice]` con 1, 2, 3) que se marcan con `click()` por JS y se verifican leyendo `checked`; el campo de renta es `type=number` y se llena con el número solo. El banner de cookies tapa el botón de enviar: «Rechazar cookies innecesarias» primero. La confirmación es «Gracias por la solicitud» con el paso «Solicitado» completo.

## Lecciones del 2026-12-02 (formulario embebido desde Himalayas)

- `himalayas.app/apply/<código>` redirige a `careers.<empresa>.com/jobs/<id>`, un Teamtailor embebido que carga el formulario con «Apply for this job». El primer clic no abre el diálogo hasta pasar el banner de cookies (elegir lo mínimo) y hay que repetirlo.
- La casilla de privacidad es obligatoria y la acepta el usuario; la de «contactar por ofertas futuras» es opcional. El estado de las casillas se lee con `javascript_tool` (`input[name^="candidate[consent"]`, `checked`): `find` llegó a decir «sin marcar» con ambas marcadas. Si aparecen duplicados con `checked: false`, son los campos ocultos del formulario.
- La dirección es un autocompletado de Google Places: se escribe «ciudad, región» y se hace clic en la primera sugerencia; con eso se llenan solos ciudad, región, país y coordenadas.
- La URL con parámetros `utm` puede hacer que `javascript_tool` devuelva «BLOCKED: Cookie/query string data»; en esta corrida respondió bien al leer el formulario y al enviar.
- `file_upload` rechazó la ruta de la carpeta de datos: se copió el PDF a una carpeta temporal ignorada por git y se borró después. Teamtailor guarda el CV en su servidor al subirlo (`resume_remote_url`).
- Confirmación: página `/applications/<id>/thanks` con «Thanks for applying». Su invitación a «Connect» (crear un perfil más rico) no se toca.

## Lección del 2026-12-13

- Con un aviso para varias ciudades, «Ubicaciones» son casillas obligatorias (`candidate[location_ids][]`). Algunos formularios no traen casilla de privacidad: «Enviar solicitud» la acepta.
- **Himalayas → Teamtailor** (2026-12-17): el formulario abre directo en `/jobs/<id>-<slug>/applications/new`, sin Cloudflare, y `get_page_text` ya lista las preguntas. El teléfono es intl-tel y arranca en Brasil: escribir `+56...` cambia la bandera solo. Región y país son selects propios: clic en el campo de búsqueda antes de escribir. Volcar `form.elements` trae miles de radios de países: filtrar. `javascript_tool` queda bloqueado por la query; leer con `find`, `read_page` y capturas. El campo «Cover letter» es un `textarea` que `form_input` llena por su ref. La casilla de privacidad es del usuario.
