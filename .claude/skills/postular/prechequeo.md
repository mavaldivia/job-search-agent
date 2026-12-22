# Antes de delegar una vacante (B47)

Solo el principal. Usa el plan vigente de `carriles` y las reglas de `SKILL.md`. Esta revisión no escribe estados, no adapta CV ni autoriza envíos. Lee el perfil activo y el material de origen. Cada comando recalcula el plan. Si cambia el ranking, vuelve a empezar.

1. Ejecuta `python -m agente0 carriles prechequeo`. Solo avanza por las filas con `falta`. Comprueba C12, consultoras y empresas confidenciales. En `restriccion` indica `tope_empresa`, `consultar_usuario` o `consentimiento` si corresponde. Si un posible duplicado es otra oferta, documenta la diferencia de ciudad, texto o código en `diferencia`. Un enlace idéntico queda bloqueado.
2. Para `falta=renta`, lee `mercado.md`. Ejecuta `python -m agente0 carriles prechequeo --rentas` con el lote por stdin. Incluye solo los datos de `renta` y restricciones conocidas, sin `web` ni `aplicar`. Se evalúa B24 en memoria. Ante un rango vencido, una conversión faltante o una omisión, resuélvelo según `mercado.md` antes de avanzar.
3. Solo con `falta=web` y consentimiento, sigue la lectura de `navegador.md` y consulta las indicaciones previas del portal correspondiente. Usa una pestaña propia por vacante. Revisa sesión, cierre, envío previo, destino real y las preguntas obligatorias visibles, incluidas las del final. Consulta el índice de respuestas y verifica la evidencia necesaria. No guardes pasos ni datos durante el prechequeo. Si el destino es externo, exige consentimiento y comprueba allí también los controles. Con sesión vencida, CAPTCHA, 2FA o bloqueo en el portal de origen, corta ese portal y anótalo en `pausas`. Si afecta solo al destino, indícalo en la vacante.
4. Ejecuta `python -m agente0 carriles prechequeo --observaciones` con el mismo lote por stdin, incluidas rentas y lecturas actuales. Incluso si no se pudo navegar, cierra la medición con las observaciones disponibles. No guardes números de identidad, credenciales, datos del formulario ni respuestas en el lote.

Ejemplo ficticio de la última pasada con una intervención pendiente.

```json
{
  "vacantes": {
    "id-del-plan": {
      "renta": {"rol":"Operaciones","seniority":"Lead","mercado":"Chile","presencialidad":"remota","evidencia":"Modalidad en el aviso"},
      "web": {"fecha":"2030-01-15","vigencia":"vigente","sesion":"no_requerida","destino":"externo_verificado","preguntas":"resueltas","intervenciones":["privacidad"],"evidencia":"Formulario activo con casilla obligatoria"}
    }
  },
  "pausas": {}
}
```

Usa la fecha local de hoy y evidencia observada. Un control omitido queda `sin_verificar`. No deduzcas que está resuelto.

| Campo | Valores |
|---|---|
| vigencia | vigente, cerrada, ya_postulada |
| sesion | activa, no_requerida, login, captcha, 2fa |
| destino | directo, externo_verificado, inaccesible |
| preguntas | resueltas, sin_visibles, falta_respuesta |
| intervenciones | lista de consentimiento, cuenta, terminos, privacidad, documento, perfil, reemplazo_cv, renta |
| pausas | mapa del nombre exacto del portal a login, captcha, 2fa o bloqueo |

Usa `sin_visibles` solo tras inspeccionar lo visible, por ejemplo si el siguiente paso exige adjuntar el CV. Si falla la carga del destino, usa `inaccesible`. El código aplica el nivel efectivo a renta y reemplazo de CV. Los demás permisos personales siguen vigentes en todo nivel.

- `lista` permite delegar la preparación. Pasa el ID, el portal, la evidencia mínima de los controles, el cuadre con su unidad y el tabId. Revalidar en la pestaña y aplicar `preparar.md` y `envio.md` antes de intentar el envío.
- `pendiente_usuario` se presenta agrupada por portal con acción, fit y brecha. Tras resolver, repite la revisión afectada.
- `bloqueada` queda en espera. No descartes por un bloqueo temporal. Las PREPARADA las retoma el principal por la cola. Verifica todo ENVIO_INTENTADO antes de un reintento.
- `descartada` es el diagnóstico del lote. Para registrar un cierre verificado, usa `oportunidad estado` a CERRADO. Para una omisión confirmada por B24, aplica `mercado.md`. No cambies estados con evidencia ambigua.
