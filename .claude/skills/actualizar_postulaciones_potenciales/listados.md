## 1. Descubrir

Piloto B48 en Laborum, Trabajando.com y LinkedIn Jobs. Si las páginas ya se pueden transferir a un archivo privado autorizado sin transcribirlas, ver [lote por navegador](lote_navegador.md) para comparar ambas rutas con una sola captura.

- `busquedas/registro.jsonl` (solo se agrega) guarda cada consulta hecha en cada fuente y cada vacante descartada a simple vista. De ahí salen la fecha de la última búsqueda por fuente, los tramos de fechas aún por revisar y el tope por corrida (`busqueda` en la configuración).

Se recorren **todas** las fuentes activas que tocan según esa frecuencia, también las de riesgo medio y alto, con el consentimiento por portal de D3 y los límites de D4. Para cada una y cada variante de consulta:

1. **Variantes**: salen de `intereses.md` (cargos de prioridad alta y secundarios) con sinónimos y traducciones (Lead, Manager, Jefe, Head; español e inglés). Cada variante es una consulta distinta y se guarda con su texto exacto.
2. **Cupo**: `busqueda cupo` con `{"fuente": "..."}`. Si `primera_pasada` es `true` (primer día de búsqueda en esa fuente), se recorre completa, sin tope, con lectura espaciada y pausa ante login, CAPTCHA o aviso de bloqueo. Si no, se respetan `paginas_restantes` y `lecturas_restantes` (`null` es sin tope); al agotarse, se corta y se registra.
3. **Qué fechas faltan**: `busqueda pendiente` con `{"fuente": "...", "consulta": "..."}` devuelve los tramos de fechas de publicación aún no revisados dentro de `ventana_dias`. Ordenar el listado por fecha, de lo más nuevo a lo más antiguo, y filtrar por fecha en el portal cuando se pueda; lo anterior al tramo ya está revisado y en las bases.
4. **Recorrer**: paginar hasta cubrir el tramo más antiguo, el fin de los resultados o el tope. Por página, enviar a `busqueda conocida-lote` una lista JSON de objetos `{"url": "...", "empresa": "...", "cargo": "..."}`. En el mismo orden, `null` indica un resultado nuevo y `coincide_por: url` una oportunidad o vista conocida que se salta sin releerla. Si coincide solo por `empresa_y_cargo`, comparar antes de decidir. Para el mismo aviso en otra fuente, sumarla con `oportunidad registrar`.
5. **Resultado nuevo**: descartar a simple vista solo cuando el título o el resumen del listado muestran un mal fit declarado en `intereses.md`; se guarda con `busqueda vista` (`{"fuente", "empresa", "cargo", "url", "motivo"}`) y no se lee. Un portal difuso trae cientos de avisos ajenos o de nivel analista: esos solo suman al `vistas` de la consulta, y `busqueda vista` se reserva para los plausibles (jefaturas, familias secundarias) y para los leídos pero no registrados. Todo lo demás se lee, se verifica (§2) y se puntúa (`puntuar.md`), y se conserva aunque el puntaje salga bajo.
   - **Fuera de ventana**: si el aviso trae una fecha de publicación anterior a `ventana_dias`, no se registra como oportunidad; queda como vista con su motivo y la fecha, y se informa al usuario si sigue vigente y encaja, para que decida si la quiere. Si la quiere, se verifica de nuevo hoy y se registra con su `publicada` (y `cierra_el` si lo trae): el código no filtra por ventana, así que entra al ranking como cualquier otra, con la brecha «fuera de ventana» anotada. La decisión vale para esa vacante, no cambia `ventana_dias`.
   - **Aviso leído a medias**: si no se leyó completo, `publicacion` lo declara entre corchetes y la evidencia lo dice; no se completa de memoria.
6. **Cierre de la consulta**: `busqueda consulta` con `{"fuente", "consulta", "paginas", "lecturas", "vistas", "nuevas", "cubre_desde", "motivo_corte"}`. `lecturas` son las publicaciones leídas completas; `vistas`, los resultados del listado; `nuevas`, las vacantes que pasaron al registro como oportunidad o vista. `cubre_desde` es el inicio del tramo más antiguo si se recorrió todo, o la fecha de la publicación más antigua a la que se llegó si se cortó (`motivo_corte`: tope, login, CAPTCHA o bloqueo). Si el portal no deja ordenar por fecha, `cubre_desde` es hoy: esa búsqueda no da por revisado nada.

Un portal con búsqueda difusa (miles de resultados para un término genérico) se recorre con consultas más específicas y, si aun así no cabe, se corta con `motivo_corte` explícito. Si el portal no ordena por fecha pero la consulta se leyó entera, `cubre_desde` es el inicio de la ventana: lo revisado es el conjunto, no el orden. Al leer páginas con scripts en el navegador, espaciar las cargas (al menos 1 s) y no pasar de 40 s por llamada.

Ante login, 2FA, CAPTCHA o aviso de bloqueo, pausar esa fuente, registrar el corte y avisar al usuario; no pedir ni escribir credenciales.

## 2. Verificar vigencia

Cada candidata se verifica en la fuente oficial: portal corporativo, LinkedIn oficial, portal confiable, agregador, en ese orden. Entra como activa solo con botón Solicitar o Apply y sin aviso de cierre; si la fuente oficial dice cerrada, es cerrada aunque el agregador diga abierta.

- Verificada: `registrar` con la `url` oficial y la `vigencia` de hoy.
- Cerrada y ya registrada: `oportunidad estado` a `CERRADO` con el motivo. Cerrada y nueva: no se registra.
- No se pudo verificar (login, CAPTCHA, sitio caído): no se registra; va en el informe como "sin verificar". Las ya registradas se muestran con la fecha de su última verificación y se revalidan las del Top en cada corrida.

```bash
python -m agente0 oportunidad registrar <<'EOF'
{"empresa": "...", "cargo": "...", "url": "<enlace oficial>", "vigencia": {"verificada_el": "AAAA-MM-DD", "fuente": "<dónde se verificó>", "evidencia": "botón Solicitar visible, sin aviso de cierre"}, "fuentes": [{"nombre": "...", "url": "..."}], "publicada": "AAAA-MM-DD", "cierra_el": "AAAA-MM-DD", "renta_publicada": 1000000}
EOF

python -m agente0 oportunidad estado <id> <<'EOF'
{"nuevo": "CERRADO", "motivo": "cierre visible en el portal"}
EOF
```

- `registrar` es idempotente: repetirlo actualiza la vigencia y suma fuentes, y no resucita una vacante cerrada o descartada. La `url` oficial fija el ID, el mismo que usará la postulación: registrar solo cuando ya se conoce el enlace oficial.

Para una candidata vigente, lee `puntuar.md` y corre `oportunidad evaluar <id>` por stdin con este formato.

```bash
python -m agente0 oportunidad evaluar <id> <<'EOF'
{"publicacion": "<texto literal de la vacante>", "criterios": {"<criterio>": {"puntaje": 0, "evidencia": "..."}}, "filtros": {"<filtro>": {"excluye": false, "motivo": ""}}, "brecha_principal": "..."}
EOF
```
