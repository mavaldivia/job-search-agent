# BNE (Bolsa Nacional de Empleo)

Lecciones de la primera vacante trabajada (2026-12-04, detenida antes de enviar).

- **No recibe un CV por postulación.** «Postular» en `/ofertas/<id>` envía el perfil estructurado del portal (datos curriculares) y no hay formulario ni vista previa, así que el envío es irreversible y sin control. No adaptar el CV ni presionar «Postular» sin haber leído antes el perfil del portal y contrastado lo que enviaría con `perfil.md`. Si el perfil está vacío o incompleto, parar y dejar la decisión al usuario (completarlo a mano o descartar el portal para ese tipo de vacantes).
- **Dónde mirar el perfil:** `https://www.bne.cl/postulante/home` muestra el indicador «Tu perfil» y el enlace «Ver postulaciones» (`/postulante/postulaciones`). «Mi perfil» (`/postulante/miPerfil`) tiene las pestañas Datos personales, Datos curriculares, Documentos relacionados CV y Generar CV. Guardar una experiencia respondió error 500 el 2026-11-23 (B28): no se sabe si hoy funciona.
- **Sesión:** la ficha `/ofertas/<id>` es la que refleja la sesión (muestra al usuario); `/login` y `/home` pueden mostrar «Iniciar sesión» aunque haya sesión. El menú de la ficha es el de empresa (Crear oferta, Mis ofertas) aunque el módulo activo sea postulante; la vista de postulante es `/postulante/home`. La sesión dura unos 27 minutos.
- **Renta:** el detalle dice «Reservado», pero el listado puede mostrar un tramo. No es una renta declarada por la empresa: no registrarla como `renta_publicada`, y contrastarla con la renta mínima antes de preparar.
- **Lectura:** los endpoints internos (`/api/postulante/...`) y `localStorage` con `javascript_tool` los bloquea el sistema de permisos: no repetirlos; leer solo por la interfaz.
