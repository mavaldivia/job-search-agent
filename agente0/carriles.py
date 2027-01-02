from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict

from agente0 import autonomia, fuentes, oportunidades, postulaciones, ranking
from agente0.datos import cargar_configuracion
from agente0.fuentes import FuenteBusqueda
from agente0.ids import DOMINIOS_EQUIVALENTES, slug_empresa
from agente0.oportunidades import Oportunidad
from agente0.postulaciones import Modo


class CarrilesError(ValueError):
    pass


class VacanteCarril(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    # Solo las que vienen del Top; una ya preparada sale del ranking (pasa a EN_POSTULACION).
    posicion: int | None = None
    empresa: str
    cargo: str
    url: str
    total: float | None = None


class Carril(BaseModel):
    """Un portal: sus vacantes se trabajan en serie dentro del carril; los carriles de portales distintos, a la vez."""

    model_config = ConfigDict(extra="forbid")

    portal: str
    riesgo: str
    nivel_efectivo: int
    envio: Modo
    # Al 75 % el envío es automático solo si se cumplen las condiciones de preferencia; si no, va a la cola.
    envio_condicionado: bool
    limite_diario: int
    enviados_hoy: int
    cupo_restante: int
    espera_segundos: int
    # Las del Top sin postulación que caben en el cupo de hoy, de mayor a menor puntaje.
    vacantes: list[VacanteCarril]
    # Las que no caben hoy: quedan POTENCIAL para la próxima corrida (D13).
    en_espera: list[str]
    en_espera_empresa: list[str]
    # Ya preparadas (PREPARADA) y a la espera del OK del usuario o de un reintento.
    en_cola: list[VacanteCarril]


class SinCarril(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    motivo: str


class PlanCarriles(BaseModel):
    model_config = ConfigDict(extra="forbid")

    generado: datetime
    ranking: str | None
    # Cuántos carriles abrir a la vez (un subagente y una pestaña cada uno); el resto espera su turno.
    en_paralelo: int
    carriles: list[Carril]
    sin_carril: list[SinCarril]


def _dominio(url: str) -> str:
    host = urlsplit(url).netloc.lower().split("@")[-1].split(":")[0]
    return DOMINIOS_EQUIVALENTES.get(host, host).removeprefix("www.")


def portal_de(o: Oportunidad, lista: list[FuenteBusqueda]) -> FuenteBusqueda | None:
    """El portal donde se postula, por el dominio del enlace oficial; si no calza, el de portales corporativos."""
    host = _dominio(o.url)
    activas = [f for f in lista if f.activa]
    for f in lista:
        base = _dominio(f.url) if f.url else ""
        if base and (host == base or host.endswith("." + base)):
            # Una fuente desactivada no se deriva al carril corporativo genérico.
            return f if f.activa else None
    return next((f for f in activas if f.tipo == "corporativa"), None)


def planear(raiz: Path, ahora: datetime | None = None) -> PlanCarriles:
    """Reparte el Top del último ranking en carriles por portal, con el cupo y el nivel de cada uno (B25, D13)."""
    ahora = ahora or datetime.now().astimezone()
    r = ranking.ultimo(raiz)
    if r is None:
        raise CarrilesError("no hay ranking: corre `ranking generar` antes de planear los carriles.")
    config = cargar_configuracion(raiz)
    lista = fuentes.cargar(raiz)
    previas = {p.id: p for p in postulaciones.listar(raiz)}
    intentos = postulaciones.intentos_de_envio(raiz)

    activas = postulaciones.activas_por_empresa(previas.values())
    por_portal: dict[str, Carril] = {}
    sin_carril: list[SinCarril] = []

    def bajo_umbral(o: Oportunidad) -> bool:
        if not config.compuerta.umbral_match_en_todo_nivel:
            return False
        resultado, detalle = autonomia.umbral(o, config.priorizacion)
        if resultado == "cumple":
            return False
        sin_carril.append(SinCarril(id=o.id, motivo=f"umbral_match: {detalle}"))
        return True

    def carril_para(o: Oportunidad) -> Carril | None:
        fuente = portal_de(o, lista)
        if fuente is None:
            sin_carril.append(SinCarril(id=o.id, motivo=f"ningún portal activo calza con {_dominio(o.url)}"))
            return None
        if fuente.nombre not in por_portal:
            nivel = autonomia.nivel_efectivo(config.autonomia, config.compuerta, fuente)
            limite, hechos = autonomia.cupo_diario(intentos, config.compuerta, fuente, ahora)
            _, espera = autonomia.limites_por_portal(intentos, config.compuerta, fuente, ahora)
            por_portal[fuente.nombre] = Carril(
                portal=fuente.nombre,
                riesgo=fuente.riesgo,
                nivel_efectivo=nivel,
                envio=autonomia.MATRIZ[nivel]["envio"],
                envio_condicionado=nivel == 75,
                limite_diario=limite,
                enviados_hoy=hechos,
                cupo_restante=max(0, limite - hechos),
                espera_segundos=espera,
                vacantes=[],
                en_espera=[],
                en_espera_empresa=[],
                en_cola=[],
            )
        return por_portal[fuente.nombre]

    for entrada in r.top:
        o = oportunidades.cargar(raiz, entrada.id)
        previa = previas.get(entrada.id)
        if o.estado != "POTENCIAL":
            sin_carril.append(SinCarril(id=o.id, motivo=f"la oportunidad está {o.estado}"))
        elif previa is not None:
            sin_carril.append(SinCarril(id=o.id, motivo=f"ya está {previa.estado}"))
        elif bajo_umbral(o):
            continue
        elif carril := carril_para(o):
            ocupadas = activas.setdefault(slug_empresa(o.empresa), [])
            if len(ocupadas) >= postulaciones.TOPE_ACTIVAS_POR_EMPRESA and not (
                postulaciones.permiso_sin_tope(config.compuerta, o.empresa)
            ):
                carril.en_espera_empresa.append(o.id)
                continue
            if len(carril.vacantes) >= carril.cupo_restante:
                carril.en_espera.append(o.id)
                continue
            ocupadas.append(o.id)
            carril.vacantes.append(
                VacanteCarril(
                    id=o.id,
                    posicion=entrada.posicion,
                    empresa=o.empresa,
                    cargo=o.cargo,
                    url=o.url,
                    total=entrada.total,
                )
            )
    for previa in previas.values():
        if previa.estado == "PREPARADA":
            o = oportunidades.cargar(raiz, previa.id)
            if o.estado in ("CERRADO", "DESCARTADO"):
                continue
            if bajo_umbral(o):
                continue
            if carril := carril_para(o):
                carril.en_cola.append(VacanteCarril(id=o.id, empresa=o.empresa, cargo=o.cargo, url=o.url))
    return PlanCarriles(
        generado=ahora,
        ranking=r.generado.isoformat(),
        en_paralelo=config.compuerta.carriles_en_paralelo,
        carriles=list(por_portal.values()),
        sin_carril=sin_carril,
    )
