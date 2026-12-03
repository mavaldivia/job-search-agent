# Chiletrabajos

Lecciones de postular en este portal. Léelo después de `SKILL.md` si la vacante es de Chiletrabajos.

- **Sesión**: sin ella la cabecera muestra «Ingresa a tu cuenta» y `/trabajo/postular/<id>` pide registro. Con sesión, la cabecera muestra el nombre del usuario.
- **Formulario de una página** (`/trabajo/postular/<id>`): `textarea#carta` (precargada), a veces `salary` numérico sin base, `input#cv` (name `att1`, admite `file_upload` por `ref`) y el botón `input[name=apply]`. No hay vista previa: el clic envía.
- **El CV es el único del perfil**: adjuntar uno al postular reemplaza el del perfil. Hace falta la autorización del usuario antes de adjuntar; conviene pedirla antes de adaptar el CV.
- **Carta precargada**: es la guardada en el perfil y puede traer afirmaciones que `perfil.md` no respalda. Es opcional: sin carta aprobada, dejarla vacía.
- **Confirmación**: «Postulacion exitosa». Historial en `/dashboard/postulaciones` (solo los últimos 30 días).
- El iframe oculto de reCAPTCHA no es un desafío; `#google_vignette` en la URL es publicidad.
- **Disponibilidad**: algunos avisos traen `input[name=disp]` (texto opcional) y la casilla `#dispoIn` «Inmediata». Marcarla solo si el perfil dice que la disponibilidad es inmediata.
- **Pausa entre envíos**: el portal admite varias seguidas; respetar igual la de la compuerta.
- **«Estás postulando con el CV que actualizaste hace N días»**: es el CV del perfil, que tras una corrida anterior suele ser el adaptado a otra vacante; sin adjuntar uno nuevo, saldría ese. El agente principal pide la autorización de reemplazar el CV antes de lanzar el subagente, para no gastar uno que se detenga. `input#cv` y el select `situacion_laboral` están ocultos hasta pulsar «click para actualizar».
- **Anuncio `#google_vignette`**: en `/trabajo/postular/<id>` puede aparecer un anuncio de pantalla completa que intercepta el clic en «click para actualizar» y abre una pestaña ajena; cerrarlo con su «Cerrar» (por coordenadas) antes de pulsar el enlace por `ref`. `form_input` con valor vacío limpia la carta precargada.
