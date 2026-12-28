---
name: postula_sin_buscar100
description: Corrida de Agente0 con autonomía 100 % solo mientras dura, que postula a las prioridades del ranking vigente sin volver a buscar vacantes en el mercado. Muestra el aviso de D12 y pide confirmación, activa 100 %, postula al Top ya guardado y vuelve al nivel anterior. Usar cuando el usuario invoque /postula_sin_buscar100 o diga «postula a lo que ya tengo, sin buscar más».
---

# postula_sin_buscar100

Variante de `postular100` sin el paso de búsqueda. Diseño: D12 y la decisión del 2026-12-04 en `docs/decisiones.md`. Esta skill es genérica: no lleva datos de ningún usuario. Solo encadena otras skills; sus reglas rigen completas.

Qué no hace: no corre `actualizar_postulaciones_potenciales`, no consulta fuentes ni portales para buscar, no corre `ranking generar` ni `investigar_terminos`. El universo es el Top del último ranking (`ranking ultimo --compacto`); no se postula fuera de él. `investigar_mercado` corre solo para una combinación de renta que venció, como en `postular/mercado.md`.

## 1. Comprobar el ranking, confirmar y activar

1. Comprobar `AGENTE0_DATOS` y correr `python -m agente0 carriles`. Si dice que no hay ranking, parar y ofrecer `/postular100` o `actualizar_postulaciones_potenciales`. Si no hay vacantes de hoy ni en cola, decirlo y terminar sin activar el 100 %.
2. Leer el nivel vigente con `python -m agente0 configuracion ver --seccion autonomia` (es el **nivel previo**). Si ya es 100 y el último cambio de `configuracion/autonomia.jsonl` menciona `/postular100` o `/postula_sin_buscar100`, quedó de una corrida interrumpida: el nivel previo es su campo `de`.
3. Mostrar completo `python -m agente0 autonomia aviso 100` y pedir confirmación con `AskUserQuestion` (autocontenida), diciendo la fecha del ranking (`ranking` de `carriles`) y cuántas vacantes entran. Invocar el comando no es la confirmación: se pide en cada corrida. Si no confirma, ofrecer la corrida al nivel previo o terminar.
4. `python -m agente0 configuracion editar` con `{"cambios": {"autonomia": 100}, "confirmacion": "<sus palabras> (/postula_sin_buscar100, solo esta corrida; al terminar vuelve a <nivel previo> %)"}`.

Con el nivel activo, lanza en paralelo la revisión del correo (`../revisar_correo/SKILL.md`, «En paralelo al postular») y sigue sin esperarla.

## 2. Postular

Con el nuevo nivel activo, vuelve a calcular `python -m agente0 carriles` sobre el ranking vigente. Sigue `postular` §6, `carriles.md` y `prechequeo.md`. Delega solo las vacantes que `carriles prechequeo --observaciones` marque `lista`, de a una por portal. Carga `adaptar_cv` solo si hace falta después de los controles. Respeta el nivel efectivo del portal.

- El ranking puede tener días: la vigencia se comprueba al abrir cada vacante en su portal. Si ya cerró, `oportunidad estado` a `CERRADO` con el motivo y se sigue con la siguiente; no se busca un reemplazo.
- Las `en_espera`, `en_espera_empresa` y `sin_carril` no se postulan y se informan en el cierre.

Lo que a 100 % sigue siendo del usuario (portales con tope, preguntas abiertas nuevas sin evidencia, login, CAPTCHA, 2FA, términos, RUT) no detiene el resto: queda `PREPARADA` o con su pestaña abierta y se le presenta todo junto. La renta, el reemplazo del CV del perfil en un portal y la carta (si el formulario trae el campo) van automáticos a 100 % efectivo y no se le preguntan, tampoco antes de lanzar los subagentes (decisión del 2026-12-04).

## 3. Volver al nivel previo

Apenas no quede nada que pueda salir solo, y también si el usuario detiene la corrida o algo falla: `configuracion editar` con `{"cambios": {"autonomia": <nivel previo>}}` (bajar no pide confirmación). Se hace antes de entregarle el turno con la cola de pendientes. Verificarlo con `configuracion ver --seccion autonomia`.

## 4. Cierre

Reporte breve: enviadas y confirmadas, intentadas sin confirmar, pendientes del usuario con lo que falta en cada una, descartadas con su motivo (incluidas las que ya habían cerrado), vacantes en espera o sin carril, la fecha del ranking usado y el nivel en que quedó la configuración.
