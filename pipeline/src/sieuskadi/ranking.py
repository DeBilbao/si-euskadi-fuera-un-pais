"""Construcción de los rankings por universo (METODOLOGIA §3, §5 y §6).

El año de referencia es el último año común a Euskadi, España regional y España
mundial. Para cada país se usa el valor de ese año o, si falta, el de hasta dos
años antes, marcado como `anio_sustituto`. Los valores se redondean a la
precisión publicada antes de ordenar y asignar puestos; los empates comparten
puesto y los vecinos saltan los valores iguales (METODOLOGIA §6).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

import pandas as pd

from sieuskadi import ajustar, coherencia
from sieuskadi.ajustar import Ajuste
from sieuskadi.transformar import etiqueta_fuente

GEO_EUSKADI = "ES21"
GEO_ESPANA = "ESP"

SENTIDOS = frozenset({"mas_es_mejor", "menos_es_mejor", "neutral"})
SUSTITUTOS_MAXIMOS = 2

Poblacion = Mapping[int, Mapping[str, float]]


@dataclass(frozen=True)
class Pais:
    """Un elemento del ranking (un país o Euskadi)."""

    iso3: str
    valor: float
    anio: int
    anio_sustituto: bool
    es_euskadi: bool = False
    poblacion: float | None = None


@dataclass(frozen=True)
class Vecino:
    """País inmediatamente por delante o por detrás, con valor distinto."""

    iso3: str
    valor: float


@dataclass(frozen=True)
class Faltante:
    """País del universo que no entra en el ranking y por qué."""

    iso3: str
    motivo: str  # "sin_datos" | "sin_anio"


@dataclass(frozen=True)
class ResultadoUniverso:
    """Ranking completo de un universo."""

    universo: str
    anio: int
    total: int
    puesto: int
    anterior: Vecino | None
    siguiente: Vecino | None
    empatados: list[Vecino]
    paises: list[Pais]
    ajuste: Ajuste
    control_coherencia: coherencia.ResultadoCoherencia
    faltantes: list[Faltante]


@dataclass(frozen=True)
class PuntoSerie:
    """Puesto de Euskadi en un año y universo."""

    anio: int
    universo: str
    puesto: int
    total: int


def _redondear(valor: float, decimales: int) -> float:
    """Redondeo a la precisión publicada, con la mitad hacia arriba."""
    cuantia = Decimal(1).scaleb(-decimales)
    return float(Decimal(str(valor)).quantize(cuantia, rounding=ROUND_HALF_UP))


def _filas(tabla: pd.DataFrame, geo: str, fuente: str) -> pd.DataFrame:
    return tabla[(tabla["geo_iso3"] == geo) & (tabla["fuente"] == fuente)]


def _anios(tabla: pd.DataFrame, geo: str, fuente: str) -> set[int]:
    return {int(anio) for anio in _filas(tabla, geo, fuente)["anio"]}


def _valor_en(tabla: pd.DataFrame, geo: str, fuente: str, anio: int) -> float | None:
    filas = _filas(tabla, geo, fuente)
    filas = filas[filas["anio"] == anio]
    if filas.empty:
        return None
    valores = filas["valor"].unique()
    if len(valores) > 1:
        raise ValueError(f"Hay más de un valor para {geo} en {anio} y {fuente}: {valores.tolist()}")
    return float(valores[0])


def anios_comparables(indicador: dict[str, Any], tabla: pd.DataFrame) -> list[int]:
    """Años utilizables para el ranking.

    Con ajuste `ninguno` basta con que haya dato de Euskadi. Con `ratio` o
    `diferencia` se exige además que España tenga dato regional y mundial en el
    mismo año, porque el ajuste usa las dos series (METODOLOGIA §3.5).
    """
    regional = etiqueta_fuente(indicador["regional"])
    anios_euskadi = _anios(tabla, GEO_EUSKADI, regional)
    if indicador.get("ajuste", "ninguno") in {"ratio", "diferencia"}:
        mundial = etiqueta_fuente(indicador["mundial"])
        anios_euskadi = (
            anios_euskadi & _anios(tabla, GEO_ESPANA, regional) & _anios(tabla, GEO_ESPANA, mundial)
        )
    return sorted(anios_euskadi)


def anio_referencia(indicador: dict[str, Any], tabla: pd.DataFrame) -> int:
    """Último año de Euskadi o, con ratio/diferencia, último año común."""
    anios = anios_comparables(indicador, tabla)
    if not anios:
        if indicador.get("ajuste", "ninguno") in {"ratio", "diferencia"}:
            raise ValueError(
                f"{indicador['id']}: no hay ningún año común a Euskadi, España regional "
                "y España mundial"
            )
        raise ValueError(f"{indicador['id']}: no hay ningún año con dato de Euskadi")
    return anios[-1]


def _valor_con_sustituto(
    tabla: pd.DataFrame, iso3: str, fuente: str, anio: int
) -> tuple[float, int, bool] | None:
    """Valor del año de referencia o, si falta, de hasta dos años antes."""
    for atras in range(SUSTITUTOS_MAXIMOS + 1):
        valor = _valor_en(tabla, iso3, fuente, anio - atras)
        if valor is not None:
            return valor, anio - atras, atras > 0
    return None


def _conjunto_universo(
    universo: str,
    paises_mundo: Mapping[str, Any],
    config_universos: Mapping[str, Any],
) -> set[str]:
    if universo == "mundo":
        return set(paises_mundo)
    if universo in {"ue27", "ocde"}:
        return set(config_universos[universo])
    raise ValueError(f"Universo desconocido: {universo!r}")


def _aplicar_tamano(
    paises: set[str],
    poblacion: Mapping[str, float],
    config_universos: Mapping[str, Any],
) -> set[str]:
    """Filtra por población, manteniendo siempre España como referencia."""
    limites = config_universos["tamano_parecido"]
    minimo = float(limites["poblacion_min"])
    maximo = float(limites["poblacion_max"])
    filtrados = {
        iso3 for iso3 in paises if iso3 in poblacion and minimo <= float(poblacion[iso3]) <= maximo
    }
    filtrados.add(GEO_ESPANA)
    return filtrados


def _vecino(
    paises: list[Pais], valor_euskadi: float, descendente: bool, anterior: bool
) -> Vecino | None:
    """Primer país con valor distinto en el lado pedido del ranking."""
    if anterior:
        candidatos = [
            pais
            for pais in paises
            if (pais.valor > valor_euskadi if descendente else pais.valor < valor_euskadi)
        ]
        if not candidatos:
            return None
        objetivo = (
            min(pais.valor for pais in candidatos)
            if descendente
            else max(pais.valor for pais in candidatos)
        )
    else:
        candidatos = [
            pais
            for pais in paises
            if (pais.valor < valor_euskadi if descendente else pais.valor > valor_euskadi)
        ]
        if not candidatos:
            return None
        objetivo = (
            max(pais.valor for pais in candidatos)
            if descendente
            else min(pais.valor for pais in candidatos)
        )
    elegido = min(
        (pais for pais in candidatos if pais.valor == objetivo), key=lambda pais: pais.iso3
    )
    return Vecino(iso3=elegido.iso3, valor=elegido.valor)


def construir_universo(
    indicador: dict[str, Any],
    tabla: pd.DataFrame,
    *,
    universo: str,
    paises_mundo: Mapping[str, Any],
    config_universos: Mapping[str, Any],
    poblacion: Poblacion,
    tamano_parecido: bool = False,
    anio: int | None = None,
) -> ResultadoUniverso:
    """Construye el ranking de Euskadi y los países de un universo."""
    sentido = str(indicador.get("sentido", "mas_es_mejor"))
    if sentido not in SENTIDOS:
        raise ValueError(f"Sentido desconocido: {sentido!r}")
    decimales = int(indicador.get("decimales", 2))
    regional = etiqueta_fuente(indicador["regional"])
    mundial = etiqueta_fuente(indicador["mundial"])
    anio = anio or anio_referencia(indicador, tabla)

    paises_universo = _conjunto_universo(universo, paises_mundo, config_universos)
    if tamano_parecido:
        paises_universo = _aplicar_tamano(
            paises_universo, poblacion.get(anio, {}), config_universos
        )
    paises_universo.add(GEO_ESPANA)

    elementos: list[Pais] = []
    for iso3 in sorted(paises_universo):
        encontrado = _valor_con_sustituto(tabla, iso3, mundial, anio)
        if encontrado is None:
            continue
        valor, anio_dato, sustituto = encontrado
        elementos.append(
            Pais(
                iso3=iso3,
                valor=_redondear(valor, decimales),
                anio=anio_dato,
                anio_sustituto=sustituto,
                poblacion=poblacion.get(anio, {}).get(iso3),
            )
        )

    euskadi_regional = _valor_en(tabla, GEO_EUSKADI, regional, anio)
    if euskadi_regional is None:
        raise ValueError(f"{indicador['id']}: sin dato de Euskadi en {anio}")
    espana_regional = _valor_en(tabla, GEO_ESPANA, regional, anio)
    espana_mundial = _valor_en(tabla, GEO_ESPANA, mundial, anio)
    ajuste = ajustar.aplicar(
        str(indicador.get("ajuste", "ninguno")),
        euskadi_regional=euskadi_regional,
        espana_regional=espana_regional,
        espana_mundial=espana_mundial,
    )
    euskadi = Pais(
        iso3=GEO_EUSKADI,
        valor=_redondear(ajuste.valor, decimales),
        anio=anio,
        anio_sustituto=False,
        es_euskadi=True,
    )
    elementos.append(euskadi)

    descendente = sentido != "menos_es_mejor"
    elementos.sort(key=lambda pais: (-pais.valor if descendente else pais.valor, pais.iso3))

    posiciones: dict[str, int] = {}
    posicion_actual = 1
    for indice, pais in enumerate(elementos):
        if indice == 0 or pais.valor != elementos[indice - 1].valor:
            posicion_actual = indice + 1
        posiciones[pais.iso3] = posicion_actual

    empatados = [
        Vecino(iso3=pais.iso3, valor=pais.valor)
        for pais in elementos
        if pais.valor == euskadi.valor and not pais.es_euskadi
    ]

    presentes = {pais.iso3 for pais in elementos}
    faltantes: list[Faltante] = []
    for iso3 in sorted(paises_universo - presentes):
        filas = tabla[(tabla["geo_iso3"] == iso3) & (tabla["fuente"] == mundial)]
        motivo = "sin_datos" if filas.empty else "sin_anio"
        faltantes.append(Faltante(iso3=iso3, motivo=motivo))

    return ResultadoUniverso(
        universo=universo,
        anio=anio,
        total=len(elementos),
        puesto=posiciones[GEO_EUSKADI],
        anterior=_vecino(elementos, euskadi.valor, descendente, anterior=True),
        siguiente=_vecino(elementos, euskadi.valor, descendente, anterior=False),
        empatados=empatados,
        paises=elementos,
        ajuste=ajuste,
        control_coherencia=coherencia.evaluar_indicador_tabla(indicador, tabla, anio),
        faltantes=faltantes,
    )


def construir_universos(
    indicador: dict[str, Any],
    tabla: pd.DataFrame,
    *,
    paises_mundo: Mapping[str, Any],
    config_universos: Mapping[str, Any],
    poblacion: Poblacion,
    tamano_parecido: bool = False,
) -> dict[str, ResultadoUniverso]:
    """Rankings de todos los universos admitidos por el indicador."""
    anio = anio_referencia(indicador, tabla)
    return {
        universo: construir_universo(
            indicador,
            tabla,
            universo=universo,
            paises_mundo=paises_mundo,
            config_universos=config_universos,
            poblacion=poblacion,
            tamano_parecido=tamano_parecido,
            anio=anio,
        )
        for universo in indicador.get("universos", [])
    }


def serie_puesto(
    indicador: dict[str, Any],
    tabla: pd.DataFrame,
    *,
    paises_mundo: Mapping[str, Any],
    config_universos: Mapping[str, Any],
    poblacion: Poblacion,
    tamano_parecido: bool = False,
) -> list[PuntoSerie]:
    """Evolución del puesto de Euskadi, si hay al menos cinco años comparables."""
    anios = anios_comparables(indicador, tabla)
    if len(anios) < 5:
        return []

    puntos: list[PuntoSerie] = []
    for universo in indicador.get("universos", []):
        for anio in anios:
            resultado = construir_universo(
                indicador,
                tabla,
                universo=universo,
                paises_mundo=paises_mundo,
                config_universos=config_universos,
                poblacion=poblacion,
                tamano_parecido=tamano_parecido,
                anio=anio,
            )
            puntos.append(
                PuntoSerie(
                    anio=anio,
                    universo=universo,
                    puesto=resultado.puesto,
                    total=resultado.total,
                )
            )
    return puntos
