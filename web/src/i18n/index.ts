import es from "./es.json";
import eu from "./eu.json";

export const locales = ["es", "eu"] as const;
export type Locale = (typeof locales)[number];

export interface Textos {
  titulo: string;
  subtitulo: string;
  hola: string;
  estado: string;
  idioma: string;
  idiomas: Record<Locale, string>;
}

const diccionarios: Record<Locale, Textos> = { es, eu };

/** Deduce el idioma de la ruta: `/eu/...` en euskera, todo lo demás en castellano. */
export function localeDeRuta(pathname: string): Locale {
  const primero = pathname.split("/").filter(Boolean)[0];
  return primero === "eu" ? "eu" : "es";
}

export function textos(locale: Locale): Textos {
  return diccionarios[locale];
}

/** Ruta equivalente en el otro idioma, conservando el resto de la ruta. */
export function rutaEnIdioma(pathname: string, locale: Locale): string {
  const partes = pathname.split("/").filter(Boolean);
  const resto = partes[0] === "es" || partes[0] === "eu" ? partes.slice(1) : partes;
  return `/${[locale, ...resto].join("/")}/`.replace(/\/+$/, "/");
}
