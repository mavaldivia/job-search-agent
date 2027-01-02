# Recuperar una preparación (B50)

`postulacion guardar-avance <id>` guarda el último paso verificado en la carpeta privada de la oportunidad, incluso antes de crear una postulación. Conserva el portal, paso visto, respuestas literales ya documentadas según la compuerta, versión del PDF adaptado auditado y pendientes. El siguiente ejemplo es ficticio.

```json
{"portal":"Portal Ejemplo","paso_verificado":"Experiencia, paso 2 de 4; pendiente revisar preguntas de renta","respuestas":[{"pregunta":"Modalidad","texto":"Híbrida","respuesta_id":"modalidad","version":"v001"}],"pendientes":["Revisar pregunta de renta y confirmar adjunto"]}
```

La propiedad opcional `cv` es la ruta del PDF auditado de esta oportunidad. El comando guarda su ID, ruta y huellas del PDF y de `auditoria.md`. Omitir documentos de identidad, contraseñas, tokens de sesión y datos de acceso. Una propuesta por aprobar va en `pendientes`, con el texto que falta resolver. Guardar al concluir una etapa costosa o antes de detener la preparación. El registro reemplaza el anterior: incluir todo lo que sigue siendo utilizable.

Al retomar, `postulacion reanudar <id>` devuelve una acción según los estados reales.

- `preparar`. Iniciar la ruta normal, incluidos los registros anteriores a B50 sin avance.
- `revalidar`. Recuperar el paso, textos y versión del CV guardados. Confirmar sesión, destino, vigencia de hoy, pregunta exacta, valores actuales del formulario y permisos. Leer las versiones vigentes de las respuestas de biblioteca y comprobar los datos del perfil y las aprobaciones. Con `cv_coincide: true`, revisar también la auditoría y que los respaldos y requisitos sigan vigentes. Con `false`, resolver el archivo que falta o cambió antes de reutilizarlo. Si la sesión expiró, rellenar únicamente los campos que falten y se puedan verificar. Repetir la compuerta y la aprobación de envío cuando corresponda.
- `verificar_envio`. Hay un intento registrado. Revisar la confirmación, el historial del portal o el correo de esa vacante. Solo con evidencia positiva usar `postulacion confirmar`. Si hay evidencia de que el envío no ocurrió, registrarla con `postulacion fallido` y volver a comprobar la compuerta. Con incertidumbre, conservar el intento y pedir intervención.
- `detener`. La oportunidad está cerrada, descartada o la postulación ya avanzó.
- `revisar_registro`. Quedaron archivos de una operación local interrumpida. Revisar el historial y las instantáneas antes de recuperar el registro. Mantener la acción de envío detenida.

El avance describe una observación pasada. Antes de repetir acciones externas, revisar efectos que ya ocurrieron, incluidos adjuntos, cambios de perfil y pasos del formulario. El envío solo sigue con la instantánea y las comprobaciones de `envio.md`.

Si se interrumpió `postulacion confirmar` después de guardar la evidencia en la instantánea, ejecutar el comando de confirmación con el mismo tipo y detalle permite completar el estado local pendiente. La evidencia ya guardada se conserva.
