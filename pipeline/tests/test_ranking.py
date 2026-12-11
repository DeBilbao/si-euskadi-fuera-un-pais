"""Pruebas del ranking por universos (METODOLOGIA §3, §5 y §6)."""

from typing import Any

import pandas as pd
import pytest

from sieuskadi import ranking

REGIONAL = "eurostat:regional"
MUNDIAL = "worldbank:W"

UNIVERSOS = {
    "ue27": ["ESP", "FRA", "DEU", "ITA", "PRT", "IRL", "SVN", "MLT", "CZE"],
    "ocde": ["ESP", "FRA", "DEU", "USA"],
    "tamano_parecido": {"poblacion_min": 1_000_000, "poblacion_max": 10_000_000},
}


def _fila(geo: str, anio: int, valor: float, fuente: str) -> dict[str, Any]:
    return {
        "geo_iso3": geo,
        "anio": anio,
        "valor": valor,
        "estado": None,
        "fuente": fuente,
    }


def _tabla(filas: list[dict[str, Any]]) -> pd.DataFrame:
    return pd.DataFrame(filas, columns=["geo_iso3", "anio", "valor", "estado", "fuente"])


def _indicador(**cambios: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "id": "prueba",
        "sentido": "mas_es_mejor",
        "decimales": 1,
        "ajuste": "ninguno",
        "universos": ["mundo"],
        "regional": {"fuente": "eurostat", "dataset": "regional"},
        "mundial": {"fuente": "worldbank", "indicador": "W"},
    }
    base.update(cambios)
    return base


def test_anio_referencia_con_ninguno_usa_el_ultimo_de_euskadi() -> None:
    tabla = _tabla(
        [
            _fila("ES21", 2023, 84.7, REGIONAL),
            _fila("ES21", 2024, 84.9, REGIONAL),
            _fila("ESP", 2023, 84.0, REGIONAL),
            _fila("ESP", 2024, 84.2, REGIONAL),
            _fila("ESP", 2023, 83.9, MUNDIAL),
        ]
    )
    assert ranking.anio_referencia(_indicador(), tabla) == 2024


def test_anio_referencia_con_ratio_usa_el_ultimo_anio_comun() -> None:
    tabla = _tabla(
        [
            _fila("ES21", 2023, 84.7, REGIONAL),
            _fila("ES21", 2024, 84.9, REGIONAL),
            _fila("ESP", 2023, 84.0, REGIONAL),
            _fila("ESP", 2024, 84.2, REGIONAL),
            _fila("ESP", 2023, 83.9, MUNDIAL),
        ]
    )
    assert ranking.anio_referencia(_indicador(ajuste="ratio"), tabla) == 2023


def test_anio_referencia_con_ratio_sin_anio_comun_falla() -> None:
    tabla = _tabla(
        [
            _fila("ES21", 2024, 1.0, REGIONAL),
            _fila("ESP", 2024, 1.0, REGIONAL),
            _fila("ESP", 2023, 1.0, MUNDIAL),
        ]
    )
    with pytest.raises(ValueError, match="no hay ningún año común"):
        ranking.anio_referencia(_indicador(ajuste="ratio"), tabla)


def test_ranking_mas_es_mejor_con_empates_y_vecinos() -> None:
    tabla = _tabla(
        [
            _fila("ES21", 2023, 84.7, REGIONAL),
            _fila("ESP", 2023, 84.0, REGIONAL),
            _fila("ESP", 2023, 84.0, MUNDIAL),
            _fila("FRA", 2023, 85.0, MUNDIAL),
            _fila("DEU", 2023, 84.7, MUNDIAL),
            _fila("ITA", 2023, 83.0, MUNDIAL),
            _fila("PRT", 2023, 84.0, MUNDIAL),
        ]
    )
    resultado = ranking.construir_universo(
        _indicador(),
        tabla,
        universo="mundo",
        paises_mundo={"ESP", "FRA", "DEU", "ITA", "PRT"},
        config_universos=UNIVERSOS,
        poblacion={},
    )

    assert resultado.anio == 2023
    assert resultado.total == 6
    assert resultado.total == len(resultado.paises)
    assert sum(pais.es_euskadi for pais in resultado.paises) == 1
    assert resultado.puesto == 2
    assert [pais.iso3 for pais in resultado.paises] == [
        "FRA",
        "DEU",
        "ES21",
        "ESP",
        "PRT",
        "ITA",
    ]
    assert resultado.empatados == [ranking.Vecino(iso3="DEU", valor=84.7)]
    assert resultado.anterior == ranking.Vecino(iso3="FRA", valor=85.0)
    assert resultado.siguiente == ranking.Vecino(iso3="ESP", valor=84.0)
    assert resultado.ajuste.metodo == "ninguno"
    assert resultado.ajuste.valor_original == 84.7
    assert resultado.control_coherencia.estado == "ok"
    assert resultado.control_coherencia.anio == 2023


def test_porcentaje_por_detras_y_parecido_con_empates() -> None:
    tabla = _tabla(
        [
            _fila("ES21", 2023, 84.7, REGIONAL),
            _fila("ESP", 2023, 84.0, REGIONAL),
            _fila("ESP", 2023, 84.0, MUNDIAL),
            _fila("FRA", 2023, 85.0, MUNDIAL),
            _fila("DEU", 2023, 84.7, MUNDIAL),
            _fila("ITA", 2023, 83.0, MUNDIAL),
            _fila("PRT", 2023, 84.0, MUNDIAL),
        ]
    )
    resultado = ranking.construir_universo(
        _indicador(),
        tabla,
        universo="mundo",
        paises_mundo={"ESP", "FRA", "DEU", "ITA", "PRT"},
        config_universos=UNIVERSOS,
        poblacion={},
    )

    assert resultado.porcentaje_por_detras == 60
    assert resultado.posicion_pct == 60.0
    assert resultado.posicion_espana_pct == 20.0
    assert resultado.parecido == ranking.Parecido(
        iso3="DEU", valor=84.7, anio=2023, anio_sustituto=False
    )
    assert {pais.iso3: pais.puesto for pais in resultado.paises} == {
        "FRA": 1,
        "DEU": 2,
        "ES21": 2,
        "ESP": 4,
        "PRT": 4,
        "ITA": 6,
    }


def test_porcentaje_por_detras_en_primero_y_ultimo() -> None:
    tabla = _tabla(
        [
            _fila("ES21", 2023, 99.0, REGIONAL),
            _fila("ESP", 2023, 98.0, REGIONAL),
            _fila("ESP", 2023, 98.0, MUNDIAL),
            _fila("FRA", 2023, 97.0, MUNDIAL),
        ]
    )
    primero = ranking.construir_universo(
        _indicador(),
        tabla,
        universo="mundo",
        paises_mundo={"ESP", "FRA"},
        config_universos=UNIVERSOS,
        poblacion={},
    )
    assert primero.puesto == 1
    assert primero.porcentaje_por_detras == 100
    assert primero.posicion_pct == 100.0

    tabla_ultimo = tabla.copy()
    tabla_ultimo.loc[tabla_ultimo["geo_iso3"] == "ES21", "valor"] = 90.0
    ultimo = ranking.construir_universo(
        _indicador(),
        tabla_ultimo,
        universo="mundo",
        paises_mundo={"ESP", "FRA"},
        config_universos=UNIVERSOS,
        poblacion={},
    )
    assert ultimo.puesto == 3
    assert ultimo.porcentaje_por_detras == 0
    assert ultimo.posicion_pct == 0.0


def test_escalera_filtra_por_la_franja_de_puestos() -> None:
    elementos = [
        ranking.Pais(
            iso3=f"P{indice:02d}",
            valor=float(100 - indice),
            anio=2023,
            anio_sustituto=False,
            puesto=indice + 1,
            es_euskadi=indice == 7,
        )
        for indice in range(15)
    ]
    escalera = ranking._escalera(elementos, 3, 13)

    assert [escalon.puesto for escalon in escalera] == list(range(3, 14))
    assert [escalon.valor for escalon in escalera] == [
        float(100 - indice) for indice in range(2, 13)
    ]
    assert sum(escalon.es_euskadi for escalon in escalera) == 1


def test_franja_fija_con_margen_de_tres() -> None:
    assert ranking._franja(mejor=8, peor=12, total=200, puesto=10) == (5, 15)


def test_franja_de_quince_filas_centrada_en_euskadi() -> None:
    desde, hasta = ranking._franja(mejor=2, peor=40, total=200, puesto=20)
    assert (desde, hasta) == (13, 27)
    assert hasta - desde + 1 == 15


def test_ranking_menos_es_mejor() -> None:
    tabla = _tabla(
        [
            _fila("ES21", 2025, 7.3, REGIONAL),
            _fila("ESP", 2025, 10.5, REGIONAL),
            _fila("ESP", 2025, 10.5, MUNDIAL),
            _fila("CZE", 2025, 2.6, MUNDIAL),
            _fila("DEU", 2025, 3.4, MUNDIAL),
            _fila("ITA", 2025, 6.0, MUNDIAL),
            _fila("PRT", 2025, 6.5, MUNDIAL),
            _fila("FRA", 2025, 7.3, MUNDIAL),
        ]
    )
    resultado = ranking.construir_universo(
        _indicador(sentido="menos_es_mejor"),
        tabla,
        universo="mundo",
        paises_mundo={"ESP", "CZE", "DEU", "ITA", "PRT", "FRA"},
        config_universos=UNIVERSOS,
        poblacion={},
    )

    assert [pais.iso3 for pais in resultado.paises] == [
        "CZE",
        "DEU",
        "ITA",
        "PRT",
        "ES21",
        "FRA",
        "ESP",
    ]
    assert resultado.puesto == 5
    assert resultado.empatados == [ranking.Vecino(iso3="FRA", valor=7.3)]
    assert resultado.anterior == ranking.Vecino(iso3="PRT", valor=6.5)
    assert resultado.siguiente == ranking.Vecino(iso3="ESP", valor=10.5)


def test_ranking_neutral_ordena_descendente() -> None:
    tabla = _tabla(
        [
            _fila("ES21", 2025, 2.2, REGIONAL),
            _fila("ESP", 2025, 48.0, REGIONAL),
            _fila("ESP", 2025, 48.0, MUNDIAL),
            _fila("FRA", 2025, 68.0, MUNDIAL),
            _fila("PRT", 2025, 10.4, MUNDIAL),
            _fila("IRL", 2025, 5.3, MUNDIAL),
        ]
    )
    resultado = ranking.construir_universo(
        _indicador(sentido="neutral"),
        tabla,
        universo="mundo",
        paises_mundo={"ESP", "FRA", "PRT", "IRL"},
        config_universos=UNIVERSOS,
        poblacion={},
    )

    valores = [pais.valor for pais in resultado.paises]
    assert valores == sorted(valores, reverse=True)
    assert resultado.puesto == 5


def test_anio_sustituto_hasta_dos_anios() -> None:
    tabla = _tabla(
        [
            _fila("ES21", 2023, 10.0, REGIONAL),
            _fila("ESP", 2023, 10.0, REGIONAL),
            _fila("ESP", 2023, 10.0, MUNDIAL),
            _fila("FRA", 2023, 12.0, MUNDIAL),
            _fila("DEU", 2021, 11.0, MUNDIAL),
            _fila("ITA", 2020, 9.0, MUNDIAL),
        ]
    )
    resultado = ranking.construir_universo(
        _indicador(),
        tabla,
        universo="mundo",
        paises_mundo={"ESP", "FRA", "DEU", "ITA"},
        config_universos=UNIVERSOS,
        poblacion={},
    )

    por_pais = {pais.iso3: pais for pais in resultado.paises}
    assert "ITA" not in por_pais
    assert por_pais["DEU"].anio == 2021
    assert por_pais["DEU"].anio_sustituto is True
    assert por_pais["FRA"].anio == 2023
    assert por_pais["FRA"].anio_sustituto is False


def test_universo_ue27_filtra_paises_de_fuera() -> None:
    tabla = _tabla(
        [
            _fila("ES21", 2023, 10.0, REGIONAL),
            _fila("ESP", 2023, 10.0, REGIONAL),
            _fila("ESP", 2023, 10.0, MUNDIAL),
            _fila("FRA", 2023, 11.0, MUNDIAL),
            _fila("DEU", 2023, 9.0, MUNDIAL),
            _fila("USA", 2023, 12.0, MUNDIAL),
        ]
    )
    resultado = ranking.construir_universo(
        _indicador(universos=["ue27"]),
        tabla,
        universo="ue27",
        paises_mundo={"ESP", "FRA", "DEU", "USA"},
        config_universos=UNIVERSOS,
        poblacion={},
    )

    assert {pais.iso3 for pais in resultado.paises} == {"ESP", "FRA", "DEU", "ES21"}


def test_filtro_tamano_parecido_mantiene_espana_y_euskadi() -> None:
    tabla = _tabla(
        [
            _fila("ES21", 2023, 2.2, REGIONAL),
            _fila("ESP", 2023, 48.0, REGIONAL),
            _fila("ESP", 2023, 48.0, MUNDIAL),
            _fila("FRA", 2023, 68.0, MUNDIAL),
            _fila("PRT", 2023, 10.4, MUNDIAL),
            _fila("IRL", 2023, 5.3, MUNDIAL),
            _fila("SVN", 2023, 2.1, MUNDIAL),
            _fila("MLT", 2023, 0.5, MUNDIAL),
        ]
    )
    poblacion = {
        2023: {
            "ESP": 48_000_000,
            "FRA": 68_000_000,
            "PRT": 10_400_000,
            "IRL": 5_300_000,
            "SVN": 2_100_000,
            "MLT": 500_000,
        }
    }
    resultado = ranking.construir_universo(
        _indicador(universos=["ue27"]),
        tabla,
        universo="ue27",
        paises_mundo={"ESP", "FRA", "PRT", "IRL", "SVN", "MLT"},
        config_universos=UNIVERSOS,
        poblacion=poblacion,
        tamano_parecido=True,
    )

    assert {pais.iso3 for pais in resultado.paises} == {"ESP", "IRL", "SVN", "ES21"}
    por_pais = {pais.iso3: pais for pais in resultado.paises}
    assert por_pais["IRL"].poblacion == 5_300_000
    assert por_pais["ES21"].poblacion is None


def test_ajuste_ratio_en_el_ranking() -> None:
    tabla = _tabla(
        [
            _fila("ES21", 2024, 125.0, REGIONAL),
            _fila("ESP", 2024, 100.0, REGIONAL),
            _fila("ESP", 2024, 50_000.0, MUNDIAL),
            _fila("FRA", 2024, 60_000.0, MUNDIAL),
            _fila("DEU", 2024, 70_000.0, MUNDIAL),
        ]
    )
    resultado = ranking.construir_universo(
        _indicador(ajuste="ratio", decimales=0),
        tabla,
        universo="mundo",
        paises_mundo={"ESP", "FRA", "DEU"},
        config_universos=UNIVERSOS,
        poblacion={},
    )

    assert resultado.ajuste.metodo == "ratio"
    assert resultado.ajuste.valor == pytest.approx(62_500.0)
    assert resultado.ajuste.valor_original == 125.0
    assert resultado.ajuste.espana_regional == 100.0
    assert resultado.ajuste.espana_mundial == 50_000.0
    assert resultado.puesto == 2
    assert resultado.anterior == ranking.Vecino(iso3="DEU", valor=70_000.0)
    assert resultado.siguiente == ranking.Vecino(iso3="FRA", valor=60_000.0)


def test_ajuste_diferencia_en_el_ranking() -> None:
    tabla = _tabla(
        [
            _fila("ES21", 2025, 7.3, REGIONAL),
            _fila("ESP", 2025, 10.5, REGIONAL),
            _fila("ESP", 2025, 12.0, MUNDIAL),
            _fila("FRA", 2025, 8.0, MUNDIAL),
            _fila("DEU", 2025, 10.0, MUNDIAL),
        ]
    )
    resultado = ranking.construir_universo(
        _indicador(ajuste="diferencia", sentido="menos_es_mejor"),
        tabla,
        universo="mundo",
        paises_mundo={"ESP", "FRA", "DEU"},
        config_universos=UNIVERSOS,
        poblacion={},
    )

    assert resultado.ajuste.metodo == "diferencia"
    assert resultado.ajuste.valor == pytest.approx(8.8)
    assert resultado.ajuste.valor_original == 7.3
    assert resultado.puesto == 2
    assert resultado.anterior == ranking.Vecino(iso3="FRA", valor=8.0)
    assert resultado.siguiente == ranking.Vecino(iso3="DEU", valor=10.0)


def test_sin_dato_de_euskadi_falla() -> None:
    tabla = _tabla(
        [
            _fila("ESP", 2023, 10.0, REGIONAL),
            _fila("ESP", 2023, 10.0, MUNDIAL),
        ]
    )
    with pytest.raises(ValueError, match="no hay ningún año con dato de Euskadi"):
        ranking.construir_universo(
            _indicador(),
            tabla,
            universo="mundo",
            paises_mundo={"ESP"},
            config_universos=UNIVERSOS,
            poblacion={},
        )


def test_universo_desconocido_falla() -> None:
    tabla = _tabla(
        [
            _fila("ES21", 2023, 10.0, REGIONAL),
            _fila("ESP", 2023, 10.0, REGIONAL),
            _fila("ESP", 2023, 10.0, MUNDIAL),
        ]
    )
    with pytest.raises(ValueError, match="Universo desconocido"):
        ranking.construir_universo(
            _indicador(),
            tabla,
            universo="planeta",
            paises_mundo={"ESP"},
            config_universos=UNIVERSOS,
            poblacion={},
        )


def test_serie_puesto_con_cinco_anios() -> None:
    filas = []
    for anio in range(2019, 2024):
        filas.extend(
            [
                _fila("ES21", anio, 10.0, REGIONAL),
                _fila("ESP", anio, 9.0, REGIONAL),
                _fila("ESP", anio, 9.0, MUNDIAL),
                _fila("FRA", anio, 11.0, MUNDIAL),
            ]
        )
    puntos = ranking.serie_puesto(
        _indicador(),
        _tabla(filas),
        paises_mundo={"ESP", "FRA"},
        config_universos=UNIVERSOS,
        poblacion={},
    )

    assert len(puntos) == 5
    assert [punto.anio for punto in puntos] == [2019, 2020, 2021, 2022, 2023]
    assert all(punto.universo == "mundo" for punto in puntos)
    assert all(punto.puesto == 2 and punto.total == 3 for punto in puntos)


def test_serie_puesto_necesita_cinco_anios() -> None:
    filas = []
    for anio in range(2020, 2024):
        filas.extend(
            [
                _fila("ES21", anio, 10.0, REGIONAL),
                _fila("ESP", anio, 9.0, REGIONAL),
                _fila("ESP", anio, 9.0, MUNDIAL),
                _fila("FRA", anio, 11.0, MUNDIAL),
            ]
        )
    assert (
        ranking.serie_puesto(
            _indicador(),
            _tabla(filas),
            paises_mundo={"ESP", "FRA"},
            config_universos=UNIVERSOS,
            poblacion={},
        )
        == []
    )


def test_serie_puesto_para_varios_universos() -> None:
    filas = []
    for anio in range(2019, 2024):
        filas.extend(
            [
                _fila("ES21", anio, 10.0, REGIONAL),
                _fila("ESP", anio, 9.0, REGIONAL),
                _fila("ESP", anio, 9.0, MUNDIAL),
                _fila("FRA", anio, 11.0, MUNDIAL),
            ]
        )
    puntos = ranking.serie_puesto(
        _indicador(universos=["mundo", "ue27"]),
        _tabla(filas),
        paises_mundo={"ESP", "FRA"},
        config_universos=UNIVERSOS,
        poblacion={},
    )

    assert len(puntos) == 10
    assert {punto.universo for punto in puntos} == {"mundo", "ue27"}


def test_serie_puesto_refleja_los_cambios_de_posicion() -> None:
    filas = []
    valores_francia = [11.0, 9.0, 11.0, 9.0, 11.0]
    for anio, valor_francia in zip(range(2019, 2024), valores_francia, strict=True):
        filas.extend(
            [
                _fila("ES21", anio, 10.0, REGIONAL),
                _fila("ESP", anio, 9.0, REGIONAL),
                _fila("ESP", anio, 9.0, MUNDIAL),
                _fila("FRA", anio, valor_francia, MUNDIAL),
            ]
        )
    puntos = ranking.serie_puesto(
        _indicador(),
        _tabla(filas),
        paises_mundo={"ESP", "FRA"},
        config_universos=UNIVERSOS,
        poblacion={},
    )

    assert [punto.puesto for punto in puntos] == [2, 1, 2, 1, 2]


def test_serie_puesto_solo_usa_anios_comparables() -> None:
    filas = []
    for anio in range(2018, 2024):
        filas.extend(
            [
                _fila("ES21", anio, 10.0, REGIONAL),
                _fila("ESP", anio, 9.0, REGIONAL),
            ]
        )
    # La fuente mundial solo llega a 2022: quedan cinco años comparables.
    for anio in range(2018, 2023):
        filas.append(_fila("ESP", anio, 9.0, MUNDIAL))
    puntos = ranking.serie_puesto(
        _indicador(ajuste="ratio"),
        _tabla(filas),
        paises_mundo={"ESP"},
        config_universos=UNIVERSOS,
        poblacion={},
    )

    assert [punto.anio for punto in puntos] == [2018, 2019, 2020, 2021, 2022]


def test_serie_puesto_empieza_al_alcanzar_el_50_por_ciento_del_total_reciente() -> None:
    filas = []
    paises_tardios = ["DEU", "ITA", "PRT", "IRL", "SVN", "CZE", "MLT"]
    for anio in range(2015, 2024):
        filas.extend(
            [
                _fila("ES21", anio, 10.0, REGIONAL),
                _fila("ESP", anio, 9.0, REGIONAL),
                _fila("ESP", anio, 9.0, MUNDIAL),
                _fila("FRA", anio, 11.0, MUNDIAL),
            ]
        )
        if anio >= 2017:
            for posicion, iso3 in enumerate(paises_tardios, start=1):
                filas.append(_fila(iso3, anio, 8.0 - posicion / 10, MUNDIAL))

    puntos = ranking.serie_puesto(
        _indicador(),
        _tabla(filas),
        paises_mundo={"ESP", "FRA", *paises_tardios},
        config_universos=UNIVERSOS,
        poblacion={},
    )

    assert [punto.anio for punto in puntos] == list(range(2017, 2024))
    assert puntos[0].inicio is not None
    assert puntos[0].inicio.anio == 2017
    assert puntos[0].inicio.total == 10
    assert puntos[0].inicio.total_reciente == 10
    assert puntos[0].inicio.umbral_pct == 50
    assert all(punto.inicio == puntos[0].inicio for punto in puntos)
    assert len(puntos[0].escalera) == 5  # puestos 1 a 5: el margen de 3 no cabe entero
    assert (puntos[0].franja_desde, puntos[0].franja_hasta) == (1, 5)


def test_serie_puesto_se_omite_si_tras_el_umbral_quedan_menos_de_cinco_anios() -> None:
    filas = []
    paises_tardios = ["DEU", "ITA", "PRT", "IRL", "SVN", "CZE", "MLT"]
    for anio in range(2015, 2024):
        filas.extend(
            [
                _fila("ES21", anio, 10.0, REGIONAL),
                _fila("ESP", anio, 9.0, REGIONAL),
                _fila("ESP", anio, 9.0, MUNDIAL),
                _fila("FRA", anio, 11.0, MUNDIAL),
            ]
        )
        if anio >= 2022:
            for posicion, iso3 in enumerate(paises_tardios, start=1):
                filas.append(_fila(iso3, anio, 8.0 - posicion / 10, MUNDIAL))

    assert (
        ranking.serie_puesto(
            _indicador(),
            _tabla(filas),
            paises_mundo={"ESP", "FRA", *paises_tardios},
            config_universos=UNIVERSOS,
            poblacion={},
        )
        == []
    )


def test_faltantes_indican_motivo() -> None:
    tabla = _tabla(
        [
            _fila("ES21", 2023, 10.0, REGIONAL),
            _fila("ESP", 2023, 10.0, REGIONAL),
            _fila("ESP", 2023, 10.0, MUNDIAL),
            _fila("FRA", 2023, 11.0, MUNDIAL),
            _fila("DEU", 2020, 9.0, MUNDIAL),
            _fila("ITA", 2020, 8.0, MUNDIAL),
        ]
    )
    resultado = ranking.construir_universo(
        _indicador(),
        tabla,
        universo="mundo",
        paises_mundo={"ESP", "FRA", "DEU", "ITA", "MLT"},
        config_universos=UNIVERSOS,
        poblacion={},
    )

    faltantes = {faltante.iso3: faltante.motivo for faltante in resultado.faltantes}
    assert faltantes == {"DEU": "sin_anio", "ITA": "sin_anio", "MLT": "sin_datos"}


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [(1.25, 1.3), (1.15, 1.2), (1.24, 1.2)],
)
def test_redondeo_mitad_hacia_arriba(valor: float, esperado: float) -> None:
    assert ranking._redondear(valor, 1) == esperado
