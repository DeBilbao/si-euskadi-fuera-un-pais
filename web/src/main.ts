import "./styles.css";
import { cargarIndicador, cargarManifest } from "./datos";
import { formatear, type Locale, locales, textos } from "./i18n";
import { iniciarRouter, parsearRuta, rutaEnIdioma, type Ruta, urlRuta } from "./router";

const app = document.querySelector<HTMLDivElement>("#app");
if (!app) {
  throw new Error("Falta el contenedor #app en index.html");
}
const raiz = app;

function escapar(valor: string): string {
  return valor
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function ponerMeta(nombre: string, contenido: string, propiedad = false): void {
  const atributo = propiedad ? "property" : "name";
  let etiqueta = document.head.querySelector<HTMLMetaElement>(`meta[${atributo}="${nombre}"]`);
  if (!etiqueta) {
    etiqueta = document.createElement("meta");
    etiqueta.setAttribute(atributo, nombre);
    document.head.append(etiqueta);
  }
  etiqueta.content = contenido;
}

function actualizarMeta(
  locale: Locale,
  titulo: string,
  descripcion: string,
  tipo: "website" | "article",
): void {
  document.documentElement.lang = locale;
  document.title = titulo;
  ponerMeta("description", descripcion);
  ponerMeta("og:title", titulo, true);
  ponerMeta("og:description", descripcion, true);
  ponerMeta("og:type", tipo, true);
  ponerMeta("og:locale", locale === "eu" ? "eu_ES" : "es_ES", true);
  ponerMeta("og:site_name", textos(locale).comun.titulo, true);
}

function cabecera(ruta: Ruta): string {
  const t = textos(ruta.locale);
  const enlacesIdioma = locales
    .map((otro) => {
      const activo = otro === ruta.locale;
      return `<a href="${escapar(rutaEnIdioma(ruta, otro))}" hreflang="${otro}" lang="${otro}"${
        activo ? ' aria-current="page"' : ""
      }>${escapar(t.comun.idiomas[otro])}</a>`;
    })
    .join("");

  const inicio = ruta.tipo === "inicio" ? ' aria-current="page"' : "";
  const metodologia = ruta.tipo === "metodologia" ? ' aria-current="page"' : "";

  return `
    <header class="cabecera">
      <a class="marca" href="${escapar(urlRuta({ tipo: "inicio", locale: ruta.locale }))}">${escapar(t.comun.titulo)}</a>
      <nav class="navegacion" aria-label="${escapar(t.comun.navegacion)}">
        <a href="${escapar(urlRuta({ tipo: "inicio", locale: ruta.locale }))}"${inicio}>${escapar(t.comun.inicio)}</a>
        <a href="${escapar(urlRuta({ tipo: "metodologia", locale: ruta.locale }))}"${metodologia}>${escapar(t.comun.metodologia)}</a>
      </nav>
      <nav class="idiomas" aria-label="${escapar(t.comun.idioma)}">${enlacesIdioma}</nav>
    </header>
  `;
}

interface Pagina {
  html: string;
  titulo: string;
  descripcion: string;
  tipo: "website" | "article";
}

async function contenido(ruta: Ruta): Promise<Pagina> {
  const t = textos(ruta.locale);
  if (ruta.tipo === "inicio") {
    const manifest = await cargarManifest();
    const lista = manifest.indicadores
      .map(
        (indicador) =>
          `<li><a href="${escapar(urlRuta({ tipo: "indicador", locale: ruta.locale, id: indicador.id }))}">${escapar(indicador.nombre[ruta.locale])}</a></li>`,
      )
      .join("");
    return {
      titulo: t.comun.titulo,
      descripcion: t.inicio.descripcion,
      tipo: "website",
      html: `
        <h1>${escapar(t.inicio.titular)}</h1>
        <p class="subtitulo">${escapar(t.inicio.descripcion)}</p>
        <ul class="lista-indicadores">${lista}</ul>
      `,
    };
  }
  if (ruta.tipo === "indicador") {
    try {
      const indicador = await cargarIndicador(ruta.id);
      const nombre = indicador.nombre[ruta.locale];
      return {
        titulo: `${nombre} · ${t.comun.titulo}`,
        descripcion: formatear(t.indicador.metaDescripcion, { nombre }),
        tipo: "article",
        html: `
          <p><a href="${escapar(urlRuta({ tipo: "inicio", locale: ruta.locale }))}">← ${escapar(t.indicador.volver)}</a></p>
          <h1>${escapar(nombre)}</h1>
          <p class="subtitulo">${escapar(indicador.unidad[ruta.locale])}</p>
          <p class="estado">${escapar(t.indicador.enConstruccion)}</p>
        `,
      };
    } catch {
      return {
        titulo: `${t.errores.noEncontrado} · ${t.comun.titulo}`,
        descripcion: t.errores.noEncontrado,
        tipo: "website",
        html: `
          <h1>${escapar(t.errores.noEncontrado)}</h1>
          <p><a href="${escapar(urlRuta({ tipo: "inicio", locale: ruta.locale }))}">${escapar(t.errores.volver)}</a></p>
        `,
      };
    }
  }
  if (ruta.tipo === "metodologia") {
    return {
      titulo: `${t.metodologia.titulo} · ${t.comun.titulo}`,
      descripcion: t.metodologia.descripcion,
      tipo: "website",
      html: `
        <h1>${escapar(t.metodologia.titulo)}</h1>
        <p class="subtitulo">${escapar(t.metodologia.descripcion)}</p>
        <p class="estado">${escapar(t.metodologia.enConstruccion)}</p>
      `,
    };
  }
  return {
    titulo: `${t.errores.noEncontrado} · ${t.comun.titulo}`,
    descripcion: t.errores.noEncontrado,
    tipo: "website",
    html: `
      <h1>${escapar(t.errores.noEncontrado)}</h1>
      <p><a href="${escapar(urlRuta({ tipo: "inicio", locale: ruta.locale }))}">${escapar(t.errores.volver)}</a></p>
    `,
  };
}

function pintar(ruta: Ruta, html: string): void {
  const t = textos(ruta.locale);
  raiz.innerHTML = `
    ${cabecera(ruta)}
    <main>${html}</main>
    <footer class="pie">${escapar(t.comun.pie)}</footer>
  `;
}

let token = 0;

async function render(): Promise<void> {
  const actual = ++token;
  const ruta = parsearRuta(window.location.pathname);
  const t = textos(ruta.locale);
  actualizarMeta(
    ruta.locale,
    t.comun.titulo,
    t.comun.subtitulo,
    ruta.tipo === "indicador" ? "article" : "website",
  );
  pintar(ruta, `<p class="estado" aria-live="polite">${escapar(t.comun.cargando)}</p>`);

  try {
    const pagina = await contenido(ruta);
    if (actual !== token) return;
    actualizarMeta(ruta.locale, pagina.titulo, pagina.descripcion, pagina.tipo);
    pintar(ruta, pagina.html);
  } catch {
    if (actual !== token) return;
    actualizarMeta(ruta.locale, `${t.comun.error} · ${t.comun.titulo}`, t.comun.error, "website");
    pintar(
      ruta,
      `<h1>${escapar(t.comun.error)}</h1>
       <p><a href="${escapar(urlRuta({ tipo: "inicio", locale: ruta.locale }))}">${escapar(t.errores.volver)}</a></p>`,
    );
  }
}

iniciarRouter(() => {
  void render();
});
