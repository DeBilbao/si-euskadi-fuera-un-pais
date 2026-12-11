"""Pruebas del lector del SHDI, con un recorte real del fichero v10.2.

El *fixture* son 14 filas copiadas del CSV original (Euskadi desde 2018 y el
nivel nacional de ESP, FRA, DEU y PRT desde 2022); no hay ninguna cifra escrita
a mano.
"""

from pathlib import Path

import pandas as pd
import pytest

from sieuskadi.fuentes import gdl

FIXTURES = Path(__file__).parent / "fixtures" / "gdl"


def test_encuentra_el_fichero_y_su_version() -> None:
    assert gdl.fichero_datos(FIXTURES).name == "Subnational HDI Data v10.2.csv"
    assert gdl.version(FIXTURES) == "10.2"


def test_sin_fichero_avisa_de_donde_descargarlo(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError) as error:
        gdl.fichero_datos(tmp_path)
    assert gdl.DOI in str(error.value)


def test_carga_tipos_y_columnas() -> None:
    datos = gdl.cargar(FIXTURES)
    assert list(datos.columns) == gdl.COLUMNAS
    assert datos["year"].dtype.kind == "i"
    assert pd.api.types.is_string_dtype(datos["gdlcode"])


def test_serie_de_euskadi() -> None:
    serie = gdl.serie_subnacional(gdl.GDLCODE_EUSKADI, FIXTURES)
    assert not serie.empty
    assert serie["region"].unique().tolist() == ["Pais Vasco"]
    assert gdl.ultimo_anio(serie) == 2023


def test_serie_nacional_solo_usa_el_nivel_nacional() -> None:
    serie = gdl.serie_nacional("ESP", FIXTURES)
    assert serie["level"].unique().tolist() == ["National"]
    assert serie["gdlcode"].unique().tolist() == ["ESPt"]


def test_regiones_de_espana_incluyen_euskadi() -> None:
    regiones = gdl.regiones_de("ESP", FIXTURES)
    assert regiones["gdlcode"].tolist() == [gdl.GDLCODE_EUSKADI]


def test_ultimo_anio_ignora_valores_nulos() -> None:
    serie = gdl.serie_nacional("ESP", FIXTURES).copy()
    serie.loc[serie.index[-1], "shdi"] = None
    assert gdl.ultimo_anio(serie) == 2022
