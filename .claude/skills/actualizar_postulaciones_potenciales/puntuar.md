## 3. Puntuar

Para cada vacante registrada sin evaluación vigente (o con la publicación cambiada), leer la publicación completa y seguir la ruta de registro de tu fuente:

- Criterios: los de `priorizacion.criterios`, cada uno de 0 a 100 con su evidencia (cita de la vacante y del perfil). Referencia: 0–30 débil, 40–60 medio, 70–85 sólido, 90 o más excepcional. Los iniciales de D11: eje tengo (`ajuste_experiencia`, `compatibilidad_tecnica`, `factibilidad`) y eje quiero (`liderazgo_crecimiento`, `remuneracion`, `industria_empresa`).
- Veracidad: el puntaje de "tengo" sale de evidencia del perfil, no de que la vacante repita palabras clave. Sin evidencia, el puntaje baja y la `brecha_principal` lo dice. Sin renta publicada, no inventarla: `remuneracion` se puntúa con el nivel del cargo y de la empresa, y se declara en la evidencia. `renta_publicada` solo si la vacante la publica, en la misma unidad que `renta_minima`.
- Filtros: `excluye: true` con motivo solo si la vacante lo incumple de forma clara (requisito obligatorio que falta, modalidad incompatible, seniority desalineado, cargo de mal fit).
- No repuntuar una vacante cuyo texto no cambió: el CLI conserva el puntaje.
- Para medir el rendimiento por familia, incluir `familia` en la evaluación cuando sea identificable a partir de las familias de `perfil/intereses.md`. Omitirla si la evidencia no permite identificar una familia única. En búsquedas por término de una familia concreta, se puede registrar también `familia` en la consulta.

- La evaluación exige todos los criterios de `priorizacion.criterios` y los filtros activos que califica el agente (`modalidad_ubicacion`, `seniority`, `requisitos_obligatorios`, `cargo_mal_fit`). `renta` y `empresa_excluida` los decide el código. Si el texto de la publicación no cambió, el CLI conserva el puntaje guardado (estabilidad de D11); `"forzar": true` solo cuando cambió el perfil y el usuario acepta repuntuar.
