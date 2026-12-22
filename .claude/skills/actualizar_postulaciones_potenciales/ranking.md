Al juntar los reportes, el principal busca duplicados entre fuentes por empresa y cargo normalizados (el mismo aviso con la empresa escrita distinto) y los consolida; dos subagentes que registran la misma vacante a la vez pueden pisar la lista de fuentes de una de las dos, así que repasa `oportunidad listar --resumen` y consulta `oportunidad ver <id>` para esos casos.

- `ranking generar` descarta con motivo las que incumplen un filtro, pasa a `EN_POSTULACION` las que ya tienen postulación, y deja en `pendientes` las que aún no tienen evaluación vigente. Con una activa en la empresa, la segunda puede entrar al Top. Con dos, informar las de `en_espera_empresa`: siguen `POTENCIAL` y se reconsideran al generar el ranking tras liberarse un cupo. Para revisar descartes de la regla anterior usar `ranking revisar-descartes`; comprobar vigencia, duplicados y filtros antes de proponer un rescate al usuario.

## 4. Ranking y presentación

1. Si todo está evaluado, `ranking generar --compacto` una sola vez. Si `pendientes` trae IDs, evaluarlos y generar de nuevo.
2. Mostrar la tabla del Top: posición, cargo y empresa, quiero, tengo, total, cumple umbrales, vigencia (fecha de verificación), fuente y enlace, brecha principal. Los dos ejes siempre por separado. Contribución por criterio si el usuario la pide.
3. Fuera del Top (`fuera_del_top`): las evaluadas y vigentes que no entraron, con sus dos ejes y si cumplen los umbrales. Si el usuario sube el Top o baja los umbrales, reaparecen sin volver a buscarlas. Luego, por fuente: la última búsqueda y las consultas distintas (`busqueda resumen`) y lo de esta corrida (vacantes nuevas, descartadas a simple vista y dónde se cortó).
4. Después: cambios respecto de la lista anterior (`NUEVA`, `SUBE`, `BAJA`, `SIN_CAMBIOS`, y las `salidas` con su motivo), las `descartadas` con su motivo (el usuario puede rescatarlas), cierres próximos (`cierra_el`), orden de ataque y las "sin verificar". El puntaje no es una probabilidad de entrevista.
5. Calibración de U4: mostrar cuáles cumplen los umbrales y cuáles no, e invitar al usuario a revisarlos con este primer ranking, antes de cualquier envío automático. Los umbrales y pesos se cambian en `configuracion.json`, nunca en código.

## 6. Acciones del usuario sobre el ranking

- Descartar una vacante: `oportunidad estado` a `DESCARTADO` con motivo "decisión del usuario".
- Rescatar una descartada: `oportunidad estado` a `POTENCIAL`; el código no la vuelve a descartar por filtros.

- Para postular a pedido del usuario, pasar a `postular`. La búsqueda por sí sola termina aquí.
