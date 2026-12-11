"""Transformación de las fuentes a una tabla larga común.

Cada indicador se convierte en una tabla con cinco columnas:
`geo_iso3 | anio | valor | estado | fuente`.

- `geo_iso3` es el código ISO3 del país. Euskadi no tiene ISO3 propio y se
  identifica con `ES21`, su código NUTS 2, para no confundirla con España.
- `fuente` distingue la serie de origen (`eurostat:<dataset>`,
  `worldbank:<indicador>` o `gdl:shdi`). Es lo que permite que España aparezca
  dos veces con valores distintos: una como fuente regional y otra como fuente
  mundial.
- `estado` conserva la marca de la fuente (`p`, `e`, `b`, `d`…) o `None`.

Las filas sin valor no se incluyen: la ausencia de dato se representa por la
ausencia de fila. Los agregados de Eurostat y del Banco Mundial se descartan en
este paso, para que no puedan colarse en un ranking.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import pandas as pd

from sieuskadi import config, geo
from sieuskadi.fuentes import eurostat, gdl, worldbank

COLUMNAS = ["geo_iso3", "anio", "valor", "estado", "fuente"]

GEO_EUSKADI = "ES21"
FUENTE_GDL = "gdl:shdi"


def etiqueta_fuente(fuente: Mapping[str, Any]) -> str:
    """Etiqueta estable de una fuente, la misma que usa la tabla larga."""
    nombre = fuente.get("fuente")
    if nombre == "eurostat":
        return f"eurostat:{fuente['dataset']}"
    if nombre == "worldbank":
        return f"worldbank:{fuente['indicador']}"
    if nombre in {"gdl", "globaldatalab_shdi"}:
        return FUENTE_GDL
    raise ValueError(f"Fuente {nombre!r} no soportada")


def _agregar(
    filas: list[dict[str, object]],
    geo_iso3: str,
    anio: int,
    valor: object,
    estado: str | None,
    fuente: str,
) -> None:
    """Añade una fila si hay valor; los huecos no entran en la tabla."""
    if valor is None or pd.isna(valor):
        return
    filas.append(
        {
            "geo_iso3": geo_iso3,
            "anio": int(anio),
            "valor": float(valor),  # type: ignore[arg-type]
            "estado": estado or None,
            "fuente": fuente,
        }
    )


def _eurostat(
    fuente: dict[str, Any], geos: list[str], *, refrescar: bool
) -> list[dict[str, object]]:
    """Filas de Eurostat para los códigos geográficos pedidos."""
    filtros: dict[str, Any] = dict(fuente.get("filtros") or {})
    filtros["geo"] = geos
    datos = eurostat.consulta(fuente["dataset"], filtros, refrescar=refrescar)
    etiqueta = etiqueta_fuente(fuente)
    filas: list[dict[str, object]] = []
    for fila in eurostat.filas(datos):
        codigo = str(fila["geo"])
        if codigo == GEO_EUSKADI:
            iso3 = GEO_EUSKADI
        else:
            try:
                iso3 = geo.eurostat_a_iso3(codigo)
            except KeyError:
                # Agregados (UE, eurozona, etc.) y códigos no reconocidos.
                continue
        _agregar(filas, iso3, int(fila["time"]), fila["valor"], fila["estado"], etiqueta)  # type: ignore[arg-type]
    return filas


def _eurostat_regional(fuente: dict[str, Any], *, refrescar: bool) -> list[dict[str, object]]:
    """Euskadi (`ES21`) y España (`ES`) en la fuente regional."""
    return _eurostat(fuente, ["ES21", "ES"], refrescar=refrescar)


def _eurostat_mundial(fuente: dict[str, Any], *, refrescar: bool) -> list[dict[str, object]]:
    """Países nacionales de Eurostat, sin regiones ni agregados."""
    return _eurostat(fuente, sorted(geo.ISO3_A_EUROSTAT.values()), refrescar=refrescar)


def _gdl_regional(fuente: dict[str, Any], *, refrescar: bool) -> list[dict[str, object]]:
    """Euskadi subnacional y España nacional del SHDI."""
    del refrescar  # el SHDI se lee de un fichero local
    campo = fuente.get("campo", "shdi")
    filas: list[dict[str, object]] = []

    euskadi = gdl.serie_subnacional(gdl.GDLCODE_EUSKADI)
    for _, fila in euskadi.iterrows():
        _agregar(filas, GEO_EUSKADI, int(fila["year"]), fila[campo], None, FUENTE_GDL)

    espana = gdl.serie_nacional("ESP")
    for _, fila in espana.iterrows():
        _agregar(filas, "ESP", int(fila["year"]), fila[campo], None, FUENTE_GDL)
    return filas


def _gdl_mundial(fuente: dict[str, Any], *, refrescar: bool) -> list[dict[str, object]]:
    """Nivel nacional del SHDI para todos los países."""
    del refrescar  # el SHDI se lee de un fichero local
    campo = fuente.get("campo", "shdi")
    datos = gdl.cargar()
    nacional = datos[datos["level"] == "National"]
    filas: list[dict[str, object]] = []
    for _, fila in nacional.iterrows():
        iso3 = geo.gdl_a_iso3(str(fila["isocode3"]))
        if len(iso3) != 3 or not iso3.isalpha():
            continue
        _agregar(filas, iso3, int(fila["year"]), fila[campo], None, FUENTE_GDL)
    return filas


def _worldbank(fuente: dict[str, Any], *, refrescar: bool) -> list[dict[str, object]]:
    """Serie mundial del Banco Mundial, sin agregados (METODOLOGIA §5)."""
    etiqueta = etiqueta_fuente(fuente)
    paises = worldbank.metadatos_paises(refrescar=refrescar)
    filas: list[dict[str, object]] = []
    for fila in worldbank.serie(fuente["indicador"], refrescar=refrescar):
        iso3 = str(fila["iso3"]).strip().upper()
        if iso3 not in paises:
            continue
        _agregar(filas, iso3, int(fila["anio"]), fila["valor"], fila["estado"], etiqueta)  # type: ignore[arg-type]
    return filas


def transformar_indicador(indicador: dict[str, Any], *, refrescar: bool = False) -> pd.DataFrame:
    """Convierte un indicador del catálogo en su tabla larga."""
    regional = indicador["regional"]
    mundial = indicador["mundial"]
    filas: list[dict[str, object]] = []

    for fuente, ambito in ((regional, "regional"), (mundial, "mundial")):
        nombre = fuente.get("fuente")
        if nombre == "eurostat":
            if ambito == "regional":
                filas.extend(_eurostat_regional(fuente, refrescar=refrescar))
            else:
                filas.extend(_eurostat_mundial(fuente, refrescar=refrescar))
        elif nombre == "worldbank":
            filas.extend(_worldbank(fuente, refrescar=refrescar))
        elif nombre in {"gdl", "globaldatalab_shdi"}:
            if ambito == "regional":
                filas.extend(_gdl_regional(fuente, refrescar=refrescar))
            else:
                filas.extend(_gdl_mundial(fuente, refrescar=refrescar))
        else:
            raise ValueError(f"Fuente {nombre!r} no soportada en {indicador['id']} ({ambito})")

    tabla = pd.DataFrame(filas, columns=COLUMNAS)
    if tabla.empty:
        return tabla
    tabla["anio"] = tabla["anio"].astype(int)
    tabla["valor"] = tabla["valor"].astype(float)
    # España puede venir de la fuente regional y de la mundial; si es el mismo
    # dataset y el mismo valor, la fila es idéntica y se queda una sola vez.
    tabla = tabla.drop_duplicates(ignore_index=True)
    return tabla.sort_values(["fuente", "geo_iso3", "anio"], ignore_index=True)


def transformar(*, fase: int = 1, refrescar: bool = False) -> dict[str, pd.DataFrame]:
    """Tabla larga de todos los indicadores de una fase, por identificador."""
    return {
        indicador["id"]: transformar_indicador(indicador, refrescar=refrescar)
        for indicador in config.indicadores_de_fase(fase)
    }
