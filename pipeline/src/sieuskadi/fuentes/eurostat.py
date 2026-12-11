"""Cliente de Eurostat: lector de JSON-stat 2.0 y consulta con caché.

Eurostat devuelve JSON-stat 2.0, donde los valores vienen en un vector plano
(`value`) indexado por la combinación de dimensiones en orden `id`, con la
última dimensión variando más rápido. Los valores pueden faltar (huecos) y
llevar marcas de estado (`p` provisional, `e` estimado, `b` ruptura de serie).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Any

from sieuskadi.fuentes.cache import descargar, ruta_cruda

BASE = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"


def _slug(filtros: Mapping[str, str | Sequence[str]]) -> str:
    """Sufijo estable y corto para nombrar la caché según los filtros."""
    partes: list[str] = []
    for clave in sorted(filtros):
        valor = filtros[clave]
        if isinstance(valor, str):
            partes.append(f"{clave}={valor}")
        else:
            partes.append(f"{clave}={'-'.join(valor)}")
    resumen = hashlib.sha1("&".join(partes).encode("utf-8")).hexdigest()[:8]
    return resumen


def consulta(
    dataset: str,
    filtros: Mapping[str, str | Sequence[str]],
    *,
    refrescar: bool = False,
) -> dict[str, Any]:
    """Descarga (o recupera de la caché) un dataset de Eurostat ya filtrado."""
    destino = descargar(
        f"{BASE}/{dataset}",
        f"eurostat/{dataset}_{_slug(filtros)}.json",
        params={"format": "JSON", "lang": "EN", **filtros},
        refrescar=refrescar,
    )
    return json.loads(destino.read_text(encoding="utf-8"))


def _indices(datos: Mapping[str, Any], dimension: str) -> dict[str, int]:
    """`{código: posición}` de una dimensión."""
    categoria = datos["dimension"][dimension]["category"]
    return dict(categoria["index"])


def categorias(datos: Mapping[str, Any], dimension: str) -> dict[str, str]:
    """`{código: etiqueta}` de una dimensión."""
    categoria = datos["dimension"][dimension]["category"]
    etiquetas: dict[str, str] = categoria.get("label", {})
    return {codigo: etiquetas.get(codigo, codigo) for codigo in categoria["index"]}


def _coordenadas(indice: int, tamanos: Sequence[int]) -> list[int]:
    """Convierte el índice plano de JSON-stat en coordenadas por dimensión."""
    coordenadas: list[int] = []
    resto = indice
    for tamano in reversed(tamanos):
        coordenadas.append(resto % tamano)
        resto //= tamano
    return list(reversed(coordenadas))


def filas(datos: Mapping[str, Any]) -> list[dict[str, object]]:
    """Convierte un dataset JSON-stat en una tabla larga de diccionarios.

    Cada fila lleva una clave por dimensión (`geo`, `time`, ...), más `valor`
    (float o `None`) y `estado` (la marca de Eurostat, o `None`).
    """
    dimensiones: list[str] = list(datos["id"])
    tamanos: list[int] = list(datos["size"])
    indices = {dimension: _indices(datos, dimension) for dimension in dimensiones}
    codigos = {
        dimension: {posicion: codigo for codigo, posicion in indices[dimension].items()}
        for dimension in dimensiones
    }

    valores = datos.get("value", {})
    if isinstance(valores, list):
        valores = {str(i): v for i, v in enumerate(valores) if v is not None}
    estados = datos.get("status", {}) or {}

    tabla: list[dict[str, object]] = []
    for clave, valor in valores.items():
        coordenadas = _coordenadas(int(clave), tamanos)
        fila: dict[str, object] = {
            dimension: codigos[dimension][posicion]
            for dimension, posicion in zip(dimensiones, coordenadas, strict=True)
        }
        fila["valor"] = float(valor) if valor is not None else None
        fila["estado"] = estados.get(clave)
        tabla.append(fila)
    return tabla


def dimensiones_abiertas(
    datos: Mapping[str, Any],
    filtros: Mapping[str, str | Sequence[str]],
    ignorar: Sequence[str] = ("geo", "time"),
) -> dict[str, list[str]]:
    """Dimensiones con más de una categoría que el filtro no fija.

    Una dimensión abierta deja que Eurostat elija por nosotros (normalmente la
    primera categoría), que es una fuente silenciosa de errores: el dataset
    puede devolver «Total» o «Hombres» sin que nadie lo haya decidido.
    """
    abiertas: dict[str, list[str]] = {}
    for dimension, tamano in zip(datos["id"], datos["size"], strict=True):
        if dimension in ignorar or dimension in filtros or tamano <= 1:
            continue
        abiertas[dimension] = list(categorias(datos, dimension))
    return abiertas


def anios(datos: Mapping[str, Any]) -> list[int]:
    """Años disponibles en el dataset, de menor a mayor."""
    return sorted(int(codigo) for codigo in _indices(datos, "time"))


def ultimo_anio(datos: Mapping[str, Any], geo: str) -> int | None:
    """Último año con dato (no nulo) para un código geográfico."""
    disponibles = [
        int(fila["time"])  # type: ignore[arg-type]
        for fila in filas(datos)
        if fila.get("geo") == geo and fila.get("valor") is not None
    ]
    return max(disponibles) if disponibles else None


def valor(datos: Mapping[str, Any], geo: str, anio: int) -> dict[str, object] | None:
    """Fila (valor y estado) de un `geo` en un año concreto."""
    for fila in filas(datos):
        if fila.get("geo") == geo and int(fila["time"]) == anio:  # type: ignore[arg-type]
            return fila
    return None


def ruta_cache(dataset: str, filtros: Mapping[str, str | Sequence[str]]) -> str:
    """Ruta relativa del fichero de caché de una consulta (para pruebas y depuración)."""
    return f"eurostat/{dataset}_{_slug(filtros)}.json"


def existe_cache(dataset: str, filtros: Mapping[str, str | Sequence[str]]) -> bool:
    """Indica si la consulta ya está descargada."""
    return ruta_cruda(ruta_cache(dataset, filtros)).exists()
