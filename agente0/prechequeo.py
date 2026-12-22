"""B47. Filtrar el plan antes de delegar. Solo lectura, sin permisos de envío."""

from datetime import date, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from agente0 import carriles, mercado, oportunidades, postulaciones, ranking
from agente0.datos import cargar_configuracion
from agente0.ids import normalizar, slug_empresa, url_canonica


class Lectura(BaseModel):
    """Solo controles visibles. Desconocido nunca equivale a verificado."""

    model_config = ConfigDict(extra="forbid")
    fecha: date
    vigencia: Literal["vigente", "cerrada", "ya_postulada", "sin_verificar"] = "sin_verificar"
    sesion: Literal["activa", "no_requerida", "login", "captcha", "2fa", "sin_verificar"] = "sin_verificar"
    destino: Literal["directo", "externo_verificado", "inaccesible", "sin_verificar"] = "sin_verificar"
    preguntas: Literal["resueltas", "sin_visibles", "falta_respuesta", "sin_verificar"] = "sin_verificar"
    intervenciones: list[
        Literal["consentimiento", "cuenta", "terminos", "privacidad", "documento", "perfil", "reemplazo_cv", "renta"]
    ] = Field(default_factory=list)
    evidencia: str = Field(pattern=r"\S")


class RentaPrevia(mercado.Solicitud):
    aplicar: Literal[False] = False


class Observacion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    renta: RentaPrevia | None = None
    web: Lectura | None = None
    # Justificación al distinguir avisos con el mismo cargo y empresa, pero enlaces distintos.
    diferencia: str | None = Field(default=None, pattern=r"\S")
    # Procesos o restricciones que solo figuran en el perfil privado.
    restriccion: Literal["tope_empresa", "consultar_usuario", "consentimiento"] | None = None


class Lote(BaseModel):
    model_config = ConfigDict(extra="forbid")
    vacantes: dict[str, Observacion] = Field(default_factory=dict)
    pausas: dict[str, Literal["login", "captcha", "2fa", "bloqueo"]] = Field(default_factory=dict)


class Resultado(BaseModel):
    id: str
    estado: Literal["lista", "pendiente_usuario", "bloqueada", "descartada"]
    motivos: list[str]
    falta: Literal["renta", "web"] | None = None
    sugerida: int | None = None
    unidad: str | None = None


class Informe(BaseModel):
    ranking: str
    por_portal: dict[str, list[Resultado]]
    sin_carril: list[Resultado]
    candidatas: int
    listas: int
    incompletas: int
    lanzamientos_evitados: int


def _web(id_: str, lectura: Lectura | None, hoy: date, nivel: int) -> Resultado:
    def resultado(estado, *motivos, falta=None):
        return Resultado(id=id_, estado=estado, motivos=list(motivos), falta=falta)

    if lectura is None or lectura.fecha != hoy:
        return resultado("bloqueada", "falta lectura de hoy", falta="web")
    if lectura.vigencia == "cerrada":
        return resultado("descartada", "cierre visible")
    if lectura.vigencia == "ya_postulada":
        return resultado("bloqueada", "figura enviada en el portal, verificar sin reenviar")
    pendientes = []
    if lectura.sesion in ("login", "captcha", "2fa"):
        pendientes.append(lectura.sesion)
    if lectura.preguntas == "falta_respuesta":
        pendientes.append("pregunta obligatoria sin respuesta documentada")
    for accion in lectura.intervenciones:
        if nivel < 100 or accion not in ("renta", "reemplazo_cv"):
            pendientes.append(accion)
    if pendientes:
        return resultado("pendiente_usuario", *dict.fromkeys(pendientes))
    if lectura.destino == "inaccesible":
        return resultado("bloqueada", "destino inaccesible, conservar la vacante")
    faltan = [k for k in ("vigencia", "sesion", "destino", "preguntas") if getattr(lectura, k) == "sin_verificar"]
    if faltan:
        return resultado("bloqueada", "sin verificar: " + ", ".join(faltan), falta="web")
    return resultado("lista", "controles previos completos")


def revisar(raiz: Path, lote: Lote | None = None, ahora: datetime | None = None) -> Informe:
    """Recalcula el plan en cada pasada. Una preparada sigue en su cola, nunca se vuelve a delegar."""
    lote = lote or Lote()
    ahora = ahora or datetime.now().astimezone()
    hoy = ahora.astimezone().date()
    plan = carriles.planear(raiz, ahora)
    prio = cargar_configuracion(raiz).priorizacion
    excluidas = {slug_empresa(e) for e in prio.empresas_excluidas}
    previas = {p.id: p for p in postulaciones.listar(raiz)}
    por_url = {}
    por_par = {}

    def indexar(v: postulaciones.Postulacion | carriles.VacanteCarril):
        por_url.setdefault(url_canonica(v.url), v.id)
        por_par.setdefault((normalizar(v.empresa), normalizar(v.cargo)), v.id)

    for previa in previas.values():
        indexar(previa)
    # Prioridad global del Top, aunque los carriles estén agrupados por portal.
    nuevas = sorted((v for c in plan.carriles for v in c.vacantes), key=lambda v: v.posicion)
    for v in nuevas:
        indexar(v)

    por_portal = {c.portal: [] for c in plan.carriles}
    cola = {v.id for c in plan.carriles for v in c.en_cola}
    sin_carril = []
    vistos = set(cola)
    for s in plan.sin_carril:
        if s.id in vistos:
            continue
        vistos.add(s.id)
        o = oportunidades.cargar(raiz, s.id)
        descartada = o.estado in ("DESCARTADO", "CERRADO")
        motivo = s.motivo
        if s.id in previas:
            motivo = f"ya está {previas[s.id].estado}"
        elif descartada:
            motivo = o.motivo or motivo
        sin_carril.append(Resultado(id=s.id, estado="descartada" if descartada else "bloqueada", motivos=[motivo]))

    # Una sesión caída en el sitio de origen afecta a todo su carril. Un ATS externo solo a su vacante.
    pausas = dict(lote.pausas)
    for c in plan.carriles:
        for v in c.vacantes:
            obs = lote.vacantes.get(v.id)
            web = obs.web if obs else None
            if web and web.fecha == hoy and web.destino == "directo" and web.sesion in ("login", "captcha", "2fa"):
                pausas.setdefault(c.portal, web.sesion)

    def comprobar(id_: str, c: carriles.Carril) -> Resultado:
        o = oportunidades.cargar(raiz, id_)
        obs = lote.vacantes.get(id_, Observacion())

        def bloqueo(motivo):
            return Resultado(id=id_, estado="bloqueada", motivos=[motivo])

        if o.estado != "POTENCIAL" or id_ in previas:
            return bloqueo("cambió el estado o ya existe una postulación")
        otro = por_url[url_canonica(o.url)]
        if otro != id_:
            return bloqueo(f"mismo enlace que {otro}")
        similar = por_par[normalizar(o.empresa), normalizar(o.cargo)]
        if similar != id_ and not obs.diferencia:
            return Resultado(id=id_, estado="pendiente_usuario", motivos=[f"posible duplicado de {similar}"])
        if slug_empresa(o.empresa) in excluidas:
            return bloqueo("empresa excluida")
        if motivo := ranking.motivo_de_descarte(o, prio):
            return Resultado(id=id_, estado="descartada", motivos=[motivo])
        if o.evaluacion is None or set(o.evaluacion.criterios) != set(prio.criterios):
            return bloqueo("evaluación desactualizada")
        if obs.restriccion == "tope_empresa":
            return bloqueo("tope de empresa según el perfil")
        if obs.restriccion:
            return Resultado(id=id_, estado="pendiente_usuario", motivos=[obs.restriccion])
        if c.espera_segundos:
            return bloqueo(f"pausa del portal: {c.espera_segundos} s")
        if pausa := pausas.get(c.portal):
            if pausa == "bloqueo":
                return bloqueo("portal bloqueado, no reintentar")
            return Resultado(id=id_, estado="pendiente_usuario", motivos=[pausa])
        if obs.renta is None:
            return Resultado(id=id_, estado="bloqueada", motivos=["falta evaluar renta"], falta="renta")
        try:
            renta = mercado.evaluar(raiz, id_, hoy=hoy, **obs.renta.model_dump(exclude={"aplicar"}))
        except mercado.MercadoError as error:
            return bloqueo(str(error))
        if renta.cuadre.resultado == "omitir":
            return Resultado(id=id_, estado="descartada", motivos=[renta.cuadre.detalle])
        resultado = _web(id_, obs.web, hoy, c.nivel_efectivo)
        if resultado.estado == "lista" or resultado.falta == "web":
            resultado.sugerida = renta.sugerida
            resultado.unidad = renta.propuesta.unidad
        return resultado

    candidatas = []
    for c in plan.carriles:
        filas = por_portal[c.portal]
        for vacante in c.vacantes:
            fila = comprobar(vacante.id, c)
            candidatas.append(fila)
            filas.append(fila)
        for ids, motivo in (
            (c.en_espera, "cupo diario reservado o agotado"),
            (c.en_espera_empresa, "tope de empresa o cupos reservados"),
        ):
            filas.extend(Resultado(id=i, estado="bloqueada", motivos=[motivo]) for i in ids)
        for v in c.en_cola:
            motivo = "PREPARADA, revalidar antes de retomar"
            if previas[v.id].intentos:
                motivo = "PREPARADA tras fallo, verificar que no se envió antes de retomar"
            filas.append(Resultado(id=v.id, estado="bloqueada", motivos=[motivo]))

    conocidos = {r.id for filas in por_portal.values() for r in filas} | {r.id for r in sin_carril}
    if lote.vacantes.keys() - conocidos or lote.pausas.keys() - por_portal.keys():
        raise carriles.CarrilesError("hay IDs o portales fuera del plan actual, revisa los carriles")
    listas = sum(r.estado == "lista" for r in candidatas)
    incompletas = sum(r.falta is not None for r in candidatas)
    return Informe(
        ranking=plan.ranking,
        por_portal=por_portal,
        sin_carril=sin_carril,
        candidatas=len(candidatas),
        listas=listas,
        incompletas=incompletas,
        lanzamientos_evitados=len(candidatas) - listas - incompletas,
    )
