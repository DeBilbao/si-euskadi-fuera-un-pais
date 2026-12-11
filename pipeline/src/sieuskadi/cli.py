"""Interfaz de línea de comandos del proceso de datos.

En la fase 0 los comandos existen pero todavía no hacen nada: `verificar` se
implementa en la fase 1 y `actualizar` en la fase 2. Ambos salen con código 1
para que nadie confunda un esqueleto con una ejecución correcta.
"""

import typer

app = typer.Typer(
    name="sieuskadi",
    help="Descarga, verifica y exporta los datos de «Si Euskadi fuera un país».",
    no_args_is_help=True,
    add_completion=False,
)

PENDIENTE = "pendiente de implementar ({fase})"


@app.command()
def verificar() -> None:
    """Comprueba datasets, filtros y datos disponibles en las fuentes."""
    typer.echo(PENDIENTE.format(fase="fase 1"))
    raise typer.Exit(code=1)


@app.command()
def actualizar() -> None:
    """Descarga, transforma y exporta los datos públicos."""
    typer.echo(PENDIENTE.format(fase="fase 2"))
    raise typer.Exit(code=1)
