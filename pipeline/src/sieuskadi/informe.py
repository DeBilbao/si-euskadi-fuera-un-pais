"""Informe legible de una actualización de datos para la *pull request*.

Compara los puestos publicados antes y después de `sieuskadi actualizar` y
añade las incidencias de la ejecución (indicadores omitidos, bloqueados o con
error). No calcula ningún dato: solo lee los JSON ya publicados.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any


def _leer_json(ruta: Path) -> Any:
    return json.loads(ruta.read_text(encoding="utf-8"))


def _manifest(directorio: Path) -> dict[str, Any] | None:
    ruta = directorio / "manifest.json"
    if not ruta.exists():
        return None
    return _leer_json(ruta)


def _indicador(directorio: Path, id_indicador: str) -> dict[str, Any] | None:
    ruta = directorio / "indicadores" / f"{id_indicador}.json"
    if not ruta.exists():
        return None
    return _leer_json(ruta)


def _puestos(datos: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Puesto y total por universo en la variante completa."""
    puestos: dict[str, dict[str, Any]] = {}
    for universo, variantes in (datos.get("universos") or {}).items():
        if not isinstance(variantes, dict):
            continue
        completo = variantes.get("completo")
        if isinstance(completo, dict):
            puestos[str(universo)] = completo
    return puestos


def _nombre(datos: Mapping[str, Any], id_indicador: str) -> str:
    nombre = datos.get("nombre")
    if isinstance(nombre, dict) and nombre.get("es"):
        return str(nombre["es"])
    return id_indicador


def _cambios(antes: Path, despues: Path) -> list[str]:
    manifiesto_antes = _manifest(antes)
    manifiesto_despues = _manifest(despues)
    if manifiesto_despues is None:
        return ["No hay `manifest.json` en los datos nuevos."]

    ids_antes = (
        {str(entrada["id"]) for entrada in manifiesto_antes.get("indicadores", [])}
        if manifiesto_antes is not None
        else set()
    )
    lineas: list[str] = []
    for entrada in manifiesto_despues.get("indicadores", []):
        id_indicador = str(entrada["id"])
        datos_despues = _indicador(despues, id_indicador)
        if datos_despues is None:
            continue
        if id_indicador not in ids_antes:
            lineas.append(
                f"- **{_nombre(datos_despues, id_indicador)}** (`{id_indicador}`): nuevo."
            )
            continue

        datos_antes = _indicador(antes, id_indicador)
        if datos_antes is None:
            continue
        puestos_antes = _puestos(datos_antes)
        puestos_despues = _puestos(datos_despues)
        for universo in sorted(set(puestos_antes) | set(puestos_despues)):
            anterior = puestos_antes.get(universo)
            nuevo = puestos_despues.get(universo)
            if nuevo is None:
                lineas.append(
                    f"- **{_nombre(datos_despues, id_indicador)}** (`{id_indicador}`) · "
                    f"{universo}: ya no se publica."
                )
                continue
            if anterior is None:
                lineas.append(
                    f"- **{_nombre(datos_despues, id_indicador)}** (`{id_indicador}`) · "
                    f"{universo}: nueva variante, {nuevo.get('puesto')}.º de "
                    f"{nuevo.get('total')}."
                )
                continue
            if (anterior.get("puesto"), anterior.get("total")) != (
                nuevo.get("puesto"),
                nuevo.get("total"),
            ):
                lineas.append(
                    f"- **{_nombre(datos_despues, id_indicador)}** (`{id_indicador}`) · "
                    f"{universo}: {anterior.get('puesto')}.º de {anterior.get('total')} → "
                    f"{nuevo.get('puesto')}.º de {nuevo.get('total')}."
                )
    return lineas


def _incidencias(ejecucion: Path | None) -> list[str]:
    if ejecucion is None or not ejecucion.exists():
        return []
    datos = _leer_json(ejecucion)
    lineas: list[str] = []
    for estado in datos.get("indicadores", []):
        if estado.get("estado") == "exportado":
            continue
        detalle = estado.get("detalle") or "sin detalle"
        lineas.append(f"- **{estado.get('id')}** — {estado.get('estado')}: {detalle}.")
    return lineas


def comparar(
    *,
    antes: Path,
    despues: Path,
    ejecucion: Path | None = None,
) -> str:
    """Genera el cuerpo Markdown de la PR con cambios e incidencias."""
    cambios = _cambios(antes, despues)
    incidencias = _incidencias(ejecucion)

    lineas = ["## Resumen de cambios de puesto", ""]
    lineas.extend(cambios or ["Sin cambios en los puestos publicados."])
    lineas.extend(["", "## Incidencias", ""])
    if incidencias:
        lineas.extend(incidencias)
        lineas.extend(
            [
                "",
                "Los indicadores omitidos conservan su JSON publicado; el resto de la "
                "actualización se ha completado con normalidad.",
            ]
        )
    else:
        lineas.append("Sin incidencias: todos los indicadores se han actualizado.")
    lineas.append("")
    return "\n".join(lineas)
