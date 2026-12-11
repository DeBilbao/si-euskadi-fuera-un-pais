"""Comprobación de las fuentes de cada indicador de fase 1.

`sieuskadi verificar` responde a tres preguntas por indicador: ¿existe el dataset
y son válidos los filtros?, ¿hay dato para Euskadi (`ES21` o `ESPr104`)? y ¿hay
dato para España en la fuente mundial? Informa además del último año disponible
en cada serie.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import httpx

from sieuskadi import config
from sieuskadi.fuentes import eurostat, gdl, worldbank

OK = "ok"
SIN_EUSKADI = "sin_euskadi"
SIN_ESPANA = "sin_espana"
ERROR = "error"
SIN_FUENTE = "sin_fuente"


@dataclass
class Resultado:
    """Resultado de verificar un indicador."""

    id: str
    regional: str
    mundial: str
    anio_euskadi: int | None = None
    anio_espana_regional: int | None = None
    anio_espana_mundial: int | None = None
    valor_espana_regional: float | None = None
    valor_espana_mundial: float | None = None
    estado: str = OK
    detalle: str = ""
    avisos: list[str] = field(default_factory=list)

    @property
    def anio_comun(self) -> int | None:
        """Último año con dato a la vez en Euskadi y en las dos series de España."""
        candidatos = [
            anio
            for anio in (self.anio_euskadi, self.anio_espana_regional, self.anio_espana_mundial)
            if anio is not None
        ]
        return min(candidatos) if len(candidatos) == 3 else None


def _eurostat_serie(
    fuente: dict[str, Any], geo: list[str], refrescar: bool
) -> dict[str, tuple[int, float | None]]:
    """Último año con dato (y su valor) por cada `geo` pedido."""
    filtros: dict[str, Any] = dict(fuente.get("filtros") or {})
    filtros["geo"] = geo
    datos = eurostat.consulta(fuente["dataset"], filtros, refrescar=refrescar)
    resultado: dict[str, tuple[int, float | None]] = {}
    for codigo in geo:
        anio = eurostat.ultimo_anio(datos, codigo)
        if anio is None:
            continue
        fila = eurostat.valor(datos, codigo, anio)
        resultado[codigo] = (anio, float(fila["valor"]) if fila else None)  # type: ignore[arg-type]
    return resultado


def _gdl_anios(refrescar: bool) -> tuple[int | None, int | None]:
    """Último año del SHDI para Euskadi y para la España nacional."""
    del refrescar  # el SHDI se lee de un fichero local: no hay nada que refrescar
    euskadi = gdl.ultimo_anio(gdl.serie_subnacional(gdl.GDLCODE_EUSKADI))
    espana = gdl.ultimo_anio(gdl.serie_nacional("ESP"))
    return euskadi, espana


def _avisos_dimensiones(indicador: dict[str, Any], resultado: Resultado) -> None:
    """Avisa si algún filtro deja una dimensión abierta (Eurostat elegiría por nosotros)."""
    for etiqueta in ("regional", "mundial"):
        fuente = indicador[etiqueta]
        if fuente.get("fuente") != "eurostat":
            continue
        filtros: dict[str, Any] = dict(fuente.get("filtros") or {})
        datos = eurostat.consulta(fuente["dataset"], {**filtros, "geo": ["ES21", "ES"]})
        abiertas = eurostat.dimensiones_abiertas(datos, filtros)
        if abiertas:
            detalle = ", ".join(
                f"{dimension}({len(valores)})" for dimension, valores in abiertas.items()
            )
            resultado.avisos.append(f"dimensión sin fijar en la fuente {etiqueta}: {detalle}")


def _verificar_eurostat(indicador: dict[str, Any], resultado: Resultado, refrescar: bool) -> None:
    regional = indicador["regional"]
    anios = _eurostat_serie(regional, ["ES21", "ES"], refrescar)
    if "ES21" in anios:
        resultado.anio_euskadi, _ = anios["ES21"]
    if "ES" in anios:
        resultado.anio_espana_regional, resultado.valor_espana_regional = anios["ES"]

    mundial = indicador["mundial"]
    if mundial.get("fuente") == "eurostat":
        anios_mundial = _eurostat_serie(mundial, ["ES"], refrescar)
        if "ES" in anios_mundial:
            resultado.anio_espana_mundial, resultado.valor_espana_mundial = anios_mundial["ES"]
    elif mundial.get("fuente") == "worldbank":
        serie = worldbank.solo_pais(
            worldbank.serie(mundial["indicador"], refrescar=refrescar), "ESP"
        )
        resultado.anio_espana_mundial = worldbank.ultimo_anio(serie)
        if resultado.anio_espana_mundial is not None:
            resultado.valor_espana_mundial = worldbank.valor_en(
                serie, resultado.anio_espana_mundial
            )
    else:
        resultado.estado = SIN_FUENTE
        resultado.detalle = f"fuente mundial no soportada: {mundial.get('fuente')}"
        return

    if resultado.anio_euskadi is None:
        resultado.estado = SIN_EUSKADI
        resultado.detalle = "sin dato para ES21"
    elif resultado.anio_espana_regional is None:
        resultado.estado = SIN_ESPANA
        resultado.detalle = "sin dato para ES en la fuente regional"
    elif resultado.anio_espana_mundial is None:
        resultado.estado = SIN_ESPANA
        resultado.detalle = "sin dato para España en la fuente mundial"

    _avisos_dimensiones(indicador, resultado)


def _verificar_gdl(indicador: dict[str, Any], resultado: Resultado, refrescar: bool) -> None:
    if (
        indicador["mundial"].get("fuente") != "gdl"
        and indicador["mundial"].get("fuente") != "globaldatalab_shdi"
    ):
        resultado.estado = SIN_FUENTE
        resultado.detalle = f"fuente mundial no soportada: {indicador['mundial'].get('fuente')}"
        return
    resultado.anio_euskadi, resultado.anio_espana_mundial = _gdl_anios(refrescar)
    resultado.anio_espana_regional = resultado.anio_espana_mundial
    if resultado.anio_euskadi is None:
        resultado.estado = SIN_EUSKADI
        resultado.detalle = f"sin dato para {gdl.GDLCODE_EUSKADI}"
    elif resultado.anio_espana_mundial is None:
        resultado.estado = SIN_ESPANA
        resultado.detalle = "sin dato nacional para ESP"


def _preview_coherencia(indicador: dict[str, Any], resultado: Resultado) -> None:
    """Aviso temprano si las dos Españas difieren mucho en el mismo año.

    No sustituye al control de METODOLOGIA §4 (fase 2): sirve para detectar
    filtros mal puestos al verificar las fuentes. Se omite cuando el dataset es
    el mismo, cuando el indicador declara `no_aplica` o cuando los años no
    coinciden.
    """
    coherencia = indicador.get("coherencia") or {}
    if coherencia.get("no_aplica"):
        return
    regional, mundial = indicador["regional"], indicador["mundial"]
    if regional.get("dataset") == mundial.get("dataset"):
        return
    if resultado.anio_espana_regional != resultado.anio_espana_mundial:
        return
    if not resultado.valor_espana_regional or not resultado.valor_espana_mundial:
        return

    diferencia = (
        abs(resultado.valor_espana_regional - resultado.valor_espana_mundial)
        / resultado.valor_espana_mundial
        * 100
    )
    aviso = float(coherencia.get("aviso", 5))
    bloqueo = float(coherencia.get("bloqueo", 15))
    if diferencia > bloqueo:
        resultado.avisos.append(
            f"coherencia {diferencia:.1f} % (umbral {bloqueo:g} %): revisar filtros"
        )
    elif diferencia > aviso:
        resultado.avisos.append(f"coherencia {diferencia:.1f} % (umbral {aviso:g} %)")


def verificar_indicador(indicador: dict[str, Any], *, refrescar: bool = False) -> Resultado:
    """Verifica un indicador contra sus fuentes reales."""
    regional = indicador["regional"]
    mundial = indicador["mundial"]
    etiqueta_mundial = mundial.get("dataset") or mundial.get("indicador", "")
    resultado = Resultado(
        id=indicador["id"],
        regional=f"{regional['fuente']}:{regional.get('dataset', '')}".rstrip(":"),
        mundial=f"{mundial['fuente']}:{etiqueta_mundial}".rstrip(":"),
    )

    try:
        if regional.get("fuente") == "eurostat":
            _verificar_eurostat(indicador, resultado, refrescar)
        elif regional.get("fuente") in {"gdl", "globaldatalab_shdi"}:
            _verificar_gdl(indicador, resultado, refrescar)
        else:
            resultado.estado = SIN_FUENTE
            resultado.detalle = f"fuente regional no soportada: {regional.get('fuente')}"
    except httpx.HTTPStatusError as error:
        resultado.estado = ERROR
        resultado.detalle = (
            f"HTTP {error.response.status_code} en {error.request.url.path.rsplit('/', 1)[-1]}"
        )
    except FileNotFoundError as error:
        resultado.estado = ERROR
        resultado.detalle = str(error)

    if resultado.estado == OK:
        _preview_coherencia(indicador, resultado)

    return resultado


def verificar(
    *, solo: str | None = None, refrescar: bool = False, fase: int = 1
) -> list[Resultado]:
    """Verifica los indicadores de una fase, opcionalmente uno solo."""
    seleccion = config.indicadores_de_fase(fase)
    if solo is not None:
        seleccion = [indicador for indicador in seleccion if indicador["id"] == solo]
        if not seleccion:
            raise ValueError(f"No hay ningún indicador de fase {fase} con id {solo!r}")
    return [verificar_indicador(indicador, refrescar=refrescar) for indicador in seleccion]


def formatear(resultados: list[Resultado]) -> str:
    """Tabla de texto para la consola."""
    cabecera = (
        f"{'indicador':22} {'fuente regional':26} {'fuente mundial':26} "
        f"{'ES21':>5} {'ESP-R':>6} {'ESP-M':>6} {'común':>6}  estado"
    )
    lineas = [cabecera, "-" * len(cabecera)]
    for resultado in resultados:
        avisos = list(resultado.avisos)
        if resultado.detalle:
            avisos.insert(0, resultado.detalle)
        sufijo = f" · {'; '.join(avisos)}" if avisos else ""
        lineas.append(
            f"{resultado.id:22} {resultado.regional:26} {resultado.mundial:26} "
            f"{_anio(resultado.anio_euskadi):>5} {_anio(resultado.anio_espana_regional):>6} "
            f"{_anio(resultado.anio_espana_mundial):>6} {_anio(resultado.anio_comun):>6}  "
            f"{resultado.estado}{sufijo}"
        )
    return "\n".join(lineas)


def _anio(valor: int | None) -> str:
    return str(valor) if valor is not None else "—"
