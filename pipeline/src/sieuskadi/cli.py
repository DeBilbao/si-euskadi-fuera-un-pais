"""Interfaz de línea de comandos del proceso de datos."""

from pathlib import Path
from typing import Annotated

import typer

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

    if resultado.errores or not resultado.exportados:
        raise typer.Exit(code=1)
