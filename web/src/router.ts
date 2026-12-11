import { type Locale, esLocale } from "./i18n";

const BASE = import.meta.env.BASE_URL.replace(/\/+$/, "");

export type Ruta =
  | { tipo: "inicio"; locale: Locale }
  | { tipo: "indicador"; locale: Locale; id: string }
  | { tipo: "metodologia"; locale: Locale }
  | { tipo: "desconocida"; locale: Locale };

/** Convierte el pathname en una ruta conocida. */
export function parsearRuta(pathname: string): Ruta {
  const relativo = BASE && pathname.startsWith(`${BASE}/`) ? pathname.slice(BASE.length) : pathname;
  const partes = relativo.split("/").filter(Boolean);
  const primero = partes[0];
  const locale: Locale = esLocale(primero) ? primero : "es";
  const resto = esLocale(primero) ? partes.slice(1) : partes;

  if (resto.length === 0) {
    return { tipo: "inicio", locale };
  }
  if (resto[0] === "metodologia" && resto.length === 1) {
    return { tipo: "metodologia", locale };
  }
  if (resto[0] === "indicador" && resto.length === 2 && resto[1]) {
    return { tipo: "indicador", locale, id: resto[1] };
  }
  return { tipo: "desconocida", locale };
}

/** URL absoluta (desde la raíz del sitio) de una ruta. */
export function urlRuta(ruta: Ruta): string {
  const prefijo = `${BASE}/${ruta.locale}`;
  switch (ruta.tipo) {
    case "inicio":
      return `${prefijo}/`;
    case "metodologia":
      return `${prefijo}/metodologia/`;
    case "indicador":
      return `${prefijo}/indicador/${encodeURIComponent(ruta.id)}/`;
    case "desconocida":
      return `${prefijo}/`;
  }
}

/** Misma ruta en el otro idioma, conservando la query. */
export function rutaEnIdioma(ruta: Ruta, locale: Locale): string {
  const equivalente: Ruta = { ...ruta, locale };
  return `${urlRuta(equivalente)}${window.location.search}`;
}

export function esRutaInterna(url: URL): boolean {
  const base = BASE === "" ? "/" : `${BASE}/`;
  return url.origin === window.location.origin && url.pathname.startsWith(base);
}

export function navegar(href: string, alCambiar: () => void): void {
  const url = new URL(href, window.location.href);
  if (!esRutaInterna(url)) {
    window.location.assign(url.href);
    return;
  }
  window.history.pushState({}, "", `${url.pathname}${url.search}${url.hash}`);
  alCambiar();
}

/** Arranca el router: enlaces internos, atrás/adelante y ruta inicial. */
export function iniciarRouter(alCambiar: () => void): void {
  document.addEventListener("click", (evento) => {
    if (
      evento.defaultPrevented ||
      evento.button !== 0 ||
      evento.metaKey ||
      evento.ctrlKey ||
      evento.shiftKey ||
      evento.altKey
    ) {
      return;
    }
    const destino = (evento.target as Element | null)?.closest("a");
    if (!destino || destino.target === "_blank" || destino.hasAttribute("download")) {
      return;
    }
    const url = new URL(destino.href, window.location.href);
    if (!esRutaInterna(url)) {
      return;
    }
    evento.preventDefault();
    navegar(url.href, alCambiar);
  });

  window.addEventListener("popstate", alCambiar);

  // `/` y las rutas sin idioma se normalizan a `/es/...`.
  const ruta = parsearRuta(window.location.pathname);
  if (
    !window.location.pathname.startsWith(`${BASE}/es/`) &&
    !window.location.pathname.startsWith(`${BASE}/eu/`)
  ) {
    window.history.replaceState({}, "", `${urlRuta(ruta)}${window.location.search}`);
  }
  alCambiar();
}
