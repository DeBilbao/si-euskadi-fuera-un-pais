import "./styles.css";
import { type Locale, locales, textos } from "./i18n";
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

function contenido(ruta: Ruta): { html: string; titulo: string; descripcion: string } {
  const t = textos(ruta.locale);
  if (ruta.tipo === "inicio") {
    return {
      titulo: t.comun.titulo,
      descripcion: t.inicio.descripcion,
      html: `
        <h1>${escapar(t.inicio.titular)}</h1>
        <p class="subtitulo">${escapar(t.inicio.descripcion)}</p>
        <p class="estado">${escapar(t.comun.cargando)}</p>
      `,
    };
  }
  if (ruta.tipo === "indicador") {
    const titulo = `${ruta.id} · ${t.comun.titulo}`;
    return {
      titulo,
      descripcion: t.indicador.metaDescripcion.replace("{nombre}", ruta.id),
      html: `
        <p><a href="${escapar(urlRuta({ tipo: "inicio", locale: ruta.locale }))}">← ${escapar(t.indicador.volver)}</a></p>
        <h1>${escapar(ruta.id)}</h1>
        <p class="estado">${escapar(t.indicador.enConstruccion)}</p>
      `,
    };
  }
  if (ruta.tipo === "metodologia") {
    return {
      titulo: `${t.metodologia.titulo} · ${t.comun.titulo}`,
      descripcion: t.metodologia.descripcion,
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
    html: `
      <h1>${escapar(t.errores.noEncontrado)}</h1>
      <p><a href="${escapar(urlRuta({ tipo: "inicio", locale: ruta.locale }))}">${escapar(t.errores.volver)}</a></p>
    `,
  };
}

function render(): void {
  const ruta = parsearRuta(window.location.pathname);
  const t = textos(ruta.locale);
  const pagina = contenido(ruta);
  actualizarMeta(
    ruta.locale,
    pagina.titulo,
    pagina.descripcion,
    ruta.tipo === "indicador" ? "article" : "website",
  );
  raiz.innerHTML = `
    ${cabecera(ruta)}
    <main>${pagina.html}</main>
    <footer class="pie">${escapar(t.comun.pie)}</footer>
  `;
}

iniciarRouter(render);
