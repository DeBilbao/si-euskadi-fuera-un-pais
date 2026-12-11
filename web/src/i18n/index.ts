import es from "./es.json";
import eu from "./eu.json";

export const locales = ["es", "eu"] as const;
export type Locale = (typeof locales)[number];

type IgualEstructura<T> = T extends string
  ? string
  : T extends boolean
    ? boolean
    : T extends readonly (infer U)[]
      ? IgualEstructura<U>[]
      : { [K in keyof T]: IgualEstructura<T[K]> };

export type Textos = IgualEstructura<typeof es>;

const diccionarios: Record<Locale, Textos> = { es, eu };

export function textos(locale: Locale): Textos {
  return diccionarios[locale];
}

export function esLocale(valor: string | null | undefined): valor is Locale {
  return valor === "es" || valor === "eu";
}

/** Sustituye `{clave}` por el valor correspondiente. */
export function formatear(plantilla: string, valores: Record<string, string | number>): string {
  return plantilla.replace(/\{(\w+)\}/g, (_coincidencia, clave: string) =>
    String(valores[clave] ?? `{${clave}}`),
  );
}
