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
      <div class="escalera__panel">
        <p class="escalera__anio" data-escalera-anio>${ultimo.anio}</p>
        <p class="escalera__resumen" data-escalera-resumen>${escapar(resumen(ultimo, datos))}</p>
        <ol class="escalera__filas" data-escalera-filas>${filas(ultimo, datos, rango)}</ol>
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
  if (!anioEl || !resumenEl || !filasEl || !boton || !controlRango) return () => undefined;

  const t = textos(datos.locale);
  const rango = rangoValores(datos.puntos);
  const reducido = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let indice = reducido ? datos.puntos.length - 1 : 0;
  let temporizador: number | undefined;
  let reproducido = false;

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
      parar();
    };
  }

  pintar(indice);
  return parar;
}
