import "./styles.css";
import { localeDeRuta, locales, rutaEnIdioma, textos } from "./i18n";

const locale = localeDeRuta(window.location.pathname);
const t = textos(locale);

document.documentElement.lang = locale;
document.title = t.titulo;

const app = document.querySelector<HTMLDivElement>("#app");
if (!app) {
  throw new Error("Falta el contenedor #app en index.html");
}

const enlaces = locales
  .map(
    (otro) =>
      `<a href="${rutaEnIdioma(window.location.pathname, otro)}" hreflang="${otro}" lang="${otro}"${
        otro === locale ? ' aria-current="page"' : ""
      }>${t.idiomas[otro]}</a>`,
  )
  .join("");

app.innerHTML = `
  <header class="cabecera">
    <p class="marca">${t.titulo}</p>
    <nav aria-label="${t.idioma}">${enlaces}</nav>
  </header>
  <main>
    <h1>${t.titulo}</h1>
    <p class="subtitulo">${t.subtitulo}</p>
    <p>${t.hola}</p>
    <p class="estado">${t.estado}</p>
  </main>
`;
