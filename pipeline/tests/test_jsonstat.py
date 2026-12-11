"""Pruebas del lector de JSON-stat 2.0 de Eurostat.

El caso sintético reproduce la estructura real de la API: vector plano indexado
por dimensiones, con un hueco y una marca de estado.
"""

from sieuskadi.fuentes.eurostat import (
    _coordenadas,
    anios,
    categorias,
    dimensiones_abiertas,
    filas,
    ultimo_anio,
    valor,
)


def dataset_sintetico() -> dict[str, object]:
    """2 países × 3 años con un hueco (ES21 en 2023) y una marca `p` en ES 2022."""
    return {
        "version": "2.0",
        "class": "dataset",
        "id": ["geo", "time"],
        "size": [2, 3],
        "dimension": {
            "geo": {
                "category": {
                    "index": {"ES21": 0, "ES": 1},
                    "label": {"ES21": "País Vasco", "ES": "España"},
                }
            },
            "time": {"category": {"index": {"2021": 0, "2022": 1, "2023": 2}, "label": {}}},
        },
        "value": {"0": 83.1, "1": 83.3, "3": 83.8, "4": 84.5, "5": 84.9},
        "status": {"4": "p"},
    }


def test_coordenadas_del_vector_plano() -> None:
    assert _coordenadas(0, [2, 3]) == [0, 0]
    assert _coordenadas(3, [2, 3]) == [1, 0]
    assert _coordenadas(5, [2, 3]) == [1, 2]


def test_filas_convierte_a_tabla_larga() -> None:
    tabla = filas(dataset_sintetico())
    assert len(tabla) == 5  # el hueco no genera fila
    assert {"geo": "ES21", "time": "2021", "valor": 83.1, "estado": None} in tabla


def test_filas_conserva_la_marca_de_estado() -> None:
    fila = valor(dataset_sintetico(), "ES", 2022)
    assert fila is not None
    assert fila["valor"] == 84.5
    assert fila["estado"] == "p"


def test_ultimo_anio_ignora_huecos() -> None:
    datos = dataset_sintetico()
    assert ultimo_anio(datos, "ES21") == 2022  # 2023 no tiene dato
    assert ultimo_anio(datos, "ES") == 2023
    assert ultimo_anio(datos, "FR") is None


def test_el_orden_de_las_categorias_manda_sobre_el_de_la_peticion() -> None:
    """Eurostat ordena las categorías por código, no por el orden de la URL.

    Es el error que se coló en la comprobación inicial de la fase 1: `ES` va
    antes que `ES21`, así que el primer valor del vector es España y no Euskadi.
    """
    datos = {
        "id": ["geo", "time"],
        "size": [2, 1],
        "dimension": {
            "geo": {"category": {"index": {"ES": 0, "ES21": 1}, "label": {}}},
            "time": {"category": {"index": {"2024": 0}, "label": {}}},
        },
        "value": {"0": 84.0, "1": 84.7},
    }
    assert valor(datos, "ES", 2024)["valor"] == 84.0  # type: ignore[index]
    assert valor(datos, "ES21", 2024)["valor"] == 84.7  # type: ignore[index]


def test_dimensiones_abiertas_detecta_filtros_incompletos() -> None:
    datos = dataset_sintetico()
    datos["id"] = ["unit", "geo", "time"]
    datos["size"] = [2, 2, 3]
    datos["dimension"]["unit"] = {
        "category": {"index": {"NR": 0, "YR": 1}, "label": {"NR": "Number", "YR": "Year"}}
    }
    abiertas = dimensiones_abiertas(datos, {"geo": ["ES21", "ES"]})
    assert abiertas == {"unit": ["NR", "YR"]}
    assert dimensiones_abiertas(datos, {"geo": ["ES21"], "unit": "NR"}) == {}


def test_anios_y_categorias() -> None:
    datos = dataset_sintetico()
    assert anios(datos) == [2021, 2022, 2023]
    assert categorias(datos, "geo")["ES21"] == "País Vasco"
