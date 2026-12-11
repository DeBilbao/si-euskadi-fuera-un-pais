import {
  cargarComparacion,
  cargarPaises,
  cargarResumen,
  esIso3,
  esUniverso,
  formatearValor,
  nombrePais,
  UNIVERSOS,
  type Comparacion,
  type Paises,
  type Resumen,
  type ResumenIndicador,
  type ResumenUniverso,
  type UniversoId,
} from "../datos";
import { bandera } from "../banderas";
import { formatearFecha } from "../fechas";
import { escapar } from "../html";
import { formatear, textos, type Locale } from "../i18n";
import { type Ruta, urlRuta } from "../router";

interface EstadoInicio {
  universo: UniversoId;
  tamano: boolean;
  compara: string | null;
}

export function leerEstadoInicio(): EstadoInicio {
  const parametros = new URLSearchParams(window.location.search);
  const universo = parametros.get("universo");
  const compara = parametros.get("compara");
  return {
    universo: esUniverso(universo) ? universo : "mundo",
    tamano: parametros.get("tamano") === "1",
    compara: esIso3(compara) ? compara : null,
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
  if (estado.compara) {
    parametros.set("compara", estado.compara);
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

function nombreConBandera(iso3: string, locale: Locale, paises: Paises | undefined): string {
  return `<span class="pais-con-bandera">${bandera(iso3, paises)}${escapar(
    nombrePais(iso3, locale, paises),
  )}</span>`;
}

function lineaVecinos(
  datos: ResumenUniverso,
  locale: Locale,
  paises: Paises | undefined,
  t: ReturnType<typeof textos>,
): string {
  const anterior = datos.anterior ? nombreConBandera(datos.anterior.iso3, locale, paises) : null;
  const siguiente = datos.siguiente ? nombreConBandera(datos.siguiente.iso3, locale, paises) : null;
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

function lineaComparacion(
  indicador: ResumenIndicador,
  estado: EstadoInicio,
  valores: ResumenUniverso,
  locale: Locale,
  paises: Paises | undefined,
  comparacion: Comparacion | undefined,
  t: ReturnType<typeof textos>,
): string {
  if (!estado.compara) return "";
  const nombre = `<span class="pais-con-bandera">${bandera(
    estado.compara,
    paises,
  )}${escapar(nombrePais(estado.compara, locale, paises))}</span>`;
  const variante = estado.tamano ? "tamano_parecido" : "completo";
  const dato = comparacion?.[indicador.id]?.[estado.universo]?.[variante];
  if (!dato) {
    return `<p class="comparacion-carta">${nombre}: ${escapar(t.inicio.comparaSinDatos)}</p>`;
  }
  const valor = formatearValor(dato.valor, indicador.decimales, locale);
  const puesto = formatear(t.inicio.puesto, { puesto: dato.puesto, total: valores.total });
  return `<p class="comparacion-carta">${nombre} ${escapar(valor)} ${escapar(
    indicador.unidad[locale],
  )} · ${escapar(puesto)}</p>`;
}

function escalaPosicion(
  indicador: ResumenIndicador,
  datos: ResumenUniverso,
  t: ReturnType<typeof textos>,
  comparado: { posicion_pct: number } | null,
): string {
  const neutral = indicador.sentido === "neutral";
  const posicion = datos.posicion_pct;
  const espana = datos.posicion_espana_pct;
  const etiqueta = neutral
    ? formatear(t.inicio.escalaNeutral, { puesto: datos.puesto, total: datos.total })
    : formatear(t.inicio.escalaAria, {
        puesto: datos.puesto,
        total: datos.total,
        pct: datos.porcentaje_por_detras,
      });
  const texto = neutral
    ? ""
    : `<p class="escala__texto">${escapar(
        formatear(t.inicio.porDelantePct, { pct: datos.porcentaje_por_detras }),
      )}</p>`;
  return `
    <div class="escala${neutral ? " escala--neutral" : ""}" role="img" aria-label="${escapar(etiqueta)}">
      <div class="escala__barra" style="--posicion: ${posicion}%; --total: ${datos.total}">
        <span class="escala__relleno" aria-hidden="true"></span>
        <span class="escala__marcas" aria-hidden="true"></span>
        ${
          espana === null
            ? ""
            : `<span class="escala__espana" style="left: ${espana}%" aria-hidden="true"></span>`
        }
        ${
          comparado
            ? `<span class="escala__comparado" style="left: ${comparado.posicion_pct}%" aria-hidden="true"></span>`
            : ""
        }
        <span class="escala__punto" style="left: ${posicion}%" aria-hidden="true"><span>${datos.puesto}</span></span>
      </div>
      ${texto}
    </div>
  `;
}

function tarjeta(
  ruta: Ruta,
  indicador: ResumenIndicador,
  estado: EstadoInicio,
  paises: Paises | undefined,
  comparacion: Comparacion | undefined,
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
  const comparado =
    estado.compara && estado.compara !== "ESP" && estado.compara !== "ES21"
      ? (comparacion?.[indicador.id]?.[estado.universo]?.[variante] ?? null)
      : null;
  const valor = formatearValor(valores.valor, indicador.decimales, ruta.locale);
  const ordinal = formatear(t.inicio.ordinal, { n: valores.puesto });
  const deTotal = formatear(t.inicio.deTotal, { total: valores.total });
  const vecinos = lineaVecinos(valores, ruta.locale, paises, t);
  const empatados = valores.empatados
    .map((vecino) => nombreConBandera(vecino.iso3, ruta.locale, paises))
    .join(", ");
  const lineaEmpate = empatados
    ? `<p class="vecinos">${formatear(t.inicio.empatada, { paises: empatados })}</p>`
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
      <div class="tarjeta__cifras">
        <p class="puesto-grande">
          <span class="puesto-grande__num">${escapar(ordinal)}</span>
          <span class="puesto-grande__de">${escapar(deTotal)}</span>
          <span class="puesto-grande__universo">· ${escapar(t.inicio.universos[estado.universo])}</span>
        </p>
        <p class="valor">${escapar(valor)} <span class="unidad">${unidad}</span></p>
      </div>
      ${escalaPosicion(indicador, valores, t, comparado)}
      ${lineaComparacion(indicador, estado, valores, ruta.locale, paises, comparacion, t)}
      <div class="tarjeta__detalle">
        ${vecinos ? `<p class="vecinos">${vecinos}</p>` : ""}
        ${lineaEmpate}
        ${lineaAnios ? `<p class="anios">${escapar(lineaAnios)}</p>` : ""}
        ${lineaAjuste}
        <p class="anio">${escapar(anio)}</p>
      </div>
    </article>
  `;
}

export function htmlInicio(
  ruta: Ruta,
  estado: EstadoInicio,
  resumen: Resumen,
  paises: Paises | undefined,
  actualizado: string,
  comparacion?: Comparacion,
): string {
  const t = textos(ruta.locale);
  const selector = UNIVERSOS.map(
    (universo) =>
      `<button type="button" data-universo="${universo}" aria-pressed="${universo === estado.universo}">${escapar(t.inicio.universos[universo])}</button>`,
  ).join("");
  const opciones = paises
    ? Object.keys(paises)
        .sort((a, b) =>
          nombrePais(a, ruta.locale, paises).localeCompare(
            nombrePais(b, ruta.locale, paises),
            ruta.locale,
          ),
        )
        .map(
          (iso3) =>
            `<option value="${escapar(iso3)}"${iso3 === estado.compara ? " selected" : ""}>${escapar(
              nombrePais(iso3, ruta.locale, paises),
            )}</option>`,
        )
        .join("")
    : "";
  const selectorComparacion = paises
    ? `<label class="filtro filtro--comparacion">
        <span>${escapar(t.inicio.comparaTitulo)}</span>
        <select id="selector-comparacion">
          <option value="">${escapar(t.inicio.comparaNinguno)}</option>
          ${opciones}
        </select>
      </label>`
    : "";
  const tarjetas = resumen.indicadores
    .map((indicador) => tarjeta(ruta, indicador, estado, paises, comparacion))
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
      ${selectorComparacion}
    </div>
    <p class="escala-global-leyenda">
      <span class="escala__clave escala__clave--euskadi"></span>${escapar(t.inicio.euskadi)}
      <span class="escala__clave escala__clave--espana"></span>${escapar(t.inicio.espana)}
      ${
        estado.compara && estado.compara !== "ESP"
          ? `<span class="escala__clave escala__clave--comparado"></span><span class="pais-con-bandera">${bandera(
              estado.compara,
              paises,
            )}${escapar(nombrePais(estado.compara, ruta.locale, paises))}</span>`
          : ""
      }
    </p>
    <div id="rejilla" class="rejilla">${tarjetas}</div>
  `;
}

export function conectarInicio(ruta: Ruta): void {
  const main = document.querySelector("main");
  if (!main) return;
  let estado = leerEstadoInicio();

  const actualizar = async (
    nuevo: EstadoInicio,
    enfocar: "universo" | "tamano" | "compara",
  ): Promise<void> => {
    estado = nuevo;
    escribirEstado(ruta, estado);
    const [resumen, paises, comparacion] = await Promise.all([
      cargarResumen(),
      cargarPaises(),
      estado.compara ? cargarComparacion(estado.compara) : Promise.resolve(undefined),
    ]);
    const contenedor = document.querySelector<HTMLDivElement>("#inicio");
    if (!contenedor) return;
    contenedor.innerHTML = htmlInicio(
      ruta,
      estado,
      resumen,
      paises,
      resumen.actualizado,
      comparacion,
    );
    const objetivo =
      enfocar === "tamano"
        ? document.querySelector<HTMLElement>("#filtro-tamano")
        : enfocar === "compara"
          ? document.querySelector<HTMLElement>("#selector-comparacion")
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
    const control = evento.target as HTMLInputElement | HTMLSelectElement;
    if (control.id === "filtro-tamano" && control instanceof HTMLInputElement) {
      void actualizar({ ...estado, tamano: control.checked }, "tamano");
      return;
    }
    if (control.id === "selector-comparacion" && control instanceof HTMLSelectElement) {
      void actualizar({ ...estado, compara: control.value || null }, "compara");
    }
  };
}
