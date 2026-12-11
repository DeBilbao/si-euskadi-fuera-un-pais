import type { Manifest } from "../datos";
import { formatearFecha } from "../fechas";
import { escapar } from "../html";
import { formatear, textos, type Locale } from "../i18n";

export function htmlMetodologia(locale: Locale, manifest: Manifest): string {
  const t = textos(locale);
  const secciones = t.metodologia.secciones
    .map(
      (seccion) => `
        <section>
          <h2>${escapar(seccion.titulo)}</h2>
          ${seccion.parrafos.map((parrafo) => `<p>${escapar(parrafo)}</p>`).join("")}
        </section>
      `,
    )
    .join("");
  return `
    <article class="metodologia">
      <h1>${escapar(t.metodologia.titulo)}</h1>
      <p class="subtitulo">${escapar(t.metodologia.descripcion)}</p>
      <p class="actualizado">${escapar(
        formatear(t.metodologia.version, {
          version: manifest.version_metodo,
          fecha: formatearFecha(manifest.actualizado, locale),
        }),
      )}</p>
      ${secciones}
    </article>
  `;
}
