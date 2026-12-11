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

/** Sufijo del año en euskera: `-eko` en 1/5 y en 10/30/50/70/90; `-ko` en el resto. */
export function sufijoAnioEuskera(anio: number): "eko" | "ko" {
  const ultima = anio % 10;
  const dosUltimas = anio % 100;
  return ultima === 1 ||
    ultima === 5 ||
    dosUltimas === 10 ||
    dosUltimas === 30 ||
    dosUltimas === 50 ||
    dosUltimas === 70 ||
    dosUltimas === 90
    ? "eko"
    : "ko";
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
