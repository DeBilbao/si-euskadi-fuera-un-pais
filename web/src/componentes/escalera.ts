import { bandera } from "../banderas";
import { nombrePais, type Paises, type PuntoSerie, type InicioSerie } from "../datos";
import { escapar } from "../html";
import { formatear, textos, type Locale } from "../i18n";

export interface DatosEscalera {
  puntos: PuntoSerie[];
  inicio: InicioSerie | undefined;
  locale: Locale;
  paises: Paises | undefined;
}

const INTERVALO_MS = 220;

function filas(punto: PuntoSerie, datos: DatosEscalera): string {
  const t = textos(datos.locale);
  return punto.escalera
    .map((escalon) => {
      const nombre = nombrePais(escalon.iso3, datos.locale, datos.paises);
      return `<li class="escalon${escalon.es_euskadi ? " escalon--euskadi" : ""}">
        <span class="escalon__puesto">${escalon.puesto}</span>
        <span class="escalon__pais">${bandera(escalon.iso3, datos.paises)}${escapar(nombre)}</span>
        ${
          escalon.es_euskadi
            ? `<span class="escalon__marca">${escapar(t.indicador.euskadi)}</span>`
            : ""
        }
      </li>`;
    })
    .join("");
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
  const indiceInicial = datos.puntos.length - 1;
  return `
    <section class="escalera-indicador" data-escalera>
      <h2>${escapar(t.indicador.escalera)}</h2>
      <p class="nota">${escapar(nota(datos, primero))}</p>
      <div class="escalera__panel">
        <p class="escalera__anio" data-escalera-anio>${ultimo.anio}</p>
        <p class="escalera__resumen" data-escalera-resumen>${escapar(resumen(ultimo, datos))}</p>
        <ol class="escalera__filas" data-escalera-filas>${filas(ultimo, datos)}</ol>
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
  const rango = seccion.querySelector<HTMLInputElement>("[data-escalera-rango]");
  if (!anioEl || !resumenEl || !filasEl || !boton || !rango) return () => undefined;

  const t = textos(datos.locale);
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
    filasEl.innerHTML = filas(punto, datos);
    rango.value = String(indice);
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

  rango.addEventListener("input", () => {
    parar();
    pintar(Number(rango.value));
  });

  if (!reducido) {
    const observador = new IntersectionObserver(
      (entradas) => {
        if (reproducido || !entradas.some((entrada) => entrada.isIntersecting)) return;
        reproducido = true;
        reproducir();
      },
      { threshold: 0.35 },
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
