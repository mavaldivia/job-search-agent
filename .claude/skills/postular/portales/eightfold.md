# Eightfold (`<empresa>.eightfold.ai/careers/apply`)

Lecciones de los formularios de Eightfold. Léelo después de `SKILL.md`.

- No pide cuenta y es una sola página: CV, contacto, preguntas y casillas de consentimiento. Tiene reCAPTCHA invisible: si muestra un desafío, lo resuelve el usuario.
- **Subir el CV abre un consentimiento de privacidad** que solo acepta el usuario; con «Cancel» el archivo no queda adjunto.
- **«Save my answers for future applications» viene marcada**: desmarcarla.
- El campo de región aparece recién después de elegir el país. Las `ref` y algunos id cambian cuando la página se vuelve a dibujar.
- Correo y LinkedIn pueden quedar vacíos con `form_input`: hacer clic en el campo, teclear y leer el valor.
- Después de subir el CV, la región puede quedar vacía aunque país y ciudad estén llenos; el error solo se ve como «1 error found» en el menú lateral. Elegirla y releer los campos antes de enviar.
- Envío probado (2026-12-23): «Submit application» envía sin vista previa y la confirmación es «Thank you for your application» en `/careers/apply/success`.
