"""Construcción de los rankings por universo (METODOLOGIA §3, §5 y §6).

El año de referencia es el último año común a Euskadi, España regional y España
mundial. Para cada país se usa el valor de ese año o, si falta, el de hasta dos
años antes, marcado como `anio_sustituto`. Los valores se redondean a la
precisión publicada antes de ordenar y asignar puestos; los empates comparten
puesto y los vecinos saltan los valores iguales (METODOLOGIA §6).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

import pandas as pd

from sieuskadi import ajustar, coherencia
from sieuskadi.ajustar import Ajuste
from sieuskadi.transformar import etiqueta_fuente

GEO_EUSKADI = "ES21"
GEO_ESPANA = "ESP"

SENTIDOS = frozenset({"mas_es_mejor", "menos_es_mejor", "neutral"})
SUSTITUTOS_MAXIMOS = 2
UMBRAL_INICIO_SERIE_PCT = 50
MARGEN_FRANJA = 3
MAX_FILAS_FRANJA = 15

Poblacion = Mapping[int, Mapping[str, float]]


@dataclass(frozen=True)
class Pais:
    """Un elemento del ranking (un país o Euskadi)."""

    iso3: str
    valor: float
    anio: int
    anio_sustituto: bool
    es_euskadi: bool = False
    poblacion: float | None = None
    puesto: int = 0
    posicion_pct: float = 0.0


@dataclass(frozen=True)
class Vecino:
    """País inmediatamente por delante o por detrás, con valor distinto."""

    iso3: str
    valor: float


@dataclass(frozen=True)
class Parecido:
    """País con el valor más cercano a Euskadi, sin juicio de similitud."""

    iso3: str
    valor: float
    anio: int
    anio_sustituto: bool


@dataclass(frozen=True)
class Escalon:
    """Una fila de la escalera de puestos de un año."""

    iso3: str
    puesto: int
    valor: float
    es_euskadi: bool


@dataclass(frozen=True)
class InicioSerie:
    """Primer año que cumple el umbral de cobertura de la serie."""

    anio: int
    total: int
    total_reciente: int
    umbral_pct: int


@dataclass(frozen=True)
class Faltante:
    """País del universo que no entra en el ranking y por qué."""

    iso3: str
    motivo: str  # "sin_datos" | "sin_anio"


@dataclass(frozen=True)
class ResultadoUniverso:
    """Ranking completo de un universo."""

    universo: str
    anio: int
    total: int
    puesto: int
    anterior: Vecino | None
    siguiente: Vecino | None
    empatados: list[Vecino]
    paises: list[Pais]
    ajuste: Ajuste
    control_coherencia: coherencia.ResultadoCoherencia
    faltantes: list[Faltante]
    porcentaje_por_detras: int
    posicion_pct: float
    posicion_espana_pct: float | None
    parecido: Parecido | None


@dataclass(frozen=True)
class PuntoSerie:
    """Puesto de Euskadi en un año y universo."""

    anio: int
    universo: str
    puesto: int
    total: int
    porcentaje_por_detras: int = 0
    escalera: list[Escalon] = field(default_factory=list)
    inicio: InicioSerie | None = None
    franja_desde: int = 1
    franja_hasta: int = 0


def _redondear(valor: float, decimales: int) -> float:
    """Redondeo a la precisión publicada, con la mitad hacia arriba."""
    cuantia = Decimal(1).scaleb(-decimales)
    return float(Decimal(str(valor)).quantize(cuantia, rounding=ROUND_HALF_UP))


def _filas(tabla: pd.DataFrame, geo: str, fuente: str) -> pd.DataFrame:
    return tabla[(tabla["geo_iso3"] == geo) & (tabla["fuente"] == fuente)]


def _anios(tabla: pd.DataFrame, geo: str, fuente: str) -> set[int]:
    return {int(anio) for anio in _filas(tabla, geo, fuente)["anio"]}


def _valor_en(tabla: pd.DataFrame, geo: str, fuente: str, anio: int) -> float | None:
    filas = _filas(tabla, geo, fuente)
    filas = filas[filas["anio"] == anio]
    if filas.empty:
        return None
    valores = filas["valor"].unique()
    if len(valores) > 1:
        raise ValueError(f"Hay más de un valor para {geo} en {anio} y {fuente}: {valores.tolist()}")
    return float(valores[0])


def anios_comparables(indicador: dict[str, Any], tabla: pd.DataFrame) -> list[int]:
    """Años utilizables para el ranking.

    Con ajuste `ninguno` basta con que haya dato de Euskadi. Con `ratio` o
    `diferencia` se exige además que España tenga dato regional y mundial en el
    mismo año, porque el ajuste usa las dos series (METODOLOGIA §3.5).
    """
    regional = etiqueta_fuente(indicador["regional"])
    anios_euskadi = _anios(tabla, GEO_EUSKADI, regional)
    if indicador.get("ajuste", "ninguno") in {"ratio", "diferencia"}:
        mundial = etiqueta_fuente(indicador["mundial"])
        anios_euskadi = (
            anios_euskadi & _anios(tabla, GEO_ESPANA, regional) & _anios(tabla, GEO_ESPANA, mundial)
        )
    return sorted(anios_euskadi)


def anio_referencia(indicador: dict[str, Any], tabla: pd.DataFrame) -> int:
    """Último año de Euskadi o, con ratio/diferencia, último año común."""
    anios = anios_comparables(indicador, tabla)
    if not anios:
        if indicador.get("ajuste", "ninguno") in {"ratio", "diferencia"}:
            raise ValueError(
                f"{indicador['id']}: no hay ningún año común a Euskadi, España regional "
                "y España mundial"
            )
        raise ValueError(f"{indicador['id']}: no hay ningún año con dato de Euskadi")
    return anios[-1]


def _valor_con_sustituto(
    tabla: pd.DataFrame, iso3: str, fuente: str, anio: int
) -> tuple[float, int, bool] | None:
    """Valor del año de referencia o, si falta, de hasta dos años antes."""
    for atras in range(SUSTITUTOS_MAXIMOS + 1):
        valor = _valor_en(tabla, iso3, fuente, anio - atras)
        if valor is not None:
            return valor, anio - atras, atras > 0
    return None


def _conjunto_universo(
    universo: str,
    paises_mundo: Mapping[str, Any],
    config_universos: Mapping[str, Any],
) -> set[str]:
    if universo == "mundo":
        return set(paises_mundo)
    if universo in {"ue27", "ocde"}:
        return set(config_universos[universo])
    raise ValueError(f"Universo desconocido: {universo!r}")


def _aplicar_tamano(
    paises: set[str],
    poblacion: Mapping[str, float],
    config_universos: Mapping[str, Any],
) -> set[str]:
    """Filtra por población, manteniendo siempre España como referencia."""
    limites = config_universos["tamano_parecido"]
    minimo = float(limites["poblacion_min"])
    maximo = float(limites["poblacion_max"])
    filtrados = {
        iso3 for iso3 in paises if iso3 in poblacion and minimo <= float(poblacion[iso3]) <= maximo
    }
    filtrados.add(GEO_ESPANA)
    return filtrados


def _vecino(
    paises: list[Pais], valor_euskadi: float, descendente: bool, anterior: bool
) -> Vecino | None:
    """Primer país con valor distinto en el lado pedido del ranking."""
    if anterior:
        candidatos = [
            pais
            for pais in paises
            if (pais.valor > valor_euskadi if descendente else pais.valor < valor_euskadi)
        ]
        if not candidatos:
            return None
        objetivo = (
            min(pais.valor for pais in candidatos)
            if descendente
            else max(pais.valor for pais in candidatos)
        )
    else:
        candidatos = [
            pais
            for pais in paises
            if (pais.valor < valor_euskadi if descendente else pais.valor > valor_euskadi)
        ]
        if not candidatos:
            return None
        objetivo = (
            max(pais.valor for pais in candidatos)
            if descendente
            else min(pais.valor for pais in candidatos)
        )
    elegido = min(
        (pais for pais in candidatos if pais.valor == objetivo), key=lambda pais: pais.iso3
    )
    return Vecino(iso3=elegido.iso3, valor=elegido.valor)


def _parecido(elementos: list[Pais], euskadi: Pais) -> Parecido | None:
    """País con menor diferencia absoluta de valor; empate resuelto por ISO3."""
    candidatos = [pais for pais in elementos if not pais.es_euskadi]
    if not candidatos:
        return None
    elegido = min(candidatos, key=lambda pais: (abs(pais.valor - euskadi.valor), pais.iso3))
    return Parecido(
        iso3=elegido.iso3,
        valor=elegido.valor,
        anio=elegido.anio,
        anio_sustituto=elegido.anio_sustituto,
    )


def _escalera(elementos: list[Pais], desde: int, hasta: int) -> list[Escalon]:
    """Países cuyo puesto cae dentro de la franja fija de la escalera."""
    return [
        Escalon(
            iso3=pais.iso3,
            puesto=pais.puesto,
            valor=pais.valor,
            es_euskadi=pais.es_euskadi,
        )
        for pais in elementos
        if desde <= pais.puesto <= hasta
    ]


def _franja(mejor: int, peor: int, total: int, puesto: int) -> tuple[int, int]:
    """Franja de puestos de la escalera.

    Si la serie cabe en 15 filas, la franja es fija: desde el mejor puesto de
    Euskadi menos 3 hasta el peor más 3. Si no, se usa una ventana de 15 filas
    centrada en el puesto de Euskadi de cada año.
    """
    desde = max(1, mejor - MARGEN_FRANJA)
    hasta = min(total, peor + MARGEN_FRANJA)
    if hasta - desde + 1 <= MAX_FILAS_FRANJA:
        return desde, hasta
    desde = max(1, puesto - MAX_FILAS_FRANJA // 2)
    hasta = min(total, desde + MAX_FILAS_FRANJA - 1)
    desde = max(1, hasta - MAX_FILAS_FRANJA + 1)
    return desde, hasta


def construir_universo(
    indicador: dict[str, Any],
    tabla: pd.DataFrame,
    *,
    universo: str,
    paises_mundo: Mapping[str, Any],
    config_universos: Mapping[str, Any],
    poblacion: Poblacion,
    tamano_parecido: bool = False,
    anio: int | None = None,
) -> ResultadoUniverso:
    """Construye el ranking de Euskadi y los países de un universo."""
    sentido = str(indicador.get("sentido", "mas_es_mejor"))
    if sentido not in SENTIDOS:
        raise ValueError(f"Sentido desconocido: {sentido!r}")
    decimales = int(indicador.get("decimales", 2))
    regional = etiqueta_fuente(indicador["regional"])
    mundial = etiqueta_fuente(indicador["mundial"])
    anio = anio or anio_referencia(indicador, tabla)

    paises_universo = _conjunto_universo(universo, paises_mundo, config_universos)
    if tamano_parecido:
        paises_universo = _aplicar_tamano(
            paises_universo, poblacion.get(anio, {}), config_universos
        )
    paises_universo.add(GEO_ESPANA)

    elementos: list[Pais] = []
    for iso3 in sorted(paises_universo):
        encontrado = _valor_con_sustituto(tabla, iso3, mundial, anio)
        if encontrado is None:
            continue
        valor, anio_dato, sustituto = encontrado
        elementos.append(
            Pais(
                iso3=iso3,
                valor=_redondear(valor, decimales),
                anio=anio_dato,
                anio_sustituto=sustituto,
                poblacion=poblacion.get(anio, {}).get(iso3),
            )
        )

    euskadi_regional = _valor_en(tabla, GEO_EUSKADI, regional, anio)
    if euskadi_regional is None:
        raise ValueError(f"{indicador['id']}: sin dato de Euskadi en {anio}")
    espana_regional = _valor_en(tabla, GEO_ESPANA, regional, anio)
    espana_mundial = _valor_en(tabla, GEO_ESPANA, mundial, anio)
    ajuste = ajustar.aplicar(
        str(indicador.get("ajuste", "ninguno")),
        euskadi_regional=euskadi_regional,
        espana_regional=espana_regional,
        espana_mundial=espana_mundial,
    )
    euskadi = Pais(
        iso3=GEO_EUSKADI,
        valor=_redondear(ajuste.valor, decimales),
        anio=anio,
        anio_sustituto=False,
        es_euskadi=True,
    )
    elementos.append(euskadi)

    descendente = sentido != "menos_es_mejor"
    elementos.sort(key=lambda pais: (-pais.valor if descendente else pais.valor, pais.iso3))

    total = len(elementos)
    indice = 0
    while indice < total:
        fin = indice
        while fin + 1 < total and elementos[fin + 1].valor == elementos[indice].valor:
            fin += 1
        puesto = indice + 1
        detras = total - fin - 1
        posicion_pct = round(100 * detras / (total - 1), 2) if total > 1 else 0.0
        for posicion in range(indice, fin + 1):
            elementos[posicion] = replace(
                elementos[posicion],
                puesto=puesto,
                posicion_pct=posicion_pct,
            )
        indice = fin + 1

    euskadi = next(pais for pais in elementos if pais.es_euskadi)
    espana = next((pais for pais in elementos if pais.iso3 == GEO_ESPANA), None)
    porcentaje = int(round(euskadi.posicion_pct))

    empatados = [
        Vecino(iso3=pais.iso3, valor=pais.valor)
        for pais in elementos
        if pais.valor == euskadi.valor and not pais.es_euskadi
    ]

    presentes = {pais.iso3 for pais in elementos}
    faltantes: list[Faltante] = []
    for iso3 in sorted(paises_universo - presentes):
        filas = tabla[(tabla["geo_iso3"] == iso3) & (tabla["fuente"] == mundial)]
        motivo = "sin_datos" if filas.empty else "sin_anio"
        faltantes.append(Faltante(iso3=iso3, motivo=motivo))

    return ResultadoUniverso(
        universo=universo,
        anio=anio,
        total=len(elementos),
        puesto=euskadi.puesto,
        anterior=_vecino(elementos, euskadi.valor, descendente, anterior=True),
        siguiente=_vecino(elementos, euskadi.valor, descendente, anterior=False),
        empatados=empatados,
        paises=elementos,
        ajuste=ajuste,
        control_coherencia=coherencia.evaluar_indicador_tabla(indicador, tabla, anio),
        faltantes=faltantes,
        porcentaje_por_detras=porcentaje,
        posicion_pct=euskadi.posicion_pct,
        posicion_espana_pct=espana.posicion_pct if espana else None,
        parecido=_parecido(elementos, euskadi),
    )


def construir_universos(
    indicador: dict[str, Any],
    tabla: pd.DataFrame,
    *,
    paises_mundo: Mapping[str, Any],
    config_universos: Mapping[str, Any],
    poblacion: Poblacion,
    tamano_parecido: bool = False,
) -> dict[str, ResultadoUniverso]:
    """Rankings de todos los universos admitidos por el indicador."""
    anio = anio_referencia(indicador, tabla)
    return {
        universo: construir_universo(
            indicador,
            tabla,
            universo=universo,
            paises_mundo=paises_mundo,
            config_universos=config_universos,
            poblacion=poblacion,
            tamano_parecido=tamano_parecido,
            anio=anio,
        )
        for universo in indicador.get("universos", [])
    }


def serie_puesto(
    indicador: dict[str, Any],
    tabla: pd.DataFrame,
    *,
    paises_mundo: Mapping[str, Any],
    config_universos: Mapping[str, Any],
    poblacion: Poblacion,
    tamano_parecido: bool = False,
) -> list[PuntoSerie]:
    """Evolución del puesto de Euskadi, si hay al menos cinco años comparables.

    La serie empieza en el primer año en que el total de países con dato alcanza
    al menos el 50 % del total del año más reciente (METODOLOGIA §3.6). Así no se
    comparan rankings formados por muy pocos países.
    """
    anios = anios_comparables(indicador, tabla)
    if len(anios) < 5:
        return []

    puntos: list[PuntoSerie] = []
    for universo in indicador.get("universos", []):
        resultados = [
            (
                anio,
                construir_universo(
                    indicador,
                    tabla,
                    universo=universo,
                    paises_mundo=paises_mundo,
                    config_universos=config_universos,
                    poblacion=poblacion,
                    tamano_parecido=tamano_parecido,
                    anio=anio,
                ),
            )
            for anio in anios
        ]
        total_reciente = resultados[-1][1].total
        inicio = next(
            (
                (anio, resultado.total)
                for anio, resultado in resultados
                if 100 * resultado.total >= UMBRAL_INICIO_SERIE_PCT * total_reciente
            ),
            None,
        )
        if inicio is None:
            continue
        anio_inicio, total_inicio = inicio
        seleccion = [(anio, resultado) for anio, resultado in resultados if anio >= anio_inicio]
        if len(seleccion) < 5:
            continue
        metadatos = InicioSerie(
            anio=anio_inicio,
            total=total_inicio,
            total_reciente=total_reciente,
            umbral_pct=UMBRAL_INICIO_SERIE_PCT,
        )
        mejor = min(resultado.puesto for _, resultado in seleccion)
        peor = max(resultado.puesto for _, resultado in seleccion)
        total_maximo = max(resultado.total for _, resultado in seleccion)
        for anio, resultado in seleccion:
            desde, hasta = _franja(mejor, peor, total_maximo, resultado.puesto)
            hasta = min(hasta, resultado.total)
            puntos.append(
                PuntoSerie(
                    anio=anio,
                    universo=universo,
                    puesto=resultado.puesto,
                    total=resultado.total,
                    porcentaje_por_detras=resultado.porcentaje_por_detras,
                    escalera=_escalera(resultado.paises, desde, hasta),
                    inicio=metadatos,
                    franja_desde=desde,
                    franja_hasta=hasta,
                )
            )
    return puntos
