import { bandera } from "../banderas";
import {
  formatearValor,
  nombrePais,
  type Paises,
  type PuntoSerie,
  type InicioSerie,
} from "../datos";
import { escapar } from "../html";
import { formatear, textos, type Locale } from "../i18n";

export interface DatosEscalera {
  puntos: PuntoSerie[];
  inicio: InicioSerie | undefined;
  locale: Locale;
  universo: string;
  paises: Paises | undefined;
  decimales: number;
  unidad: string;
}

const INTERVALO_MS = 220;

interface Rango {
  minimo: number;
  maximo: number;
}

function rangoValores(puntos: PuntoSerie[]): Rango {
  let minimo = Number.POSITIVE_INFINITY;
  let maximo = Number.NEGATIVE_INFINITY;
  for (const punto of puntos) {
    for (const escalon of punto.escalera) {
      if (escalon.valor < minimo) minimo = escalon.valor;
      if (escalon.valor > maximo) maximo = escalon.valor;
    }
  }
  return Number.isFinite(minimo) ? { minimo, maximo } : { minimo: 0, maximo: 0 };
}

function filaEscalon(
  escalon: PuntoSerie["escalera"][number],
  datos: DatosEscalera,
  rango: Rango,
): string {
  const amplitud = rango.maximo - rango.minimo;
  const nombre = nombrePais(escalon.iso3, datos.locale, datos.paises);
  const ancho =
    amplitud > 0
      ? Math.max(0, Math.min(100, ((escalon.valor - rango.minimo) / amplitud) * 100))
      : 0;
  const valor = formatearValor(escalon.valor, datos.decimales, datos.locale);
  return `<li class="escalon${escalon.es_euskadi ? " escalon--euskadi" : ""}" data-iso3="${escapar(
    escalon.iso3,
  )}">
    <span class="escalon__puesto">${escalon.puesto}</span>
    <span class="escalon__pais">${bandera(escalon.iso3, datos.paises)}<span class="escalon__nombre" title="${escapar(nombre)}">${escapar(nombre)}</span></span>
    <span class="escalon__barra" aria-hidden="true"><span style="width: ${ancho}%"></span></span>
    <span class="escalon__valor">${escapar(valor)}</span>
  </li>`;
}

function filas(punto: PuntoSerie, datos: DatosEscalera, rango: Rango): string {
  const porPuesto = new Map<number, PuntoSerie["escalera"]>();
  for (const escalon of punto.escalera) {
    const grupo = porPuesto.get(escalon.puesto) ?? [];
    grupo.push(escalon);
    porPuesto.set(escalon.puesto, grupo);
  }
  const salida: string[] = [];
  for (let puesto = punto.franja_desde; puesto <= punto.franja_hasta; puesto += 1) {
    const grupo = porPuesto.get(puesto);
    if (grupo) {
      salida.push(...grupo.map((escalon) => filaEscalon(escalon, datos, rango)));
    } else {
      salida.push(`<li class="escalon escalon--vacio" aria-hidden="true">
        <span class="escalon__puesto">${puesto}</span>
        <span class="escalon__pais"></span>
        <span class="escalon__barra"><span></span></span>
        <span class="escalon__valor"></span>
      </li>`);
    }
  }
  return salida.join("");
}

function resumen(punto: PuntoSerie, datos: DatosEscalera): string {
  const t = textos(datos.locale);
  return formatear(t.indicador.escaleraResumen, {
    puesto: punto.puesto,
    total: punto.total,
    pct: punto.porcentaje_por_detras,
  });
}

function nota(datos: DatosEscalera, primero: PuntoSerie): string {
  const t = textos(datos.locale);
  if (!datos.inicio) {
    return formatear(t.indicador.escaleraNotaSinInicio, { anio: primero.anio });
  }
  return formatear(t.indicador.escaleraNota, {
    anio: datos.inicio.anio,
    umbral: datos.inicio.umbral_pct,
    total: datos.inicio.total,
    totalReciente: datos.inicio.total_reciente,
  });
}

function tablaEvolucion(puntos: PuntoSerie[], locale: Locale): string {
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

function pasoBonito(maximo: number): number {
  if (maximo <= 5) return 1;
  const bruto = maximo / 5;
  const potencia = 10 ** Math.floor(Math.log10(bruto));
  const normalizado = bruto / potencia;
  const paso = normalizado <= 1 ? 1 : normalizado <= 2 ? 2 : normalizado <= 5 ? 5 : 10;
  return paso * potencia;
}

function franjaPuestos(puntos: PuntoSerie[]): { minimo: number; maximo: number } {
  // La escalera puede mover su ventana de 15 filas año a año. El gráfico cubre
  // la unión de esas franjas, no el ranking completo.
  const minimo = Math.min(...puntos.map((punto) => punto.franja_desde));
  const maximo = Math.max(...puntos.map((punto) => punto.franja_hasta));
  return {
    minimo: Number.isFinite(minimo) ? minimo : 1,
    maximo: Number.isFinite(maximo) ? Math.max(minimo + 1, maximo) : 2,
  };
}

interface GraficoEvolucion {
  actualizar: (indice: number) => void;
  destruir: () => void;
}

function montarEvolucion(
  contenedor: HTMLElement,
  datos: DatosEscalera,
  alElegir: (indice: number) => void,
): GraficoEvolucion {
  const t = textos(datos.locale);
  let cursor: SVGLineElement | null = null;
  let cursorPunto: SVGCircleElement | null = null;
  let indiceActual = Math.max(0, datos.puntos.length - 1);
  let dibujar: () => void = () => undefined;

  const actualizar = (indice: number): void => {
    indiceActual = indice;
    const punto = datos.puntos[indice];
    if (!punto || !cursor || !cursorPunto) return;
    const svg = cursor.ownerSVGElement;
    if (!svg) return;
    const ancho = Number(svg.dataset.ancho ?? 0);
    const alto = Number(svg.dataset.alto ?? 0);
    const margen = { arriba: 22, derecha: 16, abajo: 30, izquierda: 42 };
    const { minimo: minPuesto, maximo: maxPuesto } = franjaPuestos(datos.puntos);
    const minAnio = datos.puntos[0]?.anio ?? punto.anio;
    const maxAnio = datos.puntos[datos.puntos.length - 1]?.anio ?? punto.anio;
    const anchoUtil = Math.max(1, ancho - margen.izquierda - margen.derecha);
    const altoUtil = Math.max(1, alto - margen.arriba - margen.abajo);
    const x =
      maxAnio === minAnio
        ? margen.izquierda + anchoUtil / 2
        : margen.izquierda + ((punto.anio - minAnio) / (maxAnio - minAnio)) * anchoUtil;
    const y =
      margen.arriba + ((punto.puesto - minPuesto) / Math.max(1, maxPuesto - minPuesto)) * altoUtil;
    cursor.setAttribute("x1", String(x));
    cursor.setAttribute("x2", String(x));
    cursor.setAttribute("y1", String(margen.arriba));
    cursor.setAttribute("y2", String(alto - margen.abajo));
    cursor.setAttribute("visibility", "visible");
    cursorPunto.setAttribute("cx", String(x));
    cursorPunto.setAttribute("cy", String(y));
    cursorPunto.setAttribute("visibility", "visible");
  };

  dibujar = (): void => {
    const ancho = Math.max(260, contenedor.clientWidth || 520);
    const alto = 300;
    const margen = { arriba: 22, derecha: 16, abajo: 30, izquierda: 42 };
    const { minimo: minPuesto, maximo: maxPuesto } = franjaPuestos(datos.puntos);
    const minAnio = datos.puntos[0]?.anio ?? 0;
    const maxAnio = datos.puntos[datos.puntos.length - 1]?.anio ?? 0;
    const anchoUtil = Math.max(1, ancho - margen.izquierda - margen.derecha);
    const altoUtil = Math.max(1, alto - margen.arriba - margen.abajo);
    const x = (anio: number): number =>
      maxAnio === minAnio
        ? margen.izquierda + anchoUtil / 2
        : margen.izquierda + ((anio - minAnio) / (maxAnio - minAnio)) * anchoUtil;
    const y = (puesto: number): number =>
      margen.arriba + ((puesto - minPuesto) / Math.max(1, maxPuesto - minPuesto)) * altoUtil;

    const paso = pasoBonito(maxPuesto - minPuesto + 1);
    const puestos: number[] = [];
    for (let puesto = minPuesto; puesto <= maxPuesto; puesto += paso) {
      puestos.push(puesto);
    }
    if (puestos[puestos.length - 1] !== maxPuesto) puestos.push(maxPuesto);
    const lineas: string[] = [];
    for (const puesto of puestos) {
      const posicion = y(puesto);
      lineas.push(
        `<line x1="${margen.izquierda}" x2="${ancho - margen.derecha}" y1="${posicion}" y2="${posicion}" class="evolucion__rejilla" />`,
      );
      lineas.push(
        `<text x="${margen.izquierda - 8}" y="${posicion}" text-anchor="end" dominant-baseline="middle" class="evolucion__eje">${puesto}</text>`,
      );
    }

    const maxEtiquetas = ancho < 380 ? 4 : 7;
    const pasoAnios = Math.max(1, Math.ceil((datos.puntos.length - 1) / (maxEtiquetas - 1)));
    const indicesEtiqueta: number[] = [];
    for (let indice = 0; indice < datos.puntos.length; indice += pasoAnios) {
      indicesEtiqueta.push(indice);
    }
    const ultimoIndice = datos.puntos.length - 1;
    const anterior = indicesEtiqueta[indicesEtiqueta.length - 1];
    if (anterior !== ultimoIndice) {
      if (ultimoIndice - (anterior ?? 0) < pasoAnios) indicesEtiqueta.pop();
      indicesEtiqueta.push(ultimoIndice);
    }
    const etiquetasAnio = indicesEtiqueta
      .map((indice) => ({ indice, punto: datos.puntos[indice] }))
      .filter(
        (entrada): entrada is { indice: number; punto: PuntoSerie } => entrada.punto !== undefined,
      )
      .map(({ indice, punto }) => {
        const ancla = indice === 0 ? "start" : indice === ultimoIndice ? "end" : "middle";
        return `<text x="${x(punto.anio)}" y="${alto - margen.abajo + 18}" text-anchor="${ancla}" class="evolucion__eje">${punto.anio}</text>`;
      })
      .join("");

    const camino = datos.puntos
      .map(
        (punto, indice) =>
          `${indice === 0 ? "M" : "L"} ${x(punto.anio).toFixed(2)} ${y(punto.puesto).toFixed(2)}`,
      )
      .join(" ");
    const puntos = datos.puntos
      .map((punto, indice) => {
        const etiqueta = `${punto.anio}: ${formatear(t.inicio.puesto, {
          puesto: punto.puesto,
          total: punto.total,
        })}`;
        return `<g class="evolucion__punto" data-indice="${indice}" tabindex="0" role="button" aria-label="${escapar(
          etiqueta,
        )}">
          <circle cx="${x(punto.anio)}" cy="${y(punto.puesto)}" r="9" class="evolucion__toque" />
          <circle cx="${x(punto.anio)}" cy="${y(punto.puesto)}" r="3.5" class="evolucion__marca" />
        </g>`;
      })
      .join("");

    const descripcion = formatear(t.indicador.evolucionDescripcion, {
      universo:
        t.inicio.universos[datos.universo as keyof typeof t.inicio.universos] ?? datos.universo,
      total: datos.puntos.length,
    });

    contenedor.innerHTML = `
      <svg class="evolucion__svg" viewBox="0 0 ${ancho} ${alto}" data-ancho="${ancho}" data-alto="${alto}" role="group" aria-label="${escapar(
        descripcion,
      )}">
        ${lineas.join("")}
        ${etiquetasAnio}
        <path d="${camino}" class="evolucion__linea" />
        ${puntos}
        <line class="evolucion__cursor" visibility="hidden" />
        <circle class="evolucion__cursor-punto" r="6" visibility="hidden" />
      </svg>
    `;
    const svg = contenedor.querySelector<SVGSVGElement>(".evolucion__svg");
    cursor = contenedor.querySelector<SVGLineElement>(".evolucion__cursor");
    cursorPunto = contenedor.querySelector<SVGCircleElement>(".evolucion__cursor-punto");
    svg?.addEventListener("click", (evento) => {
      const grupo = (evento.target as Element | null)?.closest<SVGGElement>("[data-indice]");
      if (grupo) alElegir(Number(grupo.dataset.indice));
    });
    svg?.addEventListener("keydown", (evento) => {
      if (evento.key !== "Enter" && evento.key !== " ") return;
      const grupo = (evento.target as Element | null)?.closest<SVGGElement>("[data-indice]");
      if (!grupo) return;
      evento.preventDefault();
      alElegir(Number(grupo.dataset.indice));
    });
    actualizar(indiceActual);
  };

  dibujar();
  const observador = new ResizeObserver(() => dibujar());
  observador.observe(contenedor);
  return {
    actualizar,
    destruir: () => observador.disconnect(),
  };
}

export function htmlEscalera(datos: DatosEscalera): string {
  const t = textos(datos.locale);
  const primero = datos.puntos[0];
  const ultimo = datos.puntos[datos.puntos.length - 1];
  if (!primero || !ultimo) return "";
  const rango = rangoValores(datos.puntos);
  const indiceInicial = datos.puntos.length - 1;
  return `
    <section class="escalera-indicador" data-escalera>
      <h2>${escapar(t.indicador.escalera)}</h2>
      <p class="nota">${escapar(nota(datos, primero))}</p>
      <p class="nota">${escapar(
        formatear(t.indicador.escaleraEscala, {
          valor: formatearValor(rango.minimo, datos.decimales, datos.locale),
          unidad: datos.unidad,
        }),
      )}</p>
      <div class="escalera-evolucion">
        <div class="evolucion-panel">
          <div class="evolucion__cabecera">
            <h3 class="evolucion__titulo">${escapar(t.indicador.evolucion)}</h3>
            <p class="evolucion__cobertura">${escapar(
              formatear(t.indicador.evolucionDePaises, { total: ultimo.total }),
            )}</p>
          </div>
          <div class="evolucion-svg" data-evolucion></div>
          ${tablaEvolucion(datos.puntos, datos.locale)}
        </div>
        <div class="escalera__panel">
          <p class="escalera__anio" data-escalera-anio>${ultimo.anio}</p>
          <p class="escalera__resumen" data-escalera-resumen>${escapar(resumen(ultimo, datos))}</p>
          <ol class="escalera__filas" data-escalera-filas>${filas(ultimo, datos, rango)}</ol>
        </div>
      </div>
      <div class="escalera__controles">
        <button type="button" class="escalera__boton" data-escalera-play aria-pressed="false">${escapar(t.indicador.escaleraReproducir)}</button>
        <label class="escalera__rango">
          <span>${escapar(t.indicador.escaleraBarra)}</span>
          <input type="range" min="0" max="${indiceInicial}" step="1" value="${indiceInicial}" data-escalera-rango aria-label="${escapar(t.indicador.escaleraBarra)}">
        </label>
      </div>
    </section>
  `;
}

export function montarEscalera(contenedor: HTMLElement, datos: DatosEscalera): () => void {
  const seccion = contenedor.querySelector<HTMLElement>("[data-escalera]");
  if (!seccion) return () => undefined;
  const anioEl = seccion.querySelector<HTMLElement>("[data-escalera-anio]");
  const resumenEl = seccion.querySelector<HTMLElement>("[data-escalera-resumen]");
  const filasEl = seccion.querySelector<HTMLElement>("[data-escalera-filas]");
  const boton = seccion.querySelector<HTMLButtonElement>("[data-escalera-play]");
  const controlRango = seccion.querySelector<HTMLInputElement>("[data-escalera-rango]");
  const lienzoEvolucion = seccion.querySelector<HTMLElement>("[data-evolucion]");
  if (!anioEl || !resumenEl || !filasEl || !boton || !controlRango) return () => undefined;

  const t = textos(datos.locale);
  const rango = rangoValores(datos.puntos);
  const reducido = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let indice = reducido ? datos.puntos.length - 1 : 0;
  let temporizador: number | undefined;
  let reproducido = false;
  let actualizarGrafico: ((indice: number) => void) | undefined;
  let destruirGrafico: (() => void) | undefined;

  if (lienzoEvolucion) {
    const grafico = montarEvolucion(lienzoEvolucion, datos, (elegido) => {
      parar();
      pintar(elegido);
    });
    actualizarGrafico = grafico.actualizar;
    destruirGrafico = grafico.destruir;
  }

  const pintar = (nuevo: number): void => {
    indice = Math.max(0, Math.min(datos.puntos.length - 1, nuevo));
    const punto = datos.puntos[indice];
    if (!punto) return;
    anioEl.textContent = String(punto.anio);
    resumenEl.textContent = resumen(punto, datos);
    const posiciones = new Map<string, number>();
    for (const fila of filasEl.querySelectorAll<HTMLElement>("[data-iso3]")) {
      if (fila.dataset.iso3) posiciones.set(fila.dataset.iso3, fila.getBoundingClientRect().top);
    }
    filasEl.innerHTML = filas(punto, datos, rango);
    if (!reducido) {
      for (const fila of filasEl.querySelectorAll<HTMLElement>("[data-iso3]")) {
        const anterior = fila.dataset.iso3 ? posiciones.get(fila.dataset.iso3) : undefined;
        if (anterior === undefined) continue;
        const desplazamiento = anterior - fila.getBoundingClientRect().top;
        if (Math.abs(desplazamiento) < 0.5) continue;
        fila.animate(
          [{ transform: `translateY(${desplazamiento}px)` }, { transform: "translateY(0)" }],
          { duration: 180, easing: "ease-out" },
        );
      }
    }
    controlRango.value = String(indice);
    actualizarGrafico?.(indice);
  };

  const parar = (): void => {
    if (temporizador !== undefined) window.clearInterval(temporizador);
    temporizador = undefined;
    boton.textContent = t.indicador.escaleraReproducir;
    boton.setAttribute("aria-pressed", "false");
  };

  const reproducir = (): void => {
    parar();
    if (indice >= datos.puntos.length - 1) {
      indice = -1;
    }
    boton.textContent = t.indicador.escaleraPausa;
    boton.setAttribute("aria-pressed", "true");
    temporizador = window.setInterval(() => {
      if (indice >= datos.puntos.length - 1) {
        parar();
        boton.textContent = t.indicador.escaleraRepetir;
        return;
      }
      pintar(indice + 1);
    }, INTERVALO_MS);
    pintar(indice + 1);
  };

  boton.addEventListener("click", () => {
    if (temporizador !== undefined) {
      parar();
    } else {
      reproducir();
    }
  });

  controlRango.addEventListener("input", () => {
    parar();
    pintar(Number(controlRango.value));
  });

  if (!reducido) {
    const observador = new IntersectionObserver(
      (entradas) => {
        if (reproducido || !entradas.some((entrada) => entrada.isIntersecting)) return;
        reproducido = true;
        reproducir();
      },
      { threshold: 0.15 },
    );
    observador.observe(seccion);
    pintar(indice);
    return () => {
      observador.disconnect();
      destruirGrafico?.();
      parar();
    };
  }

  pintar(indice);
  return () => {
    destruirGrafico?.();
    parar();
  };
}
