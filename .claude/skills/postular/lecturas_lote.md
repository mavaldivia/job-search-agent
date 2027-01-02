# Piloto B49 · Lecturas agrupadas

Usar en la pestaña autorizada de la vacante cuando ya se conoce el portal, la URL y el ámbito exacto del formulario o listado. El generador `python -m agente0 navegador script <modo>` recibe JSON por stdin y devuelve JavaScript de solo lectura. Ejecutarlo en la pestaña actual con la herramienta JavaScript autorizada. Si el JS debe pasar por el modelo, incluir ese costo en la comparación.

- `host` y `ruta` son el dominio y pathname exactos de la página. En páginas que cambian de vacante o consulta por query string, indicar los parámetros públicos que identifican el contenido (`parametros`, como `currentJobId`, `keywords` y `start` en LinkedIn); un valor nulo comprueba que el parámetro está ausente. No incluir tokens de sesión.
- `ambito` es un selector único y visible. Usar `ancla` con el selector y texto exacto de la vacante o paso actual cuando la URL no lo identifica. Ante cambios de página, ámbito ambiguo, controles personalizados, marcos o valores inesperados, volver a la lectura habitual. Nunca repetir un envío para comprobarlo.
- Comprobar login, CAPTCHA, términos, bloqueos y sesión según [navegador.md](navegador.md) antes de seguir. La lectura agrupada no modifica el formulario ni sustituye las aprobaciones.

## Inventariar y verificar

```bash
python -m agente0 navegador script formulario <<'EOF'
{"host":"www.linkedin.com","ruta":"/jobs/view/123","ambito":"dialog","ancla":{"selector":"dialog h2","texto":"Contacto"},"cantidad":20}
EOF
```

`formulario` devuelve filas con ID, nombre, tipo, etiqueta, marcas y datos mínimos del control. El texto libre se indica como vacío o lleno. El archivo se indica por cantidad de adjuntos; se muestran las primeras ocho opciones de un select. Revisar los controles ocultos, personalizados, inválidos y los marcos. Para grupos largos, usar `desde` y `cantidad` (hasta 50), comprobar que se leyó el total y revisar diferencias entre tramos.

```bash
python -m agente0 navegador script verificar <<'EOF'
{"host":"www.linkedin.com","ruta":"/jobs/view/123","ambito":"dialog","ancla":{"selector":"dialog h2","texto":"Contacto"},"campos":[{"selector":"#ciudad","etiqueta":"Ciudad","valor":"Centro"},{"selector":"#disponible","etiqueta":"Disponibilidad","tipo":"marcado","valor":true}]}
EOF
```

`verificar` compara los textos aprobados o selecciones esperadas en una sola lectura. Devuelve un resultado por campo, en el mismo orden. Los tipos admitidos son `valor` (texto), `marcado` (booleano), `opcion` (texto visible de una opción única) y `archivo` (nombre exacto del adjunto). Verificar manualmente todo resultado distinto de `coincide`, datos personales y controles que no se puedan identificar de modo único. Para el CV, comprobar también la versión y el PDF local auditado.

## Reconocer confirmaciones

`confirmacion` usa los mismos parámetros de página y selectores para localizar mensajes documentados de Laborum, Trabajando.com, LinkedIn, Chiletrabajos, Computrabajo y Buk. `mensaje_visible` es un indicio para la verificación habitual: seguir [envio.md](envio.md), comprobar que corresponde a la vacante, leer la lista de postulaciones y guardar evidencia. Con `revisar` o confirmación ambigua, conservar `ENVIO_INTENTADO` y seguir el procedimiento de comprobación sin reenviar.

## Listados visibles

`listado` reconoce las tarjetas de LinkedIn con `componentkey=job-card-component-ref-<id>` y, en Laborum y Trabajando.com, enlaces de avisos dentro del ámbito declarado. Devuelve el total de tarjetas visibles y pares de ID y texto de tarjeta. Detenerse ante identificadores repetidos, enlaces inesperados o ámbito de tarjeta ambiguo. Si la lectura abarca varias tandas, comparar `ids_pagina` de todas ellas, comprobar que el total de pares coincide y volver a la interfaz si cambia. La presencia de una tarjeta no acredita que se haya llegado al final del filtro. Para el piloto B48 seguir [lote_navegador.md](../actualizar_postulaciones_potenciales/lote_navegador.md). La prueba local incluye los dos adaptadores nuevos, cuya validación en el navegador del usuario sigue pendiente.
