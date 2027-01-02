"""Procesar páginas ya obtenidas en el navegador (B48). Nunca abre URLs ni infiere vigencia."""

import re
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Literal
from urllib.parse import parse_qs, urlsplit

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictBool

from agente0 import busquedas, descubrimiento, fuentes
from agente0.datos import cargar_configuracion
from agente0.ids import normalizar

LABORUM = "Laborum"
TRABAJANDO = "Trabajando.com"
LINKEDIN = "LinkedIn Jobs"
DOMINIOS = {LABORUM: "laborum.cl", TRABAJANDO: "trabajando.cl", LINKEDIN: "linkedin.com"}


def clave(fuente: str, url: str) -> str | None:
    """Un aviso puede cambiar de título o aparecer bajo otra consulta del mismo sitio."""
    partes = urlsplit(url)
    if partes.hostname not in {DOMINIOS[fuente], "www." + DOMINIOS[fuente], "cl." + DOMINIOS[fuente]}:
        return None
    ruta = partes.path.rstrip("/")
    if fuente == LABORUM:
        m = re.fullmatch(r"/empleos/(?:[^/]+-)?([0-9]+)\.html", ruta)
    elif fuente == TRABAJANDO:
        m = re.fullmatch(r"(?:/trabajo-empleo/[^/]+)?/trabajo/([0-9]+)(?:-[^/]*)?", ruta)
    elif ruta in ("/jobs/search", "/jobs/search-results"):
        ids = parse_qs(partes.query).get("currentJobId", [])
        return ids[0] if len(ids) == 1 and ids[0].isdecimal() else None
    else:
        m = re.fullmatch(r"/jobs/view/(?:[^/]+-)?([0-9]+)", ruta)
    return m[1] if m else None


class _Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Pagina(_Entrada):
    numero: int = Field(ge=0)
    inicio: AwareDatetime
    fin: StrictBool
    avisos: list[dict]
    # IDs observados por la ruta habitual sobre esta misma página, antes de filtrar.
    referencia: list[str] | None = None


class Consulta(_Entrada):
    consulta: str = Field(min_length=1)
    familia: str | None = Field(default=None, min_length=1)
    paginas: list[Pagina] = Field(default_factory=list)
    # Inicio real del filtro del portal. Nunca extender cuatro días de resultados a toda la ventana.
    desde: date | None = None
    motivo_corte: str | None = Field(default=None, min_length=1)
    lecturas: int = Field(default=0, ge=0)
    nuevas: int = Field(default=0, ge=0)
    revisada: StrictBool = False


class Lote(_Entrada):
    fuente: Literal["Laborum", "Trabajando.com", "LinkedIn Jobs"]
    fecha: date
    consultas: list[Consulta] = Field(min_length=1)


def _tarjeta(fuente: str, datos: dict) -> tuple[str, str, str, date | None, str]:
    if fuente == LABORUM:
        campos = ("id", "empresa", "titulo", "fechaPublicacion", "localizacion")
    elif fuente == TRABAJANDO:
        campos = ("idOferta", "nombreEmpresa", "nombreCargo", "fechaPublicacion", "ubicacion")
    else:
        campos = ("id", "empresa", "cargo", "publicada", "ubicacion")
    identificador, empresa, cargo, fecha, lugar = (datos.get(k) for k in campos)
    if fuente == LINKEDIN and isinstance(identificador, str):
        identificador = identificador.removeprefix("job-card-component-ref-")
    if not re.fullmatch(r"[1-9][0-9]*", str(identificador)) or not isinstance(cargo, str) or not cargo.strip():
        raise ValueError("tarjeta sin ID o cargo reconocible, revisar el listado en el navegador")
    if not isinstance(empresa, str | None) or not isinstance(lugar, str | None):
        raise ValueError("formato de empresa o ubicación desconocido")
    publicada = None
    if fecha is not None:
        if not isinstance(fecha, str):
            raise ValueError("fecha de publicación no reconocida")
        if fuente == LABORUM:
            publicada = datetime.strptime(fecha, "%d-%m-%Y").date()
        else:
            publicada = datetime.fromisoformat(fecha).date()
    return str(identificador), (empresa or "").strip(), cargo.strip(), publicada, (lugar or "").strip()


def _filtrar(raiz: Path, lote: Lote, tramos_por_consulta: list[list[busquedas.Tramo]], limite: date) -> tuple[list, list]:
    fuente, hoy = lote.fuente, lote.fecha
    conocidos, pares = descubrimiento.conocidos(raiz, lambda url: clave(fuente, url))
    unicos, filas, comparaciones = {}, [], []
    for consulta, tramos in zip(lote.consultas, tramos_por_consulta):
        anteriores = set()
        for pagina in consulta.paginas:
            ids, omitidos = [], []
            for datos in pagina.avisos:
                id_, empresa, cargo, publicada, lugar = _tarjeta(fuente, datos)
                ids.append(id_)
                if publicada and publicada > hoy:
                    raise ValueError("publicación futura, revisar el formato de fecha")
                antigua = publicada and publicada < limite
                if publicada and not antigua and not any(t.desde <= publicada <= t.hasta for t in tramos):
                    omitidos.append([id_, "fecha ya cubierta"])
                    continue
                if id_ in conocidos:
                    omitidos.append([id_, "conocido"])
                    continue
                par = normalizar(empresa), normalizar(cargo)
                if id_ in unicos:
                    if unicos[id_] != par:
                        raise ValueError("un ID aparece con distintos nombres, comparar antes de deduplicar")
                    omitidos.append([id_, "repetido en el lote"])
                    continue
                unicos[id_] = par
                pista = pares.get(par, "") if empresa else ""
                if empresa:
                    pares.setdefault(par, f"comparar con {id_}")
                if antigua:
                    pista = ("fuera de ventana " + pista).strip()
                filas.append([id_, str(publicada) if publicada else None, empresa, cargo, lugar, pista])
            if ids and frozenset(ids) in anteriores:
                raise ValueError("página repetida, comprobar el paginador antes de cerrar")
            anteriores.add(frozenset(ids))
            if pagina.referencia is not None:
                if any(not re.fullmatch(r"[1-9][0-9]*", id_) for id_ in pagina.referencia):
                    raise ValueError("la referencia debe contener IDs numéricos del portal")
                referencia, captura = Counter(pagina.referencia), Counter(ids)
                comparaciones.append(
                    dict(
                        consulta=consulta.consulta,
                        pagina=pagina.numero,
                        referencia=len(pagina.referencia),
                        captura=len(ids),
                        faltantes=list((referencia - captura).elements()),
                        adicionales=list((captura - referencia).elements()),
                        omitidos=omitidos,
                    )
                )
    return filas, comparaciones


def procesar(raiz: Path, lote: Lote, *, registrar: bool = False, hoy: date | None = None) -> dict:
    hoy = hoy or date.today()
    fuente = lote.fuente
    if lote.fecha != hoy:
        raise ValueError("el lote debe ser de hoy")
    if not any(f.nombre == fuente and f.activa and f.metodo == "navegador" for f in fuentes.cargar(raiz)):
        raise ValueError("se requiere una fuente activa por navegador")
    registro = [c for c in busquedas.consultas(raiz) if c.fuente == fuente]
    anteriores = [c for c in registro if c.fecha.date() == hoy]
    if any(c.motivo_corte for c in anteriores):
        raise ValueError("fuente cortada hoy, revisar el motivo antes de continuar por la ruta habitual")
    terminos = {normalizar(c.consulta) for c in lote.consultas}
    if "" in terminos or len(terminos) != len(lote.consultas):
        raise ValueError("consulta vacía o repetida")
    ultima = max((c.fecha.astimezone() for c in anteriores), default=None)
    cupo = busquedas.cupo(raiz, fuente, hoy)
    paginas, lecturas = cupo.paginas_restantes, cupo.lecturas_restantes
    ventana = cargar_configuracion(raiz).priorizacion.ventana_dias
    plan, cierres, tramos_por_consulta = [], [], []
    anterior = ultima
    ahora = datetime.combine(hoy, datetime.now().time()).astimezone()
    for indice, consulta in enumerate(lote.consultas):
        tramos = busquedas.tramos_pendientes(registro, consulta.consulta, hoy, ventana)
        tramos_por_consulta.append(tramos)
        if consulta.desde and consulta.desde > hoy:
            raise ValueError("el filtro de fechas empieza en el futuro")
        numero = 0 if fuente == LABORUM else 1
        vistas, fin = 0, False
        for pagina in consulta.paginas:
            if fin or pagina.numero != numero or pagina.inicio.date() != hoy:
                raise ValueError("página fuera de secuencia, posterior al fin o de otra fecha")
            if pagina.inicio > ahora:
                raise ValueError("inicio de página en el futuro")
            if ultima is not None and pagina.inicio <= ultima:
                raise ValueError("página anterior al último registro de hoy, comprobar si ya se contabilizó")
            if anterior is not None and pagina.inicio.timestamp() - anterior.timestamp() < 1:
                raise ValueError("se requiere al menos un segundo entre cargas")
            if paginas == 0 or lecturas == 0:
                raise ValueError("se agotó el cupo antes de esta página")
            anterior = pagina.inicio
            numero += 1
            if paginas is not None:
                paginas -= 1
            fin = pagina.fin
            if not pagina.avisos and not fin:
                raise ValueError("página vacía sin fin verificado, detener y revisar el portal")
            vistas += len(pagina.avisos)
        if consulta.nuevas > vistas or consulta.lecturas > vistas:
            raise ValueError("más lecturas o registros que avisos")
        if lecturas is not None:
            lecturas -= consulta.lecturas
            if lecturas < 0:
                raise ValueError("se excedió el cupo de lecturas")
        corte = consulta.motivo_corte
        if not fin and not corte and (paginas == 0 or lecturas == 0):
            corte = "tope"
        if corte and indice != len(lote.consultas) - 1:
            raise ValueError("no se puede continuar después de un corte o de agotar el cupo")
        completo = fin and not corte and consulta.revisada and consulta.desde is not None
        desde = max(consulta.desde, tramos[0].desde) if completo else hoy
        if registrar:
            if consulta.paginas and not {"lecturas", "nuevas"} <= consulta.model_fields_set:
                raise ValueError("declarar lecturas y nuevas antes de registrar")
            if not corte and not completo:
                raise ValueError("falta fin, revisión o fecha de inicio del filtro, o declarar el corte")
            cierres.append(
                busquedas.Consulta(
                    fecha=ahora,
                    fuente=fuente,
                    consulta=consulta.consulta,
                    familia=consulta.familia,
                    paginas=len(consulta.paginas),
                    lecturas=consulta.lecturas,
                    vistas=vistas,
                    nuevas=consulta.nuevas,
                    cubre_desde=desde,
                    motivo_corte=corte,
                )
            )
        plan.append(
            dict(
                consulta=consulta.consulta,
                desde_pendiente=str(tramos[0].desde),
                siguiente=None if fin or corte else numero,
                vistas=vistas,
                cubre_desde=str(desde),
                corte=corte,
            )
        )
    filas, comparaciones = _filtrar(raiz, lote, tramos_por_consulta, hoy - timedelta(days=ventana))
    if registrar and any(c["faltantes"] or c["adicionales"] for c in comparaciones):
        raise ValueError("la captura y la referencia difieren; revisar la cobertura antes de registrar")
    # Validar el lote completo antes de agregar la primera línea.
    for cierre in cierres:
        busquedas.registrar_consulta(raiz, ahora=cierre.fecha, **cierre.model_dump(exclude={"tipo", "fecha"}))
    resultado = dict(
        paginas_restantes=paginas,
        lecturas_restantes=lecturas,
        consultas=plan,
        registradas=len(cierres),
        avisos=[] if registrar else filas,
    )
    if comparaciones:
        resultado["comparaciones"] = comparaciones
    return resultado
