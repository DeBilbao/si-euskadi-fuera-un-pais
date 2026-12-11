import "./styles.css";
import logoMarcaCabecera from "./marca/logo-marca-cabecera.svg";
import { montarEscalera } from "./componentes/escalera";
import { montarEvolucion } from "./componentes/evolucion";
import { montarGrafico } from "./componentes/grafico";
import {
  cargarComparacion,
  cargarIndicador,
  cargarManifest,
  cargarPaises,
  cargarResumen,
  esUniverso,
  type UniversoId,
} from "./datos";
import { escapar } from "./html";
import { formatear, type Locale, locales, textos } from "./i18n";
import { conectarIndicador, consumirFocoIndicador, htmlIndicador } from "./paginas/indicador";
import { conectarInicio, htmlInicio, leerEstadoInicio } from "./paginas/inicio";
import { htmlMetodologia } from "./paginas/metodologia";
import { iniciarRouter, parsearRuta, rutaEnIdioma, type Ruta, urlRuta } from "./router";

const app = document.querySelector<HTMLDivElement>("#app");
if (!app) {
  throw new Error("Falta el contenedor #app en index.html");
}
const raiz = app;

function ponerMeta(nombre: string, contenido: string, propiedad = false): void {
  const atributo = propiedad ? "property" : "name";
  let etiqueta = document.head.querySelector<HTMLMetaElement>(`meta[${atributo}="${nombre}"]`);
  if (!etiqueta) {
    etiqueta = document.createElement("meta");
    etiqueta.setAttribute(atributo, nombre);
    document.head.append(etiqueta);
  }
  etiqueta.content = contenido;
}

function actualizarMeta(
  locale: Locale,
  titulo: string,
  descripcion: string,
  tipo: "website" | "article",
): void {
  document.documentElement.lang = locale;
  document.title = titulo;
  ponerMeta("description", descripcion);
  ponerMeta("og:title", titulo, true);
  ponerMeta("og:description", descripcion, true);
  ponerMeta("og:type", tipo, true);
  ponerMeta("og:locale", locale === "eu" ? "eu_ES" : "es_ES", true);
  ponerMeta("og:site_name", textos(locale).comun.titulo, true);
}

function cabecera(ruta: Ruta): string {
  const t = textos(ruta.locale);
  const enlacesIdioma = locales
    .map((otro) => {
      const activo = otro === ruta.locale;
      return `<a href="${escapar(rutaEnIdioma(ruta, otro))}" hreflang="${otro}" lang="${otro}"${
        activo ? ' aria-current="page"' : ""
      }>${escapar(t.comun.idiomas[otro])}</a>`;
    })
    .join("");

  const inicio = ruta.tipo === "inicio" ? ' aria-current="page"' : "";
  const metodologia = ruta.tipo === "metodologia" ? ' aria-current="page"' : "";
  const [antes = "", ...resto] = t.comun.titulo.split("Euskadi");
  const textoMarca =
    resto.length > 0
      ? `${escapar(antes)}<strong class="marca__euskadi">Euskadi</strong>${escapar(
          resto.join("Euskadi"),
        )}`
      : escapar(t.comun.titulo);

  return `
    <a class="salto" href="#contenido">${escapar(t.comun.saltar)}</a>
    <header class="cabecera">
      <a class="marca" href="${escapar(urlRuta({ tipo: "inicio", locale: ruta.locale }))}">
        <img class="marca__logo" src="${escapar(logoMarcaCabecera)}" alt="" width="54" height="18" />
        <span class="marca__texto">${textoMarca}</span>
      </a>
      <nav class="navegacion" aria-label="${escapar(t.comun.navegacion)}">
        <a href="${escapar(urlRuta({ tipo: "inicio", locale: ruta.locale }))}"${inicio}>${escapar(t.comun.inicio)}</a>
        <a href="${escapar(urlRuta({ tipo: "metodologia", locale: ruta.locale }))}"${metodologia}>${escapar(t.comun.metodologia)}</a>
      </nav>
      <nav class="idiomas" aria-label="${escapar(t.comun.idioma)}">${enlacesIdioma}</nav>
    </header>
  `;
}

type Montaje = (raiz: HTMLElement) => Promise<(() => void) | void> | (() => void) | void;

interface Pagina {
  html: string;
  titulo: string;
  descripcion: string;
  tipo: "website" | "article";
  montar?: Montaje;
}

async function contenido(ruta: Ruta): Promise<Pagina> {
  const t = textos(ruta.locale);
  if (ruta.tipo === "inicio") {
    const [manifest, resumen, paises] = await Promise.all([
      cargarManifest(),
      cargarResumen(),
      cargarPaises(),
    ]);
    const estado = leerEstadoInicio();
    const comparacion = estado.compara ? await cargarComparacion(estado.compara) : undefined;
    return {
      titulo: t.comun.titulo,
      descripcion: t.inicio.descripcion,
      tipo: "website",
      html: `<div id="inicio">${htmlInicio(
        ruta,
        estado,
        resumen,
        paises,
        manifest.actualizado,
        comparacion,
      )}</div>`,
    };
  }
  if (ruta.tipo === "indicador") {
    try {
      const [indicador, paises] = await Promise.all([cargarIndicador(ruta.id), cargarPaises()]);
      const nombre = indicador.nombre[ruta.locale];
      const estado = leerEstadoInicio();
      const universo: UniversoId | undefined = esUniverso(estado.universo)
        ? estado.universo
        : undefined;
      const disponible = universo && indicador.universos[universo] ? universo : undefined;
      const elegido =
        disponible ?? (Object.keys(indicador.universos)[0] as UniversoId | undefined) ?? "mundo";
      const variante = estado.tamano ? "tamano_parecido" : "completo";
      const datos = indicador.universos[elegido]?.[variante];
      const puntos = indicador.serie_puesto[variante].filter((punto) => punto.universo === elegido);
      return {
        titulo: `${nombre} · ${t.comun.titulo}`,
        descripcion: formatear(t.indicador.metaDescripcion, { nombre }),
        tipo: "article",
        html: htmlIndicador(ruta, indicador, paises, estado),
        montar: async (contenedor) => {
          const divGrafico = contenedor.querySelector<HTMLElement>("#grafico-ranking");
          const divEvolucion = contenedor.querySelector<HTMLElement>("#grafico-evolucion");
          const limpiarGrafico =
            divGrafico && datos
              ? await montarGrafico(
                  divGrafico,
                  {
                    paises: datos.paises,
                    anio: datos.anio,
                    total: datos.total,
                    unidad: indicador.unidad[ruta.locale],
                    decimales: indicador.decimales,
                    locale: ruta.locale,
                    universo: elegido,
                    compara: estado.compara,
                  },
                  paises,
                )
              : undefined;
          const limpiarEvolucion =
            divEvolucion && puntos.length > 0
              ? await montarEvolucion(divEvolucion, {
                  puntos,
                  locale: ruta.locale,
                  universo: elegido,
                })
              : undefined;
          const inicio = indicador.serie_puesto.inicio[variante]?.[elegido];
          const limpiarEscalera =
            puntos.length > 0
              ? montarEscalera(contenedor, {
                  puntos,
                  inicio,
                  locale: ruta.locale,
                  paises,
                  decimales: indicador.decimales,
                  unidad: indicador.unidad[ruta.locale],
                })
              : undefined;
          const limpiarControles = conectarIndicador(ruta, () => {
            void render();
          });
          return () => {
            limpiarGrafico?.();
            limpiarEvolucion?.();
            limpiarEscalera?.();
            limpiarControles();
          };
        },
      };
    } catch {
      return {
        titulo: `${t.errores.noEncontrado} · ${t.comun.titulo}`,
        descripcion: t.errores.noEncontrado,
        tipo: "website",
        html: `
          <h1>${escapar(t.errores.noEncontrado)}</h1>
          <p><a href="${escapar(urlRuta({ tipo: "inicio", locale: ruta.locale }))}">${escapar(t.errores.volver)}</a></p>
        `,
      };
    }
  }
  if (ruta.tipo === "metodologia") {
    const manifest = await cargarManifest();
    return {
      titulo: `${t.metodologia.titulo} · ${t.comun.titulo}`,
      descripcion: t.metodologia.descripcion,
      tipo: "website",
      html: htmlMetodologia(ruta.locale, manifest),
    };
  }
  return {
    titulo: `${t.errores.noEncontrado} · ${t.comun.titulo}`,
    descripcion: t.errores.noEncontrado,
    tipo: "website",
    html: `
      <h1>${escapar(t.errores.noEncontrado)}</h1>
      <p><a href="${escapar(urlRuta({ tipo: "inicio", locale: ruta.locale }))}">${escapar(t.errores.volver)}</a></p>
    `,
  };
}

function pintar(ruta: Ruta, html: string): void {
  const t = textos(ruta.locale);
  raiz.innerHTML = `
    ${cabecera(ruta)}
    <main id="contenido">${html}</main>
    <footer class="pie">${escapar(t.comun.pie)}</footer>
  `;
  const main = raiz.querySelector("main");
  if (main) {
    main.onclick = null;
    main.onchange = null;
  }
}

let token = 0;
let limpiar: (() => void) | undefined;

async function render(): Promise<void> {
  const actual = ++token;
  limpiar?.();
  limpiar = undefined;
  const ruta = parsearRuta(window.location.pathname);
  const t = textos(ruta.locale);
  actualizarMeta(
    ruta.locale,
    t.comun.titulo,
    t.comun.subtitulo,
    ruta.tipo === "indicador" ? "article" : "website",
  );
  pintar(ruta, `<p class="estado" aria-live="polite">${escapar(t.comun.cargando)}</p>`);

  try {
    const pagina = await contenido(ruta);
    if (actual !== token) return;
    actualizarMeta(ruta.locale, pagina.titulo, pagina.descripcion, pagina.tipo);
    pintar(ruta, pagina.html);
    const foco = consumirFocoIndicador();
    if (foco) document.querySelector<HTMLElement>(foco)?.focus();
    try {
      const resultado = await pagina.montar?.(raiz);
      if (actual !== token) return;
      limpiar = typeof resultado === "function" ? resultado : undefined;
    } catch {
      // La página sigue siendo válida aunque el gráfico no se pueda montar.
    }
    if (ruta.tipo === "inicio") {
      conectarInicio(ruta);
    }
  } catch {
    if (actual !== token) return;
    actualizarMeta(ruta.locale, `${t.comun.error} · ${t.comun.titulo}`, t.comun.error, "website");
    pintar(
      ruta,
      `<h1>${escapar(t.comun.error)}</h1>
       <p><a href="${escapar(urlRuta({ tipo: "inicio", locale: ruta.locale }))}">${escapar(t.errores.volver)}</a></p>`,
    );
  }
}

iniciarRouter(() => {
  void render();
});
