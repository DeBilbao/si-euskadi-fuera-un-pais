"""Pruebas de coherencia de la configuración."""

from sieuskadi import config


def test_ue27_tiene_27_paises_sin_repetir() -> None:
    ue27 = config.universos()["ue27"]
    assert len(ue27) == 27
    assert len(set(ue27)) == 27
    assert "ESP" in ue27
    assert "GBR" not in ue27


def test_ocde_tiene_38_paises_sin_repetir() -> None:
    ocde = config.universos()["ocde"]
    assert len(ocde) == 38
    assert len(set(ocde)) == 38
    assert {"ESP", "CRI", "USA"} <= set(ocde)


def test_universos_verificados() -> None:
    universos = config.universos()
    assert universos["verificado"] is True
    assert universos["fecha_verificacion"]


def test_codigos_iso3_bien_formados() -> None:
    universos = config.universos()
    for nombre in ("ue27", "ocde"):
        for iso3 in universos[nombre]:
            assert len(iso3) == 3 and iso3.isalpha() and iso3.isupper(), iso3


def test_indicadores_de_fase_1_tienen_lo_minimo() -> None:
    obligatorios = {"id", "nombre", "unidad", "sentido", "decimales", "regional", "mundial"}
    for indicador in config.indicadores_de_fase(1):
        assert obligatorios <= indicador.keys(), indicador["id"]
        assert indicador["sentido"] in {"mas_es_mejor", "menos_es_mejor", "neutral"}
        assert indicador["verificado"] is True, indicador["id"]
