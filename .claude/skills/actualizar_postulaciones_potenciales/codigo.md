### Get on Board, Chiletrabajos, Himalayas y Take a Luk: por comando, sin recorrer el portal (B37, B39, B40)

Para estas fuentes, no navegar, no bajar páginas ni escribir scripts. `<fuente>` es `getonboard`, `chiletrabajos`, `himalayas` o `takealuk`.

- Get on Board recorre todas las categorías: no usa términos.
- Himalayas recorre por la API todo lo abierto a Chile: no usa términos. Tarda unos 12 minutos, más que el tope de un comando: el agente principal corre `listar` en segundo plano (`run_in_background`) antes de lanzar el subagente. La fecha es la de última actualización del aviso.
- Take a Luk recorre el listado de empleos en Chile (unos 2 minutos): no usa términos. La fecha del listado es aproximada; `leer` la corrige con la de la ficha.
- En Himalayas y Take a Luk lo que se registra como listado no vuelve a salir: revisar **todas** las líneas antes de `registrar`. La primera corrida trae miles de líneas en Himalayas y cerca de mil en Take a Luk; las siguientes, solo lo no listado.
- Chiletrabajos busca los términos guardados (`busqueda terminos`). Con la lista vacía, proponer una con los cargos y términos de `intereses.md` y las consultas ya registradas en esa fuente, y guardarla con `busqueda terminos-guardar` (JSON: lista de textos) solo con el OK del usuario; sin ese OK, la fuente se busca según `listados.md`. El comando sigue desde lo que cada término ya tiene cubierto y registra una consulta por término.

1. `python -m agente0 <fuente> listar > <archivo temporal>` (Chiletrabajos tarda unos minutos: `timeout` 600000) (en Himalayas reutilizar el archivo del principal, sin repetir el listado) y leer el archivo entero, por partes si no cabe en una lectura: una línea por aviso aún no revisado ni conocido.
2. Revisar todas las líneas y correr `<fuente> leer <n> <n> ...` con los que podrían encajar con `intereses.md`; ante la duda, leer. Los de mal fit claro por el título no se leen.
3. Si hay candidatas, puntuar según `puntuar.md`. Incluso sin candidatas, cerrar con **un solo** `<fuente> registrar` (JSON por stdin):
   ```json
   {"evaluaciones": [{"n": 1, "criterios": {"<criterio>": {"puntaje": 0, "evidencia": "..."}}, "filtros": {"<filtro>": {"excluye": false, "motivo": ""}}, "brecha_principal": "..."}], "descartadas": [{"n": 2, "motivo": "..."}]}
   ```
   `evaluaciones`: los leídos que quedan como oportunidad; el texto literal, la URL, el cierre y la vigencia los pone el código, no se copian. `descartadas`: solo los plausibles o leídos que no se registran; el resto cuenta como visto. El código rechaza puntuar lo que no se mostró con `leer` y no registra un aviso cerrado o sin verificar.
4. Renta: la de Get on Board y la de Himalayas vienen en moneda extranjera y solo sirven de evidencia para `remuneracion`. La de Chiletrabajos viene en CLP mensual sin decir si es líquida o bruta: agregar `renta_publicada` a esa evaluación solo si el texto del aviso la declara en la unidad de `renta_minima`.
5. Si el comando corta (portal caído o cambiado), informar; no completar a mano.
