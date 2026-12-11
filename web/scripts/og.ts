import { readFileSync } from "node:fs";
import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

import sharp from "sharp";

type Locale = "es" | "eu";
type TipoImagen = "inicio" | "metodologia" | "indicador";

const ANCHO = 1200;
const ALTO = 630;
const VERDE = "#0E5A3A";
const GRIS = "#4A5A52";
const PISTA = "#DCE7E1";

const raizWeb = fileURLToPath(new URL("..", import.meta.url));
const raizDatos = path.resolve(raizWeb, "..", "data", "public");

interface TextosOg {
  comun: { titulo: string; subtitulo: string };
  inicio: { universos: Record<string, string> };
  metodologia: { titulo: string; descripcion: string };
  og: {
    puesto: string;
    valor: string;
    anioUniverso: string;
    sinDatos: string;
  };
}

interface IndicadorOg {
  id: string;
  nombre: Record<Locale, string>;
  unidad: Record<Locale, string>;
  decimales: number;
  euskadi: { anio: number; valor: number };
  universos: Record<string, { completo: { puesto: number; total: number } }>;
}

interface Contenido {
  archivo: string;
  titulo: string;
  subtitulo?: string;
  puesto?: string;
  valor?: string;
  detalle?: string;
}

function leerJson<T>(ruta: string): T {
  return JSON.parse(readFileSync(ruta, "utf8")) as T;
}

function formatear(plantilla: string, valores: Record<string, string>): string {
  return plantilla.replace(/\{(\w+)\}/g, (_coincidencia, clave: string) => valores[clave] ?? "");
}

function escapar(texto: string): string {
  return texto
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function partir(texto: string, maximo: number): string[] {
  const palabras = texto.split(/\s+/).filter(Boolean);
  const lineas: string[] = [];
  let actual = "";
  for (const palabra of palabras) {
    const candidata = actual ? `${actual} ${palabra}` : palabra;
    if (actual && candidata.length > maximo) {
      lineas.push(actual);
      actual = palabra;
    } else {
      actual = candidata;
    }
  }
  if (actual) lineas.push(actual);
  return lineas;
}

function lineasSvg(
  lineas: string[],
  x: number,
  y: number,
  salto: number,
  atributos: string,
): string {
  return lineas
    .map(
      (linea, indice) =>
        `<text x="${x}" y="${y + indice * salto}" ${atributos}>${escapar(linea)}</text>`,
    )
    .join("\n    ");
}

export function rutaImagenOg(tipo: TipoImagen, locale: Locale, id?: string): string {
  if (tipo === "indicador") {
    return `og/indicador-${encodeURIComponent(id ?? "")}-${locale}.png`;
  }
  return `og/${tipo}-${locale}.png`;
}

function universoPrincipal(indicador: IndicadorOg): string | null {
  if (indicador.universos.mundo?.completo) return "mundo";
  return (
    Object.keys(indicador.universos).find((universo) => indicador.universos[universo]?.completo) ??
    null
  );
}

function contenidoIndicador(indicador: IndicadorOg, textos: TextosOg, locale: Locale): Contenido {
  const universo = universoPrincipal(indicador);
  const datos = universo ? indicador.universos[universo]?.completo : undefined;
  const valor = new Intl.NumberFormat(locale, {
    minimumFractionDigits: indicador.decimales,
    maximumFractionDigits: indicador.decimales,
  }).format(indicador.euskadi.valor);
  const unidad = indicador.unidad[locale];
  return {
    archivo: rutaImagenOg("indicador", locale, indicador.id),
    titulo: indicador.nombre[locale],
    puesto: datos
      ? formatear(textos.og.puesto, {
          puesto: String(datos.puesto),
          total: String(datos.total),
        })
      : undefined,
    valor: formatear(textos.og.valor, { valor, unidad }),
    detalle:
      datos && universo
        ? formatear(textos.og.anioUniverso, {
            anio: String(indicador.euskadi.anio),
            universo: textos.inicio.universos[universo] ?? universo,
          })
        : undefined,
  };
}

function plantilla(contenido: Contenido, textos: TextosOg): string {
  const titulo = partir(contenido.titulo, 24);
  const tituloLargo = titulo.length > 3;
  const tieneCifras = Boolean(contenido.puesto);
  const tamTitulo = tituloLargo ? 40 : 56;
  const saltoTitulo = tituloLargo ? 44 : 62;
  const yTitulo = tituloLargo ? 272 : tieneCifras ? 286 : 316;
  const subtitulo = contenido.subtitulo ? partir(contenido.subtitulo, 46) : [];
  const valor = contenido.valor ? partir(contenido.valor, 34) : [];

  const bloqueTitulo = lineasSvg(
    titulo,
    72,
    yTitulo,
    saltoTitulo,
    `font-size="${tamTitulo}" font-weight="700" fill="${VERDE}"`,
  );
  const bloqueSubtitulo = lineasSvg(
    subtitulo,
    72,
    yTitulo + titulo.length * saltoTitulo + (tituloLargo ? 8 : 18),
    38,
    `font-size="27" fill="${GRIS}"`,
  );
  const bloqueCifras = tieneCifras
    ? `
    <text x="72" y="482" font-size="72" font-weight="700" fill="${VERDE}">${escapar(
      contenido.puesto ?? "",
    )}</text>
    ${lineasSvg(valor, 72, 540, 38, `font-size="31" fill="${GRIS}"`)}
    ${
      contenido.detalle
        ? `<text x="72" y="586" font-size="23" fill="${GRIS}">${escapar(contenido.detalle)}</text>`
        : ""
    }`
    : "";

  return `<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="${ANCHO}" height="${ALTO}" viewBox="0 0 ${ANCHO} ${ALTO}">
  <rect width="${ANCHO}" height="${ALTO}" fill="#FFFFFF" />
  <text x="300" y="100" font-family="DejaVu Sans, Arial, Helvetica, sans-serif" font-size="31" font-weight="700" fill="${VERDE}">${escapar(
    textos.comun.titulo,
  )}</text>
  <text x="300" y="136" font-family="DejaVu Sans, Arial, Helvetica, sans-serif" font-size="18" fill="${GRIS}">${escapar(
    textos.comun.subtitulo,
  )}</text>
  <line x1="72" y1="218" x2="1128" y2="218" stroke="${PISTA}" stroke-width="2" />
  <g font-family="DejaVu Sans, Arial, Helvetica, sans-serif">
    ${bloqueTitulo}
    ${bloqueSubtitulo}
    ${bloqueCifras}
  </g>
</svg>`;
}

async function escribirImagen(
  destino: string,
  contenido: Contenido,
  textos: TextosOg,
  logo: Buffer,
  skyline: Buffer,
): Promise<void> {
  const logoPng = await sharp(logo)
    .resize({ width: 198, height: 66, fit: "contain" })
    .png()
    .toBuffer();
  const skylinePng = await sharp(skyline).resize({ width: 520 }).png().toBuffer();
  const fondo = await sharp(Buffer.from(plantilla(contenido, textos)))
    .png()
    .toBuffer();
  const imagen = await sharp(fondo)
    .composite([
      { input: logoPng, left: 72, top: 56 },
      { input: skylinePng, left: 640, top: 430 },
    ])
    .png()
    .toBuffer();
  await fs.mkdir(path.dirname(destino), { recursive: true });
  await fs.writeFile(destino, imagen);
}

export async function generarImagenesOg(dist: string): Promise<void> {
  const logo = await fs.readFile(path.join(raizWeb, "src", "marca", "logo-marca.svg"));
  const skyline = await fs.readFile(path.join(raizWeb, "src", "marca", "skyline-capitales.svg"));
  const textos = {
    es: leerJson<TextosOg>(path.join(raizWeb, "src", "i18n", "es.json")),
    eu: leerJson<TextosOg>(path.join(raizWeb, "src", "i18n", "eu.json")),
  };
  const manifest = leerJson<{ indicadores: Array<{ id: string }> }>(
    path.join(raizDatos, "manifest.json"),
  );

  for (const locale of ["es", "eu"] as const) {
    const t = textos[locale];
    await escribirImagen(
      path.join(dist, rutaImagenOg("inicio", locale)),
      {
        archivo: rutaImagenOg("inicio", locale),
        titulo: t.og.sinDatos,
        subtitulo: t.comun.subtitulo,
      },
      t,
      logo,
      skyline,
    );
    await escribirImagen(
      path.join(dist, rutaImagenOg("metodologia", locale)),
      {
        archivo: rutaImagenOg("metodologia", locale),
        titulo: t.metodologia.titulo,
        subtitulo: t.metodologia.descripcion,
      },
      t,
      logo,
      skyline,
    );
    for (const entrada of manifest.indicadores) {
      const indicador = leerJson<IndicadorOg>(
        path.join(raizDatos, "indicadores", `${entrada.id}.json`),
      );
      await escribirImagen(
        path.join(dist, rutaImagenOg("indicador", locale, indicador.id)),
        contenidoIndicador(indicador, t, locale),
        t,
        logo,
        skyline,
      );
    }
  }
}
