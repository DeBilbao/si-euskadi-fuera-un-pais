"""Conversión entre los códigos geográficos de las fuentes y ISO 3166-1 alfa-3.

Eurostat usa códigos de dos letras que casi siempre coinciden con ISO 3166-1
alfa-2, pero no siempre: Grecia es `EL` y el Reino Unido es `UK`. Este módulo es
el único sitio donde se hace esa conversión (AGENTS.md, «Trampas conocidas»).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping

# Códigos de Eurostat -> ISO 3166-1 alfa-3. Solo los países que aparecen en las
# tablas que usamos (UE-27, EFTA, candidatos y vecinos); los agregados quedan fuera.
EUROSTAT_A_ISO3: dict[str, str] = {
    "AL": "ALB",
    "AT": "AUT",
    "BA": "BIH",
    "BE": "BEL",
    "BG": "BGR",
    "CH": "CHE",
    "CY": "CYP",
    "CZ": "CZE",
    "DE": "DEU",
    "DK": "DNK",
    "EE": "EST",
    "EL": "GRC",
    "ES": "ESP",
    "FI": "FIN",
    "FR": "FRA",
    "HR": "HRV",
    "HU": "HUN",
    "IE": "IRL",
    "IS": "ISL",
    "IT": "ITA",
    "LI": "LIE",
    "LT": "LTU",
    "LU": "LUX",
    "LV": "LVA",
    "ME": "MNE",
    "MK": "MKD",
    "MT": "MLT",
    "NL": "NLD",
    "NO": "NOR",
    "PL": "POL",
    "PT": "PRT",
    "RO": "ROU",
    "RS": "SRB",
    "SE": "SWE",
    "SI": "SVN",
    "SK": "SVK",
    "TR": "TUR",
    "UK": "GBR",
    "XK": "XKX",
}

ISO3_A_EUROSTAT: dict[str, str] = {iso3: codigo for codigo, iso3 in EUROSTAT_A_ISO3.items()}

# Global Data Lab usa algún código propio que no es ISO3: Kosovo es `XKO`,
# mientras que el Banco Mundial lo identifica como `XKX`.
GDL_A_ISO3: dict[str, str] = {"XKO": "XKX"}

# Agregados que Eurostat devuelve junto a los países y que nunca deben entrar en
# un ranking (UE, eurozona, Espacio Económico Europeo, etc.).
AGREGADOS_EUROSTAT: frozenset[str] = frozenset(
    {
        "EU",
        "EU27_2007",
        "EU27_2020",
        "EU28",
        "EA",
        "EA11",
        "EA12",
        "EA13",
        "EA15",
        "EA16",
        "EA17",
        "EA18",
        "EA19",
        "EA20",
        "EEA",
        "EEA30",
        "EEA31",
        "EFTA",
        "EFTA4",
    }
)


def eurostat_a_iso3(codigo: str) -> str:
    """Convierte un código de país de Eurostat a ISO3.

    Lanza `KeyError` si el código no es un país conocido (por ejemplo, un
    agregado): es preferible fallar a colar un agregado en un ranking.
    """
    try:
        return EUROSTAT_A_ISO3[codigo]
    except KeyError as exc:
        raise KeyError(f"Código de Eurostat no reconocido como país: {codigo!r}") from exc


def iso3_a_eurostat(iso3: str) -> str:
    """Convierte un ISO3 a código de Eurostat. Lanza `KeyError` si no existe."""
    try:
        return ISO3_A_EUROSTAT[iso3]
    except KeyError as exc:
        raise KeyError(f"ISO3 sin equivalente en Eurostat: {iso3!r}") from exc


def gdl_a_iso3(codigo: str) -> str:
    """Convierte un código de país de Global Data Lab a ISO3.

    Solo hay una diferencia conocida: Kosovo es `XKO` en GDL y `XKX` en ISO3.
    """
    normalizado = codigo.strip().upper()
    return GDL_A_ISO3.get(normalizado, normalizado)


def es_agregado_eurostat(codigo: str) -> bool:
    """Indica si un código de Eurostat es un agregado (UE, eurozona, etc.)."""
    return codigo in AGREGADOS_EUROSTAT


def pais_de_geo(codigo: str) -> str:
    """Devuelve el ISO3 del país al que pertenece un código geográfico de Eurostat.

    Acepta tanto un país (`ES`) como una región NUTS (`ES21`, `EL30`): en ese caso
    se queda con las dos primeras letras.
    """
    if es_agregado_eurostat(codigo):
        raise ValueError(f"{codigo!r} es un agregado, no un país")
    return eurostat_a_iso3(codigo[:2])


def paises_mundo(metadatos: Iterable[Mapping[str, object]]) -> dict[str, str]:
    """Devuelve `{iso3: nombre}` de las economías que son países.

    METODOLOGIA §5: se excluyen los agregados del Banco Mundial, que son los que
    llevan `region.id == "NA"` (regiones, grupos de renta, «mundo»). También se
    descartan las entradas sin código ISO3.
    """
    paises: dict[str, str] = {}
    for fila in metadatos:
        iso3 = str(fila.get("id", "")).strip().upper()
        if len(iso3) != 3 or not iso3.isalpha():
            continue
        region = fila.get("region")
        region_id = region.get("id") if isinstance(region, Mapping) else None
        if region_id == "NA":
            continue
        paises[iso3] = str(fila.get("name", iso3))
    return paises
