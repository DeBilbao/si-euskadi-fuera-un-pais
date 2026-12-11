"""Pruebas de los métodos de ajuste, con cifras inventadas (METODOLOGIA §2)."""

import pytest

from sieuskadi import ajustar


def test_ninguno_devuelve_el_valor_de_euskadi() -> None:
    assert ajustar.ninguno(84.7) == 84.7


def test_ratio_aplica_la_proporcion_de_la_fuente_regional() -> None:
    # Euskadi está un 25 % por encima de España en la fuente regional;
    # se aplica esa proporción al dato mundial de España.
    assert ajustar.ratio(125.0, 100.0, 50_000.0) == pytest.approx(62_500.0)


def test_diferencia_aplica_la_distancia_en_puntos() -> None:
    # Euskadi está 3 puntos por debajo de España; se traslada a la fuente mundial.
    assert ajustar.diferencia(7.0, 10.0, 12.0) == pytest.approx(9.0)


def test_ratio_falla_si_espana_regional_es_cero() -> None:
    with pytest.raises(ValueError, match="no está definido"):
        ajustar.ratio(1.0, 0.0, 10.0)


def test_aplicar_ninguno_no_necesita_espana() -> None:
    resultado = ajustar.aplicar("ninguno", euskadi_regional=84.7)
    assert resultado.metodo == "ninguno"
    assert resultado.valor == 84.7
    assert resultado.valor_original == 84.7
    assert resultado.espana_regional is None
    assert resultado.espana_mundial is None


def test_aplicar_ratio_conserva_los_valores_de_entrada() -> None:
    resultado = ajustar.aplicar(
        "ratio",
        euskadi_regional=125.0,
        espana_regional=100.0,
        espana_mundial=50_000.0,
    )
    assert resultado.valor == pytest.approx(62_500.0)
    assert resultado.valor_original == 125.0
    assert resultado.espana_regional == 100.0
    assert resultado.espana_mundial == 50_000.0


def test_aplicar_diferencia_conserva_los_valores_de_entrada() -> None:
    resultado = ajustar.aplicar(
        "diferencia",
        euskadi_regional=7.0,
        espana_regional=10.0,
        espana_mundial=12.0,
    )
    assert resultado.valor == pytest.approx(9.0)
    assert resultado.valor_original == 7.0


@pytest.mark.parametrize("metodo", ["ratio", "diferencia"])
def test_aplicar_exige_los_dos_valores_de_espana(metodo: str) -> None:
    with pytest.raises(ValueError, match="necesita el valor de España"):
        ajustar.aplicar(metodo, euskadi_regional=1.0)


def test_aplicar_rechaza_metodo_desconocido() -> None:
    with pytest.raises(ValueError, match="desconocido"):
        ajustar.aplicar("media_ponderada", euskadi_regional=1.0)


def test_el_ajuste_no_redondea() -> None:
    # 10 × (7 / 3) = 23,333...; el redondeo se hace al ordenar y exportar.
    assert ajustar.ratio(7.0, 3.0, 10.0) == pytest.approx(23.3333333333)
