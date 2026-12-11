"""Lectura de la configuración del proyecto (`config/*.yaml`)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

RAIZ_REPO = Path(__file__).resolve().parents[3]
DIR_CONFIG = RAIZ_REPO / "config"


def _leer(nombre: str) -> dict[str, Any]:
    ruta = DIR_CONFIG / nombre
    return yaml.safe_load(ruta.read_text(encoding="utf-8"))


def indicadores() -> list[dict[str, Any]]:
    """Catálogo de indicadores, en el orden del YAML."""
    return list(_leer("indicadores.yaml")["indicadores"])


def indicadores_de_fase(fase: int) -> list[dict[str, Any]]:
    """Indicadores de una fase concreta."""
    return [indicador for indicador in indicadores() if indicador.get("fase") == fase]


def universos() -> dict[str, Any]:
    """Universos de comparación y filtro de tamaño."""
    return _leer("universos.yaml")
