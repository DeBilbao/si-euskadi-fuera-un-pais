"""Pruebas del informe de cambios de puesto para la pull request."""

import json
from pathlib import Path

from sieuskadi import informe


def _escribir(directorio: Path, puesto: int, total: int) -> None:
    (directorio / "indicadores").mkdir(parents=True)
    (directorio / "manifest.json").write_text(
        json.dumps(
            {
                "indicadores": [{"id": "idh"}],
            }
        ),
        encoding="utf-8",
    )
    (directorio / "indicadores" / "idh.json").write_text(
        json.dumps(
            {
                "nombre": {"es": "Índice de Desarrollo Humano", "eu": "Giza garapen indizea"},
                "universos": {
                    "mundo": {"completo": {"puesto": puesto, "total": total}},
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def test_informe_resume_cambios_e_incidencias(tmp_path: Path) -> None:
    antes = tmp_path / "antes"
    despues = tmp_path / "despues"
    _escribir(antes, 8, 189)
    _escribir(despues, 7, 190)
    ejecucion = tmp_path / "ejecucion.json"
    ejecucion.write_text(
        json.dumps(
            {
                "indicadores": [
                    {"id": "idh", "estado": "omitido", "detalle": "falta el CSV del SHDI"}
                ]
            }
        ),
        encoding="utf-8",
    )

    texto = informe.comparar(antes=antes, despues=despues, ejecucion=ejecucion)

    assert "8.º de 189 → 7.º de 190" in texto
    assert "**idh** — omitido" in texto
    assert "conservan su JSON publicado" in texto


def test_informe_sin_cambios(tmp_path: Path) -> None:
    antes = tmp_path / "antes"
    despues = tmp_path / "despues"
    _escribir(antes, 7, 190)
    _escribir(despues, 7, 190)

    texto = informe.comparar(antes=antes, despues=despues)

    assert "Sin cambios en los puestos publicados." in texto
    assert "Sin incidencias" in texto
