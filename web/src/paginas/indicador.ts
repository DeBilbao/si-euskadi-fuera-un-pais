import { fraseResumen } from "../componentes/frase";
import {
  esUniverso,
  formatearValor,
  nombrePais,
  urlDato,
  type Indicador,
  type Paises,
  type Universo,
  type UniversoId,
} from "../datos";
import { formatearFecha } from "../fechas";
import { escapar } from "../html";
import { formatear, textos, type Locale } from "../i18n";
import { posiciones } from "../posiciones";
import { type Ruta, urlRuta } from "../router";
import { leerEstadoInicio } from "./inicio";

interface EstadoIndicador {
  universo: UniversoId;
  tamano: boolean;
}

let focoPendiente: string | null = null;

export function consumirFocoIndicador(): string | null {
  const foco = focoPendiente;
  focoPendiente = null;
  return foco;
}

function universoValido(indicador: Indicador, estado: EstadoIndicador): UniversoId {
  if (indicador.universos[estado.universo]) return estado.universo;
  return (Object.keys(indicador.universos)[0] as UniversoId | undefined) ?? "mundo";
}

function queryEstado(estado: EstadoIndicador): string {
  const parametros = new URLSearchParams();
  if (estado.universo !== "mundo") {
    parametros.set("universo", estado.universo);
  }
  if (estado.tamano) {
    parametros.set("tamano", "1");
  }
  const query = parametros.toString();
  return query ? `?${query}` : "";
}

function escribirEstado(ruta: Ruta, estado: EstadoIndicador): void {
  if (ruta.tipo !== "indicador") return;
  const url = `${urlRuta({ tipo: "indicador", locale: ruta.locale, id: ruta.id })}${queryEstado(estado)}`;
  window.history.replaceState({}, "", url);
}

function valor(
  dato: number | null | undefined,
  decimales: number,
  locale: Locale,
  noDisponible: string,
): string {
  if (dato === null || dato === undefined) return noDisponible;
  return formatearValor(dato, decimales, locale);
}

function tablaVecinos(
  datos: Universo,
  decimales: number,
  locale: Locale,
  paises: Paises | undefined,
): string {
  const t = textos(locale);
  const indice = datos.paises.findIndex((pais) => pais.es_euskadi || pais.iso3 === "ES21");
  if (indice < 0) return "";
  const desde = Math.max(0, indice - 5);
  const hasta = Math.min(datos.paises.length, indice + 6);
  const filas = datos.paises.slice(desde, hasta);
  const puestos = posiciones(datos.paises);
  const haySustitutos = filas.some((pais) => pais.anio_sustituto);
  const cuerpo = filas
    .map((pais) => {
      const nombre = nombrePais(pais.iso3, locale, paises);
      return `<tr${pais.es_euskadi || pais.iso3 === "ES21" ? ' class="fila-euskadi"' : ""}>
        <td>${puestos.get(pais.iso3) ?? ""}</td>
        <td>${escapar(nombre)}</td>
        <td>${escapar(formatearValor(pais.valor, decimales, locale))}${pais.anio_sustituto ? "*" : ""}</td>
        <td>${pais.anio}</td>
      </tr>`;
    })
    .join("");
  return `
    <section class="vecinos">
      <h2>${escapar(t.indicador.vecinos)}</h2>
      <table>
        <caption class="solo-lectores">${escapar(t.indicador.vecinos)}</caption>
        <thead>
          <tr>
            <th scope="col">${escapar(t.grafico.puesto)}</th>
            <th scope="col">${escapar(t.grafico.pais)}</th>
            <th scope="col">${escapar(t.grafico.valor)}</th>
            <th scope="col">${escapar(t.grafico.anio)}</th>
          </tr>
        </thead>
        <tbody>${cuerpo}</tbody>
      </table>
      ${haySustitutos ? `<p class="nota">${escapar(t.grafico.notaSustituto)}</p>` : ""}
    </section>
  `;
}

function aniosResumen(datos: Universo): {
  anioPaises: number | null;
  sustitutos: number;
} {
  const cuenta = new Map<number, number>();
  for (const pais of datos.paises) {
    if (pais.es_euskadi) continue;
    cuenta.set(pais.anio, (cuenta.get(pais.anio) ?? 0) + 1);
  }
  const entradas = [...cuenta.entries()].sort((a, b) => b[1] - a[1] || b[0] - a[0]);
  return {
    anioPaises: entradas[0]?.[0] ?? null,
    sustitutos: datos.paises.filter((pais) => pais.anio_sustituto).length,
  };
}

function ficha(
  ruta: Ruta,
  indicador: Indicador,
  datos: Universo | undefined,
  paises: Paises | undefined,
): string {
  const t = textos(ruta.locale);
  const decimales = indicador.decimales;
  const unidad = indicador.unidad[ruta.locale];
  const unidadOriginal = indicador.euskadi.unidad_original[ruta.locale];
  const estados = {
    ok: t.ficha.coherenciaOk,
    aviso: t.ficha.coherenciaAviso,
    bloqueo: t.ficha.coherenciaBloqueo,
    no_aplica: t.ficha.coherenciaNoAplica,
  };
  const control = indicador.control_coherencia;
  const metodo = t.ficha[indicador.metodo_ajuste];
  const advertencias =
    indicador.advertencias.length > 0
      ? `<ul>${indicador.advertencias
          .map((advertencia) => `<li>${escapar(advertencia[ruta.locale])}</li>`)
          .join("")}</ul>`
      : `<p>${escapar(t.ficha.sinAdvertencias)}</p>`;
  const contrastes =
    indicador.contrastes.length > 0
      ? `<h3>${escapar(t.ficha.contrastes)}</h3><ul>${indicador.contrastes
          .map(
            (contraste) => `<li>
              <a href="${escapar(contraste.url)}" target="_blank" rel="noreferrer">${escapar(contraste.fuente)} ${contraste.anio}</a>:
              ${escapar(formatearValor(contraste.valor, decimales, ruta.locale))} ${escapar(unidad)}
              ${contraste.puesto !== null ? `· ${escapar(t.grafico.puesto)} ${contraste.puesto}` : ""}
              <p>${escapar(contraste.nota[ruta.locale])}</p>
            </li>`,
          )
          .join("")}</ul>`
      : "";
  const fuentes = indicador.fuentes
    .map(
      (fuente) =>
        `<li><a href="${escapar(fuente.url)}" target="_blank" rel="noreferrer">${escapar(fuente.nombre)}</a> · ${escapar(t.ficha.consultado)} ${escapar(formatearFecha(fuente.consultado, ruta.locale))}</li>`,
    )
    .join("");
  const faltantes =
    datos && datos.faltantes.length > 0
      ? `<h3>${escapar(t.indicador.faltantes)}</h3>
        <details class="faltantes"${datos.faltantes.length <= 5 ? " open" : ""}>
          <summary>${escapar(formatear(t.indicador.verFaltantes, { n: datos.faltantes.length }))}</summary>
          <ul>${datos.faltantes
            .map(
              (faltante) =>
                `<li>${escapar(nombrePais(faltante.iso3, ruta.locale, paises))}: ${escapar(
                  faltante.motivo === "sin_datos"
                    ? t.indicador.faltanteSinDatos
                    : t.indicador.faltanteSinAnio,
                )}</li>`,
            )
            .join("")}</ul>
        </details>`
      : "";

  return `
    <section class="ficha">
      <h2>${escapar(t.indicador.ficha)}</h2>
      <dl>
        <dt>${escapar(t.ficha.metodo)}</dt><dd>${escapar(metodo)}</dd>
        <dt>${escapar(t.ficha.valorComparable)}</dt><dd>${escapar(valor(indicador.euskadi.valor, decimales, ruta.locale, t.ficha.noDisponible))} ${escapar(unidad)}</dd>
        <dt>${escapar(t.ficha.valorOriginal)}</dt><dd>${escapar(valor(indicador.euskadi.valor_original, decimales, ruta.locale, t.ficha.noDisponible))} ${escapar(unidadOriginal)}</dd>
        <dt>${escapar(t.ficha.control)}</dt><dd>${escapar(estados[control.estado])}</dd>
        <dt>${escapar(t.ficha.anioControl)}</dt><dd>${control.anio ?? t.ficha.noDisponible}</dd>
        <dt>${escapar(t.ficha.espanaRegional)}</dt><dd>${escapar(valor(control.espana_fuente_regional, decimales, ruta.locale, t.ficha.noDisponible))} ${escapar(unidad)}</dd>
        <dt>${escapar(t.ficha.espanaMundial)}</dt><dd>${escapar(valor(control.espana_fuente_mundial, decimales, ruta.locale, t.ficha.noDisponible))} ${escapar(unidad)}</dd>
        <dt>${escapar(t.ficha.diferencia)}</dt><dd>${control.diferencia_pct === null ? escapar(t.ficha.noDisponible) : `${control.diferencia_pct.toFixed(2)} %`}</dd>
        <dt>${escapar(t.ficha.actualizado)}</dt><dd>${escapar(formatearFecha(indicador.actualizado, ruta.locale))}</dd>
      </dl>
      ${control.detalle ? `<p class="nota">${escapar(control.detalle)}</p>` : ""}
      <h3>${escapar(t.ficha.advertencias)}</h3>
      ${advertencias}
      ${contrastes}
      <h3>${escapar(t.ficha.fuentes)}</h3>
      <ul>${fuentes}</ul>
      ${faltantes}
    </section>
  `;
}

export function htmlIndicador(
  ruta: Ruta,
  indicador: Indicador,
  paises: Paises | undefined,
  estado: EstadoIndicador,
): string {
  const t = textos(ruta.locale);
  const universo = universoValido(indicador, estado);
  const variante = estado.tamano ? "tamano_parecido" : "completo";
  const datos = indicador.universos[universo]?.[variante];
  const universos = Object.keys(indicador.universos) as UniversoId[];
  const nombre = indicador.nombre[ruta.locale];
  const unidad = indicador.unidad[ruta.locale];

  const selector = universos
    .map(
      (opcion) =>
        `<button type="button" data-universo="${opcion}" aria-pressed="${opcion === universo}">${escapar(t.inicio.universos[opcion] ?? opcion)}</button>`,
    )
    .join("");

  const frase = datos
    ? fraseResumen(
        ruta.locale,
        { unidad: indicador.unidad, decimales: indicador.decimales },
        {
          valor: indicador.euskadi.valor,
          anio: indicador.euskadi.anio,
          puesto: datos.puesto,
          total: datos.total,
          anterior: datos.anterior,
          siguiente: datos.siguiente,
          empatados: datos.empatados,
        },
        universo,
        paises,
      )
    : t.inicio.sinDatos;

  const puntos = indicador.serie_puesto[variante].filter((punto) => punto.universo === universo);

  const { anioPaises, sustitutos } = datos
    ? aniosResumen(datos)
    : { anioPaises: null, sustitutos: 0 };
  let lineaAnios = "";
  if (datos && anioPaises !== null && anioPaises !== datos.anio) {
    lineaAnios = formatear(t.inicio.anioEuskadiPaises, {
      euskadi: datos.anio,
      paises: anioPaises,
    });
    if (sustitutos > 0) {
      lineaAnios += ` · ${formatear(t.inicio.conSustitutos, { n: sustitutos })}`;
    }
  } else if (datos && sustitutos > 0) {
    lineaAnios = formatear(t.inicio.soloSustitutos, { n: sustitutos });
  }

  return `
    <div id="contenido-indicador">
      <p><a href="${escapar(urlRuta({ tipo: "inicio", locale: ruta.locale }))}">← ${escapar(t.indicador.volver)}</a></p>
      <h1>${escapar(nombre)}</h1>
      <p class="subtitulo">${escapar(unidad)}</p>
      <div class="controles">
        <div class="selector" role="group" aria-label="${escapar(t.inicio.selectorUniverso)}">${selector}</div>
        <label class="filtro">
          <input type="checkbox" id="filtro-tamano"${estado.tamano ? " checked" : ""} />
          ${escapar(t.inicio.filtroTamano)}
        </label>
      </div>
      <p class="frase">${escapar(frase)}</p>
      ${lineaAnios ? `<p class="anios">${escapar(lineaAnios)}</p>` : ""}
      <div id="grafico-ranking"><p class="estado">${escapar(t.comun.cargando)}</p></div>
      ${datos ? tablaVecinos(datos, indicador.decimales, ruta.locale, paises) : ""}
      ${
        puntos.length > 0
          ? `<section><h2>${escapar(t.indicador.evolucion)}</h2><div id="grafico-evolucion"><p class="estado">${escapar(t.comun.cargando)}</p></div></section>`
          : ""
      }
      ${ficha(ruta, indicador, datos, paises)}
      <section>
        <h2>${escapar(t.indicador.descargas)}</h2>
        <p>
          <a href="${escapar(urlDato(`indicadores/${indicador.id}.csv`))}" download>${escapar(t.indicador.csv)}</a>
          · <a href="${escapar(urlDato(`indicadores/${indicador.id}.json`))}" download>${escapar(t.indicador.json)}</a>
        </p>
      </section>
      <section>
        <button type="button" data-accion="compartir">${escapar(t.indicador.compartir)}</button>
        <span id="estado-compartir" role="status" aria-live="polite"></span>
      </section>
    </div>
  `;
}

async function compartir(locale: Locale): Promise<void> {
  const t = textos(locale);
  const estado = document.querySelector<HTMLElement>("#estado-compartir");
  try {
    await navigator.clipboard.writeText(window.location.href);
    if (estado) estado.textContent = t.indicador.copiado;
  } catch {
    if (estado) estado.textContent = window.location.href;
  }
}

export function conectarIndicador(ruta: Ruta, alCambiar: () => void): () => void {
  const main = document.querySelector("main");
  if (!main) return () => undefined;

  main.onclick = (evento) => {
    const boton = (evento.target as Element | null)?.closest<HTMLButtonElement>("[data-universo]");
    if (boton) {
      const universo = boton.dataset.universo;
      if (!esUniverso(universo)) return;
      const estado = leerEstadoInicio();
      escribirEstado(ruta, { universo, tamano: estado.tamano });
      focoPendiente = `[data-universo="${universo}"]`;
      alCambiar();
      return;
    }
    const accion = (evento.target as Element | null)?.closest<HTMLElement>(
      "[data-accion='compartir']",
    );
    if (accion) {
      void compartir(ruta.locale);
    }
  };

  main.onchange = (evento) => {
    const control = evento.target as HTMLInputElement;
    if (control.id !== "filtro-tamano") return;
    const estado = leerEstadoInicio();
    escribirEstado(ruta, { universo: estado.universo, tamano: control.checked });
    focoPendiente = "#filtro-tamano";
    alCambiar();
  };

  return () => {
    main.onclick = null;
    main.onchange = null;
  };
}
