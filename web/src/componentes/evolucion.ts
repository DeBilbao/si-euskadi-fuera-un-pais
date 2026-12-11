import type { PuntoSerie, UniversoId } from "../datos";
import { escapar } from "../html";
import { formatear, textos, type Locale } from "../i18n";

export interface DatosEvolucion {
  puntos: PuntoSerie[];
  locale: Locale;
  universo: UniversoId;
}

function tabla(puntos: PuntoSerie[], locale: Locale): string {
  const t = textos(locale);
  const filas = puntos
    .map(
      (punto) => `<tr>
        <td>${punto.anio}</td>
        <td>${punto.puesto}</td>
        <td>${punto.total}</td>
      </tr>`,
    )
    .join("");
  return `
    <table class="solo-lectores">
      <caption>${escapar(t.indicador.evolucion)}</caption>
      <thead>
        <tr>
          <th scope="col">${escapar(t.grafico.anio)}</th>
          <th scope="col">${escapar(t.grafico.puesto)}</th>
          <th scope="col">${escapar(t.grafico.total)}</th>
        </tr>
      </thead>
      <tbody>${filas}</tbody>
    </table>
  `;
}

export function htmlEvolucion(datos: DatosEvolucion): string {
  const t = textos(datos.locale);
  const descripcion = formatear(t.indicador.evolucionDescripcion, {
    universo: t.inicio.universos[datos.universo],
    total: datos.puntos.length,
  });
  return `
    <figure class="grafico">
      <div class="grafico-svg" aria-hidden="true"></div>
      <figcaption class="solo-lectores">${escapar(descripcion)}</figcaption>
      ${tabla(datos.puntos, datos.locale)}
    </figure>
  `;
}

export async function montarEvolucion(
  contenedor: HTMLElement,
  datos: DatosEvolucion,
): Promise<() => void> {
  contenedor.innerHTML = htmlEvolucion(datos);
  const lienzo = contenedor.querySelector<HTMLElement>(".grafico-svg");
  if (!lienzo) return () => undefined;

  let Plot: typeof import("@observablehq/plot");
  try {
    Plot = await import("@observablehq/plot");
  } catch {
    lienzo.textContent = textos(datos.locale).comun.error;
    return () => undefined;
  }

  const estilos = getComputedStyle(document.documentElement);
  const acento = estilos.getPropertyValue("--acento").trim() || "#0b5d3b";
  const tenue = estilos.getPropertyValue("--tenue").trim() || "#5a5a5a";
  const texto = estilos.getPropertyValue("--texto").trim() || "#1b1b1b";

  const dibujar = (): void => {
    const ancho = lienzo.clientWidth || 720;
    const ultimo = datos.puntos[datos.puntos.length - 1];
    const grafico = Plot.plot({
      width: ancho,
      height: 220,
      marginLeft: 40,
      marginRight: 16,
      style: { maxWidth: "100%", height: "auto" },
      x: { label: textos(datos.locale).grafico.anio, grid: true, tickFormat: "d" },
      y: {
        label: textos(datos.locale).indicador.evolucion,
        reverse: true,
        grid: true,
        tickFormat: "d",
      },
      marks: [
        Plot.line(datos.puntos, {
          x: "anio",
          y: "puesto",
          stroke: acento,
          strokeWidth: 2,
        }),
        Plot.dot(datos.puntos, {
          x: "anio",
          y: "puesto",
          fill: acento,
          r: 3,
          tip: true,
          title: (punto: PuntoSerie) => `${punto.anio}: ${punto.puesto} / ${punto.total}`,
        }),
        ...(ultimo
          ? [
              Plot.text([ultimo], {
                x: "anio",
                y: "puesto",
                text: (punto: PuntoSerie) => String(punto.puesto),
                dy: -9,
                fill: texto,
                fontSize: 11,
                fontWeight: 600,
              }),
              Plot.ruleY([ultimo.puesto], {
                stroke: tenue,
                strokeOpacity: 0.25,
              }),
            ]
          : []),
      ],
    });
    lienzo.replaceChildren(grafico);
  };

  const observador = new ResizeObserver(dibujar);
  observador.observe(lienzo);
  dibujar();
  return () => observador.disconnect();
}
