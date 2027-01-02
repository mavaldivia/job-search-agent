# Piloto B48 · Laborum, Trabajando.com y LinkedIn Jobs

Usar solo con listados que ya puedas obtener y transferir a un archivo privado por el método autorizado del portal. Si hay que transcribir las tarjetas a mano, seguir con `listados.md`. Mantener el consentimiento, la frecuencia y la sesión del navegador. El CLI no navega, no verifica vigencia ni registra oportunidades.

1. Antes de cargar páginas, consultar `python -m agente0 busqueda listados` por stdin con la fuente, fecha local de hoy y las consultas exactas, inicialmente sin `paginas`. Comprobar los cupos globales y `desde_pendiente`. Un cupo nulo es ilimitado. No cargar si queda cero o hay un corte. No lanzar dos recorridos de una fuente.
2. Guardar solo datos de avisos en el archivo temporal, fuera del repo. Cada página lleva la hora real de inicio con zona local. Espaciar las cargas al menos un segundo, máximo 40 segundos por llamada. Verificar los cupos **antes** de cada carga y lectura. El CLI solo comprueba lo declarado. Ante login, CAPTCHA, 2FA, términos, bloqueo o cambio de formato, detener la fuente, registrar el motivo y avisar. No reintentar.
3. Ejecutar `python -m agente0 busqueda listados < "$lote"` sobre las páginas acumuladas. `siguiente` es el número que sigue, salvo fin o corte. Las filas de `avisos` contienen ID del portal, fecha, empresa, cargo, ubicación y pista. Las fechas desconocidas quedan nulas. Revisar las coincidencias por empresa y cargo, los avisos sin fecha y los que estén fuera de ventana según `listados.md`.
4. Leer las candidatas y verificar el enlace oficial y el botón de postulación. Registrar las vistas y oportunidades por la ruta habitual. Puntuar según `puntuar.md`. Conservar el ID para ubicar la tarjeta en el archivo. Contar cada alta una vez bajo la consulta que la originó.
5. Para cerrar, indicar en cada consulta `lecturas` y `nuevas` reales. Marcar `revisada` solo tras revisar todo. `desde` es el primer día **completo** que abarcó el filtro real. Usar `fin` solo al verificar el último resultado del filtro, nunca por una respuesta inesperada. En un corte, agregar `motivo_corte` a la última consulta, omitir las que no comenzaron y dejar las fechas pendientes. Ejecutar una vez `python -m agente0 busqueda registrar-listados < "$lote"`. Esto reemplaza únicamente el paso `busqueda consulta` para ese lote. Si la captura es inválida, anotar lo efectivamente recorrido por la ruta habitual sin duplicar registros.

Ejemplo ficticio de cierre tras revisar una página completa.

```json
{"fuente":"Laborum","fecha":"2026-05-09","consultas":[{"consulta":"Calidad","desde":"2026-05-06","paginas":[{"numero":0,"inicio":"2026-05-09T09:00:00-04:00","fin":true,"avisos":[{"id":123,"titulo":"Control de calidad","empresa":"Ejemplo","fechaPublicacion":"08-05-2026"}]}],"revisada":true,"lecturas":1,"nuevas":1}]}
```

| Fuente | Página inicial | Campos de cada tarjeta |
|---|---:|---|
| Laborum | 0 | `id`, `empresa`, `titulo`, `fechaPublicacion` en DD-MM-AAAA, `localizacion` |
| Trabajando.com | 1 | `idOferta`, `nombreEmpresa`, `nombreCargo`, `fechaPublicacion` ISO, `ubicacion` |
| LinkedIn Jobs | 1 | `id` numérico o `job-card-component-ref-<id>`, `empresa`, `cargo`, `publicada` ISO, `ubicacion` |

Omitir ubicación y fecha cuando falten. No convertir textos relativos en fechas exactas. Para comparar rutas, usar las mismas páginas y fechas, comparar IDs antes de registrar y contar las diferencias. No repetir cargas ni cierres.

**Prueba de cobertura.** En cada página del lote incluye `referencia` con los IDs del recorrido habitual sobre esa misma captura, como textos numéricos. Es opcional en la operación normal. Recoger todos los IDs, incluidos los descartados a simple vista. `busqueda listados` devuelve `comparaciones` por consulta y página, con los recuentos de ambas rutas, las ocurrencias faltantes y adicionales y los IDs omitidos en el resumen con su motivo (fecha cubierta, conocido o repetido). Comprobar también si alguna fecha ya cubierta es de una vacante nueva relevante. Si ambas rutas difieren, resolver las diferencias antes del registro; `registrar-listados` rechaza esa captura. Una comparación parcial solo acredita las páginas con referencia.
