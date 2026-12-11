"""Lector del *Subnational HDI* de Global Data Lab.

El fichero se descarga a mano desde `https://globaldatalab.org/shdi/download/`
(requiere cuenta) y se deja en `data/raw/gdl/`. Esta versión lleva el DOI
permanente `https://doi.org/10.34973/qbpx-by38`.

El SHDI usa el mismo método que el IDH del PNUD para los países, así que Euskadi
(`ESPr104`, «Pais Vasco») y los países son directamente comparables: método de
ajuste `ninguno` (METODOLOGIA §2.1).
"""

from __future__ import annotations

import os
import re
from functools import lru_cache
from pathlib import Path

import pandas as pd

from sieuskadi.fuentes.cache import DIR_CRUDO

DOI = "https://doi.org/10.34973/qbpx-by38"
GDLCODE_EUSKADI = "ESPr104"

DIR_GDL = Path(os.environ.get("SIEUSKADI_GDL_DIR", DIR_CRUDO / "gdl"))

# Significado de las columnas que usa el pipeline, según
# `Subnational HDI Labels v10.2.csv` (se conserva en `data/raw/gdl/` como
# trazabilidad; el pipeline no lo lee):
#   isocode3  ISO 3166-1 alfa-3 del país
#   country   nombre del país
#   year      año del dato
#   gdlcode   código de región de Global Data Lab (p. ej. `ESPr104`)
#   level     nivel de agregación (`National`, `Subnat`, ...)
#   region    nombre de la región subnacional (`Pais Vasco`)
#   shdi      Subnational HDI (0–1)
#   lifexp    esperanza de vida al nacer (años)
#   esch      años esperados de escolarización
#   lgnic     logaritmo del INB per cápita (USD 2017 PPA)
#   pop       población en miles
COLUMNAS = [
    "isocode3",
    "country",
    "year",
    "gdlcode",
    "level",
    "region",
    "shdi",
    "lifexp",
    "esch",
    "lgnic",
    "pop",
]

_PATRON_DATOS = re.compile(r"Subnational HDI Data v(?P<version>[\d.]+)\.csv$")


def _version_de(ruta: Path) -> tuple[int, ...]:
    coincidencia = _PATRON_DATOS.search(ruta.name)
    if not coincidencia:
        return ()
    return tuple(int(parte) for parte in coincidencia.group("version").split("."))


def disponible(directorio: Path | None = None) -> bool:
    """Indica si el CSV del SHDI está presente en la caché local."""
    try:
        fichero_datos(directorio)
    except FileNotFoundError:
        return False
    return True


def fichero_datos(directorio: Path | None = None) -> Path:
    """Ruta del CSV de datos más reciente dentro del directorio.

    Si no hay ninguno, lanza `FileNotFoundError` explicando de dónde sale el
    fichero: el pipeline no descarga esta fuente automáticamente.
    """
    directorio = directorio or DIR_GDL
    candidatos = [ruta for ruta in directorio.glob("Subnational HDI Data*.csv")]
    if not candidatos:
        raise FileNotFoundError(
            f"No hay fichero del SHDI en {directorio}. Descárgalo desde "
            f"{DOI} y déjalo ahí (la descarga directa pide registro)."
        )
    return max(candidatos, key=_version_de)


def version(directorio: Path | None = None) -> str:
    """Versión del SHDI a partir del nombre del fichero (p. ej. `10.2`)."""
    return ".".join(str(parte) for parte in _version_de(fichero_datos(directorio)))


def cargar(directorio: Path | None = None) -> pd.DataFrame:
    """Carga el SHDI con los tipos correctos y solo las columnas que usamos.

    El fichero pesa unos 13 MB y se usa para varios indicadores, así que el
    resultado se guarda en memoria mientras dure el proceso.
    """
    return _cargar(str(directorio or DIR_GDL))


@lru_cache(maxsize=4)
def _cargar(directorio: str) -> pd.DataFrame:
    ruta = fichero_datos(Path(directorio))
    datos = pd.read_csv(ruta, dtype={"isocode3": str, "gdlcode": str}, usecols=COLUMNAS)
    datos["year"] = datos["year"].astype(int)
    return datos.sort_values(["isocode3", "gdlcode", "year"], ignore_index=True)


def serie_subnacional(gdlcode: str, directorio: Path | None = None) -> pd.DataFrame:
    """Serie de una región concreta (Euskadi es `ESPr104`)."""
    datos = cargar(directorio)
    return datos[datos["gdlcode"] == gdlcode].reset_index(drop=True)


def serie_nacional(iso3: str, directorio: Path | None = None) -> pd.DataFrame:
    """Serie nacional de un país (nivel `National`, que coincide con el IDH del PNUD)."""
    datos = cargar(directorio)
    filtro = (datos["isocode3"] == iso3) & (datos["level"] == "National")
    return datos[filtro].reset_index(drop=True)


def regiones_de(iso3: str, directorio: Path | None = None) -> pd.DataFrame:
    """Regiones subnacionales disponibles de un país (`gdlcode`, `region`)."""
    datos = cargar(directorio)
    filtro = (datos["isocode3"] == iso3) & (datos["level"] == "Subnat")
    return datos.loc[filtro, ["gdlcode", "region"]].drop_duplicates().reset_index(drop=True)


def ultimo_anio(serie: pd.DataFrame) -> int | None:
    """Último año con valor de SHDI no nulo."""
    con_dato = serie[serie["shdi"].notna()]
    if con_dato.empty:
        return None
    return int(con_dato["year"].max())
