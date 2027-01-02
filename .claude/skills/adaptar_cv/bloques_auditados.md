# Piloto de reutilización de bloques auditados (B51)

El piloto permite comparar una adaptación completa con otra que recupera fragmentos ya auditados de la misma familia e idioma. Mantener la ruta habitual de `SKILL.md` durante la comparación y mientras falta evaluar el ahorro neto. Ningún comando modifica el CV base ni escribe un CV adaptado.

## Registrar una versión para la prueba

Selecciona un fragmento reutilizable de `cv_ats.tex` en una oportunidad con su PDF, auditoría, resumen y aprobación terminados. Lee la auditoría, verifica la aprobación correspondiente y extrae del perfil los respaldos literales de cada afirmación. Utiliza la versión del CV base vigente, que debe coincidir con la que se usó para esa adaptación. Revisa la familia de cargo y el idioma. Una afirmación dependiente de una vacante específica solo sirve si se verifican sus condiciones en la vacante nueva.

`python -m agente0 cv bloque-guardar` recibe por stdin un bloque como este ejemplo ficticio.

```json
{"familia":"datos","idioma":"es","clave":"experiencia-prediccion","oportunidad":"empresa-cargo-abc123","version_cv":"2026-01-02","version_base":"2026-01-01","texto":"\\item Lideré un proyecto de predicción.","evidencias":["Proyecto de predicción, liderazgo confirmado."],"aprobacion":"Revisión de veracidad aprobada en resumen.md"}
```

El texto debe estar literalmente en el CV de origen y los respaldos en el perfil. La fecha de la carpeta base es insuficiente si el contenido se editó ese mismo día. El CLI compara la línea `Base SHA256: <huella>` del resumen de origen con la base vigente. Si falta o difiere, revisar expresamente cada afirmación contra el perfil y la base vigentes, incluida cualquier cifra reemplazada, y declarar el resultado y respaldo en `revalidacion_base` antes de registrar el fragmento histórico. Si una afirmación perdió vigencia, no registrar el fragmento. El registro conserva una versión privada con huellas del perfil completo, CV de origen, PDF, auditoría, resumen, CV base, su auditoría y límites. La comprobación de coincidencias textuales no acredita por sí sola la veracidad o la aprobación; el agente debe verificarlas. Al cambiar el perfil, cualquiera de los archivos o la versión base, se invalida la recuperación hasta revisar y guardar otra versión. Por ahora cualquier cambio de perfil requiere revisión, incluso si no afecta ese bloque.

## Comparar dos adaptaciones

1. Elegir una misma vacante y versión base. Preparar una adaptación completa por la ruta habitual y otra en una carpeta separada de prueba, con el mismo modelo, idioma y requisitos. No usar la copia de prueba en un portal.
2. En la segunda ruta, consultar `python -m agente0 cv bloques <familia> <es|en> --referencias` después de leer el perfil. La vista devuelve los fragmentos vigentes, sus marcadores exactos y las líneas de evidencia del perfil, evitando repetir las citas completas. Para recuperar el registro y la aprobación de origen, usar el mismo comando sin `--referencias`. Utilizar solo fragmentos cuya pertinencia se compruebe contra la vacante, el perfil y los límites. Escribir el marcador en una línea completa del borrador temporal, por ejemplo `<<BLOQUE:experiencia-prediccion:v1>>`. `python -m agente0 cv resolver-bloques <familia> <es|en> < borrador.tex > cv_ats.tex` lo expande al texto literal; falla si la versión cambió, el bloque perdió vigencia o se repite, o el marcador tiene formato incorrecto. Comprobar la salida del comando antes de usar el archivo. Comparar la redacción con la adaptación completa.
3. Aplicar todas las comprobaciones de formato, veracidad, lectura del PDF y auditoría de `SKILL.md`, incluida la revisión independiente o la aprobación que corresponda. Comprobar que el fragmento encaja en el bloque correspondiente, sin alterar cargos, hechos o atributos del perfil.
4. Registrar en `docs/tracking/consumo.md` los tokens y turnos totales por variante, costo de registrar y recuperar bloques, requisitos cubiertos, brechas, errores de veracidad, fallos de formato y PDF válido. Usar datos agregados de varias vacantes comparables. La recuperación solo se incorpora a la ruta habitual tras demostrar calidad equivalente y ahorro neto.
