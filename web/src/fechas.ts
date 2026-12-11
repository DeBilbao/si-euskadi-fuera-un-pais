import type { Locale } from "./i18n";

const MESES_EU = [
  "urtarrilaren",
  "otsailaren",
  "martxoaren",
  "apirilaren",
  "maiatzaren",
  "ekainaren",
  "uztailaren",
  "abuztuaren",
  "irailaren",
  "urriaren",
  "azaroaren",
  "abenduaren",
];

/**
 * Sufijo del año en euskera.
 *
 * `-ko` en los años terminados en 11, 31, 51, 71 o 91 («hamaika») y en el
 * resto de terminaciones que no sean 1/5 ni 10/30/50/70/90.
 * `-eko` en 1/5 (salvo las terminaciones anteriores) y en 10/30/50/70/90.
 */
export function sufijoAnioEuskera(anio: number): "eko" | "ko" {
  const dosUltimas = anio % 100;
  const ultima = anio % 10;
  if ([11, 31, 51, 71, 91].includes(dosUltimas)) {
    return "ko";
  }
  return ultima === 1 || ultima === 5 || [10, 30, 50, 70, 90].includes(dosUltimas) ? "eko" : "ko";
}

export function formatearFechaEuskera(iso: string): string {
  const [anio, mes, dia] = iso.split("-").map(Number);
  const nombreMes = MESES_EU[(mes ?? 1) - 1] ?? "";
  return `${anio}${sufijoAnioEuskera(anio ?? 0)} ${nombreMes} ${dia}`;
}

export function formatearFecha(iso: string, locale: Locale): string {
  if (locale === "eu") {
    return formatearFechaEuskera(iso);
  }
  return new Intl.DateTimeFormat("es", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(`${iso}T00:00:00Z`));
}
