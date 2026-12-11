import {
  cargarPaises,
  cargarResumen,
  esUniverso,
  formatearValor,
  nombrePais,
  UNIVERSOS,
  type Paises,
  type Resumen,
  type ResumenIndicador,
  type ResumenUniverso,
  type UniversoId,
} from "../datos";
import { formatearFecha } from "../fechas";
import { escapar } from "../html";
import { formatear, textos, type Locale } from "../i18n";
import { type Ruta, urlRuta } from "../router";

interface EstadoInicio {
  universo: UniversoId;
  tamano: boolean;
}

export function leerEstadoInicio(): EstadoInicio {
  const parametros = new URLSearchParams(window.location.search);
  const universo = parametros.get("universo");
  return {
    universo: esUniverso(universo) ? universo : "mundo",
    tamano: parametros.get("tamano") === "1",
  };
}

function queryEstado(estado: EstadoInicio): string {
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

function escribirEstado(ruta: Ruta, estado: EstadoInicio): void {
  const url = `${urlRuta({ tipo: "inicio", locale: ruta.locale })}${queryEstado(estado)}`;
  window.history.replaceState({}, "", url);
}

function enlaceIndicador(ruta: Ruta, indicador: ResumenIndicador, estado: EstadoInicio): string {
  return `${urlRuta({ tipo: "indicador", locale: ruta.locale, id: indicador.id })}${queryEstado(estado)}`;
}

function lineaVecinos(
  datos: ResumenUniverso,
  locale: Locale,
  paises: Paises | undefined,
  t: ReturnType<typeof textos>,
): string {
  const anterior = datos.anterior ? nombrePais(datos.anterior.iso3, locale, paises) : null;
  const siguiente = datos.siguiente ? nombrePais(datos.siguiente.iso3, locale, paises) : null;
  if (anterior && siguiente) {
    return formatear(t.inicio.entre, { anterior, siguiente });
  }
  if (anterior) {
    return formatear(t.inicio.porDetrasDe, { pais: anterior });
  }
  if (siguiente) {
    return formatear(t.inicio.porDelanteDe, { pais: siguiente });
  }
  return "";
}

function tarjeta(
  ruta: Ruta,
  indicador: ResumenIndicador,
  estado: EstadoInicio,
  paises: Paises | undefined,
): string {
  const t = textos(ruta.locale);
  const nombre = escapar(indicador.nombre[ruta.locale]);
  const unidad = escapar(indicador.unidad[ruta.locale]);
  const variante = estado.tamano ? "tamano_parecido" : "completo";
  const datos = indicador.universos[estado.universo];

  if (!datos) {
    const disponibles = Object.keys(indicador.universos)
      .map((universo) => t.inicio.universos[universo as UniversoId] ?? universo)
      .join(", ");
    const primerUniverso = Object.keys(indicador.universos)[0] ?? "mundo";
    const enlace = `${urlRuta({
      tipo: "indicador",
      locale: ruta.locale,
      id: indicador.id,
    })}?universo=${primerUniverso}`;
    return `
      <article class="tarjeta tarjeta--no-disponible">
        <h2><a href="${escapar(enlace)}">${nombre}</a></h2>
        <p class="estado">${escapar(formatear(t.inicio.disponibleSolo, { universo: disponibles }))}</p>
      </article>
    `;
  }

  const valores = datos[variante];
  const valor = formatearValor(valores.valor, indicador.decimales, ruta.locale);
  const puesto = formatear(t.inicio.puesto, {
    puesto: valores.puesto,
    total: valores.total,
  });
  const vecinos = lineaVecinos(valores, ruta.locale, paises, t);
  const empatados = valores.empatados
    .map((vecino) => nombrePais(vecino.iso3, ruta.locale, paises))
    .join(", ");
  const lineaEmpate = empatados
    ? `<p class="vecinos">${escapar(formatear(t.inicio.empatada, { paises: empatados }))}</p>`
    : "";
  const anio = formatear(t.inicio.anio, { anio: valores.anio });

  const ajustado = indicador.metodo_ajuste !== "ninguno";
  const explicacionAjuste =
    indicador.metodo_ajuste === "ratio" ? t.inicio.ajusteRatio : t.inicio.ajusteDiferencia;
  const lineaAjuste = ajustado
    ? `<p class="ajuste"><strong>${escapar(t.inicio.valorAjustado)}</strong>. ${escapar(explicacionAjuste)}</p>`
    : "";

  let lineaAnios = "";
  if (valores.anio_paises !== null && valores.anio_paises !== valores.anio) {
    lineaAnios = formatear(t.inicio.anioEuskadiPaises, {
      euskadi: valores.anio,
      paises: valores.anio_paises,
    });
    if (valores.sustitutos_paises > 0) {
      lineaAnios += ` · ${formatear(t.inicio.conSustitutos, { n: valores.sustitutos_paises })}`;
    }
  } else if (valores.sustitutos_paises > 0) {
    lineaAnios = formatear(t.inicio.soloSustitutos, {
      n: valores.sustitutos_paises,
    });
  }

  return `
    <article class="tarjeta">
      <h2><a href="${escapar(enlaceIndicador(ruta, indicador, estado))}">${nombre}</a></h2>
      <p class="valor">${escapar(valor)} <span class="unidad">${unidad}</span></p>
      <p class="puesto">${escapar(puesto)} · ${escapar(t.inicio.universos[estado.universo])}</p>
      ${vecinos ? `<p class="vecinos">${escapar(vecinos)}</p>` : ""}
      ${lineaEmpate}
      ${lineaAnios ? `<p class="anios">${escapar(lineaAnios)}</p>` : ""}
      ${lineaAjuste}
      <p class="anio">${escapar(anio)}</p>
    </article>
  `;
}

export function htmlInicio(
  ruta: Ruta,
  estado: EstadoInicio,
  resumen: Resumen,
  paises: Paises | undefined,
  actualizado: string,
): string {
  const t = textos(ruta.locale);
  const selector = UNIVERSOS.map(
    (universo) =>
      `<button type="button" data-universo="${universo}" aria-pressed="${universo === estado.universo}">${escapar(t.inicio.universos[universo])}</button>`,
  ).join("");
  const tarjetas = resumen.indicadores
    .map((indicador) => tarjeta(ruta, indicador, estado, paises))
    .join("");

  return `
    <h1>${escapar(t.inicio.titular)}</h1>
    <p class="subtitulo">${escapar(t.inicio.descripcion)}</p>
    <p class="actualizado">${escapar(
      formatear(t.comun.actualizado, {
        fecha: formatearFecha(actualizado, ruta.locale),
      }),
    )}</p>
    <div class="controles">
      <div class="selector" role="group" aria-label="${escapar(t.inicio.selectorUniverso)}">
        ${selector}
      </div>
      <label class="filtro">
        <input type="checkbox" id="filtro-tamano"${estado.tamano ? " checked" : ""} />
        ${escapar(t.inicio.filtroTamano)}
      </label>
    </div>
    <div id="rejilla" class="rejilla">${tarjetas}</div>
  `;
}

export function conectarInicio(ruta: Ruta): void {
  const main = document.querySelector("main");
  if (!main) return;
  let estado = leerEstadoInicio();

  const actualizar = async (nuevo: EstadoInicio, enfocar: "universo" | "tamano"): Promise<void> => {
    estado = nuevo;
    escribirEstado(ruta, estado);
    const [resumen, paises] = await Promise.all([cargarResumen(), cargarPaises()]);
    const contenedor = document.querySelector<HTMLDivElement>("#inicio");
    if (!contenedor) return;
    contenedor.innerHTML = htmlInicio(ruta, estado, resumen, paises, resumen.actualizado);
    const objetivo =
      enfocar === "tamano"
        ? document.querySelector<HTMLElement>("#filtro-tamano")
        : document.querySelector<HTMLElement>(`[data-universo="${estado.universo}"]`);
    objetivo?.focus();
  };

  main.onclick = (evento) => {
    const boton = (evento.target as Element | null)?.closest<HTMLButtonElement>("[data-universo]");
    if (!boton) return;
    const universo = boton.dataset.universo;
    if (!esUniverso(universo)) return;
    void actualizar({ ...estado, universo }, "universo");
  };

  main.onchange = (evento) => {
    const control = evento.target as HTMLInputElement;
    if (control.id !== "filtro-tamano") return;
    void actualizar({ ...estado, tamano: control.checked }, "tamano");
  };
}
