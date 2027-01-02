import os
import re
import shutil
import tempfile
from collections.abc import Iterable
from datetime import date, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from agente0 import cv_ids
from agente0.datos import ARCHIVO_CONFIGURACION, bloqueo_exclusivo, cargar_configuracion
from agente0.esquemas import NIVELES_AUTONOMIA, Compuerta
from agente0.ids import id_existente, id_postulacion, slug_empresa

Estado = Literal["PREPARADA", "ENVIO_INTENTADO", "POSTULADO", "EN_PROCESO", "FINALIZADA"]
Resultado = Literal[
    "oferta_aceptada", "oferta_rechazada_por_usuario", "rechazada_por_empresa", "retirada", "sin_respuesta"
]
# D12: pasos del subflujo que la autonomía puede automatizar y cómo se resuelve cada uno.
Accion = Literal["cv", "respuestas", "formulario", "envio"]
Modo = Literal["aprobar", "aprobar_nuevas", "automatico"]
TipoEvento = Literal[
    "CAMBIO_ESTADO",
    "PRIMER_CONTACTO_ENTREVISTA",
    "ENTREVISTA_REALIZADA",
    "NUEVA_ETAPA",
    "OFERTA_RECIBIDA",
    "RECHAZO",
    "RETIRO",
    "CIERRE_POR_SILENCIO",
    "RECOMPENSA",
]

# D5: sin retrocesos; la única vuelta es ENVIO_INTENTADO -> PREPARADA si el envío falló sin enviarse (D14).
_TRANSICIONES: dict[str, set[str]] = {
    "PREPARADA": {"ENVIO_INTENTADO", "FINALIZADA"},
    "ENVIO_INTENTADO": {"POSTULADO", "PREPARADA"},
    "POSTULADO": {"EN_PROCESO", "FINALIZADA"},
    "EN_PROCESO": {"EN_PROCESO", "FINALIZADA"},
    "FINALIZADA": set(),
}
# Eventos tipados (D5) que además mueven el estado: tipo -> (estado nuevo, campos que fijan).
_EFECTOS: dict[str, tuple[str, dict[str, str]]] = {
    "PRIMER_CONTACTO_ENTREVISTA": ("EN_PROCESO", {"etapa": "primera entrevista"}),
    "NUEVA_ETAPA": ("EN_PROCESO", {}),
    "RECHAZO": ("FINALIZADA", {"resultado": "rechazada_por_empresa"}),
    "RETIRO": ("FINALIZADA", {"resultado": "retirada"}),
    "CIERRE_POR_SILENCIO": ("FINALIZADA", {"resultado": "sin_respuesta"}),
}
_SOLO_REGISTRO = {"ENTREVISTA_REALIZADA", "OFERTA_RECIBIDA"}
_ID = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
# D16: solo la primera entrevista puntúa. El valor vigente sale de la configuración; este es el inicial.
PREMIO_PRIMER_CONTACTO = 1.0
TOPE_ACTIVAS_POR_EMPRESA = 2


class PostulacionError(ValueError):
    pass


class RespuestaEnviada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pregunta: str = Field(min_length=1)
    texto: str = Field(min_length=1)
    respuesta_id: str | None = None
    version: str | None = None


class Condicion(BaseModel):
    """Una condición de la compuerta (D12) con su resultado, tal como queda en la instantánea."""

    model_config = ConfigDict(extra="forbid")

    nombre: str = Field(min_length=1)
    tipo: Literal["vigente", "preferencia"]
    resultado: Literal["cumple", "no_cumple", "no_evaluada", "no_aplica"]
    detalle: str = ""


class Envio(BaseModel):
    model_config = ConfigDict(extra="forbid")

    autonomia: int
    aprobacion: str = Field(min_length=1)
    cv: Path
    # ID numérico del CV adaptado (`cv_ids`): une el CV enviado con su fila de `postulaciones.csv`.
    cv_id: int | None = Field(default=None, gt=0)
    respuestas: list[RespuestaEnviada] = Field(default_factory=list)
    # Registro de la compuerta (B11). Opcionales: las instantáneas anteriores a B11 no los traen.
    portal: str | None = None
    nivel_efectivo: int | None = None
    acciones: dict[Accion, Modo] = Field(default_factory=dict)
    condiciones: list[Condicion] = Field(default_factory=list)
    # Renta declarada, para `postulaciones.csv`: el texto tal como salió y, si aplica, su equivalente líquido en CLP.
    renta_declarada: str | None = None
    renta_clp_liquida: int | None = Field(default=None, gt=0)

    @field_validator("autonomia")
    @classmethod
    def _nivel_fijo(cls, valor: int) -> int:
        # Se registra el nivel realmente usado: redondear aquí falsearía la traza.
        if valor not in NIVELES_AUTONOMIA:
            raise ValueError(f"autonomia debe ser uno de {NIVELES_AUTONOMIA}.")
        return valor


class Evidencia(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tipo: Literal["confirmacion_visible", "correo", "verificacion_portal"]
    detalle: str = Field(min_length=1)
    captura: Path | None = None


class Postulacion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    empresa: str
    cargo: str
    url: str
    estado: Estado = "PREPARADA"
    etapa: str | None = None
    resultado: Resultado | None = None
    fecha_postulacion: date | None = None
    intentos: int = 0

    @model_validator(mode="after")
    def _coherente(self) -> "Postulacion":
        if self.estado == "EN_PROCESO" and not self.etapa:
            raise ValueError("EN_PROCESO exige etapa.")
        if self.estado == "FINALIZADA" and not self.resultado:
            raise ValueError("FINALIZADA exige resultado.")
        return self


class RespuestaPremiada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    respuesta_id: str
    version: str


class Recompensa(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hito: Literal["PRIMER_CONTACTO_ENTREVISTA"]
    valor: float
    intento: int
    respuestas: list[RespuestaPremiada]


class Evento(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fecha: datetime = Field(default_factory=lambda: datetime.now().astimezone())
    tipo: TipoEvento
    estado: Estado
    detalle: str = ""
    recompensa: Recompensa | None = None


def _carpeta(raiz: Path, id_: str) -> Path:
    if not _ID.fullmatch(id_):
        raise PostulacionError(f"ID de postulación inválido: {id_!r}.")
    return raiz / "postulaciones" / id_


def cargar(raiz: Path, id_: str) -> Postulacion:
    archivo = _carpeta(raiz, id_) / "postulacion.json"
    if not archivo.exists():
        raise PostulacionError(f"no existe la postulación {id_}.")
    return Postulacion.model_validate_json(archivo.read_text(encoding="utf-8"))


def listar(raiz: Path) -> list[Postulacion]:
    carpeta = raiz / "postulaciones"
    if not carpeta.is_dir():
        return []
    # B25: con carriles en paralelo, otra postulación puede estar recién creada y sin su archivo todavía.
    return [cargar(raiz, d.name) for d in sorted(carpeta.iterdir()) if (d / "postulacion.json").exists()]


def permiso_sin_tope(compuerta: Compuerta, empresa: str) -> str | None:
    """Las palabras del usuario si levantó el tope para la empresa; un permiso en blanco no cuenta."""
    slug = slug_empresa(empresa)
    permisos = compuerta.empresas_sin_tope.items()
    return next((p for nombre, p in permisos if slug_empresa(nombre) == slug and p.strip()), None)


def activas_por_empresa(todas: Iterable[Postulacion]) -> dict[str, list[str]]:
    activas: dict[str, list[str]] = {}
    for postulacion in todas:
        if postulacion.estado != "FINALIZADA":
            activas.setdefault(slug_empresa(postulacion.empresa), []).append(postulacion.id)
    return activas


class IntentoDeEnvio(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    intento: int
    momento: datetime
    portal: str | None


def intentos_de_envio(raiz: Path) -> list[IntentoDeEnvio]:
    """Cada paso a ENVIO_INTENTADO de todas las postulaciones, con el portal de su instantánea (D12: límites y pausa)."""
    intentos = []
    for postulacion in listar(raiz):
        pasos = [
            e for e in _eventos(raiz, postulacion.id) if e.tipo == "CAMBIO_ESTADO" and e.estado == "ENVIO_INTENTADO"
        ]
        for numero, evento in enumerate(pasos, start=1):
            archivo = _carpeta(raiz, postulacion.id) / "instantanea" / f"{numero:03d}" / "envio.json"
            portal = Envio.model_validate_json(archivo.read_text(encoding="utf-8")).portal
            intentos.append(IntentoDeEnvio(id=postulacion.id, intento=numero, momento=evento.fecha, portal=portal))
    return intentos


def _guardar(carpeta: Path, postulacion: Postulacion, evento: Evento) -> None:
    with (carpeta / "eventos.jsonl").open("a", encoding="utf-8") as archivo:
        archivo.write(evento.model_dump_json() + "\n")
    _guardar_estado(carpeta, postulacion)


def _guardar_estado(carpeta: Path, postulacion: Postulacion) -> None:
    temporal = carpeta / "postulacion.json.tmp"
    temporal.write_text(postulacion.model_dump_json(indent=2) + "\n", encoding="utf-8")
    os.replace(temporal, carpeta / "postulacion.json")


def _mover(raiz: Path, id_: str, nuevo: str, tipo: str, detalle: str = "", **cambios) -> Postulacion:
    actual = cargar(raiz, id_)
    if nuevo not in _TRANSICIONES[actual.estado]:
        raise PostulacionError(f"{id_}: {actual.estado} no pasa a {nuevo}.")
    # Sin envío no hay respuesta posible de la empresa: solo se puede retirar, para liberar su cupo.
    if actual.estado == "PREPARADA" and nuevo == "FINALIZADA" and cambios.get("resultado") != "retirada":
        raise PostulacionError(f"{id_}: una postulación sin enviar solo se finaliza como retirada.")
    postulacion = Postulacion.model_validate({**actual.model_dump(), "estado": nuevo, **cambios})
    _guardar(_carpeta(raiz, id_), postulacion, Evento(tipo=tipo, estado=nuevo, detalle=detalle))
    return postulacion


def _exigir(postulacion: Postulacion, estado: str) -> None:
    if postulacion.estado != estado:
        raise PostulacionError(f"{postulacion.id}: está {postulacion.estado}, se requiere {estado}.")


def _congelar(carpeta: Path) -> None:
    # Solo lectura: la instantánea no se reescribe por accidente; la carpeta sigue abierta para sumar la evidencia.
    for archivo in carpeta.iterdir():
        archivo.chmod(0o444)


def crear(
    raiz: Path, empresa: str, cargo: str, url: str, *, tope_empresa_levantado: str | None = None
) -> Postulacion:
    id_ = id_postulacion(empresa, cargo, url)
    carpeta = _carpeta(raiz, id_)
    carpeta.parent.mkdir(parents=True, exist_ok=True)
    with bloqueo_exclusivo(carpeta.parent / ".crear.lock"):
        id_ = id_existente(carpeta.parent, id_, url, "postulacion.json")
        carpeta = _carpeta(raiz, id_)
        if carpeta.exists():
            raise PostulacionError(f"{id_} ya existe: no se crea de nuevo ni se reenvía sin instrucción expresa.")
        activas = activas_por_empresa(listar(raiz)).get(slug_empresa(empresa), [])
        detalle = "creada"
        if len(activas) >= TOPE_ACTIVAS_POR_EMPRESA:
            if not tope_empresa_levantado and (raiz / ARCHIVO_CONFIGURACION).exists():
                tope_empresa_levantado = permiso_sin_tope(cargar_configuracion(raiz).compuerta, empresa)
            if not isinstance(tope_empresa_levantado, str) or not tope_empresa_levantado.strip():
                raise PostulacionError(f"tope_por_empresa: ya hay {len(activas)} postulaciones activas en la empresa.")
            detalle += f"; tope levantado por el usuario: {tope_empresa_levantado}"
        postulacion = Postulacion(id=id_, empresa=empresa, cargo=cargo, url=url)
        carpeta.mkdir()
        _guardar(carpeta, postulacion, Evento(tipo="CAMBIO_ESTADO", estado="PREPARADA", detalle=detalle))
    return postulacion


def intentar_envio(raiz: Path, id_: str, envio: Envio) -> Postulacion:
    """Congela lo que se envía (CV, respuestas literales, autonomía y aprobación) y pasa a ENVIO_INTENTADO."""
    carpeta = _carpeta(raiz, id_)
    cargar(raiz, id_)
    with bloqueo_exclusivo(carpeta / ".envio.lock"):
        actual = cargar(raiz, id_)
        _exigir(actual, "PREPARADA")
        if not envio.cv.is_file():
            raise PostulacionError(f"el CV {envio.cv} no existe.")
        intento = actual.intentos + 1
        destino = carpeta / "instantanea" / f"{intento:03d}"
        if destino.exists():
            raise PostulacionError("hay una instantánea sin transición; revisar el registro antes de enviar.")
        destino.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=destino.parent) as temporal:
            provisional = Path(temporal)
            copia = provisional / f"cv{envio.cv.suffix}"
            shutil.copyfile(envio.cv, copia)
            (provisional / "envio.json").write_text(
                envio.model_copy(update={"cv": Path(copia.name), "cv_id": cv_ids.leer(envio.cv.parent)}).model_dump_json(
                    indent=2
                )
                + "\n",
                encoding="utf-8",
            )
            _congelar(provisional)
            provisional.rename(destino)
        return _mover(raiz, id_, "ENVIO_INTENTADO", "CAMBIO_ESTADO", f"intento {intento}", intentos=intento)


def confirmar_envio(raiz: Path, id_: str, evidencia: Evidencia) -> Postulacion:
    """POSTULADO solo con evidencia (D14): la guarda junto a la instantánea del intento confirmado."""
    carpeta = _carpeta(raiz, id_)
    cargar(raiz, id_)
    with bloqueo_exclusivo(carpeta / ".envio.lock"):
        actual = cargar(raiz, id_)
        _exigir(actual, "ENVIO_INTENTADO")
        destino = carpeta / "instantanea" / f"{actual.intentos:03d}"
        archivo = destino / "evidencia.json"
        ultimo = _eventos(raiz, id_)[-1]
        if archivo.exists():
            # Si se cortó la escritura local después de guardar la evidencia, preservarla y terminar el registro.
            guardada = Evidencia.model_validate_json(archivo.read_text(encoding="utf-8"))
            if (guardada.tipo, guardada.detalle) != (evidencia.tipo, evidencia.detalle):
                raise PostulacionError("ya hay evidencia distinta para este intento; revisar el registro.")
            if guardada.captura is not None and not (destino / guardada.captura).is_file():
                raise PostulacionError("falta el archivo de evidencia guardado; revisar el registro.")
        else:
            if ultimo.estado != "ENVIO_INTENTADO":
                raise PostulacionError("el historial del intento no coincide con su estado; revisar el registro.")
            nombre_captura = None
            if evidencia.captura is not None:
                if not evidencia.captura.is_file():
                    raise PostulacionError(f"la captura {evidencia.captura} no existe.")
                nombre_captura = f"captura{evidencia.captura.suffix}"
                shutil.copyfile(evidencia.captura, destino / nombre_captura)
            temporal = destino / "evidencia.json.tmp"
            temporal.write_text(
                evidencia.model_copy(update={"captura": nombre_captura}).model_dump_json(indent=2) + "\n",
                encoding="utf-8",
            )
            temporal.replace(archivo)
        _congelar(destino)
        if ultimo.tipo == "CAMBIO_ESTADO" and ultimo.estado == "POSTULADO":
            # El evento se alcanzó a escribir antes del corte: recuperar el estado sin contar otro envío.
            confirmado = actual.model_copy(update={"estado": "POSTULADO", "fecha_postulacion": ultimo.fecha.date()})
            _guardar_estado(carpeta, confirmado)
            return confirmado
        if ultimo.estado != "ENVIO_INTENTADO":
            raise PostulacionError("el historial del intento no coincide con su estado; revisar el registro.")
        return _mover(raiz, id_, "POSTULADO", "CAMBIO_ESTADO", evidencia.tipo, fecha_postulacion=date.today())


def envio_fallido(raiz: Path, id_: str, detalle: str) -> Postulacion:
    """El envío falló sin enviarse (D14): vuelve a PREPARADA; el próximo intento crea otra instantánea."""
    carpeta = _carpeta(raiz, id_)
    cargar(raiz, id_)
    with bloqueo_exclusivo(carpeta / ".envio.lock"):
        actual = cargar(raiz, id_)
        _exigir(actual, "ENVIO_INTENTADO")
        if not detalle.strip():
            raise PostulacionError("registrar la evidencia de que el envío no ocurrió.")
        if (carpeta / "instantanea" / f"{actual.intentos:03d}" / "evidencia.json").exists():
            raise PostulacionError("el intento tiene evidencia de confirmación; revisar el registro.")
        return _mover(raiz, id_, "PREPARADA", "CAMBIO_ESTADO", detalle)


def _eventos(raiz: Path, id_: str) -> list[Evento]:
    lineas = (_carpeta(raiz, id_) / "eventos.jsonl").read_text(encoding="utf-8").splitlines()
    return [Evento.model_validate_json(linea) for linea in lineas]


def eventos_de(raiz: Path, id_: str) -> list[Evento]:
    return _eventos(raiz, id_)


def instantanea(raiz: Path, id_: str, intento: int | None = None) -> Envio:
    """Lo congelado en un intento de envío (por defecto el último): nivel, aprobación, portal y respuestas literales."""
    numero = intento or cargar(raiz, id_).intentos
    archivo = _carpeta(raiz, id_) / "instantanea" / f"{numero:03d}" / "envio.json"
    if not archivo.is_file():
        raise PostulacionError(f"{id_}: no hay instantánea del intento {numero}.")
    return Envio.model_validate_json(archivo.read_text(encoding="utf-8"))


def recompensar(raiz: Path, id_: str, valor: float = PREMIO_PRIMER_CONTACTO) -> Evento:
    """Crea el evento de recompensa del primer contacto, ligado a lo realmente enviado (D16).

    Idempotente: si el hito ya fue premiado devuelve ese evento y no escribe nada, así que repetir el aviso
    o reprocesar el hito no duplica el premio. También recupera un premio que quedó sin escribir.
    """
    actual = cargar(raiz, id_)
    eventos = _eventos(raiz, id_)
    previo = next((e for e in eventos if e.tipo == "RECOMPENSA"), None)
    if previo is not None:
        return previo
    if not any(e.tipo == "PRIMER_CONTACTO_ENTREVISTA" for e in eventos):
        raise PostulacionError(f"{id_}: no hay primer contacto registrado, no hay nada que premiar.")
    # Las respuestas premiadas salen de la instantánea del intento confirmado, no de la biblioteca: así son
    # exactamente las que se enviaron, con la versión con que se enviaron.
    enviado = Envio.model_validate_json(
        (_carpeta(raiz, id_) / "instantanea" / f"{actual.intentos:03d}" / "envio.json").read_text(encoding="utf-8")
    )
    premiadas = [
        RespuestaPremiada(respuesta_id=r.respuesta_id, version=r.version)
        for r in enviado.respuestas
        if r.respuesta_id and r.version
    ]
    evento = Evento(
        tipo="RECOMPENSA",
        estado=actual.estado,
        detalle="PRIMER_CONTACTO_ENTREVISTA",
        recompensa=Recompensa(
            hito="PRIMER_CONTACTO_ENTREVISTA", valor=valor, intento=actual.intentos, respuestas=premiadas
        ),
    )
    _guardar(_carpeta(raiz, id_), actual, evento)
    return evento


def registrar_evento(
    raiz: Path,
    id_: str,
    tipo: str,
    detalle: str = "",
    etapa: str | None = None,
    valor_recompensa: float = PREMIO_PRIMER_CONTACTO,
) -> Postulacion:
    actual = cargar(raiz, id_)
    if tipo in _SOLO_REGISTRO:
        _exigir(actual, "EN_PROCESO")
        estado, cambios = "EN_PROCESO", {}
    elif tipo in _EFECTOS:
        estado, cambios = _EFECTOS[tipo]
        if tipo == "PRIMER_CONTACTO_ENTREVISTA":
            # Solo desde POSTULADO: un segundo aviso no puede crear otro hito (regla 6 de CLAUDE.md).
            _exigir(actual, "POSTULADO")
        if tipo == "NUEVA_ETAPA":
            if not etapa:
                raise PostulacionError("NUEVA_ETAPA exige etapa.")
            cambios = {"etapa": etapa}
    else:
        raise PostulacionError(f"tipo de evento no válido: {tipo!r}.")
    postulacion = _mover(raiz, id_, estado, tipo, detalle, **cambios)
    if tipo == "PRIMER_CONTACTO_ENTREVISTA":
        recompensar(raiz, id_, valor_recompensa)
    return postulacion


def finalizar(raiz: Path, id_: str, resultado: str, detalle: str = "") -> Postulacion:
    carpeta = _carpeta(raiz, id_)
    cargar(raiz, id_)
    with bloqueo_exclusivo(carpeta / ".envio.lock"):
        return _mover(raiz, id_, "FINALIZADA", "CAMBIO_ESTADO", detalle, resultado=resultado)
