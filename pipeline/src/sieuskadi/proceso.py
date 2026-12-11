"""Orquestación de `sieuskadi actualizar`: fuentes → ranking → exportación."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

from sieuskadi import config, exportar, ranking, transformar
from sieuskadi.fuentes import gdl, worldbank

EXPORTADO = "exportado"
BLOQUEADO = "bloqueado"
OMITIDO = "omitido"
ERROR = "error"


@dataclass(frozen=True)
class EstadoIndicador:
    """Resultado de procesar un indicador."""

    id: str
    estado: str
    detalle: str = ""
    modelo: exportar.IndicadorModel | None = None


@dataclass(frozen=True)
class ResultadoActualizacion:
    """Resumen de una ejecución completa."""

    actualizado: str
    indicadores: list[EstadoIndicador]
    manifiesto: exportar.ManifestModel | None

    @property
    def exportados(self) -> list[EstadoIndicador]:
        return [estado for estado in self.indicadores if estado.estado == EXPORTADO]

    @property
    def bloqueados(self) -> list[EstadoIndicador]:
        return [estado for estado in self.indicadores if estado.estado == BLOQUEADO]

    @property
    def omitidos(self) -> list[EstadoIndicador]:
        return [estado for estado in self.indicadores if estado.estado == OMITIDO]

    @property
    def errores(self) -> list[EstadoIndicador]:
        return [estado for estado in self.indicadores if estado.estado == ERROR]

    def informe(self) -> dict[str, object]:
        """Resumen de la ejecución para la PR y el resumen del workflow."""
        return {
            "actualizado": self.actualizado,
            "version_metodo": (
                self.manifiesto.version_metodo if self.manifiesto is not None else None
            ),
            "indicadores": [
                {"id": estado.id, "estado": estado.estado, "detalle": estado.detalle}
                for estado in self.indicadores
            ],
        }


def _usa_gdl(indicador: dict[str, object]) -> bool:
    """Indica si alguna de las fuentes del indicador es el SHDI de GDL."""
    for clave in ("regional", "mundial"):
        fuente = indicador.get(clave)
        if isinstance(fuente, dict) and fuente.get("fuente") in {"gdl", "globaldatalab_shdi"}:
            return True
    return False


def cargar_poblacion(*, refrescar: bool = False) -> dict[int, dict[str, float]]:
    """Población del Banco Mundial por año e ISO3, para el filtro de tamaño."""
    poblacion: dict[int, dict[str, float]] = {}
    for fila in worldbank.serie("SP.POP.TOTL", refrescar=refrescar):
        valor = fila.get("valor")
        if valor is None:
            continue
        poblacion.setdefault(int(fila["anio"]), {})[str(fila["iso3"]).upper()] = float(valor)
    return poblacion


def actualizar(
    *,
    fase: int = 1,
    solo: str | None = None,
    refrescar: bool = False,
    directorio: Path | None = None,
    actualizado: str | None = None,
) -> ResultadoActualizacion:
    """Descarga, transforma, rankea y exporta los indicadores de una fase.

    Con `solo` se procesa un único indicador y **no** se reescribe el
    manifiesto, para no dejarlo incompleto en una ejecución de comprobación.
    """
    if actualizado is not None:
        try:
            date.fromisoformat(actualizado)
        except ValueError as error:
            raise ValueError(f"Fecha no válida: {actualizado!r} (usa AAAA-MM-DD)") from error
    actualizado = actualizado or datetime.now(UTC).date().isoformat()

    indicadores = config.indicadores_de_fase(fase)
    if solo is not None:
        indicadores = [indicador for indicador in indicadores if indicador["id"] == solo]
        if not indicadores:
            raise ValueError(f"No hay ningún indicador de fase {fase} con id {solo!r}")

    paises_detalle = worldbank.metadatos_paises_detalle(refrescar=refrescar)
    paises_mundo = {iso3: datos["nombre"] for iso3, datos in paises_detalle.items()}
    universos_cfg = config.universos()
    poblacion = cargar_poblacion(refrescar=refrescar)

    estados: list[EstadoIndicador] = []
    modelos: list[exportar.IndicadorModel] = []
    for indicador in indicadores:
        if _usa_gdl(indicador) and not gdl.disponible():
            detalle = (
                "falta el CSV del SHDI en data/raw/gdl; se conserva el JSON publicado "
                "y el resto de indicadores se actualiza con normalidad"
            )
            estados.append(EstadoIndicador(indicador["id"], OMITIDO, detalle))
            if solo is None:
                previo = exportar.leer_indicador(indicador["id"], directorio=directorio)
                if previo is not None:
                    modelos.append(previo)
                else:
                    estados[-1] = EstadoIndicador(
                        indicador["id"],
                        OMITIDO,
                        f"{detalle}; no hay JSON previo que conservar",
                    )
            continue

        try:
            tabla = transformar.transformar_indicador(indicador, refrescar=refrescar)
            resultados = ranking.construir_universos(
                indicador,
                tabla,
                paises_mundo=paises_mundo,
                config_universos=universos_cfg,
                poblacion=poblacion,
            )
            resultados_filtrados = ranking.construir_universos(
                indicador,
                tabla,
                paises_mundo=paises_mundo,
                config_universos=universos_cfg,
                poblacion=poblacion,
                tamano_parecido=True,
            )
            series = {
                "completo": ranking.serie_puesto(
                    indicador,
                    tabla,
                    paises_mundo=paises_mundo,
                    config_universos=universos_cfg,
                    poblacion=poblacion,
                ),
                "tamano_parecido": ranking.serie_puesto(
                    indicador,
                    tabla,
                    paises_mundo=paises_mundo,
                    config_universos=universos_cfg,
                    poblacion=poblacion,
                    tamano_parecido=True,
                ),
            }
            modelo = exportar.exportar_indicador(
                indicador,
                resultados,
                resultados_filtrados,
                series,
                directorio=directorio,
                actualizado=actualizado,
            )
            modelos.append(modelo)
            estados.append(EstadoIndicador(indicador["id"], EXPORTADO, modelo=modelo))
        except exportar.IndicadorBloqueado as error:
            estados.append(EstadoIndicador(indicador["id"], BLOQUEADO, str(error)))
        except Exception as error:  # noqa: BLE001
            estados.append(
                EstadoIndicador(
                    indicador["id"],
                    ERROR,
                    f"{type(error).__name__}: {error}",
                )
            )

    manifiesto = None
    if modelos and solo is None:
        exportar.exportar_resumen(modelos, directorio=directorio, actualizado=actualizado)
        exportar.exportar_paises(paises_detalle, directorio=directorio)
        manifiesto = exportar.exportar_manifest(
            modelos, directorio=directorio, actualizado=actualizado
        )
    return ResultadoActualizacion(actualizado, estados, manifiesto)


def formatear(resultado: ResultadoActualizacion) -> str:
    """Resumen legible para la consola."""
    lineas: list[str] = []
    for estado in resultado.indicadores:
        if estado.estado == EXPORTADO and estado.modelo is not None:
            modelo = estado.modelo
            anio = next(iter(modelo.universos.values())).completo.anio if modelo.universos else "—"
            posiciones = " · ".join(
                f"{universo} {datos.completo.puesto}/{datos.completo.total}"
                for universo, datos in modelo.universos.items()
            )
            lineas.append(
                f"{estado.id:22} {estado.estado:10} {anio}  {posiciones}  "
                f"coherencia {modelo.control_coherencia.estado}"
            )
        else:
            lineas.append(f"{estado.id:22} {estado.estado:10} {estado.detalle}")
    lineas.append("")
    lineas.append(
        f"{len(resultado.exportados)} exportados, {len(resultado.bloqueados)} bloqueados, "
        f"{len(resultado.omitidos)} omitidos, {len(resultado.errores)} errores."
    )
    if resultado.manifiesto is not None:
        lineas.append(
            f"Manifiesto: {resultado.manifiesto.actualizado} · "
            f"versión {resultado.manifiesto.version_metodo}"
        )
    return "\n".join(lineas)
