"""Exportación de los datos públicos (SPECS §5.4 y §5.5).

Genera, por indicador, un JSON validado con `pydantic` y un CSV equivalente,
más un `manifest.json` con la lista de indicadores, la fecha de actualización y
la versión del método. Un indicador en estado de coherencia `bloqueo` no se
exporta.
"""

from __future__ import annotations

import csv
import json
from collections import Counter
from collections.abc import Iterable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from sieuskadi.fuentes import cache, gdl
from sieuskadi.ranking import PuntoSerie, ResultadoUniverso
from sieuskadi.transformar import etiqueta_fuente

VERSION_METODO = "1.1"
DIR_PUBLICO = Path(__file__).resolve().parents[3] / "data" / "public"

Sentido = Literal["mas_es_mejor", "menos_es_mejor", "neutral"]
Metodo = Literal["ninguno", "ratio", "diferencia"]


class Texto(BaseModel):
    """Texto bilingüe."""

    model_config = ConfigDict(extra="forbid")

    es: str
    eu: str


class VecinoModel(BaseModel):
    """País inmediatamente por delante o por detrás."""

    model_config = ConfigDict(extra="forbid")

    iso3: str
    valor: float


class PaisModel(BaseModel):
    """Un elemento del ranking."""

    model_config = ConfigDict(extra="forbid")

    iso3: str
    valor: float
    anio: int
    anio_sustituto: bool
    es_euskadi: bool = False
    poblacion: float | None = None
    puesto: int
    posicion_pct: float


class ParecidoModel(BaseModel):
    """País con el valor más cercano a Euskadi."""

    model_config = ConfigDict(extra="forbid")

    iso3: str
    valor: float
    anio: int
    anio_sustituto: bool


class FaltanteModel(BaseModel):
    """País del universo que no entra en el ranking."""

    model_config = ConfigDict(extra="forbid")

    iso3: str
    motivo: Literal["sin_datos", "sin_anio"]


class UniversoModel(BaseModel):
    """Ranking de un universo."""

    model_config = ConfigDict(extra="forbid")

    anio: int
    total: int
    puesto: int
    anterior: VecinoModel | None
    siguiente: VecinoModel | None
    empatados: list[VecinoModel]
    paises: list[PaisModel]
    faltantes: list[FaltanteModel]
    porcentaje_por_detras: int
    posicion_pct: float
    posicion_espana_pct: float | None
    parecido: ParecidoModel | None


class VariantesUniversoModel(BaseModel):
    """Ranking completo y con filtro de tamaño parecido."""

    model_config = ConfigDict(extra="forbid")

    completo: UniversoModel
    tamano_parecido: UniversoModel


class EuskadiModel(BaseModel):
    """Valor de Euskadi y su valor original."""

    model_config = ConfigDict(extra="forbid")

    anio: int
    valor: float
    valor_original: float
    unidad_original: Texto
    fuente: str


class ControlCoherenciaModel(BaseModel):
    """Control de coherencia entre la fuente regional y la mundial."""

    model_config = ConfigDict(extra="forbid")

    anio: int | None
    espana_fuente_regional: float | None
    espana_fuente_mundial: float | None
    diferencia_pct: float | None
    estado: str
    bloquea: bool
    detalle: str | None = None


class EscalonModel(BaseModel):
    """Fila de la escalera de puestos alrededor de Euskadi."""

    model_config = ConfigDict(extra="forbid")

    iso3: str
    puesto: int
    valor: float
    es_euskadi: bool


class InicioSerieModel(BaseModel):
    """Primer año de la serie y cobertura que lo justifica."""

    model_config = ConfigDict(extra="forbid")

    anio: int
    total: int
    total_reciente: int
    umbral_pct: int


class SeriePuestoModel(BaseModel):
    """Punto de la serie histórica del puesto."""

    model_config = ConfigDict(extra="forbid")

    anio: int
    universo: str
    puesto: int
    total: int
    porcentaje_por_detras: int
    franja_desde: int
    franja_hasta: int
    escalera: list[EscalonModel]


class VariantesInicioModel(BaseModel):
    """Año de inicio por universo para cada variante."""

    model_config = ConfigDict(extra="forbid")

    completo: dict[str, InicioSerieModel]
    tamano_parecido: dict[str, InicioSerieModel]


class VariantesSerieModel(BaseModel):
    """Serie histórica completa y con filtro de tamaño parecido."""

    model_config = ConfigDict(extra="forbid")

    completo: list[SeriePuestoModel]
    tamano_parecido: list[SeriePuestoModel]
    inicio: VariantesInicioModel


class FuenteModel(BaseModel):
    """Fuente citada en la ficha técnica."""

    model_config = ConfigDict(extra="forbid")

    nombre: str
    url: str
    consultado: str


class ContrasteModel(BaseModel):
    """Valor de otra fuente oficial para el mismo indicador y año."""

    model_config = ConfigDict(extra="forbid")

    fuente: str
    anio: int
    valor: float
    puesto: int | None = None
    publicado: str | None = None
    consultado: str | None = None
    url: str
    nota: Texto


class TemaModel(BaseModel):
    """Tema de portada al que pertenece un indicador."""

    model_config = ConfigDict(extra="forbid")

    id: str
    nombre: Texto


class IndicadorModel(BaseModel):
    """Esquema de `data/public/indicadores/<id>.json` (SPECS §5.5)."""

    model_config = ConfigDict(extra="forbid")

    id: str
    tema: TemaModel | None = None
    icono: str | None = None
    nombre: Texto
    unidad: Texto
    unidad_frase: Texto
    nombre_valor: Texto
    sentido: Sentido
    decimales: int
    metodo_ajuste: Metodo
    actualizado: str
    euskadi: EuskadiModel
    control_coherencia: ControlCoherenciaModel
    universos: dict[str, VariantesUniversoModel]
    serie_puesto: VariantesSerieModel
    advertencias: list[Texto] = Field(default_factory=list)
    contrastes: list[ContrasteModel] = Field(default_factory=list)
    fuentes: list[FuenteModel]


class ResumenPaisModel(BaseModel):
    """Valor y puesto de un país en el resumen de tarjeta."""

    model_config = ConfigDict(extra="forbid")

    valor: float
    puesto: int


class ResumenUniversoModel(BaseModel):
    """Datos mínimos de una tarjeta para un universo y variante."""

    model_config = ConfigDict(extra="forbid")

    anio: int
    anio_paises: int | None
    sustitutos_paises: int
    valor: float
    puesto: int
    total: int
    espana: ResumenPaisModel | None
    anterior: VecinoModel | None
    siguiente: VecinoModel | None
    empatados: list[VecinoModel]
    porcentaje_por_detras: int
    posicion_pct: float
    posicion_espana_pct: float | None


class VariantesResumenModel(BaseModel):
    """Resumen completo y con filtro de tamaño parecido."""

    model_config = ConfigDict(extra="forbid")

    completo: ResumenUniversoModel
    tamano_parecido: ResumenUniversoModel


class ResumenIndicadorModel(BaseModel):
    """Entrada de un indicador en `resumen.json`."""

    model_config = ConfigDict(extra="forbid")

    id: str
    tema: TemaModel | None = None
    icono: str | None = None
    nombre: Texto
    unidad: Texto
    unidad_original: Texto
    sentido: Sentido
    decimales: int
    metodo_ajuste: Metodo
    valor_original: float
    universos: dict[str, VariantesResumenModel]


class ResumenModel(BaseModel):
    """Esquema de `data/public/resumen.json`."""

    model_config = ConfigDict(extra="forbid")

    version_metodo: str
    actualizado: str
    indicadores: list[ResumenIndicadorModel]


class ManifestIndicadorModel(BaseModel):
    """Entrada de un indicador en el manifiesto."""

    model_config = ConfigDict(extra="forbid")

    id: str
    nombre: Texto
    unidad: Texto
    sentido: Sentido
    decimales: int
    universos: list[str]
    archivo: str
    csv: str


class ManifestModel(BaseModel):
    """Esquema de `data/public/manifest.json`."""

    model_config = ConfigDict(extra="forbid")

    version_metodo: str
    actualizado: str
    resumen: str
    paises: str
    indicadores: list[ManifestIndicadorModel]


class IndicadorBloqueado(RuntimeError):
    """El control de coherencia impide publicar el indicador."""

    def __init__(self, id_indicador: str, detalle: str) -> None:
        super().__init__(f"{id_indicador}: {detalle}")
        self.id_indicador = id_indicador


def _hoy() -> str:
    return datetime.now(UTC).date().isoformat()


def _advertencias(indicador: Mapping[str, Any]) -> list[dict[str, str]]:
    """Normaliza las advertencias del YAML (texto o lista) a pares es/eu."""
    advertencias = indicador.get("advertencias") or {}
    es = advertencias.get("es", [])
    eu = advertencias.get("eu", [])
    if isinstance(es, str):
        es = [es]
    if isinstance(eu, str):
        eu = [eu]
    if len(es) != len(eu):
        raise ValueError(
            f"{indicador['id']}: hay {len(es)} advertencias en castellano y {len(eu)} en euskera"
        )
    return [{"es": texto_es, "eu": texto_eu} for texto_es, texto_eu in zip(es, eu, strict=True)]


def _fecha_consulta(prefijo: str, por_defecto: str) -> str:
    """Fecha de consulta más reciente de la caché para un prefijo de fichero."""
    fechas = [
        str(entrada["consultado"])[:10]
        for entrada in cache.leer_manifiesto()
        if str(entrada.get("fichero", "")).startswith(prefijo) and entrada.get("consultado")
    ]
    return max(fechas) if fechas else por_defecto


def _fuentes(indicador: Mapping[str, Any], actualizado: str) -> list[dict[str, str]]:
    """Fuentes del indicador, con URL y fecha de consulta."""
    fuentes: list[dict[str, str]] = []
    vistos: set[tuple[str, str]] = set()
    for clave in ("regional", "mundial"):
        fuente = indicador[clave]
        nombre = fuente.get("fuente")
        if nombre == "eurostat":
            dataset = fuente["dataset"]
            entrada = {
                "nombre": f"Eurostat {dataset}",
                "url": f"https://ec.europa.eu/eurostat/databrowser/view/{dataset}/default/table?lang=en",
                "consultado": _fecha_consulta(f"eurostat/{dataset}_", actualizado),
            }
        elif nombre == "worldbank":
            indicador_banco = fuente["indicador"]
            entrada = {
                "nombre": f"Banco Mundial {indicador_banco}",
                "url": f"https://data.worldbank.org/indicator/{indicador_banco}",
                "consultado": _fecha_consulta(f"worldbank/{indicador_banco}_", actualizado),
            }
        elif nombre in {"gdl", "globaldatalab_shdi"}:
            entrada = {
                "nombre": f"Global Data Lab SHDI {gdl.version()}",
                "url": gdl.DOI,
                "consultado": actualizado,
            }
        else:
            raise ValueError(f"{indicador['id']}: fuente desconocida {nombre!r}")
        clave_fuente = (entrada["nombre"], entrada["url"])
        if clave_fuente not in vistos:
            vistos.add(clave_fuente)
            fuentes.append(entrada)
    return fuentes


def _control(indicador: Mapping[str, Any], resultado: ResultadoUniverso) -> ControlCoherenciaModel:
    """Convierte el control calculado por el ranking y bloquea si procede."""
    control = resultado.control_coherencia
    if control.bloquea:
        raise IndicadorBloqueado(
            str(indicador["id"]),
            f"coherencia {control.diferencia_pct:.1f} % en estado {control.estado}",
        )
    return ControlCoherenciaModel(
        anio=control.anio,
        espana_fuente_regional=control.espana_regional,
        espana_fuente_mundial=control.espana_mundial,
        diferencia_pct=(
            round(control.diferencia_pct, 2) if control.diferencia_pct is not None else None
        ),
        estado=control.estado,
        bloquea=control.bloquea,
        detalle=control.detalle,
    )


def _universo(resultado: ResultadoUniverso) -> dict[str, Any]:
    return {
        "anio": resultado.anio,
        "total": resultado.total,
        "puesto": resultado.puesto,
        "anterior": (
            {"iso3": resultado.anterior.iso3, "valor": resultado.anterior.valor}
            if resultado.anterior
            else None
        ),
        "siguiente": (
            {"iso3": resultado.siguiente.iso3, "valor": resultado.siguiente.valor}
            if resultado.siguiente
            else None
        ),
        "empatados": [
            {"iso3": vecino.iso3, "valor": vecino.valor} for vecino in resultado.empatados
        ],
        "paises": [
            {
                "iso3": pais.iso3,
                "valor": pais.valor,
                "anio": pais.anio,
                "anio_sustituto": pais.anio_sustituto,
                "es_euskadi": pais.es_euskadi,
                "poblacion": pais.poblacion,
                "puesto": pais.puesto,
                "posicion_pct": pais.posicion_pct,
            }
            for pais in resultado.paises
        ],
        "faltantes": [
            {"iso3": faltante.iso3, "motivo": faltante.motivo} for faltante in resultado.faltantes
        ],
        "porcentaje_por_detras": resultado.porcentaje_por_detras,
        "posicion_pct": resultado.posicion_pct,
        "posicion_espana_pct": resultado.posicion_espana_pct,
        "parecido": (
            {
                "iso3": resultado.parecido.iso3,
                "valor": resultado.parecido.valor,
                "anio": resultado.parecido.anio,
                "anio_sustituto": resultado.parecido.anio_sustituto,
            }
            if resultado.parecido
            else None
        ),
    }


def _serie(puntos: Iterable[PuntoSerie]) -> list[dict[str, object]]:
    return [
        {
            "anio": punto.anio,
            "universo": punto.universo,
            "puesto": punto.puesto,
            "total": punto.total,
            "porcentaje_por_detras": punto.porcentaje_por_detras,
            "franja_desde": punto.franja_desde,
            "franja_hasta": punto.franja_hasta,
            "escalera": [
                {
                    "iso3": escalon.iso3,
                    "puesto": escalon.puesto,
                    "valor": escalon.valor,
                    "es_euskadi": escalon.es_euskadi,
                }
                for escalon in punto.escalera
            ],
        }
        for punto in puntos
    ]


def _inicios(
    series: Mapping[str, Iterable[PuntoSerie]],
) -> dict[str, dict[str, dict[str, int]]]:
    """Año de inicio de la serie por universo, tomado de sus puntos."""
    inicios: dict[str, dict[str, dict[str, int]]] = {
        "completo": {},
        "tamano_parecido": {},
    }
    for variante, puntos in series.items():
        for punto in puntos:
            if punto.inicio is None or punto.universo in inicios.setdefault(variante, {}):
                continue
            inicios[variante][punto.universo] = {
                "anio": punto.inicio.anio,
                "total": punto.inicio.total,
                "total_reciente": punto.inicio.total_reciente,
                "umbral_pct": punto.inicio.umbral_pct,
            }
    return inicios


def construir_indicador(
    indicador: Mapping[str, Any],
    resultados: Mapping[str, ResultadoUniverso],
    resultados_tamano_parecido: Mapping[str, ResultadoUniverso],
    series: Mapping[str, Iterable[PuntoSerie]],
    *,
    actualizado: str | None = None,
) -> IndicadorModel:
    """Construye y valida el JSON público de un indicador."""
    actualizado = actualizado or _hoy()
    if not resultados:
        raise ValueError(f"{indicador['id']}: no hay ningún universo calculado")
    if set(resultados) != set(resultados_tamano_parecido):
        raise ValueError(
            f"{indicador['id']}: los universos completo y de tamaño parecido no coinciden"
        )
    primero = next(iter(resultados.values()))
    ajuste = primero.ajuste
    decimales = int(indicador.get("decimales", 2))

    datos = {
        "id": indicador["id"],
        "tema": indicador.get("tema"),
        "icono": indicador.get("icono"),
        "nombre": indicador["nombre"],
        "unidad": indicador["unidad"],
        "unidad_frase": indicador.get("unidad_frase") or indicador["unidad"],
        "nombre_valor": indicador.get("nombre_valor") or indicador["nombre"],
        "sentido": indicador["sentido"],
        "decimales": decimales,
        "metodo_ajuste": indicador["ajuste"],
        "actualizado": actualizado,
        "euskadi": {
            "anio": primero.anio,
            "valor": round(ajuste.valor, decimales),
            "valor_original": ajuste.valor_original,
            "unidad_original": indicador.get("unidad_original") or indicador["unidad"],
            "fuente": etiqueta_fuente(indicador["regional"]),
        },
        "control_coherencia": _control(indicador, primero).model_dump(),
        "universos": {
            universo: {
                "completo": _universo(resultado),
                "tamano_parecido": _universo(resultados_tamano_parecido[universo]),
            }
            for universo, resultado in resultados.items()
        },
        "serie_puesto": {
            "completo": _serie(series.get("completo", ())),
            "tamano_parecido": _serie(series.get("tamano_parecido", ())),
            "inicio": _inicios(series),
        },
        "advertencias": _advertencias(indicador),
        "contrastes": list(indicador.get("contrastes") or []),
        "fuentes": _fuentes(indicador, actualizado),
    }
    return IndicadorModel.model_validate(datos)


def _posiciones(resultado: ResultadoUniverso) -> dict[str, int]:
    """Puesto de cada elemento, con la misma regla de empates que el ranking."""
    posiciones: dict[str, int] = {}
    posicion = 1
    for indice, pais in enumerate(resultado.paises):
        if indice == 0 or pais.valor != resultado.paises[indice - 1].valor:
            posicion = indice + 1
        posiciones[pais.iso3] = posicion
    return posiciones


def filas_csv(
    resultados: Mapping[str, ResultadoUniverso],
    resultados_tamano_parecido: Mapping[str, ResultadoUniverso],
) -> list[dict[str, object]]:
    """Tabla larga del CSV: una fila por variante, universo y país."""
    filas: list[dict[str, object]] = []
    for variante, conjunto in (
        ("completo", resultados),
        ("tamano_parecido", resultados_tamano_parecido),
    ):
        for universo, resultado in conjunto.items():
            posiciones = _posiciones(resultado)
            for pais in resultado.paises:
                filas.append(
                    {
                        "variante": variante,
                        "universo": universo,
                        "iso3": pais.iso3,
                        "valor": pais.valor,
                        "anio": pais.anio,
                        "anio_sustituto": pais.anio_sustituto,
                        "puesto": posiciones[pais.iso3],
                        "es_euskadi": pais.es_euskadi,
                        "poblacion": pais.poblacion,
                    }
                )
    return filas


def _escribir_json(destino: Path, datos: BaseModel) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(datos.model_dump(mode="json"), ensure_ascii=False, indent=2)
    destino.write_text(texto + "\n", encoding="utf-8")


def _escribir_csv(destino: Path, filas: list[dict[str, object]]) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    campos = [
        "variante",
        "universo",
        "iso3",
        "valor",
        "anio",
        "anio_sustituto",
        "puesto",
        "es_euskadi",
        "poblacion",
    ]
    with destino.open("w", encoding="utf-8", newline="") as fichero:
        escritor = csv.DictWriter(fichero, fieldnames=campos, lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)


def leer_indicador(id_indicador: str, *, directorio: Path | None = None) -> IndicadorModel | None:
    """Lee un JSON público ya publicado, si existe.

    Sirve para conservar un indicador cuya fuente no está disponible en una
    ejecución (por ejemplo, el SHDI de Global Data Lab) sin reescribir su JSON.
    """
    raiz = directorio or DIR_PUBLICO
    ruta = raiz / "indicadores" / f"{id_indicador}.json"
    if not ruta.exists():
        return None
    return IndicadorModel.model_validate_json(ruta.read_text(encoding="utf-8"))


def exportar_indicador(
    indicador: Mapping[str, Any],
    resultados: Mapping[str, ResultadoUniverso],
    resultados_tamano_parecido: Mapping[str, ResultadoUniverso],
    series: Mapping[str, Iterable[PuntoSerie]],
    *,
    directorio: Path | None = None,
    actualizado: str | None = None,
) -> IndicadorModel:
    """Valida y escribe el JSON y el CSV de un indicador."""
    modelo = construir_indicador(
        indicador,
        resultados,
        resultados_tamano_parecido,
        series,
        actualizado=actualizado,
    )
    raiz = directorio or DIR_PUBLICO
    _escribir_json(raiz / "indicadores" / f"{modelo.id}.json", modelo)
    _escribir_csv(
        raiz / "indicadores" / f"{modelo.id}.csv",
        filas_csv(resultados, resultados_tamano_parecido),
    )
    return modelo


def _resumen_universo(valor_euskadi: float, resultado: ResultadoUniverso) -> dict[str, Any]:
    conteo_anios = Counter(pais.anio for pais in resultado.paises if not pais.es_euskadi)
    anio_paises = (
        max(conteo_anios.items(), key=lambda item: (item[1], item[0]))[0] if conteo_anios else None
    )
    espana = next((pais for pais in resultado.paises if pais.iso3 == "ESP"), None)
    return {
        "anio": resultado.anio,
        "anio_paises": anio_paises,
        "sustitutos_paises": sum(1 for pais in resultado.paises if pais.anio_sustituto),
        "valor": valor_euskadi,
        "puesto": resultado.puesto,
        "total": resultado.total,
        "espana": (
            {"valor": espana.valor, "puesto": espana.puesto} if espana is not None else None
        ),
        "anterior": (
            {"iso3": resultado.anterior.iso3, "valor": resultado.anterior.valor}
            if resultado.anterior
            else None
        ),
        "siguiente": (
            {"iso3": resultado.siguiente.iso3, "valor": resultado.siguiente.valor}
            if resultado.siguiente
            else None
        ),
        "empatados": [
            {"iso3": vecino.iso3, "valor": vecino.valor} for vecino in resultado.empatados
        ],
        "porcentaje_por_detras": resultado.porcentaje_por_detras,
        "posicion_pct": resultado.posicion_pct,
        "posicion_espana_pct": resultado.posicion_espana_pct,
    }


def construir_resumen(
    indicadores: Iterable[IndicadorModel],
    *,
    actualizado: str | None = None,
) -> ResumenModel:
    """Construye el resumen compacto que consume la portada."""
    actualizado = actualizado or _hoy()
    entradas = []
    for modelo in indicadores:
        entradas.append(
            {
                "id": modelo.id,
                "tema": modelo.tema.model_dump() if modelo.tema else None,
                "icono": modelo.icono,
                "nombre": modelo.nombre.model_dump(),
                "unidad": modelo.unidad.model_dump(),
                "unidad_original": modelo.euskadi.unidad_original.model_dump(),
                "sentido": modelo.sentido,
                "decimales": modelo.decimales,
                "metodo_ajuste": modelo.metodo_ajuste,
                "valor_original": modelo.euskadi.valor_original,
                "universos": {
                    universo: {
                        "completo": _resumen_universo(modelo.euskadi.valor, variantes.completo),
                        "tamano_parecido": _resumen_universo(
                            modelo.euskadi.valor, variantes.tamano_parecido
                        ),
                    }
                    for universo, variantes in modelo.universos.items()
                },
            }
        )
    return ResumenModel.model_validate(
        {
            "version_metodo": VERSION_METODO,
            "actualizado": actualizado,
            "indicadores": entradas,
        }
    )


def exportar_resumen(
    indicadores: Iterable[IndicadorModel],
    *,
    directorio: Path | None = None,
    actualizado: str | None = None,
) -> ResumenModel:
    """Escribe `resumen.json` para las tarjetas de la portada."""
    resumen = construir_resumen(indicadores, actualizado=actualizado)
    raiz = directorio or DIR_PUBLICO
    _escribir_json(raiz / "resumen.json", resumen)
    return resumen


def exportar_paises(
    paises: Mapping[str, Mapping[str, str]],
    *,
    directorio: Path | None = None,
) -> dict[str, dict[str, str]]:
    """Escribe `paises.json` con ISO2 y nombre de la fuente para la web."""
    datos = {iso3: dict(valores) for iso3, valores in sorted(paises.items())}
    raiz = directorio or DIR_PUBLICO
    destino = raiz / "paises.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return datos


def exportar_manifest(
    indicadores: Iterable[IndicadorModel],
    *,
    directorio: Path | None = None,
    actualizado: str | None = None,
) -> ManifestModel:
    """Escribe el manifiesto con los indicadores exportados."""
    actualizado = actualizado or _hoy()
    entradas = [
        {
            "id": modelo.id,
            "nombre": modelo.nombre.model_dump(),
            "unidad": modelo.unidad.model_dump(),
            "sentido": modelo.sentido,
            "decimales": modelo.decimales,
            "universos": list(modelo.universos),
            "archivo": f"indicadores/{modelo.id}.json",
            "csv": f"indicadores/{modelo.id}.csv",
        }
        for modelo in indicadores
    ]
    manifiesto = ManifestModel(
        version_metodo=VERSION_METODO,
        actualizado=actualizado,
        resumen="resumen.json",
        paises="paises.json",
        indicadores=entradas,
    )
    raiz = directorio or DIR_PUBLICO
    _escribir_json(raiz / "manifest.json", manifiesto)
    return manifiesto
