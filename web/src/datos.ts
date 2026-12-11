import nombresJson from "./datos/nombres-paises.json";
import { type Locale } from "./i18n";

export type Sentido = "mas_es_mejor" | "menos_es_mejor" | "neutral";

export const UNIVERSOS = ["mundo", "ue27", "ocde"] as const;
export type UniversoId = (typeof UNIVERSOS)[number];

export function esUniverso(valor: string | null | undefined): valor is UniversoId {
  return valor === "mundo" || valor === "ue27" || valor === "ocde";
}

export function esIso3(valor: string | null | undefined): valor is string {
  return typeof valor === "string" && /^[A-Z]{3}$/.test(valor) && valor !== "ES21";
}

export interface Texto {
  es: string;
  eu: string;
}

export interface Vecino {
  iso3: string;
  valor: number;
}

export interface Pais {
  iso3: string;
  valor: number;
  anio: number;
  anio_sustituto: boolean;
  es_euskadi: boolean;
  poblacion: number | null;
  puesto: number;
  posicion_pct: number;
}

export interface Parecido {
  iso3: string;
  valor: number;
  anio: number;
  anio_sustituto: boolean;
}

export interface Escalon {
  iso3: string;
  puesto: number;
  valor: number;
  es_euskadi: boolean;
}

export interface InicioSerie {
  anio: number;
  total: number;
  total_reciente: number;
  umbral_pct: number;
}

export interface Faltante {
  iso3: string;
  motivo: "sin_datos" | "sin_anio";
}

export interface Universo {
  anio: number;
  total: number;
  puesto: number;
  anterior: Vecino | null;
  siguiente: Vecino | null;
  empatados: Vecino[];
  paises: Pais[];
  faltantes: Faltante[];
  porcentaje_por_detras: number;
  posicion_pct: number;
  posicion_espana_pct: number | null;
  parecido: Parecido | null;
}

export interface VariantesUniverso {
  completo: Universo;
  tamano_parecido: Universo;
}

export interface PuntoSerie {
  anio: number;
  universo: string;
  puesto: number;
  total: number;
  porcentaje_por_detras: number;
  franja_desde: number;
  franja_hasta: number;
  escalera: Escalon[];
}

export interface Euskadi {
  anio: number;
  valor: number;
  valor_original: number;
  unidad_original: Texto;
  fuente: string;
}

export interface ControlCoherencia {
  anio: number | null;
  espana_fuente_regional: number | null;
  espana_fuente_mundial: number | null;
  diferencia_pct: number | null;
  estado: "ok" | "aviso" | "bloqueo" | "no_aplica";
  bloquea: boolean;
  detalle: string | null;
}

export interface Fuente {
  nombre: string;
  url: string;
  consultado: string;
}

export interface Contraste {
  fuente: string;
  anio: number;
  valor: number;
  puesto: number | null;
  publicado: string | null;
  consultado: string | null;
  url: string;
  nota: Texto;
}

export interface Tema {
  id: string;
  nombre: Texto;
}

export interface Indicador {
  id: string;
  tema: Tema | null;
  icono: string | null;
  nombre: Texto;
  unidad: Texto;
  unidad_frase: Texto;
  nombre_valor: Texto;
  sentido: Sentido;
  decimales: number;
  metodo_ajuste: "ninguno" | "ratio" | "diferencia";
  actualizado: string;
  euskadi: Euskadi;
  control_coherencia: ControlCoherencia;
  universos: Record<string, VariantesUniverso>;
  serie_puesto: {
    completo: PuntoSerie[];
    tamano_parecido: PuntoSerie[];
    inicio: {
      completo: Record<string, InicioSerie>;
      tamano_parecido: Record<string, InicioSerie>;
    };
  };
  advertencias: Texto[];
  contrastes: Contraste[];
  fuentes: Fuente[];
}

export interface ManifestIndicador {
  id: string;
  nombre: Texto;
  unidad: Texto;
  sentido: Sentido;
  decimales: number;
  universos: string[];
  archivo: string;
  csv: string;
}

export interface Manifest {
  version_metodo: string;
  actualizado: string;
  resumen: string;
  paises: string;
  indicadores: ManifestIndicador[];
}

export interface ResumenUniverso {
  anio: number;
  anio_paises: number | null;
  sustitutos_paises: number;
  valor: number;
  puesto: number;
  total: number;
  espana: { valor: number; puesto: number } | null;
  anterior: Vecino | null;
  siguiente: Vecino | null;
  empatados: Vecino[];
  porcentaje_por_detras: number;
  posicion_pct: number;
  posicion_espana_pct: number | null;
}

export interface ResumenIndicador {
  id: string;
  tema: Tema | null;
  icono: string | null;
  nombre: Texto;
  unidad: Texto;
  unidad_original: Texto;
  sentido: Sentido;
  decimales: number;
  metodo_ajuste: "ninguno" | "ratio" | "diferencia";
  valor_original: number;
  universos: Record<string, { completo: ResumenUniverso; tamano_parecido: ResumenUniverso }>;
}

export interface Resumen {
  version_metodo: string;
  actualizado: string;
  indicadores: ResumenIndicador[];
}

export interface DatoComparacion {
  valor: number;
  puesto: number;
  posicion_pct: number;
  anio: number;
  anio_sustituto: boolean;
}

/** Indicador → universo → variante → dato del país elegido. */
export type Comparacion = Record<string, Record<string, Record<string, DatoComparacion | null>>>;

export interface PaisFuente {
  nombre: string;
  iso2: string;
}

export type Paises = Record<string, PaisFuente>;

export interface NombresPaises {
  _meta: Record<string, string>;
  paises: Record<string, { es: string; eu: string; _revisar?: boolean; _manual?: boolean }>;
}

const BASE = import.meta.env.BASE_URL.replace(/\/+$/, "");
const RAIZ = `${BASE}/data`;
const cache = new Map<string, Promise<unknown>>();

const NOMBRES = nombresJson as NombresPaises;

function cargarJson<T>(ruta: string): Promise<T> {
  const existente = cache.get(ruta) as Promise<T> | undefined;
  if (existente) return existente;
  const promesa = fetch(`${RAIZ}/${ruta}`).then(async (respuesta) => {
    if (!respuesta.ok) {
      throw new Error(`No se pudo cargar ${ruta} (HTTP ${respuesta.status})`);
    }
    return (await respuesta.json()) as T;
  });
  cache.set(ruta, promesa);
  return promesa;
}

export function urlDato(ruta: string): string {
  return `${RAIZ}/${ruta}`;
}

export function cargarManifest(): Promise<Manifest> {
  return cargarJson<Manifest>("manifest.json");
}

export function cargarResumen(): Promise<Resumen> {
  return cargarJson<Resumen>("resumen.json");
}

export function cargarPaises(): Promise<Paises> {
  return cargarJson<Paises>("paises.json");
}

export function cargarIndicador(id: string): Promise<Indicador> {
  return cargarJson<Indicador>(`indicadores/${encodeURIComponent(id)}.json`);
}

export function cargarNombres(): NombresPaises {
  return NOMBRES;
}

const cacheComparacion = new Map<string, Promise<Comparacion>>();

/** Valores de un país en todos los indicadores, cargados bajo demanda. */
export function cargarComparacion(iso3: string): Promise<Comparacion> {
  const existente = cacheComparacion.get(iso3);
  if (existente) return existente;
  const promesa = (async () => {
    const manifest = await cargarManifest();
    const indicadores = await Promise.all(
      manifest.indicadores.map((entrada) => cargarIndicador(entrada.id)),
    );
    const salida: Comparacion = {};
    for (const indicador of indicadores) {
      const universos: Record<string, Record<string, DatoComparacion | null>> = {};
      for (const [universo, variantes] of Object.entries(indicador.universos)) {
        const variantesSalida: Record<string, DatoComparacion | null> = {};
        for (const variante of ["completo", "tamano_parecido"] as const) {
          const pais = variantes[variante].paises.find((elemento) => elemento.iso3 === iso3);
          variantesSalida[variante] = pais
            ? {
                valor: pais.valor,
                puesto: pais.puesto,
                posicion_pct: pais.posicion_pct,
                anio: pais.anio,
                anio_sustituto: pais.anio_sustituto,
              }
            : null;
        }
        universos[universo] = variantesSalida;
      }
      salida[indicador.id] = universos;
    }
    return salida;
  })();
  cacheComparacion.set(iso3, promesa);
  return promesa;
}

export function nombrePais(iso3: string, locale: Locale, paises: Paises | undefined): string {
  if (iso3 === "ES21") return "Euskadi";
  const nombre = NOMBRES.paises[iso3];
  if (nombre) return nombre[locale];
  return paises?.[iso3]?.nombre ?? iso3;
}

export function formatearValor(valor: number, decimales: number, locale: Locale): string {
  return new Intl.NumberFormat(locale, {
    minimumFractionDigits: decimales,
    maximumFractionDigits: decimales,
  }).format(valor);
}
