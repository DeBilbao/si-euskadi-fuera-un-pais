"""Control de coherencia entre la fuente regional y la mundial (METODOLOGIA §4).

Se compara el valor de España en las dos fuentes para el mismo año. El estado
resultante es `ok`, `aviso`, `bloqueo` o `no_aplica`.

El control no bloquea cuando el indicador usa ajuste `ratio` o `diferencia`: el
ajuste ya corrige el desnivel y el valor se muestra en la ficha técnica. En ese
caso el estado se conserva, pero `bloquea` es falso.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from sieuskadi.transformar import etiqueta_fuente

OK = "ok"
AVISO = "aviso"
BLOQUEO = "bloqueo"
NO_APLICA = "no_aplica"

ESTADOS = frozenset({OK, AVISO, BLOQUEO, NO_APLICA})


@dataclass(frozen=True)
class ResultadoCoherencia:
    """Resultado del control, con los valores y umbrales que lo justifican."""

    estado: str
    diferencia_pct: float | None
    espana_regional: float | None
    espana_mundial: float | None
    umbral_aviso: float
    umbral_bloqueo: float
    bloquea: bool
    detalle: str | None = None
    anio: int | None = None


def es_misma_fuente(indicador: dict[str, Any]) -> bool:
    """Indica si la fuente regional y la mundial son el mismo dataset.

    Comparar España consigo misma no aporta información: en ese caso el control
    se marca `no_aplica` (decisión registrada en DECISIONES.md).
    """
    regional = indicador["regional"]
    mundial = indicador["mundial"]
    return (
        regional.get("fuente") == mundial.get("fuente")
        and regional.get("dataset") == mundial.get("dataset")
        and regional.get("indicador") == mundial.get("indicador")
    )


def evaluar(
    *,
    espana_regional: float | None,
    espana_mundial: float | None,
    umbral_aviso: float = 5.0,
    umbral_bloqueo: float = 15.0,
    no_aplica: bool = False,
    mismo_dataset: bool = False,
    ajuste: str = "ninguno",
    detalle: str | None = None,
    anio: int | None = None,
) -> ResultadoCoherencia:
    """Calcula el estado de coherencia a partir de los dos valores de España."""
    base = {
        "espana_regional": espana_regional,
        "espana_mundial": espana_mundial,
        "umbral_aviso": umbral_aviso,
        "umbral_bloqueo": umbral_bloqueo,
        "anio": anio,
    }

    if no_aplica or mismo_dataset:
        motivo = detalle or (
            "no_aplica declarado en el catálogo"
            if no_aplica
            else "la fuente regional y la mundial son el mismo dataset"
        )
        return ResultadoCoherencia(
            estado=NO_APLICA, diferencia_pct=None, bloquea=False, detalle=motivo, **base
        )

    if espana_regional is None or espana_mundial is None:
        return ResultadoCoherencia(
            estado=NO_APLICA,
            diferencia_pct=None,
            bloquea=False,
            detalle=detalle or "faltan valores de España para comparar",
            **base,
        )

    if espana_mundial == 0:
        return ResultadoCoherencia(
            estado=NO_APLICA,
            diferencia_pct=None,
            bloquea=False,
            detalle=detalle or "el valor mundial de España es 0: el porcentaje no está definido",
            **base,
        )

    diferencia = abs(espana_regional - espana_mundial) / abs(espana_mundial) * 100
    if diferencia <= umbral_aviso:
        estado = OK
    elif diferencia <= umbral_bloqueo:
        estado = AVISO
    else:
        estado = BLOQUEO

    return ResultadoCoherencia(
        estado=estado,
        diferencia_pct=diferencia,
        bloquea=estado == BLOQUEO and ajuste == "ninguno",
        detalle=detalle,
        **base,
    )


def evaluar_indicador(
    indicador: dict[str, Any],
    *,
    espana_regional: float | None,
    espana_mundial: float | None,
    anio: int | None = None,
) -> ResultadoCoherencia:
    """Aplica el control con los umbrales y excepciones del catálogo."""
    opciones = indicador.get("coherencia") or {}
    return evaluar(
        espana_regional=espana_regional,
        espana_mundial=espana_mundial,
        umbral_aviso=float(opciones.get("aviso", 5)),
        umbral_bloqueo=float(opciones.get("bloqueo", 15)),
        no_aplica=bool(opciones.get("no_aplica", False)),
        mismo_dataset=es_misma_fuente(indicador),
        ajuste=str(indicador.get("ajuste", "ninguno")),
        anio=anio,
    )


def _serie_espana(tabla: pd.DataFrame, fuente: str) -> dict[int, float]:
    """`{año: valor}` de España en una fuente concreta."""
    filas = tabla[(tabla["geo_iso3"] == "ESP") & (tabla["fuente"] == fuente)]
    return {
        int(anio): float(valor) for anio, valor in zip(filas["anio"], filas["valor"], strict=True)
    }


def evaluar_indicador_tabla(
    indicador: dict[str, Any],
    tabla: pd.DataFrame,
    anio_referencia: int,
) -> ResultadoCoherencia:
    """Control de coherencia usando la tabla larga.

    Si falta el valor de España en la fuente mundial en el año de referencia, se
    usa el último año común a las dos fuentes y se deja constancia en `anio`.
    Si no hay ningún año común, se marca `no_aplica`.
    """
    opciones = indicador.get("coherencia") or {}
    umbral_aviso = float(opciones.get("aviso", 5))
    umbral_bloqueo = float(opciones.get("bloqueo", 15))
    ajuste = str(indicador.get("ajuste", "ninguno"))
    no_aplica = bool(opciones.get("no_aplica", False))
    mismo_dataset = es_misma_fuente(indicador)

    regional = _serie_espana(tabla, etiqueta_fuente(indicador["regional"]))
    mundial = _serie_espana(tabla, etiqueta_fuente(indicador["mundial"]))

    if no_aplica or mismo_dataset:
        return evaluar(
            espana_regional=regional.get(anio_referencia),
            espana_mundial=mundial.get(anio_referencia),
            umbral_aviso=umbral_aviso,
            umbral_bloqueo=umbral_bloqueo,
            no_aplica=no_aplica,
            mismo_dataset=mismo_dataset,
            ajuste=ajuste,
            anio=anio_referencia,
        )

    comunes = sorted(anio for anio in set(regional) & set(mundial) if anio <= anio_referencia)
    if not comunes:
        return evaluar(
            espana_regional=None,
            espana_mundial=None,
            umbral_aviso=umbral_aviso,
            umbral_bloqueo=umbral_bloqueo,
            no_aplica=True,
            ajuste=ajuste,
            detalle="no hay ningún año común a las dos fuentes de España",
            anio=None,
        )

    anio_control = comunes[-1]
    detalle = None
    if anio_control != anio_referencia:
        detalle = (
            f"calculado en {anio_control}, último año común a las dos fuentes "
            f"(el año de referencia es {anio_referencia})"
        )
    return evaluar(
        espana_regional=regional[anio_control],
        espana_mundial=mundial[anio_control],
        umbral_aviso=umbral_aviso,
        umbral_bloqueo=umbral_bloqueo,
        no_aplica=False,
        mismo_dataset=False,
        ajuste=ajuste,
        detalle=detalle,
        anio=anio_control,
    )
