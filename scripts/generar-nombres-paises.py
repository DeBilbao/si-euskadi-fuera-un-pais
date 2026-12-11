#!/usr/bin/env python3
"""Genera `web/src/datos/nombres-paises.json` a partir de CLDR y de `paises.json`.

Uso:
    python3 scripts/generar-nombres-paises.py

Fuente de los nombres: Unicode CLDR, paquete `cldr-json`, versión fijada en
`CLDR_TAG` (por defecto `release-46`). Licencia: Unicode License V3.

Los códigos que CLDR no resuelve se cubren con `MANUALES`. Si aparece un código
nuevo sin nombre CLDR y sin entrada manual, se omite del mapa y la web usará el
nombre de la fuente (`data/public/paises.json`) como respaldo.
"""

from __future__ import annotations

import argparse
import json
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PAISES = RAIZ / "data" / "public" / "paises.json"
SALIDA = RAIZ / "web" / "src" / "datos" / "nombres-paises.json"

CLDR_TAG = "release-46"
CLDR_VERSION = "46"
CLDR_BASE = "https://raw.githubusercontent.com/unicode-org/cldr-json"
CLDR_RUTA = "cldr-json/cldr-localenames-full/main/{locale}/territories.json"

# El nombre `alt-short` de CLDR solo se usa cuando aporta un nombre legible
# (Hong Kong, Macao, Palestina). Para otros territorios es una sigla («RU»,
# «EE. UU.») y se prefiere el nombre completo.
CORTOS_CLDR = {"HK", "MO", "PS"}

# Códigos que CLDR no resuelve. Se revisan a mano antes de publicar.
MANUALES: dict[str, dict[str, object]] = {
    # El Banco Mundial usa `CHI` para Channel Islands (iso2 `JG`), no para China.
    "CHI": {
        "es": "Islas del Canal",
        "eu": "Kanaleko uharteak",
        "_revisar": True,
        "_manual": True,
    },
}


def _cldr(locale: str, tag: str) -> dict[str, str]:
    url = f"{CLDR_BASE}/{tag}/{CLDR_RUTA.format(locale=locale)}"
    with urllib.request.urlopen(url, timeout=60) as respuesta:
        datos = json.load(respuesta)
    return datos["main"][locale]["localeDisplayNames"]["territories"]


def generar(tag: str, fecha: str) -> dict[str, object]:
    paises = json.loads(PAISES.read_text(encoding="utf-8"))
    es = _cldr("es", tag)
    eu = _cldr("eu", tag)

    resultado: dict[str, dict[str, object]] = {}
    omitidos: list[str] = []
    for iso3, datos in sorted(paises.items()):
        iso2 = str(datos.get("iso2", "")).strip().upper()
        nombre_es = (es.get(f"{iso2}-alt-short") if iso2 in CORTOS_CLDR else None) or es.get(iso2)
        nombre_eu = (eu.get(f"{iso2}-alt-short") if iso2 in CORTOS_CLDR else None) or eu.get(iso2)
        if nombre_es and nombre_eu:
            resultado[iso3] = {"es": nombre_es, "eu": nombre_eu}
        elif iso3 in MANUALES:
            resultado[iso3] = dict(MANUALES[iso3])
        else:
            omitidos.append(iso3)

    if omitidos:
        print(
            "AVISO: sin nombre CLDR ni entrada manual; la web usará el nombre de "
            f"la fuente: {', '.join(omitidos)}"
        )

    return {
        "_meta": {
            "cldr_version": CLDR_VERSION,
            "cldr_tag": tag,
            "fuente": "Unicode CLDR (cldr-json)",
            "url": f"{CLDR_BASE}/{tag}",
            "licencia": "Unicode License V3",
            "nombres": "alt-short de CLDR para Hong Kong, Macao y Palestina",
            "script": "scripts/generar-nombres-paises.py",
            "generado": fecha,
        },
        "paises": resultado,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cldr-tag", default=CLDR_TAG)
    parser.add_argument("--fecha", default=datetime.now(UTC).date().isoformat())
    args = parser.parse_args()

    datos = generar(args.cldr_tag, args.fecha)
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(
        json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Escrito {SALIDA} con {len(datos['paises'])} países.")


if __name__ == "__main__":
    main()
