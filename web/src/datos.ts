import nombresJson from "./datos/nombres-paises.json";
import { type Locale } from "./i18n";

export type Sentido = "mas_es_mejor" | "menos_es_mejor" | "neutral";

export const UNIVERSOS = ["mundo", "ue27", "ocde"] as const;
export type UniversoId = (typeof UNIVERSOS)[number];

export function esUniverso(valor: string | null | undefined): valor is UniversoId {
  return valor === "mundo" || valor === "ue27" || valor === "ocde";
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

export interface Indicador {
  id: string;
  nombre: Texto;
  unidad: Texto;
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
  anterior: Vecino | null;
  siguiente: Vecino | null;
  empatados: Vecino[];
}

export interface ResumenIndicador {
  id: string;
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

export function formatearFecha(iso: string, locale: Locale): string {
  return new Intl.DateTimeFormat(locale, {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(`${iso}T00:00:00Z`));
}
