"""Interfaz de línea de comandos del proceso de datos."""

import json
from pathlib import Path
from typing import Annotated

import typer

from sieuskadi import informe as modulo_informe
from sieuskadi import proceso
from sieuskadi import verificar as comprobacion

app = typer.Typer(
    name="sieuskadi",
    help="Descarga, verifica y exporta los datos de «Si Euskadi fuera un país».",
    no_args_is_help=True,
    add_completion=False,
)


@app.command()
def verificar(
    solo: Annotated[
        str | None,
        typer.Option("--solo", help="Verifica solo el indicador con este id."),
    ] = None,
    fase: Annotated[int, typer.Option(help="Fase del catálogo que se verifica.")] = 1,
    refrescar: Annotated[
        bool,
        typer.Option("--refrescar", help="Ignora la caché y vuelve a descargar."),
    ] = False,
) -> None:
    """Comprueba datasets, filtros y datos disponibles en las fuentes."""
    try:
        resultados = comprobacion.verificar(solo=solo, refrescar=refrescar, fase=fase)
    except ValueError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=2) from error

    typer.echo(comprobacion.formatear(resultados))

    fallos = [resultado for resultado in resultados if resultado.estado != comprobacion.OK]
    typer.echo()
    typer.echo(f"{len(resultados) - len(fallos)} de {len(resultados)} indicadores en estado ok.")
    if fallos:
        typer.echo("Revisa: " + ", ".join(resultado.id for resultado in fallos))
        raise typer.Exit(code=1)


@app.command()
def actualizar(
    fase: Annotated[int, typer.Option(help="Fase del catálogo que se actualiza.")] = 1,
    refrescar: Annotated[
        bool,
        typer.Option("--refrescar", help="Ignora la caché y vuelve a descargar."),
    ] = False,
    directorio: Annotated[
        Path | None,
        typer.Option(
            "--directorio",
            help="Directorio de salida (por defecto, data/public).",
        ),
    ] = None,
    fecha: Annotated[
        str | None,
        typer.Option("--fecha", help="Fecha de actualización en formato AAAA-MM-DD."),
    ] = None,
    informe: Annotated[
        Path | None,
        typer.Option(
            "--informe",
            help="Escribe un JSON con el estado de cada indicador (para la PR).",
        ),
    ] = None,
) -> None:
    """Descarga, transforma, rankea y exporta los datos públicos."""
    try:
        resultado = proceso.actualizar(
            fase=fase,
            refrescar=refrescar,
            directorio=directorio,
            actualizado=fecha,
        )
    except ValueError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=2) from error

    typer.echo(proceso.formatear(resultado))
    if informe is not None:
        informe.parent.mkdir(parents=True, exist_ok=True)
        informe.write_text(
            json.dumps(resultado.informe(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    if resultado.errores or (not resultado.exportados and not resultado.omitidos):
        raise typer.Exit(code=1)


@app.command()
def informe(
    antes: Annotated[
        Path,
        typer.Option("--antes", help="Copia de data/public anterior a la actualización."),
    ],
    despues: Annotated[
        Path,
        typer.Option("--despues", help="Directorio de datos publicados después."),
    ] = Path("data/public"),
    ejecucion: Annotated[
        Path | None,
        typer.Option("--ejecucion", help="JSON de estado generado con --informe."),
    ] = None,
    salida: Annotated[
        Path | None,
        typer.Option("--salida", help="Fichero Markdown de salida (por defecto, stdout)."),
    ] = None,
) -> None:
    """Genera el resumen de cambios de puesto para la pull request."""
    texto = modulo_informe.comparar(antes=antes, despues=despues, ejecucion=ejecucion)
    if salida is None:
        typer.echo(texto)
    else:
        salida.parent.mkdir(parents=True, exist_ok=True)
        salida.write_text(texto, encoding="utf-8")
