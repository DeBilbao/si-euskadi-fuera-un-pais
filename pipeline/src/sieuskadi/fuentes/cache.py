"""Descarga de datos con caché local y registro en el manifiesto.

AGENTS.md, regla 4: cada descarga guarda la respuesta tal cual en `data/raw/` y
una entrada en `data/raw/manifest.json` con la URL completa, la fecha y el hash
SHA-256. Nada se vuelve a descargar si ya está en la caché, salvo que se pida
explícitamente con `refrescar=True`.
"""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path

import httpx

RAIZ_REPO = Path(__file__).resolve().parents[4]
DIR_DATOS = Path(os.environ.get("SIEUSKADI_DATA_DIR", RAIZ_REPO / "data"))
DIR_CRUDO = DIR_DATOS / "raw"
MANIFIESTO = DIR_CRUDO / "manifest.json"

TIEMPO_ESPERA = 60.0


def ruta_cruda(relativa: str) -> Path:
    """Ruta absoluta de un fichero dentro de `data/raw/`."""
    return DIR_CRUDO / relativa


def sha256(ruta: Path) -> str:
    """Hash SHA-256 de un fichero."""
    resumen = hashlib.sha256()
    with ruta.open("rb") as fichero:
        for bloque in iter(lambda: fichero.read(1 << 20), b""):
            resumen.update(bloque)
    return resumen.hexdigest()


def leer_manifiesto() -> list[dict[str, object]]:
    """Entradas del manifiesto; lista vacía si todavía no existe."""
    if not MANIFIESTO.exists():
        return []
    return json.loads(MANIFIESTO.read_text(encoding="utf-8"))


def _registrar(entrada: dict[str, object]) -> None:
    """Añade una entrada al manifiesto, sustituyendo la anterior del mismo fichero."""
    entradas = [e for e in leer_manifiesto() if e.get("fichero") != entrada["fichero"]]
    entradas.append(entrada)
    entradas.sort(key=lambda e: str(e.get("fichero")))
    MANIFIESTO.parent.mkdir(parents=True, exist_ok=True)
    MANIFIESTO.write_text(
        json.dumps(entradas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def descargar(
    url: str,
    relativa: str,
    *,
    params: Mapping[str, str | Sequence[str]] | None = None,
    refrescar: bool = False,
) -> Path:
    """Descarga `url` en `data/raw/<relativa>` y la registra en el manifiesto.

    Si el fichero ya existe y `refrescar` es falso, no se hace ninguna petición.
    """
    destino = ruta_cruda(relativa)
    if destino.exists() and not refrescar:
        return destino

    with httpx.Client(timeout=TIEMPO_ESPERA, follow_redirects=True) as cliente:
        respuesta = cliente.get(url, params=params)
        respuesta.raise_for_status()

    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(respuesta.content)

    _registrar(
        {
            "fichero": relativa,
            "url": str(respuesta.request.url),
            "consultado": datetime.now(UTC).isoformat(timespec="seconds"),
            "sha256": sha256(destino),
            "bytes": destino.stat().st_size,
        }
    )
    return destino
