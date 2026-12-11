"""Métodos de ajuste para comparar Euskadi con los países (METODOLOGIA §2).

Los tres métodos parten del valor de Euskadi en la fuente regional y, cuando
hace falta, del valor de España en la fuente regional y en la mundial:

- `ninguno`: la definición ya es comparable; se usa el valor de Euskadi tal cual.
- `ratio`: se aplica a España la proporción Euskadi/España de la fuente regional.
- `diferencia`: se aplica a España la distancia en puntos entre Euskadi y España.

El resultado no se redondea aquí: la precisión publicada se aplica al ordenar y
al exportar (METODOLOGIA §6).
"""

from __future__ import annotations

from dataclasses import dataclass

METODOS = frozenset({"ninguno", "ratio", "diferencia"})


@dataclass(frozen=True)
class Ajuste:
    """Resultado del ajuste, con los valores de entrada que lo justifican."""

    metodo: str
    valor: float
    valor_original: float
    espana_regional: float | None = None
    espana_mundial: float | None = None


def ninguno(euskadi_regional: float) -> float:
    """Valor de Euskadi sin transformación (METODOLOGIA §2.1)."""
    return euskadi_regional


def ratio(euskadi_regional: float, espana_regional: float, espana_mundial: float) -> float:
    """Ancla nacional por cociente (METODOLOGIA §2.2).

    `valor = España_mundial × (Euskadi_regional / España_regional)`.
    """
    if espana_regional == 0:
        raise ValueError("El valor regional de España es 0: el ratio no está definido")
    return espana_mundial * (euskadi_regional / espana_regional)


def diferencia(euskadi_regional: float, espana_regional: float, espana_mundial: float) -> float:
    """Ancla nacional por diferencia (METODOLOGIA §2.3).

    `valor = España_mundial + (Euskadi_regional − España_regional)`.
    """
    return espana_mundial + (euskadi_regional - espana_regional)


def aplicar(
    metodo: str,
    *,
    euskadi_regional: float,
    espana_regional: float | None = None,
    espana_mundial: float | None = None,
) -> Ajuste:
    """Aplica el método declarado por el indicador y devuelve el resultado.

    Lanza `ValueError` si el método no existe o si faltan los valores de España
    que ese método necesita.
    """
    if metodo not in METODOS:
        raise ValueError(f"Método de ajuste desconocido: {metodo!r}")
    if metodo == "ninguno":
        return Ajuste(
            metodo=metodo,
            valor=ninguno(euskadi_regional),
            valor_original=euskadi_regional,
            espana_regional=espana_regional,
            espana_mundial=espana_mundial,
        )

    if espana_regional is None or espana_mundial is None:
        raise ValueError(
            f"El método {metodo!r} necesita el valor de España en la fuente "
            "regional y en la mundial"
        )

    if metodo == "ratio":
        valor = ratio(euskadi_regional, espana_regional, espana_mundial)
    else:
        valor = diferencia(euskadi_regional, espana_regional, espana_mundial)

    return Ajuste(
        metodo=metodo,
        valor=valor,
        valor_original=euskadi_regional,
        espana_regional=espana_regional,
        espana_mundial=espana_mundial,
    )
