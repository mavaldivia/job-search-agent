---
name: postular
description: Prepara y tramita una postulación de Agente0 por ID o un lote por portal. Aplica la compuerta, congela la instantánea y exige confirmación visible.
---

# Postular

Rigen las reglas de `CLAUDE.md` en cada etapa. Usa `python -m agente0` en el perfil activo. Antes de actuar, comprueba el consentimiento por portal y el nivel efectivo. Al 0 % muestra cada texto y espera su aprobación antes de escribirlo y pide aparte el OK del envío.

## Reglas que no se negocian

- Nada se envía si la compuerta no lo permite: o el usuario aprobó **ese** envío en el chat, o `autonomia evaluar` lo marca `automatico` y `postulacion intentar` lo acepta. Una aprobación anterior (de un texto, de un paso, de otra vacante) no reemplaza la del envío.
- No se ingresan contraseñas, no se crean cuentas ni se aceptan términos o cookies por el usuario; ante login, CAPTCHA, 2FA o un campo sin respuesta con evidencia, pausar y pedir intervención (D4), en todo nivel, también al 100 %.
- Los textos salen de la biblioteca (`respuestas ver`) o se arman solo con datos confirmados del perfil (D9). Un texto guardado en el portal **no** es evidencia: contrastarlo con `perfil.md` y descartar lo que no esté respaldado (por ejemplo, años de experiencia que el perfil no confirma).
- Lo que el sitio guarda "para futuras postulaciones" modifica el perfil del usuario en el portal: avisarlo antes de escribir.
- `POSTULADO` exige la confirmación visible del sitio (D14). Sin ella queda `ENVIO_INTENTADO`: verificar en el portal o el correo antes de cualquier reintento, y no reenviar sin verificar.
- **Toda postulación confirmada queda en `$AGENTE0_DATOS/postulaciones.csv` con el status «Postulado sin validar»** (`postulacion confirmar` lo agrega solo; ver `envio.md` §5). El status es del usuario: lo cambia él cuando le llega el correo del portal que confirma la postulación, pide completar datos o pide una prueba. Nunca lo cambies tú ni lo marques como validado por haber visto la confirmación del sitio. Única excepción: `revisar_correo` §4, que actualiza la etapa con lo que encuentre en el correo (regla del usuario).
- El RUT y otros documentos de identidad los escribe solo el usuario y se omiten de la instantánea. Nunca avanzar un paso que guarde datos sin los permisos correspondientes.
- Antes del envío exige vigencia de hoy, revisión del CV, respuestas documentadas, cupos, pausa y aprobación según el portal. Una lectura previa nunca autoriza enviar.

## Al partir

Lanza en paralelo la revisión del correo (`../revisar_correo/SKILL.md`, «En paralelo al postular»), una sola vez por corrida: si ya la lanzó `postular100` o `postula_sin_buscar100`, o eres un subagente, no la lances.

## Ruta de una vacante

Lee estos archivos de la carpeta de la skill solo al llegar a cada etapa. Si hay un bloqueo, detente y reporta la causa.

1. §0 y §1 → `preparar.md` para estado, duplicados, empresa y compuerta. Si no hay cuadre vigente del principal, usa `mercado.md` antes de navegar.
2. §2 → `navegador.md` y solo la guía del portal o formulario en uso. Verifica sesión, vigencia y requisitos visibles antes de escribir o adaptar.
3. Solo si hace falta adaptar y ya se resolvieron las intervenciones previas, lee `../adaptar_cv/SKILL.md`. Si ya hay CV aprobado para esta vacante, comprueba su auditoría y versión. Si el portal usa el del perfil, resuelve su reemplazo antes de adaptar.
4. §3 → `formulario.md` antes de llenar o subir archivos. Si hay conversión o aviso de renta, añade `renta.md`.
5. §4 y §5 → `envio.md` antes de crear, congelar, enviar o confirmar. Repite la compuerta con los juicios finales.

Si completaste una etapa costosa (CV auditado, respuestas documentadas o vista previa), o la vacante queda detenida mientras espera al usuario, guarda el avance según `reanudacion.md`. Al retomar, verifica la sesión y el formulario antes de reutilizarlo.

En `portales/` usa el nombre de la plataforma en minúsculas sin espacios ni dominio, por ejemplo `getonboard.md`, `linkedin.md`, `hiringroom.md` o `bne.md`. Laborum y Trabajando.com comparten `laborum_trabajando.md`. Al cambiar de sitio comprueba el consentimiento y lee la guía del destino si existe. Para corporativos sin guía propia usa `portales_corporativos.md`. Si falta una guía, aplica estas reglas y reporta lo aprendido sin datos personales.

## 6. Lotes

El principal lee `carriles.md` antes de repartir. Si recibiste una vacante delegada, lee primero `subagente.md` y sigue la ruta individual. Las aprobaciones y las escrituras compartidas las gestiona el principal.
