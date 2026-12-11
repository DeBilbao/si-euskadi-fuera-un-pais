import { bandera } from "../banderas";
import { formatearValor, nombrePais, type Pais, type Paises, type UniversoId } from "../datos";
import { escapar } from "../html";
import { formatear, textos, type Locale } from "../i18n";

export interface DatosGrafico {
  paises: Pais[];
  anio: number;
  total: number;
  unidad: string;
  decimales: number;
  locale: Locale;
  universo: UniversoId;
  compara?: string | null;
}

function tablaEquivalente(datos: DatosGrafico, paises: Paises | undefined): string {
  const t = textos(datos.locale);
  const filas = datos.paises
    .map((pais) => {
      const nombre = nombrePais(pais.iso3, datos.locale, paises);
      const valor = formatearValor(pais.valor, datos.decimales, datos.locale);
      return `<tr>
        <td>${pais.puesto}</td>
        <td>${escapar(nombre)}</td>
        <td>${escapar(valor)}${pais.anio_sustituto ? "*" : ""}</td>
        <td>${pais.anio}</td>
        <td>${pais.anio_sustituto ? escapar(t.grafico.si) : escapar(t.grafico.no)}</td>
      </tr>`;
    })
    .join("");
  return `
    <table class="solo-lectores">
      <caption>${escapar(t.grafico.tabla)}</caption>
      <thead>
        <tr>
          <th scope="col">${escapar(t.grafico.puesto)}</th>
          <th scope="col">${escapar(t.grafico.pais)}</th>
          <th scope="col">${escapar(t.grafico.valor)}</th>
          <th scope="col">${escapar(t.grafico.anio)}</th>
          <th scope="col">${escapar(t.grafico.sustituto)}</th>
        </tr>
      </thead>
      <tbody>${filas}</tbody>
    </table>
  `;
}

export function htmlGrafico(datos: DatosGrafico, paises: Paises | undefined): string {
  const t = textos(datos.locale);
  const sustitutos = datos.paises.some((pais) => pais.anio_sustituto);
  const descripcion = formatear(t.grafico.descripcion, { total: datos.total });
  const comparado =
    datos.compara && datos.compara !== "ES21" && datos.compara !== "ESP"
      ? `<span class="pais-con-bandera">${bandera(datos.compara, paises)}${escapar(
          nombrePais(datos.compara, datos.locale, paises),
        )}</span>`
      : "";
  return `
    <figure class="grafico">
      <p class="grafico-leyenda">
        <span class="pais-con-bandera">${bandera("ES21", paises)}${escapar(t.inicio.euskadi)}</span>
        <span class="pais-con-bandera">${bandera("ESP", paises)}${escapar(t.inicio.espana)}</span>
        ${comparado}
      </p>
      <div class="grafico-svg" aria-hidden="true"></div>
      <figcaption class="solo-lectores">${escapar(descripcion)}</figcaption>
      ${tablaEquivalente(datos, paises)}
      ${sustitutos ? `<p class="nota">${escapar(t.grafico.notaSustituto)}</p>` : ""}
    </figure>
  `;
}

function jitter(iso3: string): number {
  let hash = 0;
  for (const caracter of iso3) {
    hash = (hash * 31 + caracter.charCodeAt(0)) | 0;
  }
  return (((hash % 1000) + 1000) % 1000) / 1000 - 0.5;
}

export async function montarGrafico(
  contenedor: HTMLElement,
  datos: DatosGrafico,
  paises: Paises | undefined,
): Promise<() => void> {
  contenedor.innerHTML = htmlGrafico(datos, paises);
  const lienzo = contenedor.querySelector<HTMLElement>(".grafico-svg");
  if (!lienzo) return () => undefined;

  let Plot: typeof import("@observablehq/plot");
  try {
    Plot = await import("@observablehq/plot");
  } catch {
    const t = textos(datos.locale);
    lienzo.textContent = t.comun.error;
    return () => undefined;
  }

  const estilos = getComputedStyle(document.documentElement);
  const acento = estilos.getPropertyValue("--acento").trim() || "#0b5d3b";
  const secundario = estilos.getPropertyValue("--secundario").trim() || "#b45309";
  const tenue = estilos.getPropertyValue("--tenue").trim() || "#5a5a5a";
  const texto = estilos.getPropertyValue("--texto").trim() || "#1b1b1b";
  const fondo = estilos.getPropertyValue("--fondo").trim() || "#ffffff";

  const dibujar = (): void => {
    const ancho = lienzo.clientWidth || 720;
    const grafico = Plot.plot({
      width: ancho,
      height: 200,
      marginTop: 30,
      marginLeft: 16,
      marginRight: 90,
      style: { maxWidth: "100%", height: "auto" },
      x: {
        label: datos.unidad,
        grid: true,
        tickFormat: (valor: number) => formatearValor(valor, datos.decimales, datos.locale),
      },
      y: { axis: null, domain: [-0.5, 0.5] },
      marks: [
        Plot.ruleY([0], { stroke: tenue, strokeOpacity: 0.35 }),
        Plot.dot(datos.paises, {
          x: "valor",
          y: (pais: Pais) => jitter(pais.iso3),
          r: (pais: Pais) => (pais.iso3 === "ES21" ? 6 : pais.iso3 === "ESP" ? 5 : 2.5),
          fill: (pais: Pais) =>
            pais.iso3 === "ES21" ? acento : pais.iso3 === "ESP" ? secundario : tenue,
          opacity: (pais: Pais) => (pais.iso3 === "ES21" || pais.iso3 === "ESP" ? 1 : 0.55),
          tip: true,
          title: (pais: Pais) =>
            `${nombrePais(pais.iso3, datos.locale, paises)}: ${formatearValor(
              pais.valor,
              datos.decimales,
              datos.locale,
            )} ${datos.unidad} (${pais.anio}${pais.anio_sustituto ? "*" : ""})`,
        }),
        Plot.text(
          datos.paises.filter((pais) => pais.iso3 === "ES21"),
          {
            x: "valor",
            y: (pais: Pais) => jitter(pais.iso3),
            text: (pais: Pais) => nombrePais(pais.iso3, datos.locale, paises),
            textAnchor: "end",
            dx: -10,
            dy: -14,
            fontSize: 12,
            fontWeight: 600,
            fill: texto,
            stroke: fondo,
            strokeWidth: 3,
          },
        ),
        Plot.text(
          datos.paises.filter((pais) => pais.iso3 === "ESP"),
          {
            x: "valor",
            y: (pais: Pais) => jitter(pais.iso3),
            text: (pais: Pais) => nombrePais(pais.iso3, datos.locale, paises),
            textAnchor: "end",
            dx: -10,
            dy: 16,
            fontSize: 12,
            fontWeight: 600,
            fill: texto,
            stroke: fondo,
            strokeWidth: 3,
          },
        ),
      ],
    });
    lienzo.replaceChildren(grafico);
  };

  const observador = new ResizeObserver(dibujar);
  observador.observe(lienzo);
  dibujar();
  return () => observador.disconnect();
}
