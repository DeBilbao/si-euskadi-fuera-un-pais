import type { Paises } from "./datos";
import { escapar } from "./html";

const BASE = import.meta.env.BASE_URL.replace(/\/+$/, "");

/** Códigos sin bandera SVG libre: se usa un cuadrado neutro, nunca una inventada. */
const SIN_BANDERA = new Set(["JG"]);

export function urlBandera(iso3: string, paises: Paises | undefined): string | null {
  if (iso3 === "ES21") return `${BASE}/banderas/euskadi.svg`;
  const iso2 = paises?.[iso3]?.iso2;
  if (!iso2 || SIN_BANDERA.has(iso2.toUpperCase())) return null;
  return `${BASE}/banderas/${encodeURIComponent(iso2.toLowerCase())}.svg`;
}

/** Bandera decorativa: el nombre del país siempre va al lado. */
export function bandera(iso3: string, paises: Paises | undefined): string {
  const url = urlBandera(iso3, paises);
  if (!url) {
    return `<span class="bandera bandera--vacia" aria-hidden="true"></span>`;
  }
  return `<img class="bandera" src="${escapar(url)}" alt="" width="20" height="15" loading="lazy" decoding="async">`;
}
