"""Genera lecturas JS para ejecutar en la pestaña del portal (B49). No abre el navegador."""

import json
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictStr


class _Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Campo(_Entrada):
    selector: str = Field(min_length=1)
    etiqueta: str = Field(min_length=1)
    valor: StrictStr | StrictBool
    tipo: Literal["valor", "marcado", "archivo", "opcion"] = "valor"


class Ancla(_Entrada):
    selector: str = Field(min_length=1)
    texto: str = Field(min_length=1)


class Lectura(_Entrada):
    host: str = Field(pattern=r"^[a-zA-Z0-9.-]+$")
    ruta: str = Field(pattern=r"^/[^?#]*$")
    ambito: str = Field(min_length=1)
    ancla: Ancla | None = None
    # Solo parámetros públicos que identifican la consulta, página o vacante.
    parametros: dict[str, StrictStr | None] = Field(default_factory=dict)
    desde: int = Field(default=0, ge=0)
    cantidad: int = Field(default=10, gt=0, le=50)
    campos: list[Campo] = Field(default_factory=list)


# Cada lectura comprueba la página y el ámbito. No conserva variables entre navegaciones.
_COMUN = """
const visible = e => !!e && e.getClientRects().length > 0 &&
  !e.closest('[hidden],[inert],[aria-hidden="true"]') &&
  getComputedStyle(e).visibility === 'visible' &&
  ![e, ...ancestros(e)].some(x => getComputedStyle(x).opacity === '0');
function* ancestros(e) { while ((e = e.parentElement)) yield e; }
const limpio = s => String(s || '').replace(/\\s+/g, ' ').trim();
const detener = motivo => JSON.stringify({estado:'revisar', motivo});
if (location.hostname !== p.host || location.pathname !== p.ruta)
  return detener('cambio de pagina');
const query = new URLSearchParams(location.search);
for (const [nombre, esperado] of Object.entries(p.parametros)) {
  const valores = query.getAll(nombre);
  if (esperado===null ? valores.length!==0 : valores.length!==1 || valores[0]!==esperado)
    return detener('cambio de parametros de pagina');
}
if ((p.host==='linkedin.com'||p.host.endsWith('.linkedin.com')) &&
    query.has('currentJobId') && !Object.hasOwn(p.parametros, 'currentJobId'))
  return detener('falta identificar la vacante seleccionada');
const ambitos = [...document.querySelectorAll(p.ambito)].filter(visible);
if (ambitos.length !== 1) return detener('ambito ausente o ambiguo');
const a = ambitos[0];
if (p.ancla) {
  const nodos = [...document.querySelectorAll(p.ancla.selector)].filter(visible);
  if (nodos.length!==1 || limpio(nodos[0].innerText)!==p.ancla.texto)
    return detener('cambio de vacante o paso');
}
"""

_CAMPOS = """
const texto = e => limpio(e?.innerText || e?.textContent);
const tipo = e => e.tagName === 'INPUT' ? e.type : e.tagName.toLowerCase();
const etiqueta = e => {
  if ((p.host==='chiletrabajos.cl'||p.host.endsWith('.chiletrabajos.cl')) && /^q[0-9]+$/.test(e.name)) {
    const q = a.querySelector('[name="' + e.name + '_label"]');
    if (q?.value) return limpio(q.value);
  }
  const refs = (e.getAttribute('aria-labelledby') || '').split(/\\s+/).filter(Boolean);
  const nombre = limpio(e.getAttribute('aria-label')) ||
    limpio(refs.map(id => texto(document.getElementById(id))).join(' ')) ||
    limpio([...(e.labels || [])].map(texto).join(' ')) ||
    limpio(e.getAttribute('placeholder'));
  const grupo = ['radio','checkbox'].includes(e.type) ?
    texto(e.closest('fieldset')?.querySelector('legend')) : '';
  return grupo ? [grupo,nombre].filter(Boolean).join(' / ') : nombre;
};
const controles = 'input:not([type=hidden]),textarea,select,[contenteditable=true],[role=combobox],[role=radio],[role=checkbox],[role=switch],[role=textbox],[role=listbox]';
const sensible = e => /password|one-time-code|current-password|new-password|contrase[nñ]a|clave de acceso|\\brut\\b|\\brun\\b|documento|n[uú]mero de cuenta|ssn|passport|pasaporte|c[oó]digo de verificaci[oó]n/i.test(
  [e.type,e.id,e.name,e.autocomplete,etiqueta(e)].join(' '));
const nativo = e => ['INPUT','TEXTAREA','SELECT'].includes(e.tagName);
const deshabilitado = e => e.matches(':disabled') || !!e.closest('[aria-disabled="true"]');
"""

_FORMULARIO = """
const esVisible = e => visible(e) || (['radio','checkbox'].includes(e.type) &&
  [...(e.labels || [])].some(visible) && !e.closest('[hidden],[inert],[aria-hidden="true"]'));
const cs = [...a.querySelectorAll(controles)].filter(e => esVisible(e) &&
  !['submit','button','reset','image'].includes(tipo(e)));
const filas = cs.slice(p.desde,p.desde+p.cantidad).map(e => {
  const oculto = !visible(e), t = tipo(e), privado = sensible(e);
  const flags = [e.required || e.getAttribute('aria-required')==='true' ? 'obligatorio' : '',
    deshabilitado(e) ? 'deshabilitado' : '',
    e.readOnly ? 'solo lectura' : '', oculto ? 'control oculto con etiqueta visible' : '',
    privado ? 'dato personal' : '', !nativo(e) ? 'personalizado' : '',
    e.getAttribute('aria-invalid')==='true' || e.validity?.valid===false ? 'invalido' : ''].filter(Boolean);
  const extra = privado ? null : t==='file' ? {accept:e.accept,adjuntos:e.files.length} :
    t==='radio' || t==='checkbox' ? {marcado:e.checked} :
    t==='select' ? {opciones:e.options.length,seleccion:texto(e.selectedOptions[0]),
      primeras:[...e.options].slice(0,8).map(o=>texto(o))} :
    nativo(e) ? {vacio:e.value==='',max:e.maxLength>0?e.maxLength:null} : null;
  return [e.id||'',e.name||'',t,etiqueta(e),flags,extra];
});
const botones = [...a.querySelectorAll('button,input[type=submit],[role=button]')].filter(visible);
return JSON.stringify({estado:'lectura',total:cs.length,desde:p.desde,campos:filas,
  botones:botones.slice(0,12).map(e=>[texto(e)||e.value||e.getAttribute('aria-label')||'',deshabilitado(e)]),
  total_botones:botones.length,marcos:[...a.querySelectorAll('iframe')].filter(visible).length,
  ocultos:[...a.querySelectorAll(controles)].filter(e=>!esVisible(e)).length});
"""

_VERIFICAR = """
const resultados = [];
for (const c of p.campos) {
  const encontrados = [...a.querySelectorAll(c.selector)].filter(visible);
  if (encontrados.length!==1) { resultados.push('ausente o ambiguo'); continue; }
  const e = encontrados[0];
  if (etiqueta(e)!==c.etiqueta || !nativo(e) || sensible(e)) {
    resultados.push('campo distinto o requiere revision'); continue;
  }
  let coincide = false;
  if (c.tipo==='marcado' && ['radio','checkbox'].includes(e.type))
    coincide = e.checked===c.valor;
  else if (c.tipo==='archivo' && e.type==='file')
    coincide = e.files.length===1 && e.files[0].name===c.valor;
  else if (c.tipo==='opcion' && e.tagName==='SELECT' && !e.multiple)
    coincide = e.selectedOptions.length===1 && texto(e.selectedOptions[0])===c.valor &&
      [...e.options].filter(o=>texto(o)===c.valor).length===1;
  else if (c.tipo==='valor' && !['file','radio','checkbox','password','hidden','submit','button','reset','image'].includes(e.type) &&
    !(e.tagName==='SELECT' && e.multiple))
    coincide = e.value===c.valor;
  resultados.push(!coincide?'distinto':
    deshabilitado(e) || e.getAttribute('aria-invalid')==='true' || e.validity?.valid===false ?
    'revisar validez' : 'coincide');
}
return JSON.stringify({estado:resultados.every(x=>x==='coincide')?'coinciden':'revisar',resultados});
"""

# Mensajes documentados en las guías de portal. Una coincidencia es un candidato a evidencia.
_CONFIRMACION = """
const frases = {
  'laborum.cl':['¡Postulación exitosa!','Postulación exitosa'],
  'trabajando.cl':['¡Has postulado al empleo!'],
  'linkedin.com':['Solicitud enviada','Estado de la solicitud: Solicitud enviada'],
  'chiletrabajos.cl':['Postulacion exitosa','Postulación exitosa'],
  'computrabajo.com':['Te postulaste correctamente'],
  'buk.cl':['Éxito — Respuesta Enviada!']
};
const dominio = Object.keys(frases).find(d=>p.host===d || p.host.endsWith('.'+d));
if (!dominio) return detener('portal sin regla de confirmacion');
if (dominio==='computrabajo.com' && !/^\\/candidate\\/postapply\\/?$/i.test(p.ruta))
  return detener('ruta de confirmacion no reconocida');
if (dominio==='buk.cl' && !/\\/show_attempt\\/?$/.test(p.ruta))
  return detener('ruta de confirmacion no reconocida');
if (/revisa tu correo electrónico para validar|no se ha enviado|todavía no se ha enviado|error en el servidor|submitting application|no se pudo enviar/i.test(a.innerText))
  return detener('aviso pendiente o error visible');
const vistos = [...new Set([a,...a.querySelectorAll('*')].filter(visible)
  .map(e=>limpio(e.innerText)).filter(t=>frases[dominio].includes(t)))];
return JSON.stringify(vistos.length ? {estado:'mensaje_visible',mensajes:vistos} :
  {estado:'revisar',motivo:'sin mensaje reconocido'});
"""

_LISTADO = """
const dominio = ['linkedin.com','laborum.cl','trabajando.cl'].find(d=>p.host===d || p.host.endsWith('.'+d));
if (!dominio)
  return detener('listado DOM sin adaptador para este portal');
let tarjetas, ids;
if (dominio==='linkedin.com') {
  tarjetas = [...a.querySelectorAll('[componentkey^="job-card-component-ref-"]')].filter(visible);
  ids = tarjetas.map(e=>e.getAttribute('componentkey').replace('job-card-component-ref-',''));
} else {
  const selector = dominio==='laborum.cl' ? 'a[href*="/empleos/"]' : 'a[href*="/trabajo/"]';
  const patron = dominio==='laborum.cl' ? /^\\/empleos\\/(?:[^/]+-)?([0-9]+)\\.html$/ :
    /^(?:\\/trabajo-empleo\\/[^/]+)?\\/trabajo\\/([0-9]+)(?:-[^/]*)?$/;
  tarjetas = [...a.querySelectorAll(selector)].filter(visible);
  ids = tarjetas.map(e=>{
    const url = new URL(e.href);
    if (!(url.hostname===dominio || url.hostname.endsWith('.'+dominio))) return '';
    return url.pathname.replace(/\\/$/,'').match(patron)?.[1] || '';
  });
  if (dominio==='trabajando.cl') {
    tarjetas = tarjetas.map(e=>{
      let tarjeta=e;
      for (let i=0;i<6 && tarjeta && a.contains(tarjeta) && tarjeta!==a;i++,tarjeta=tarjeta.parentElement) {
        if (/Hace|Hoy|hora/i.test(tarjeta.innerText || '') && tarjeta.innerText.length>40) return tarjeta;
      }
      return null;
    });
    if (tarjetas.some(e=>!e) || new Set(tarjetas).size!==tarjetas.length)
      return detener('ambito de tarjeta no reconocido');
  }
}
if (!tarjetas.length) return detener('sin tarjetas reconocibles');
if (ids.some(id=>!/^\\d+$/.test(id)) || new Set(ids).size!==ids.length)
  return detener('identificadores incompletos o repetidos');
if (p.desde>=tarjetas.length) return detener('inicio fuera del listado');
const filas = tarjetas.slice(p.desde,p.desde+p.cantidad).map((e,i)=>[
  ids[p.desde+i], limpio(e.innerText)]);
if (filas.some(([,t])=>!t)) return detener('tarjeta incompleta');
const resultado = {estado:'lectura',total:tarjetas.length,desde:p.desde,avisos:filas};
if (p.desde || tarjetas.length>p.cantidad) resultado.ids_pagina = ids;
return JSON.stringify(resultado);
"""

_MODOS = {"formulario": _FORMULARIO, "verificar": _VERIFICAR, "confirmacion": _CONFIRMACION, "listado": _LISTADO}


def script(modo: str, lectura: Lectura) -> str:
    if modo not in _MODOS:
        raise ValueError("lectura desconocida")
    if modo == "verificar" and not lectura.campos:
        raise ValueError("indica los campos aprobados que quieres comprobar")
    if modo != "verificar" and lectura.campos:
        raise ValueError("campos solo se usa al verificar")
    funciones = _CAMPOS if modo in ("formulario", "verificar") else ""
    parametros = json.dumps(lectura.model_dump(), ensure_ascii=False)
    return (
        "(() => { try { const p = "
        + parametros
        + ";\n"
        + _COMUN
        + funciones
        + _MODOS[modo]
        + "\n} catch (_) { return JSON.stringify({estado:'revisar',motivo:'lectura no reconocida'}); } })()"
    )
