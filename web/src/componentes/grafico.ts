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

interface Etiqueta {
  pais: Pais;
  dy: number;
  anchor: "start" | "middle" | "end";
}

function etiquetas(datos: DatosGrafico): Etiqueta[] {
  const valores = datos.paises.map((pais) => pais.valor);
  const minimo = Math.min(...valores);
  const maximo = Math.max(...valores);
  const margen = Math.max((maximo - minimo) * 0.08, 0.0001);
  const deseadas = ["ES21", "ESP", datos.compara ?? ""].filter(
    (iso3, indice, lista) => iso3 && lista.indexOf(iso3) === indice,
  );
  const resultado: Etiqueta[] = [];
  for (const iso3 of deseadas) {
    const pais = datos.paises.find((elemento) => elemento.iso3 === iso3);
    if (!pais) continue;
    const anchor =
      pais.valor >= maximo - margen ? "end" : pais.valor <= minimo + margen ? "start" : "middle";
    const dy = resultado.length === 0 ? -24 : resultado.length === 1 ? 24 : 46;
    resultado.push({ pais, dy, anchor });
  }
  return resultado;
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
    const marcas = etiquetas(datos).map((marca) =>
      Plot.text([marca.pais], {
        x: "valor",
        y: 0,
        text: (pais: Pais) => nombrePais(pais.iso3, datos.locale, paises),
        textAnchor: marca.anchor,
        dy: marca.dy,
        fontSize: 12,
        fontWeight: 600,
        fill: texto,
        stroke: fondo,
        strokeWidth: 3,
      }),
    );
    const grafico = Plot.plot({
      width: ancho,
      height: 190,
      marginTop: 55,
      marginBottom: 45,
      marginLeft: 30,
      marginRight: 40,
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
          y: 0,
          r: (pais: Pais) => (pais.iso3 === "ES21" ? 5 : pais.iso3 === "ESP" ? 4 : 2.2),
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
        ...marcas,
      ],
    });
    lienzo.replaceChildren(grafico);
  };

  const observador = new ResizeObserver(dibujar);
  observador.observe(lienzo);
  dibujar();
  return () => observador.disconnect();
}
