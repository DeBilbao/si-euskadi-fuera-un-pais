"""Cliente del Banco Mundial (API v2) con paginación y caché.

La respuesta es `[metadatos, datos]` y viene paginada. Se pide `per_page=20000`
para traer la serie completa de un indicador en una o dos páginas. Los agregados
(regiones, grupos de renta, «mundo») se excluyen con `geo.paises_mundo`, usando
los metadatos de país.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from typing import Any

from sieuskadi.fuentes.cache import descargar

BASE = "https://api.worldbank.org/v2"
POR_PAGINA = 20000


def _extraer(payload: Any) -> tuple[Mapping[str, Any], list[Mapping[str, Any]]]:
    """Separa `[metadatos, datos]`; `datos` puede venir como `None`."""
    if not isinstance(payload, list) or len(payload) != 2:
        raise ValueError(f"Respuesta del Banco Mundial inesperada: {str(payload)[:200]}")
    metadatos, datos = payload
    return metadatos, list(datos or [])


def _fila(registro: Mapping[str, Any]) -> dict[str, object]:
    """Normaliza un registro de la API a la tabla larga del pipeline."""
    pais = registro.get("countryiso3code") or registro.get("country", {}).get("id", "")
    return {
        "iso3": str(pais).upper(),
        "anio": int(registro["date"]),
        "valor": float(registro["value"]) if registro.get("value") is not None else None,
        "estado": registro.get("obs_status") or None,
    }


def serie(indicador: str, *, refrescar: bool = False) -> list[dict[str, object]]:
    """Serie completa de un indicador para todas las economías, paginada y cacheada."""
    filas: list[dict[str, object]] = []
    pagina = 1
    total_paginas = 1
    while pagina <= total_paginas:
        destino = descargar(
            f"{BASE}/country/all/indicator/{indicador}",
            f"worldbank/{indicador}_p{pagina}.json",
            params={"format": "json", "per_page": POR_PAGINA, "page": pagina},
            refrescar=refrescar,
        )
        metadatos, datos = _extraer(json.loads(destino.read_text(encoding="utf-8")))
        total_paginas = int(metadatos.get("pages", 1))
        filas.extend(_fila(registro) for registro in datos)
        pagina += 1
    return filas


def metadatos_paises_detalle(*, refrescar: bool = False) -> dict[str, dict[str, str]]:
    """`{iso3: {nombre, iso2}}` de los países, sin agregados (METODOLOGIA §5)."""
    destino = descargar(
        f"{BASE}/country",
        "worldbank/paises.json",
        params={"format": "json", "per_page": 400},
        refrescar=refrescar,
    )
    metadatos, paises = _extraer(json.loads(destino.read_text(encoding="utf-8")))
    del metadatos
    detalle: dict[str, dict[str, str]] = {}
    for fila in paises:
        iso3 = str(fila.get("id", "")).strip().upper()
        if len(iso3) != 3 or not iso3.isalpha():
            continue
        region = fila.get("region")
        region_id = region.get("id") if isinstance(region, Mapping) else None
        if region_id == "NA":
            continue
        detalle[iso3] = {
            "nombre": str(fila.get("name", iso3)),
            "iso2": str(fila.get("iso2Code", "")).strip().upper(),
        }
    return detalle


def metadatos_paises(*, refrescar: bool = False) -> dict[str, str]:
    """`{iso3: nombre}` de los países del mundo, sin agregados (METODOLOGIA §5)."""
    return {
        iso3: datos["nombre"]
        for iso3, datos in metadatos_paises_detalle(refrescar=refrescar).items()
    }


def ultimo_anio(serie_pais: Iterable[Mapping[str, object]]) -> int | None:
    """Último año con dato no nulo de una serie."""
    anios = [int(fila["anio"]) for fila in serie_pais if fila.get("valor") is not None]  # type: ignore[arg-type]
    return max(anios) if anios else None


def valor_en(serie_pais: Iterable[Mapping[str, object]], anio: int) -> float | None:
    """Valor de un año concreto, o `None` si no hay dato."""
    for fila in serie_pais:
        if int(fila["anio"]) == anio:  # type: ignore[arg-type]
            return float(fila["valor"]) if fila.get("valor") is not None else None  # type: ignore[arg-type]
    return None


def solo_pais(serie_completa: Iterable[Mapping[str, object]], iso3: str) -> list[dict[str, object]]:
    """Filtra la serie de un país concreto."""
    return [dict(fila) for fila in serie_completa if fila.get("iso3") == iso3]
