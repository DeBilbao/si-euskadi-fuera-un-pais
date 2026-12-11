import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import type { Plugin } from "vite";

import { NOINDEX, SITIO } from "../src/config-publicacion";
import { generarImagenesOg, rutaImagenOg } from "./og";

type Locale = "es" | "eu";

interface Manifest {
  indicadores: Array<{
    id: string;
    nombre: Record<Locale, string>;
  }>;
}

interface Textos {
  comun: { titulo: string; subtitulo: string };
  inicio: { descripcion: string };
  metodologia: { titulo: string; descripcion: string };
  indicador: { metaDescripcion: string };
}

const raizWeb = fileURLToPath(new URL("..", import.meta.url));
const raizDatos = path.resolve(raizWeb, "..", "data", "public");

function leerJson<T>(ruta: string): T {
  return JSON.parse(fs.readFileSync(ruta, "utf8")) as T;
}

function escapar(valor: string): string {
  return valor
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function formatear(plantilla: string, valores: Record<string, string>): string {
  return plantilla.replace(/\{(\w+)\}/g, (_coincidencia, clave: string) => valores[clave] ?? "");
}

const META_ROBOTS = '<meta name="robots" content="noindex" />';

function conNoindex(html: string): string {
  if (!NOINDEX || html.includes('name="robots"')) return html;
  return html.replace("</head>", `    ${META_ROBOTS}\n  </head>`);
}

function robotsTxt(): string {
  // Se permite el rastreo para que los buscadores puedan leer el meta noindex
  // y las redes sociales no bloqueen las vistas previas.
  return "User-agent: *\nAllow: /\n";
}

function rutaRelativa(
  locale: Locale,
  tipo: "inicio" | "metodologia" | "indicador",
  id?: string,
): string {
  if (tipo === "inicio") return `${locale}/`;
  if (tipo === "metodologia") return `${locale}/metodologia/`;
  return `${locale}/indicador/${encodeURIComponent(id ?? "")}/`;
}

function transformar(
  plantilla: string,
  locale: Locale,
  titulo: string,
  descripcion: string,
  tipo: "website" | "article",
  sitio: string,
  ruta: string,
  imagen: string,
): string {
  const conLang = plantilla.replace(/<html lang="[^"]*">/, `<html lang="${locale}">`);
  const conTitulo = conLang.replace(/<title>.*?<\/title>/s, `<title>${escapar(titulo)}</title>`);
  const conDescripcion = conTitulo.replace(
    /<meta\s+name="description"\s+content="[^"]*"\s*\/>/s,
    `<meta name="description" content="${escapar(descripcion)}" />`,
  );
  const absoluta = `${SITIO}${ruta}`;
  const imagenAbsoluta = `${SITIO}${imagen}`;
  const metas = [
    `<meta property="og:title" content="${escapar(titulo)}" />`,
    `<meta property="og:description" content="${escapar(descripcion)}" />`,
    `<meta property="og:type" content="${tipo}" />`,
    `<meta property="og:locale" content="${locale === "eu" ? "eu_ES" : "es_ES"}" />`,
    `<meta property="og:site_name" content="${escapar(sitio)}" />`,
    `<meta property="og:url" content="${escapar(absoluta)}" />`,
    `<meta property="og:image" content="${escapar(imagenAbsoluta)}" />`,
    `<meta property="og:image:width" content="1200" />`,
    `<meta property="og:image:height" content="630" />`,
    `<meta property="og:image:alt" content="${escapar(titulo)}" />`,
    `<link rel="canonical" href="${escapar(absoluta)}" />`,
  ].join("\n    ");
  return conNoindex(conDescripcion.replace("</head>", `    ${metas}\n  </head>`));
}

export function rutasHtml(): Plugin {
  let outDir = "dist";
  let base = "/";

  return {
    name: "rutas-html",
    apply: "build",
    configResolved(config) {
      outDir = config.build.outDir;
      base = config.base.endsWith("/") ? config.base : `${config.base}/`;
    },
    transformIndexHtml(html) {
      return conNoindex(html);
    },
    async closeBundle() {
      const dist = path.resolve(raizWeb, outDir);
      await generarImagenesOg(dist);
      const plantilla = fs.readFileSync(path.join(dist, "index.html"), "utf8");
      const manifest = leerJson<Manifest>(path.join(raizDatos, "manifest.json"));
      const textos = {
        es: leerJson<Textos>(path.join(raizWeb, "src", "i18n", "es.json")),
        eu: leerJson<Textos>(path.join(raizWeb, "src", "i18n", "eu.json")),
      };

      const paginas: Array<{
        locale: Locale;
        ruta: string;
        titulo: string;
        descripcion: string;
        tipo: "website" | "article";
        imagen: string;
      }> = [];

      for (const locale of ["es", "eu"] as const) {
        const t = textos[locale];
        paginas.push({
          locale,
          ruta: rutaRelativa(locale, "inicio"),
          titulo: t.comun.titulo,
          descripcion: t.inicio.descripcion,
          tipo: "website",
          imagen: rutaImagenOg("inicio", locale),
        });
        paginas.push({
          locale,
          ruta: rutaRelativa(locale, "metodologia"),
          titulo: `${t.metodologia.titulo} · ${t.comun.titulo}`,
          descripcion: t.metodologia.descripcion,
          tipo: "website",
          imagen: rutaImagenOg("metodologia", locale),
        });
        for (const indicador of manifest.indicadores) {
          paginas.push({
            locale,
            ruta: rutaRelativa(locale, "indicador", indicador.id),
            titulo: `${indicador.nombre[locale]} · ${t.comun.titulo}`,
            descripcion: formatear(t.indicador.metaDescripcion, {
              nombre: indicador.nombre[locale],
            }),
            tipo: "article",
            imagen: rutaImagenOg("indicador", locale, indicador.id),
          });
        }
      }

      for (const pagina of paginas) {
        const html = transformar(
          plantilla,
          pagina.locale,
          pagina.titulo,
          pagina.descripcion,
          pagina.tipo,
          textos[pagina.locale].comun.titulo,
          pagina.ruta,
          pagina.imagen,
        ).replace(
          "</head>",
          `    <link rel="alternate" hreflang="es" href="${base}es/${pagina.ruta.slice(3)}" />\n` +
            `    <link rel="alternate" hreflang="eu" href="${base}eu/${pagina.ruta.slice(3)}" />\n  </head>`,
        );
        const destino = path.join(dist, pagina.ruta, "index.html");
        fs.mkdirSync(path.dirname(destino), { recursive: true });
        fs.writeFileSync(destino, html);
      }
      fs.writeFileSync(path.join(dist, "robots.txt"), robotsTxt());
    },
  };
}
