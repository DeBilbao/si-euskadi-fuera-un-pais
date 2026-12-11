"""Pruebas del control de coherencia (METODOLOGIA §4)."""

import pandas as pd
import pytest

from sieuskadi import coherencia, config

COLUMNAS = ["geo_iso3", "anio", "valor", "estado", "fuente"]


def _tabla(filas: list[dict[str, object]]) -> pd.DataFrame:
    return pd.DataFrame(filas, columns=COLUMNAS)


def _fila(anio: int, valor: float, fuente: str) -> dict[str, object]:
    return {"geo_iso3": "ESP", "anio": anio, "valor": valor, "estado": None, "fuente": fuente}


def test_diferencia_pequena_es_ok() -> None:
    resultado = coherencia.evaluar(espana_regional=100.0, espana_mundial=102.0)
    assert resultado.estado == coherencia.OK
    assert resultado.diferencia_pct == pytest.approx(1.9608, rel=1e-3)
    assert resultado.bloquea is False


def test_diferencia_media_es_aviso() -> None:
    resultado = coherencia.evaluar(espana_regional=100.0, espana_mundial=110.0)
    assert resultado.estado == coherencia.AVISO
    assert resultado.bloquea is False


def test_diferencia_grande_es_bloqueo_con_ajuste_ninguno() -> None:
    resultado = coherencia.evaluar(espana_regional=100.0, espana_mundial=120.0)
    assert resultado.estado == coherencia.BLOQUEO
    assert resultado.bloquea is True


def test_ratio_o_diferencia_no_bloquean() -> None:
    resultado = coherencia.evaluar(espana_regional=100.0, espana_mundial=120.0, ajuste="ratio")
    assert resultado.estado == coherencia.BLOQUEO
    assert resultado.bloquea is False


def test_umbrales_personalizados() -> None:
    aviso = coherencia.evaluar(
        espana_regional=100.0,
        espana_mundial=103.0,
        umbral_aviso=2.0,
        umbral_bloqueo=5.0,
    )
    bloqueo = coherencia.evaluar(
        espana_regional=100.0,
        espana_mundial=106.0,
        umbral_aviso=2.0,
        umbral_bloqueo=5.0,
    )
    assert aviso.estado == coherencia.AVISO
    assert bloqueo.estado == coherencia.BLOQUEO


def test_no_aplica_declarado_en_el_catalogo() -> None:
    resultado = coherencia.evaluar(espana_regional=100.0, espana_mundial=120.0, no_aplica=True)
    assert resultado.estado == coherencia.NO_APLICA
    assert resultado.diferencia_pct is None
    assert resultado.bloquea is False


def test_mismo_dataset_no_aplica() -> None:
    resultado = coherencia.evaluar(espana_regional=100.0, espana_mundial=120.0, mismo_dataset=True)
    assert resultado.estado == coherencia.NO_APLICA
    assert "mismo dataset" in (resultado.detalle or "")


def test_faltan_valores_no_aplica() -> None:
    resultado = coherencia.evaluar(espana_regional=None, espana_mundial=120.0)
    assert resultado.estado == coherencia.NO_APLICA
    assert "faltan valores" in (resultado.detalle or "")


def test_valor_mundial_cero_no_define_porcentaje() -> None:
    resultado = coherencia.evaluar(espana_regional=1.0, espana_mundial=0.0)
    assert resultado.estado == coherencia.NO_APLICA
    assert "no está definido" in (resultado.detalle or "")


def test_es_misma_fuente_gdl() -> None:
    indicador = {
        "regional": {"fuente": "globaldatalab_shdi"},
        "mundial": {"fuente": "globaldatalab_shdi"},
    }
    assert coherencia.es_misma_fuente(indicador) is True


def test_es_misma_fuente_eurostat_mismo_dataset() -> None:
    indicador = {
        "regional": {"fuente": "eurostat", "dataset": "edat_lfse_04"},
        "mundial": {"fuente": "eurostat", "dataset": "edat_lfse_04"},
    }
    assert coherencia.es_misma_fuente(indicador) is True


def test_es_misma_fuente_eurostat_datasets_distintos() -> None:
    indicador = {
        "regional": {"fuente": "eurostat", "dataset": "ilc_peps11n"},
        "mundial": {"fuente": "eurostat", "dataset": "ilc_peps01n"},
    }
    assert coherencia.es_misma_fuente(indicador) is False


def test_evaluar_indicador_usa_los_umbrales_del_catalogo() -> None:
    poblacion = next(i for i in config.indicadores() if i["id"] == "poblacion")
    resultado = coherencia.evaluar_indicador(poblacion, espana_regional=100.0, espana_mundial=103.0)
    assert resultado.estado == coherencia.AVISO  # umbrales 2/5 en el catálogo
    assert resultado.umbral_aviso == 2.0
    assert resultado.umbral_bloqueo == 5.0


def test_evaluar_indicador_respeta_no_aplica_del_catalogo() -> None:
    pib = next(i for i in config.indicadores() if i["id"] == "pib_pc_ppa")
    resultado = coherencia.evaluar_indicador(pib, espana_regional=100.0, espana_mundial=200.0)
    assert resultado.estado == coherencia.NO_APLICA


def test_control_en_el_ultimo_anio_comun() -> None:
    tabla = _tabla(
        [
            _fila(2024, 1.5, "eurostat:x"),
            _fila(2023, 1.5, "eurostat:x"),
            _fila(2023, 1.49362, "worldbank:y"),
        ]
    )
    indicador = {
        "id": "gasto",
        "regional": {"fuente": "eurostat", "dataset": "x"},
        "mundial": {"fuente": "worldbank", "indicador": "y"},
        "ajuste": "ninguno",
    }
    resultado = coherencia.evaluar_indicador_tabla(indicador, tabla, 2024)

    assert resultado.estado == coherencia.OK
    assert resultado.anio == 2023
    assert resultado.espana_regional == 1.5
    assert resultado.espana_mundial == 1.49362
    assert "2023" in (resultado.detalle or "")


def test_control_en_el_anio_de_referencia_no_lleva_detalle() -> None:
    tabla = _tabla(
        [
            _fila(2024, 1.5, "eurostat:x"),
            _fila(2024, 1.49362, "worldbank:y"),
        ]
    )
    indicador = {
        "id": "gasto",
        "regional": {"fuente": "eurostat", "dataset": "x"},
        "mundial": {"fuente": "worldbank", "indicador": "y"},
        "ajuste": "ninguno",
    }
    resultado = coherencia.evaluar_indicador_tabla(indicador, tabla, 2024)

    assert resultado.estado == coherencia.OK
    assert resultado.anio == 2024
    assert resultado.detalle is None


def test_control_sin_anio_comun_marca_no_aplica() -> None:
    tabla = _tabla(
        [
            _fila(2024, 1.5, "eurostat:x"),
            _fila(2022, 1.49362, "worldbank:y"),
        ]
    )
    indicador = {
        "id": "gasto",
        "regional": {"fuente": "eurostat", "dataset": "x"},
        "mundial": {"fuente": "worldbank", "indicador": "y"},
        "ajuste": "ninguno",
    }
    resultado = coherencia.evaluar_indicador_tabla(indicador, tabla, 2024)

    assert resultado.estado == coherencia.NO_APLICA
    assert resultado.anio is None
    assert "no hay ningún año común" in (resultado.detalle or "")


def test_control_mismo_dataset_no_aplica() -> None:
    indicador = {
        "id": "mismo",
        "regional": {"fuente": "eurostat", "dataset": "x"},
        "mundial": {"fuente": "eurostat", "dataset": "x"},
        "ajuste": "ninguno",
    }
    resultado = coherencia.evaluar_indicador_tabla(indicador, _tabla([]), 2024)

    assert resultado.estado == coherencia.NO_APLICA
    assert resultado.anio == 2024


def test_control_no_aplica_declarado_en_el_catalogo() -> None:
    indicador = {
        "id": "pib",
        "regional": {"fuente": "eurostat", "dataset": "x"},
        "mundial": {"fuente": "worldbank", "indicador": "y"},
        "ajuste": "ratio",
        "coherencia": {"no_aplica": True},
    }
    resultado = coherencia.evaluar_indicador_tabla(indicador, _tabla([]), 2024)

    assert resultado.estado == coherencia.NO_APLICA
    assert resultado.anio == 2024
