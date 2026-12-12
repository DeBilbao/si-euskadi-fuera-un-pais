# Registro de decisiones

> Una entrada por decisión no prevista en SPECS o METODOLOGIA. La más reciente arriba.
> Formato: fecha · decisión · motivo · quién decide.

## 2026-12-12 · Primera ejecución manual del workflow de datos

- **Ejecución**: run `48897908015` de «Actualizar datos», lanzada manualmente sobre `main`.
- **Resultado**: terminó correctamente y no encontró cambios en `data/public`, así que no abrió ninguna *pull request*, como estaba previsto. El despliegue en GitHub Pages funciona.
- **Acciones**: se actualizan todas las usadas por los workflows a versiones con Node 24: `actions/checkout@v7`, `astral-sh/setup-uv@v10.4.2`, `actions/setup-node@v7`, `actions/configure-pages@v6`, `actions/upload-pages-artifact@v5`, `actions/deploy-pages@v5` y `peter-evans/create-pull-request@v8`. Comprobado en el `action.yml` de cada versión.
- **Corrección**: `astral-sh/setup-uv` no publica el tag móvil `v10`, aunque la última release sea `v10.4.2`; se fija la versión exacta. El resto de acciones sí tienen tag móvil de su versión mayor.
- **Cierre**: con esta ejecución, las cinco tareas de la fase 4 quedan completas.
- **Decide**: José Ramón.

## 2026-12-12 · Comprobación de Lighthouse de la fase 4

- **Entorno**: `npm run preview -- --port 4173` con la base `/si-euskadi-fuera-un-pais/`, Chromium de Playwright en modo headless y Lighthouse en su configuración móvil por defecto.
- **Resultados**: portada ES **100 rendimiento / 100 accesibilidad**; portada EU **100 / 100**; ficha del IDH **96 / 100**. En escritorio, portada ES **100 / 100**.
- **Nota**: la primera ejecución en frío de la portada dio 81 de rendimiento por una tarea larga no atribuible de 771 ms; las ejecuciones siguientes dieron 100. Se anota para no confundir esa variación con una regresión del sitio.
- **Pendiente**: repetir la comprobación sobre la URL publicada en GitHub Pages cuando esté activo el despliegue.
- **Decide**: José Ramón.

## 2026-12-12 · Imágenes Open Graph generadas en el build

- **Decisión**: el *build* genera imágenes PNG de 1200 × 630 para la portada, la metodología y cada indicador, en castellano y euskera. Llevan la marca de la barra con el punto, el nombre del sitio, el nombre del indicador, el puesto, el valor con su unidad y el año con el universo. Usan `web/src/marca/skyline-capitales.svg` (Guggenheim, Peine del Viento y torre de Santa María) sin modificar el dibujo.
- **Datos**: el nombre, el puesto, el valor, la unidad y el año salen de `data/public/`. El universo es `mundo` si el indicador lo admite y, si no, el primero disponible. No hay cifras escritas a mano.
- **Metadatos**: cada página añade `og:image`, `og:image:width`, `og:image:height`, `og:image:alt`, `og:url` absoluto y `canonical`, con la URL pública `https://debilbao.github.io/si-euskadi-fuera-un-pais/`.
- **Dependencia**: `sharp` `^0.35.6` como dependencia de desarrollo. Solo se usa en el *build*; no llega al navegador.
- **Comprobado**: `npm run check` y `npm run build` en verde; se generan 24 PNG (inicio, metodología y 10 indicadores × 2 idiomas), todas de 1200 × 630, y el HTML apunta a la imagen y a la URL absoluta correctas. Revisadas visualmente `indicador-idh-es.png`, `indicador-riesgo_pobreza-eu.png` e `inicio-es.png`.
- **Afecta a**: `web/scripts/og.ts`, `rutas-html.ts`, `src/config-publicacion.ts`, `src/i18n/{es,eu}.json`, `web/package.json`, `web/package-lock.json`, `web/tsconfig.json`, `web/src/marca/LEEME.md` y `TAREAS.md`.
- **Decide**: José Ramón.

## 2026-12-12 · Bloqueo de indexación hasta cerrar la fase 5

- **Decisión**: mientras no estén revisados el euskera y la metodología, todas las páginas llevan `<meta name="robots" content="noindex">`. El *build* genera un `robots.txt` con `Allow: /`, **no** con `Disallow: /`: si se bloquea el rastreo, los buscadores no pueden leer la meta `noindex` y podrían listar las URL sin contenido; además se bloquearían los lectores de vistas previas de redes sociales. El único interruptor sigue siendo `NOINDEX` en `web/src/config-publicacion.ts`: al ponerlo en `false` se retira la meta de todas las páginas.
- **Motivo**: evitar que los buscadores indexen una versión provisional con textos en euskera pendientes de revisión, sin impedir que lean la directiva ni que las redes sociales generen la vista previa.
- **Comprobado**: el HTML generado para la portada, la metodología y cada indicador contiene la meta; `dist/robots.txt` contiene `User-agent: *` y `Allow: /`.
- **Pendiente (fase 5)**: cambiar `NOINDEX` a `false` tras las dos revisiones y comprobar que desaparece la meta. El `robots.txt` puede seguir permitiendo el acceso.
- **Afecta a**: `web/src/config-publicacion.ts`, `web/scripts/rutas-html.ts` y `TAREAS.md`.
- **Decide**: José Ramón.

## 2026-12-12 · Workflow mensual de datos y omisión del SHDI

- **Decisión**: `actualizar-datos.yml` se ejecuta el día 5 de cada mes a las 06:00 UTC y manualmente. Guarda una copia de `data/public`, ejecuta `sieuskadi actualizar --informe`, genera un Markdown con los cambios de puesto y las incidencias, y abre o actualiza una PR en la rama `actualizacion-datos` solo si hay cambios. Usa `GITHUB_TOKEN` con permisos `contents: write` y `pull-requests: write`.
- **SHDI**: si falta el CSV de Global Data Lab, `sieuskadi actualizar` marca el indicador como `omitido`, conserva su JSON y su CSV publicados, y sigue con el resto. El comando termina con éxito; el cuerpo de la PR explica que el IDH no se ha actualizado. Así el workflow no falla porque los CSV del SHDI no se versionan y no existen en GitHub Actions.
- **Informe**: `sieuskadi informe` compara los `manifest.json` y los JSON de indicadores antes y después. Solo lee datos publicados; no calcula puestos ni valores nuevos.
- **Comprobado en local** con `SIEUSKADI_GDL_DIR` apuntando a un directorio vacío: 9 exportados, 1 omitido, 0 errores, salida 0, `idh.json` byte a byte intacto y PR con la incidencia del SHDI.
- **Ajustes manuales en GitHub**: (1) Pages debe usar **GitHub Actions** como fuente; (2) hay que permitir que GitHub Actions cree *pull requests*.
- **Afecta a**: `.github/workflows/actualizar-datos.yml`, `pipeline/src/sieuskadi/{proceso,cli,informe}.py`, `pipeline/src/sieuskadi/fuentes/gdl.py`, `exportar.py`, pruebas y `TAREAS.md`.
- **Decide**: José Ramón.

## 2026-12-11 · Renombrado del repositorio a `si-euskadi-fuera-un-pais`

- **Decisión**: el repositorio pasa de `si-euskadi-opencode` a `DeBilbao/si-euskadi-fuera-un-pais`. Se actualizan las referencias del README y del script `scripts/crear-repo.sh` (nombre por defecto) y se fija `base: "/si-euskadi-fuera-un-pais/"` en `web/vite.config.ts`, porque la web se publicará en `https://debilbao.github.io/si-euskadi-fuera-un-pais/`.
- **Motivo**: el nombre anterior aludía a la herramienta de desarrollo y no al producto. La base de Vite deriva del nombre del repositorio en GitHub Pages y las rutas de datos, banderas, marca y manifiesto ya usan `BASE_URL`.
- **Comprobado**: `npm run check` y `npm run build` en verde; el HTML generado referencia `/si-euskadi-fuera-un-pais/` y cada ruta conserva su `index.html`.
- **Afecta a**: `README.md`, `scripts/crear-repo.sh`, `web/vite.config.ts` y este registro.
- **Decide**: José Ramón.

## 2026-12-11 · Marcas de España y del país comparado fuera de la barra

- **Decisión**: la marca de España se dibuja encima de la barra y la del país comparado debajo, en lugar de atravesarla o compartir el centro con el punto de Euskadi. Así las tres marcas se ven siempre, incluso cuando los tres valores están muy próximos (por ejemplo, la tasa de paro con Estonia).
- **Afecta a**: `inicio.ts` y `styles.css`.
- **Decide**: José Ramón.

## 2026-12-11 · Evolución y escalera sincronizadas

- **Decisión**: el gráfico de evolución del puesto se dibuja junto a la escalera (a la izquierda en escritorio y encima en móvil) con el puesto 1 arriba. Comparten un único estado: reproducir avanza el cursor del gráfico y la escalera; pulsar o activar con teclado un año del gráfico salta la escalera a ese año. El gráfico se dibuja como SVG propio para controlar el cursor, el foco y el clic sin recalcular la escala en el navegador.
- **Movimiento**: la escalera mantiene fija la franja de puestos y anima el desplazamiento de los países con una transición breve; con `prefers-reduced-motion` no hay animación ni reproducción automática.
- **Afecta a**: `escalera.ts` (sustituye a `evolucion.ts`), `indicador.ts`, `main.ts` y `styles.css`.
- **Decide**: José Ramón.

## 2026-12-11 · Portada por temas e iconos Lucide

- **Decisión**: la portada agrupa las tarjetas por tema y el catálogo (`config/indicadores.yaml`) guarda para cada indicador el `tema` con su nombre en castellano y euskera. El orden del catálogo fija el orden de los grupos y de las tarjetas.
- **Iconos**: se usa la colección libre **Lucide** (https://lucide.dev), licencia **ISC**, en su variante de línea de 24 × 24. Los SVG se copian en línea en `web/src/iconos.ts` para no añadir una dependencia en tiempo de ejecución; no se redibujan. Cada indicador declara su `icono` en el catálogo (`heart`, `hand-coins`, `banknote`, `flask-conical`, `briefcase`, `user-x`, `heart-pulse`, `graduation-cap`, `users`, `baby`) y la tarjeta lo muestra junto al título.
- **Afecta a**: `config/indicadores.yaml`, `exportar.py`, `datos.ts`, `iconos.ts`, `inicio.ts`, `styles.css`, `i18n` y `data/public`.
- **Decide**: José Ramón.

## 2026-12-11 · Marca propia del proyecto

- **Decisión**: la marca de «Si Euskadi fuera un país» es un **diseño propio del proyecto**, sin licencias de terceros. Los originales viven en `web/src/marca/`; no se redibujan ni se modifican. `logo-marca-cabecera.svg` se usa en la cabecera junto al nombre en HTML, con «Euskadi» en `#0E5A3A` y peso 700.
- **Publicación**: en el *build* se copian a la raíz pública `favicon.ico`, `favicon.svg`, `favicon-16.png`, `favicon-32.png`, `apple-touch-icon.png`, `icon-192.png`, `icon-512.png` y `manifest.webmanifest`. Se excluyen `vista-previa-marca.png` y `favicon-pequeno.svg`. El manifiesto usa rutas relativas para funcionar también bajo la base de GitHub Pages.
- **Afecta a**: `main.ts`, `styles.css`, `index.html`, `scripts/copiar-marca.mjs`, `package.json`, `.gitignore` y `.prettierignore`.
- **Decide**: José Ramón.

## 2026-12-11 · Escala de barras de la escalera

- **Decisión**: las barras de la escalera se normalizan entre el mínimo y el máximo de toda la serie, no desde cero, para que las diferencias se vean también en indicadores con valores muy próximos (IDH). Cada barra muestra su valor al final y una nota visible indica el valor en que empieza la escala («Barras desde 0,766 índice (0–1)»).
- **Motivo**: una escala desde cero deja todas las barras casi llenas en el IDH y no permite leer la carrera anual.
- **Afecta a**: `escalera.ts`, `styles.css`, `data/public/indicadores` (`valor` por escalón) y `DECISIONES.md`.
- **Decide**: José Ramón.

## 2026-12-11 · Correcciones de revisión de la fase 3b

- **Portada**: tarjetas compactas con el puesto como dato principal («12.º de 189»), valor y unidad debajo; una fila de tres tarjetas cabe en 1280 × 800. Leyenda Euskadi/España una sola vez sobre la rejilla.
- **Barra**: relleno verde firme, parte vacía muy clara, marcas de país sutiles y punto de Euskadi más grande. Sigue siendo un solo color.
- **Nombres**: se usa `alt-short` de CLDR para Hong Kong, Macao y Palestina; para el resto se mantiene el nombre completo (evita siglas como «RU»).
- **Frase**: el catálogo añade `nombre_valor` y `unidad_frase`; la frase queda «Con un IDH de 0,947 en 2023, Euskadi estaría en el puesto 8 de los 27 países de la UE con datos, entre Finlandia y Eslovenia».
- **Parecido**: formato «Finlandia: 0,948 en 2023», sin paréntesis anidados.
- **Escalera**: cada fila exporta su `valor` y dibuja una barra normalizada entre el mínimo y el máximo de la serie, para que la animación sea una carrera visible. Se quita la etiqueta «Euskadi» de la derecha.
- **Ranking**: puntos en una sola línea, sin dispersión vertical; etiquetas de Euskadi, España y país comparado en carriles distintos.
- **Decide**: José Ramón.

## 2026-12-11 · Comprobaciones de la fase 3b

- **Accesibilidad**: `axe-core` da **0 violaciones** en portada ES/EU, IDH UE-27 con comparación, gasto y metodología a 360 px. `lang` correcto en cada página.
- **Rendimiento**: Lighthouse en local con Chromium headless: portada ES **99 rendimiento / 100 accesibilidad**, indicador IDH **100 / 100**, portada EU **99 / 100**.
- **Peso**: JS inicial 60,1 KB (19,6 gzip), CSS 9,0 KB (2,5 gzip), `resumen.json` 2,9 KB gzip; cada indicador añade unos 5–7 KB gzip por la escalera. Las banderas se cargan bajo demanda.
- **Movimiento reducido**: comprobado que el punto no anima y la escalera muestra directamente 2023 sin autoplay.
- **Decide**: José Ramón.

## 2026-12-11 · Banderas SVG y comparación

- **Banderas**: SVG de `flag-icons` 7.8.0, licencia MIT (© Panayiotis Lipiridis), copiados desde `node_modules` en `predev`/`prebuild` a `web/public/banderas`. La ikurriña es un SVG propio de dominio público, con proporción 14:25. `JG` (Islas del Canal) no tiene bandera libre: se usa un cuadrado neutro, nunca una bandera inventada. No se usan emojis.
- **Carga**: solo se piden las banderas visibles (`loading="lazy"`); no se incluyen en el JS inicial. En el gráfico de ranking se muestran en la leyenda de Euskadi, España y el país comparado, no en los 200 puntos.
- **Comparación**: el selector vive en la URL (`?compara=ISO3`), aparece en portada y ficha, y muestra Euskadi y el país elegido lado a lado. La portada carga los JSON de indicador solo al elegir país y los cachea; no se crea un fichero de datos duplicado.
- **Movimiento**: el punto de la escala y la escalera se desactivan con `prefers-reduced-motion: reduce`; la escalera no se reproduce automáticamente.
- **Decide**: José Ramón.

## 2026-12-11 · Escala de posición, país parecido y escalera

- **Escala de tarjeta**: izquierda = último puesto, derecha = primero. El relleno nace en la izquierda y llega hasta el punto de Euskadi. `posicion_pct` y `posicion_espana_pct` son iguales al porcentaje de países estrictamente por detrás, sin contar empatados; así el relleno y el punto coinciden. En indicadores `neutral` no hay relleno ni frase de porcentaje; solo puesto y total.
- **País parecido**: se elige por diferencia absoluta de valor en el universo y variante activos, con empate resuelto por ISO3. No se usa un índice compuesto ni se interpreta como similitud sustantiva.
- **Escalera histórica**: cada año exporta 5 países por encima, Euskadi y 5 por debajo. La serie empieza en el primer año con al menos el 50 % del total de países del año más reciente (METODOLOGIA §3.6), para no comparar rankings con muy pocos países. El umbral se calcula en el pipeline y el JSON guarda `serie_puesto.inicio`.
- **Afecta a**: `ranking.py`, `exportar.py`, `data/public`, `METODOLOGIA.md` y la web. El método sube a **1.1** porque cambia el inicio de la serie histórica.
- **Decide**: José Ramón.

## 2026-12-11 · Fechas en euskera con regla propia

- **Decisión**: no se usa `Intl` para las fechas en euskera, porque devuelve la plantilla genérica «2026(e)ko abenduaren 11(a)». `formatearFechaEuskera` produce «2026ko abenduaren 11»: sufijo **`-eko`** cuando el año termina en 1 o 5, o en 10, 30, 50, 70 o 90 (2021eko, 2025eko, 2030eko); **`-ko`** en el resto (2020ko, 2024ko, 2026ko), incluidos los años terminados en **11, 31, 51, 71 o 91** («hamaika»: 2011ko, 2031ko, 2091ko). El día va sin sufijo.
- **Aplicado en**: portada, ficha, metodología y fechas de consulta de fuentes.
- **Pruebas**: se añade **Vitest** como dependencia de desarrollo, `npm test` a la CI y casos para 2000, 2010, 2020, 2021, 2024, 2025, 2026, 2030, 2011, 2031, 2041 y 2091, además de fechas completas.
- **Motivo**: evitar una forma agramatical y dejar una regla reproducible y comprobada.
- **Afecta a**: `web/src/fechas.ts`, `inicio.ts`, `indicador.ts`, `metodologia.ts`, `package.json` y CI.
- **Decide**: José Ramón.

## 2026-12-11 · Valores ajustados y años sustitutos visibles

- **Decisión**: el resumen de tarjetas incluye `metodo_ajuste`, `valor_original`, `unidad_original`, `anio_paises` y `sustitutos_paises`. Las tarjetas marcan «Valor ajustado» con una explicación breve cuando el método es `ratio` o `diferencia`, y muestran «Euskadi X · países Y» cuando el año de los países difiere del de Euskadi. La ficha enseña el valor original con su unidad original y las fechas en formato largo localizado.
- **Motivo**: evitar que un valor ajustado (7,2 % de paro, 73.058 USD PPA) se confunda con el dato oficial de Euskadi (7,3 %, 45.800 PPS) y explicar por qué la tarjeta no coincide con el último dato publicado.
- **Afecta a**: `exportar.py`, `ranking.py`, `data/public/resumen.json`, `inicio.ts`, `indicador.ts` e i18n.
- **Decide**: José Ramón.

## 2026-12-11 · Países faltantes con motivo

- **Decisión**: cada universo exporta `faltantes` con el motivo `sin_datos` (no aparece en la fuente para ese indicador) o `sin_anio` (tiene datos, pero no en el año de referencia ni en los dos anteriores). La ficha muestra la lista con el nombre y el motivo, abierta si hay cinco o menos.
- **Motivo**: un total menor que el universo debe poder explicarse; por ejemplo, Malta no tiene SHDI en el IDH y el total de UE-27 baja a 27.
- **Afecta a**: `ranking.py`, `exportar.py`, `indicador.ts` y SPECS §5.5.
- **Decide**: José Ramón.

## 2026-12-11 · Revisión móvil y accesibilidad

- **Comprobado**: capturas con Firefox headless a **360, 768 y 1280 px** de la portada, la página de indicador y la metodología; `axe-core` da **0 violaciones** en `/es/`, `/eu/`, `/es/indicador/idh/` y `/es/metodologia/` a 360 px; `lang` correcto en cada página.
- **Ajustes**: `main` pasa a 64 rem para aprovechar escritorio (3 columnas a 1280), la ficha técnica se apila a menos de 480 px, las etiquetas del gráfico se separan, la tabla de vecinos elimina la columna de sustituto (se marca con `*` y una nota) y las tarjetas no disponibles dejan de usar opacidad para no bajar el contraste.
- **Accesibilidad**: enlace de salto, foco visible, botones y enlaces nativos, `aria-pressed` en selectores, tablas con `th scope`, gráficos con tabla equivalente oculta y `aria-live` en cargas y estado de compartir.
- **Decide**: José Ramón.

## 2026-12-11 · Página de indicador y estado en la URL

- **Decisión**: la página de indicador reutiliza `?universo` y `?tamano` de la URL, muestra el ranking, los vecinos, la evolución, la ficha técnica (método, valor original/comparable, control con su año, advertencias, contrastes y fuentes), las descargas y un botón para copiar el enlace. Al cambiar de universo o filtro se vuelve a renderizar la página y se conserva el foco en el control usado.
- **Motivo**: coherencia con la portada y enlaces compartibles; la ficha reúne toda la trazabilidad que exige SPECS §4.2.
- **Afecta a**: `web/src/paginas/indicador.ts`, `main.ts`, `componentes/evolucion.ts` y `posiciones.ts`.
- **Decide**: José Ramón.

## 2026-12-11 · Gráfico de ranking con Observable Plot

- **Decisión**: el gráfico de ranking se carga solo en la página de indicador, con `import()` dinámico de Observable Plot. Es una tira horizontal de puntos con jitter determinista, Euskadi y España resaltadas, tooltip y una tabla equivalente oculta para lectores de pantalla.
- **Motivo**: Plot pesa unos 131 KB gzip y no debe cargarse en la portada; la tabla oculta garantiza una alternativa accesible sin duplicar la vista visible.
- **Afecta a**: `web/src/componentes/grafico.ts`, `main.ts` y `styles.css`.
- **Decide**: José Ramón.

## 2026-12-11 · Estado de la portada en la URL

- **Decisión**: el universo y el filtro de tamaño se guardan en la URL (`?universo=ue27&tamano=1`) y la portada consume `resumen.json` y los rankings precalculados. Los indicadores que no admiten el universo elegido no desaparecen: muestran «Disponible solo en…».
- **Motivo**: los enlaces son compartibles y la web no filtra ni recalcula nada en el navegador.
- **Afecta a**: `web/src/paginas/inicio.ts`, `router.ts` y `resumen.json`.
- **Decide**: José Ramón.

## 2026-12-11 · Datos copiados al build, sin duplicarlos en git

- **Decisión**: `web/scripts/copiar-datos.mjs` copia `data/public` a `web/public/data` en `predev` y `prebuild`. `web/public/data` está en `.gitignore` y `.prettierignore`; la única copia versionada es `data/public`.
- **Motivo**: la web necesita servir los JSON y CSV desde su propio `dist`, pero duplicar los datos en git obligaría a mantener dos versiones. La copia se regenera en cada build.
- **Comprobado**: `npm run build` genera `dist/data` (24 ficheros) y `vite preview` sirve `manifest.json`, `resumen.json`, `paises.json`, los JSON de indicadores y los CSV.
- **Afecta a**: `web/package.json`, `web/scripts/copiar-datos.mjs`, `.gitignore` y `web/.prettierignore`.
- **Decide**: José Ramón.

## 2026-12-11 · Rutas con HTML estático por ruta

- **Decisión**: el build genera un HTML por ruta (`/es/`, `/eu/`, metodología y cada indicador) mediante `web/scripts/rutas-html.ts`, con `lang`, título, descripción y metadatos Open Graph. La navegación interna sigue siendo JavaScript con History API y el router propio.
- **Motivo**: cada URL responde 200 en GitHub Pages sin depender de un `404.html`, y los metadatos se sirven sin ejecutar JavaScript. Se evita además un SPA con redirecciones.
- **Afecta a**: `vite.config.ts`, `web/scripts/rutas-html.ts`, `web/src/router.ts`, `web/src/main.ts` y `web/src/i18n/`.
- **Pendiente (fase 4)**: `og:url`, imagen Open Graph y `base` definitivo de GitHub Pages.
- **Decide**: José Ramón.

## 2026-12-11 · Node 24 para la web

- **Decisión**: el proyecto pasa a **Node 24**. `web/.nvmrc` fija `24`, `web/package.json` declara `engines.node = "24.x"` y la CI usa `node-version: "24"`. El README pide Node.js 24.
- **Motivo**: Node 20 dejó de tener soporte en abril de 2026. El equipo usa Node 24.24.0 mediante `nvm`; el Node 26 de Homebrew estaba roto y se ha retirado.
- **Comprobado**: `npm install`, `npm run check` y `npm run build` pasan con Node 24.24.0 y npm 11.21.3.
- **Sustituye a**: la entrada «Node 20 fijado para la web».
- **Decide**: José Ramón.

## 2026-12-11 · Nombres de país desde CLDR 46

- **Fuente**: Unicode CLDR, paquete `cldr-json`, etiqueta **`release-46`** (CLDR 46); ficheros `cldr-localenames-full/main/{es,eu}/territories.json`.
- **Licencia**: **Unicode License V3**.
- **Mapa**: `web/src/datos/nombres-paises.json`, generado por `scripts/generar-nombres-paises.py`. El propio JSON lleva `_meta` con versión, etiqueta, fuente, licencia, script y fecha de generación.
- **Códigos sin nombre en CLDR**: `CHI` (Channel Islands, `iso2` `JG` en el Banco Mundial; **no** es China) se añade a mano como «Islas del Canal» / «Kanaleko uharteak», marcado `_revisar`. `XKX` (Kosovo) resuelve por `XK` y no necesita entrada manual.
- **Respaldo**: el nombre de la fuente de `paises.json` solo se usa si aparece un código nuevo sin entrada en el mapa.
- **Pendiente**: revisión humana de los nombres en euskera en la fase 5.
- **Decide**: José Ramón.

## 2026-12-11 · Nombres de país: CLDR empaquetado, no `Intl.DisplayNames`

- **Comprobado**: `Intl.DisplayNames` está soportado en Chrome 81+, Firefox 86+ y Safari 14.1+ (MDN). En V8/Deno, `supportedLocalesOf(["eu"])` devuelve `[]` y los nombres caen al español; `XK` sí devuelve «Kosovo», pero `XKX` y `CHI` lanzan `RangeError` porque la API solo acepta ISO2. CLDR sí tiene nombres en euskera (`ES` = «Espainia», `FR` = «Frantzia», `XK` = «Kosovo»).
- **Decisión**: la web usará un mapa CLDR empaquetado con `nombre_es` y `nombre_eu`; `data/public/paises.json` aporta `iso2` y el nombre de la fuente como respaldo para códigos no ISO o desconocidos. No se dependerá de `Intl.DisplayNames`.
- **Motivo**: garantizar el euskera en todos los navegadores y evitar diferencias de datos ICU entre Chrome, Firefox y Safari.
- **Afecta a**: capa de datos de la web y `paises.json`.
- **Decide**: José Ramón.

## 2026-12-11 · Datos precalculados para la web

- **Decisión**: `exportar.py` genera `decimales`, rankings y series en dos variantes (`completo` y `tamano_parecido`) para cada universo, un `resumen.json` compacto para las tarjetas y un `paises.json` con ISO2 y nombre de la fuente. La web solo elige la variante; no filtra ni recalcula.
- **Motivo**: el filtro de tamaño debe aplicar exactamente las reglas de METODOLOGIA y la portada no debe cargar los 10 JSON completos.
- **Afecta a**: `exportar.py`, `proceso.py`, SPECS §5.5 y `data/public/`.
- **Decide**: José Ramón.

## 2026-12-11 · Comprobación manual de la ejecución real (fase 2)

- **PIB per cápita PPA**: comprobados en Eurostat `nama_10r_2gdp` (2024) Euskadi **45.800** PPS/hab y España **36.400** PPS/hab, y en el Banco Mundial `NY.GDP.PCAP.PP.CD` España **58.064** USD PPA. El ratio da **73.058** USD PPA para Euskadi. Cuadra.
- **IDH**: Euskadi **0,947** en 2023 comprobado en la tabla del SHDI de Global Data Lab; España **0,918** confirmado con el informe del PNUD. Eustat da **0,948** (contraste informativo, no fuente principal). Cuadra.
- **`gasto_id`**: se mantiene la regla de §3.5 (año de referencia 2024, 99 en el mundo, 68 sustitutos). El control de coherencia se calcula en 2023 (0,43 %, `ok`).
- **Decide**: José Ramón.

## 2026-12-11 · Control de coherencia en el último año común

- **Decisión**: si en el año de referencia falta el dato de España en la fuente mundial, el control de coherencia se calcula en el **último año común** a las dos fuentes (España regional y España mundial). El JSON indica ese año en `control_coherencia.anio` y lo explica en `detalle`. Si no hay ningún año común, se marca `no_aplica`.
- **Motivo**: en `gasto_id` el año de referencia es 2024, pero la serie mundial de España termina en 2023. Marcar `no_aplica` ocultaba una comparación que sí se puede hacer con un año anterior; calcularla en 2023 da 0,43 % (`ok`) y deja claro qué año se ha usado.
- **Afecta a**: METODOLOGIA §4, `coherencia.py`, `ranking.py`, `exportar.py`, el JSON de `gasto_id` y SPECS §5.5.
- **Decide**: José Ramón.

## 2026-12-11 · Año de referencia de `gasto_id`: se aplica la regla de §3.5

- **Corrección**: la entrada «Año de referencia también con ajuste `ninguno`» extendía §3.5 a todos los métodos. No era lo que dice la metodología. Se revierte: con ajuste `ninguno`, el año de referencia es el **último año de Euskadi** (2024 para `gasto_id`) y los países usan años sustitutos si hace falta.
- **Comparación de las dos opciones** (mundo / UE-27 / OCDE, con Euskadi incluida en el total):

  | Opción | Mundo | Sustitutos mundo | UE-27 | Sustitutos UE-27 | OCDE | Sustitutos OCDE | Puesto |
  | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
  | 2024 (regla actual) | 99 | 68 | 28 | 27 | 37 | 34 | 16 / 7 / 14 |
  | 2023 (año común) | 103 | 18 | 28 | 0 | 38 | 2 | 16 / 7 / 14 |

- **Decisión**: se aplica la regla tal como está (2024). La opción 2023 daría más países y menos sustitutos, pero exigiría un cambio de método y usaría un dato anterior de Euskadi sin alterar el puesto. No se adopta.
- **Afecta a**: METODOLOGIA §3.5, `ranking.py` y el JSON de `gasto_id`.
- **Decide**: José Ramón.

## 2026-12-11 · Kosovo: GDL `XKO` se traduce a ISO3 `XKX`

- **Decisión**: en `transformar.py`, el código `XKO` del SHDI se traduce a `XKX` mediante `geo.gdl_a_iso3`. Es el único código nacional del SHDI que no coincide con el ISO3 del Banco Mundial.
- **Motivo**: el universo `mundo` se define con los metadatos del Banco Mundial (`XKX`); sin la traducción, Kosovo quedaba fuera y el total del `idh` era 188 (187 países + Euskadi) en vez de 189 (188 + Euskadi).
- **Afecta a**: `geo.py`, `transformar.py` y el JSON del `idh`.
- **Decide**: José Ramón.

## 2026-12-11 · Población en el JSON para el filtro de tamaño

- **Decisión**: cada entrada de `paises` incluye `poblacion`, la población del país en el año de referencia según el Banco Mundial. Euskadi lleva `null` porque el filtro de tamaño no la excluye nunca.
- **Motivo**: el filtro de 1 a 10 millones de SPECS §4.1 se aplica en la web y necesita la población; sin este campo, el JSON no basta para reproducirlo.
- **Afecta a**: `ranking.py`, `exportar.py`, SPECS §5.5 y el CSV público.
- **Decide**: José Ramón.

## 2026-12-11 · Formato de los ficheros públicos

- **Decisión**:
  - `advertencias` se exporta como lista de pares `{es, eu}`.
  - Cada entrada de `paises` incluye `es_euskadi` para que la web destaque a Euskadi sin depender del código.
  - El CSV de cada indicador es una tabla larga por universo y país, con columnas `universo, iso3, valor, anio, anio_sustituto, puesto, es_euskadi, poblacion`.
  - `manifest.json` incluye `version_metodo`, `actualizado` y, por indicador, `id`, `nombre`, `unidad`, `sentido`, `universos`, `archivo` y `csv`.
  - Las fuentes citan URL y fecha de consulta; la fecha sale de `data/raw/manifest.json` y, para el SHDI manual, de la fecha de ejecución.
- **Motivo**: SPECS §5.5 no fijaba la forma de las advertencias ni del CSV; el manifiesto necesita rutas explícitas para que la web cargue cada indicador.
- **Afecta a**: `exportar.py`, SPECS §5.5 y la web (fase 3).
- **Decide**: José Ramón.

## 2026-12-11 · Serie histórica sobre el universo completo

- **Decisión**: `serie_puesto` se calcula para cada universo admitido y para todos los años comparables (Euskadi, España regional y España mundial), sobre el universo completo. El filtro de tamaño parecido no altera la serie histórica; es una vista del ranking actual.
- **Motivo**: el esquema JSON tiene una serie por universo (`{anio, universo, puesto, total}`) y no distingue filtros; además, el filtro es una opción de lectura de la página, no del método.
- **Afecta a**: `ranking.py` y `exportar.py` (fase 2).
- **Decide**: José Ramón.

## 2026-12-11 · Año de referencia también con ajuste `ninguno` · **sustituida**

- **Sustituida** por la entrada «Año de referencia de `gasto_id`: se aplica la regla de §3.5».
- **Decisión**: el año de referencia es el último año común a Euskadi, España regional y España mundial **para todos los métodos**, no solo para `ratio` y `diferencia`. Si la fuente mundial no llega al último año de Euskadi, se retrocede a ese año común.
- **Motivo**: evita que, cuando la fuente mundial va por detrás, todos los países entren como año sustituto y se comparen años distintos. Es el caso de `gasto_id`, ya decidido en la fase 1: Euskadi llega a 2024, pero la serie mundial de España solo a 2023, así que el ranking se hace a 2023.
- **Afecta a**: METODOLOGIA §3.5 y `ranking.py` (fase 2).
- **Decide**: José Ramón.

## 2026-12-11 · Redondeo del ranking: mitad hacia arriba

- **Decisión**: los valores se redondean a los `decimales` publicados con `ROUND_HALF_UP` antes de ordenar y asignar puestos, tanto para Euskadi como para los países.
- **Motivo**: el redondeo bancario de Python puede dar un resultado distinto al esperado en los empates; la mitad hacia arriba es la convención habitual y deja el puesto reproducible.
- **Afecta a**: `ranking.py` y `exportar.py` (fase 2).
- **Decide**: José Ramón.

## 2026-12-11 · Filtro de tamaño parecido: España y Euskadi siempre

- **Decisión**: el filtro de 1 a 10 millones de habitantes se aplica a los países del universo, pero **España y Euskadi se mantienen siempre** como referencias. Los países sin dato de población en el año de referencia quedan fuera del filtro.
- **Motivo**: METODOLOGIA §5 dice que España siempre aparece en el ranking; Euskadi es el sujeto de la comparación. Sin ellos, el filtro dejaría la página sin referencia.
- **Afecta a**: `ranking.py` (fase 2).
- **Decide**: José Ramón.

## 2026-12-11 · Contraste del IDH con Eustat

- **Decisión**: se mantiene **Global Data Lab (SHDI)** como fuente principal del `idh`. Se añade un contraste informativo con **Eustat**: **0,948** para Euskadi en 2023 (**puesto 12**), frente al **0,947** del SHDI. El dato se guarda en `config/indicadores.yaml` (`contrastes`) con enlace a la nota del 27/05/2025 y se exportará en el JSON del indicador; no entra en el cálculo ni en el ranking.
- **Comprobado**: España 2023 = **0,918**, confirmado con el informe del PNUD. Nota de Eustat: https://es.eustat.eus/elementos/ele0024400/la-ca/not0024470_c.html
- **Motivo**: ofrecer a la web una referencia oficial vasca con la misma metodología, sin cambiar la fuente que garantiza la comparabilidad con los países.
- **Nota**: es un valor externo citado, no calculado por el pipeline; por eso queda documentado aquí y en el YAML con su URL y fecha de consulta.
- **Decide**: José Ramón.

## 2026-12-11 · Euskadi en la tabla larga: código `ES21`

- **Decisión**: en la tabla larga de `transformar.py`, Euskadi se identifica con `ES21` (NUTS 2) en la columna `geo_iso3`, porque no tiene ISO3 propio y usar `ESP` la confundiría con España. La columna `fuente` distingue la serie regional de la mundial cuando España aparece dos veces.
- **Motivo**: TAREAS fija `geo_iso3` sin prever una región; `ES21` es el código oficial que ya usa el resto del pipeline.
- **Afecta a**: `transformar.py`, `ranking.py` y `exportar.py` (fase 2).
- **Decide**: José Ramón.

## 2026-12-11 · Huellas SHA-256 de los CSV del SHDI

- **Decisión**: se registran las huellas de los dos ficheros manuales que usa la fase 2, tal como están en `data/raw/gdl/`:
  - `Subnational HDI Data v10.2.csv` · 13.464.984 bytes · `2013c5b766149873988684acabe72459e1c4525bfac80d17e10bb7bbb9a526d9`
  - `Subnational HDI Labels v10.2.csv` · 4.832 bytes · `264a30e21a1c82c80e8f51a97d7ebd574762a5b7c2832069ee9bfd697014bdbb`
- **Motivo**: el SHDI no se descarga desde el pipeline, así que no queda registrado en `data/raw/manifest.json`. Estas huellas hacen comprobable que la ejecución usa exactamente los ficheros acordados.
- **Decide**: José Ramón.

## 2026-12-11 · Vecinos con empate y lista `empatados`

- **Decisión**: en el ranking, «anterior» y «siguiente» son el primer país por delante y por detrás **con un valor distinto** al de Euskadi. Los países que comparten puesto con Euskadi se publican en una lista `empatados` dentro de cada universo (`[{iso3, valor}]`), para que la frase resumen pueda decir «empatada con…». Si no hay vecino con valor distinto, el campo se omite.
- **Motivo**: con empates, el país contiguo en la lista puede tener el mismo valor y la frase «entre X e Y» sería engañosa.
- **Afecta a**: METODOLOGIA §6, esquema JSON de SPECS §5.5 y `ranking.py` (fase 2).
- **Decide**: José Ramón.

## 2026-12-11 · Orden de los indicadores neutrales

- **Decisión**: `fecundidad` y `poblacion` se ordenan de mayor a menor valor para asignar el puesto, sin lenguaje de mejor o peor. Los empates siguen la regla general de METODOLOGIA §6.
- **Motivo**: METODOLOGIA §6 dice «posición por tamaño» pero no fija el sentido; el descendente es el habitual en las tablas de población y permite leer la evolución entre años sin invertir el orden.
- **Afecta a**: `ranking.py` (fase 2).
- **Decide**: José Ramón.

## 2026-12-11 · Etiquetas del SHDI para documentar las columnas

- **Decisión**: se conserva `Subnational HDI Labels v10.2.csv` junto al fichero de datos en `data/raw/gdl/` y se usa solo para documentar el significado de las columnas que lee el pipeline (`isocode3`, `country`, `year`, `gdlcode`, `level`, `region`, `shdi`, `lifexp`, `esch`, `lgnic`, `pop`). El pipeline no lo lee ni lo interpreta como dato.
- **Motivo**: trazabilidad y comprensión del fichero; el CSV de datos no trae diccionario propio.
- **Decide**: José Ramón.

## 2026-12-11 · Node 20 fijado para la web · **sustituida**

- **Sustituida** por la entrada «Node 24 para la web».
- **Decisión**: `web/package.json` declara `engines.node = "20.x"` y `web/.nvmrc` fija `20`, la misma versión que usa la CI. El equipo local tiene Node 26; con `nvm use` dentro de `web/` se cambia a la esperada.
- **Motivo**: dejar escrita la versión de referencia y evitar diferencias entre local y CI.
- **Decide**: José Ramón.

## 2026-12-11 · Esperanza de vida 2023: la caché da 83,8 para España

- **Comprobado**: `demo_r_mlifexp` (`sex=T`, `age=Y_LT1`, `unit=YR`), con datos actualizados el **2026-12-10**, da para 2023 **ES = 83,8** y **ES21 = 84,5**; para 2024, **ES = 84,0** y **ES21 = 84,7**. La misma consulta en SDMX-CSV devuelve exactamente lo mismo, y la tabla nacional `demo_mlexpec` (`sex=T`, `age=Y_LT1`) también da España **83,8 en 2023** y **84,0 en 2024**.
- **Conclusión**: no hay revisión ni diferencia entre la tabla regional y la nacional. El **84,0** corresponde a **2024** (el dato que confirmamos juntos), no a 2023. Por tanto se mantiene la explicación del orden invertido: los 83,8 y 84,5 del sondeo inicial eran España y Euskadi en 2023, asignados al revés.
- **Si en el navegador aparece 84,0 para 2023**: sería otra combinación de edad o sexo, u otra vintage del dataset; conviene anotar la URL exacta para compararla. Con la API actual no se reproduce.
- **Decide**: José Ramón.

## 2026-12-11 · Fecundidad: un decimal

- **Decisión**: `fecundidad` publica **1 decimal** (antes 2), porque Eurostat y el Banco Mundial dan 2024 con un solo decimal (`1.1`). Publicar 1,10 sugeriría una precisión que la fuente no tiene.
- **Efecto en el ranking**: los valores se redondean a 1 decimal antes de ordenar (METODOLOGIA §6), así que Euskadi, España y los países empatados a 1,1 comparten puesto.
- **Decide**: José Ramón.

## 2026-12-11 · Confirmación visual de los valores y origen del desajuste inicial

- **Confirmado por la persona responsable** en el navegador de datos de Eurostat: esperanza de vida 2024 **ES21 = 84,7** y **ES = 84,0**; tasa de paro 2025 **ES21 = 7,3** y **ES = 10,5**. Coincide con el lector y con la respuesta SDMX-CSV.
- **Qué falló en la comprobación inicial**: el primer sondeo leyó el vector plano suponiendo que el orden de los valores seguía el de la URL (`geo=ES21&geo=ES`). Eurostat ordena las categorías por código, así que `ES` ocupa la posición 0 y `ES21` la 1: los valores de 2023 estaban **intercambiados** en el informe (83,8 era España y 84,5 Euskadi). No había ningún error en los datos, sino en la lectura del sondeo.
- **Por qué no afecta al pipeline**: el lector no usa el orden de la petición, sino `dimension.<dim>.category.index`, que dice qué posición ocupa cada código. El *fixture* real de `demo_r_mlifexp` tiene `ES: 0, ES21: 1` y las pruebas fijan ES21 = 84,7 y ES = 84,0.
- **Cobertura nueva**: prueba `test_el_orden_de_las_categorias_manda_sobre_el_de_la_peticion`, con un dataset cuyo índice de `geo` va al revés que la URL.
- **Decide**: José Ramón.

## 2026-12-11 · Fecundidad: filtro de unidad y dimensiones abiertas

- **Decisión**: `fecundidad` fija `unit: NR` (número). El dataset `demo_r_find2` tiene dos unidades (`NR` y `YR`) y solo `NR` trae datos para `TOTFERRT`; sin filtro, Eurostat decidía por nosotros.
- **Valores 2024** (dos decimales del catálogo): Euskadi **1,10**, España regional **1,10**, España mundial **1,10**. Coinciden porque cada fuente publica 2024 con un decimal: Eurostat devuelve `1.1` para `ES21` y `ES`, y el Banco Mundial `1.1` para `ESP` (campo `decimal: 1`). En 2023 las series se separan —Eurostat `ES21 = 1,15` y `ES = 1,12`—, lo que confirma que son tres series independientes que redondean al mismo valor en 2024, no una copia.
- **Fuentes**: Euskadi y España regional de `demo_r_find2` (`indic_de=TOTFERRT`, `unit=NR`, NUTS 2); España mundial de `SP.DYN.TFRT.IN` (Banco Mundial, estimación de población).
- **Cobertura nueva**: `verificar` avisa si algún filtro deja una dimensión con más de una categoría (`eurostat.dimensiones_abiertas`). Se auditaron los 12 usos de datasets de Eurostat del catálogo y, tras añadir `unit: NR`, ninguno queda con dimensiones abiertas.
- **Decide**: José Ramón.

## 2026-12-11 · Filtros ausentes y aviso de coherencia en `verificar`

- **Decisión 1**: la fuente mundial de `estudios_superiores` no declaraba filtros y Eurostat devolvía la primera categoría de cada dimensión (España 14,9 % en vez de 42,4 %). Se copian los filtros de la fuente regional (`sex=T`, `age=Y25-64`, `isced11=ED5-8`, `unit=PC`). Además, `pib_pc_ppa` declara `coherencia: { no_aplica: true }` porque la fuente regional está en PPS y la mundial en dólares internacionales.
- **Decisión 2**: `sieuskadi verificar` añade un aviso **no bloqueante** cuando el valor de España en la fuente regional y en la mundial difieren más de los umbrales (5 % / 15 %) en el mismo año. No sustituye al control de METODOLOGIA §4, que se implementa en la fase 2.
- **Motivo**: la primera versión de `verificar` solo comprobaba que existiera dato, y un filtro ausente pasaba desapercibido. El aviso lo habría detectado (184,6 % de diferencia).
- **Decide**: José Ramón.

## 2026-12-11 · Contraste del lector JSON-stat con Eurostat

- **Decisión**: además de las pruebas sintéticas, el lector se contrasta con la misma consulta servida en **SDMX-CSV** (otra serialización de la misma fuente) para dos indicadores, y el contraste queda como prueba permanente con los dos ficheros guardados en `pipeline/tests/fixtures/eurostat/`.
- **Esperanza de vida** (`demo_r_mlifexp`, `sex=T`, `age=Y_LT1`, `unit=YR`):
  - Consulta SDMX-CSV: `https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/demo_r_mlifexp/A.YR.T.Y_LT1.ES21+ES?startPeriod=2015&format=SDMX-CSV`
  - Navegador de datos: `https://ec.europa.eu/eurostat/databrowser/view/demo_r_mlifexp/default/table?lang=en`
  - Valores: **ES21 84,7** y **ES 84,0** en 2024. El lector JSON-stat da exactamente lo mismo en las 20 celdas desde 2015.
- **Tasa de paro** (`lfst_r_lfu3rt`, `sex=T`, `age=Y15-74`, `isced11=TOTAL`, `unit=PC`):
  - Consulta SDMX-CSV: `https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/lfst_r_lfu3rt/A.TOTAL.T.Y15-74.PC.ES21+ES?startPeriod=2015&format=SDMX-CSV`
  - Navegador de datos: `https://ec.europa.eu/eurostat/databrowser/view/lfst_r_lfu3rt/default/table?lang=en`
  - Valores: **ES21 7,3** y **ES 10,5** en 2025 (ambos con marca `d`). Coinciden en las 22 celdas desde 2015, incluida la marca de estado.
- **Resultado**: cero discrepancias en las 42 celdas comparadas. Los dos ficheros de cada indicador (JSON-stat y SDMX-CSV) están en `pipeline/tests/fixtures/eurostat/` y una prueba falla si el lector deja de coincidir.
- **Pendiente**: confirmación visual de esos cuatro valores en el navegador de datos por parte de la persona responsable (el navegador es una aplicación JavaScript y no se puede leer desde el pipeline).
- **Decide**: José Ramón.

## 2026-12-11 · Universos verificados (UE-27 y OCDE)

- **Decisión**: se confirman las listas de `config/universos.yaml` y se marcan `verificado: true` con fecha 2026-12-11. No hubo cambios.
- **Fuentes consultadas**: 27 Estados miembros según `https://european-union.europa.eu/principles-countries-history/eu-countries_en`; 38 miembros de la OCDE según `https://www.oecd.org/en/about/members-partners.html` (Costa Rica fue el último en incorporarse, 2021; los países en proceso de adhesión no cuentan como miembros).
- **Motivo**: el universo `ue27` se usa en tres indicadores y el `ocde` en siete; un miembro de más o de menos cambia el total `M` y el puesto.
- **Decide**: José Ramón.

## 2026-12-11 · Verificación de los 10 indicadores de fase 1

- **Decisión**: los códigos y filtros candidatos del catálogo se confirman contra las APIs y se marcan `verificado: true` (solo los de fase 1; el de PISA sigue en `false`). Ningún código hubo que cambiarlo.
- **Resultado** (`uv run sieuskadi verificar`, 10 de 10 en `ok`; último año con dato):

| Indicador | Regional | Mundial | ES21 | España reg. | España mund. | Año común |
| --- | --- | --- | --- | --- | --- | --- |
| idh | SHDI `ESPr104` | SHDI nacional | 2023 | 2023 | 2023 | 2023 |
| pib_pc_ppa | `nama_10r_2gdp` | `NY.GDP.PCAP.PP.CD` | 2024 | 2024 | 2025 | 2024 |
| esperanza_vida | `demo_r_mlifexp` | `SP.DYN.LE00.IN` | 2024 | 2024 | 2024 | 2024 |
| tasa_paro | `lfst_r_lfu3rt` | `SL.UEM.TOTL.ZS` | 2025 | 2025 | 2025 | 2025 |
| gasto_id | `rd_e_gerdreg` | `GB.XPD.RSDV.GD.ZS` | 2024 | 2025 | 2023 | 2023 |
| estudios_superiores | `edat_lfse_04` | `edat_lfse_04` | 2025 | 2025 | 2025 | 2025 |
| riesgo_pobreza | `ilc_peps11n` | `ilc_peps01n` | 2025 | 2025 | 2025 | 2025 |
| fecundidad | `demo_r_find2` | `SP.DYN.TFRT.IN` | 2024 | 2024 | 2024 | 2024 |
| poblacion | `demo_r_d2jan` | `SP.POP.TOTL` | 2025 | 2025 | 2025 | 2025 |
| tasa_empleo | `lfst_r_lfe2emprt` | `lfsi_emp_a` | 2025 | 2025 | 2025 | 2025 |

- **Etiquetas comprobadas**: los títulos de cada dataset de Eurostat coinciden con el indicador pedido (renta, esperanza de vida, paro por nivel educativo, I+D por sector, población por nivel educativo, AROPE, fecundidad, población y empleo), y cada filtro resuelve a la categoría prevista (`Total`, `From 15 to 74 years`, `Tertiary education (levels 5-8)`…).
- **Observaciones para la fase 2**:
  - `pib_pc_ppa`: la fuente regional está en PPS por habitante y la mundial en dólares internacionales; el control de coherencia será `no_aplica` (METODOLOGIA §4) y el ajuste por ratio cancela las unidades.
  - `gasto_id`: España regional llega a 2025 pero la serie mundial solo a 2023; el año de referencia será 2023 (METODOLOGIA §3.5).
  - `riesgo_pobreza`: los dos datasets existen para `ES21` y `ES`; al ser distintos, el control de coherencia se aplica.
  - `fecundidad`: confirmado `demo_r_find2` con `indic_de=TOTFERRT`.
- **Decide**: José Ramón.

## 2026-12-11 · Global Data Lab: descarga manual y código de Euskadi

- **Decisión**: el SHDI se descarga **a mano** desde la web de Global Data Lab (la descarga anónima devuelve HTTP 403) y se deja en `data/raw/gdl/`. El pipeline no lo descarga ni usa rutas alternativas. Versión usada: **10.2** (13 de mayo de 2026), DOI `https://doi.org/10.34973/qbpx-by38`.
- **Código de Euskadi**: `ESPr104` («Pais Vasco», nivel `Subnat`); el nivel nacional de España es `ESPt`. Último año del fichero: **2023**. El `gdlcode` y el año se leen del propio CSV, no se escriben a mano.
- **Motivo**: SPECS §5.1 obliga a parar si una fuente pide registro; la persona responsable ha descargado el fichero y lo ha puesto en la caché.
- **Pendiente (fase 4)**: comprobar si desde el DOI se puede descargar sin registro para automatizar la actualización mensual.
- **Decide**: José Ramón.

## 2026-12-11 · Lector JSON-stat 2.0 propio

- **Decisión**: el pipeline lee JSON-stat 2.0 con un módulo propio (`pipeline/src/sieuskadi/fuentes/eurostat.py`) en vez de añadir `pyjstat`. Convierte el vector plano a tabla larga, conserva las marcas de estado (`p`, `e`, `b`) y trata los huecos como ausencia de dato.
- **Motivo**: evita una dependencia y permite controlar explícitamente el orden de dimensiones, los valores dispersos y las marcas. Cubierto con pruebas sobre una respuesta sintética y, en la casilla de *fixtures*, sobre respuestas reales.
- **Verificación manual pendiente**: para al menos dos indicadores se comparará el valor del lector con el que muestra el navegador de datos de Eurostat para `ES21` y `ES`; la URL y el valor visto se anotarán aquí.
- **Decide**: José Ramón.

## 2026-12-11 · Pila técnica de la v1

- **Decisión**: Python 3.12 gestionado con `uv`; Node 20; dependencias fijadas en `pipeline/pyproject.toml`:
  `httpx==0.29.0`, `pandas==3.1.2`, `pydantic==2.14.4`, `pyyaml==6.0.4`, `typer==0.29.3`;
  desarrollo: `pytest==9.2.0`, `ruff==0.17.7`. Web: Vite + TypeScript estricto + Observable Plot + Prettier.
- **Motivo**: son las versiones estables disponibles en el momento de arrancar; fijarlas deja el entorno reproducible. El intérprete del sistema es 3.13, así que `uv` instala y fija 3.12 para no depender de la máquina.
- **Pendiente**: las versiones exactas de las dependencias de la web se fijan en `web/package-lock.json` al instalarlas (misma fecha).
- **Decide**: José Ramón.

## 2026-12-11 · Control de coherencia cuando la fuente es la misma

- **Decisión**: si el dataset de la fuente mundial es el mismo que el regional, el control de coherencia se marca `no_aplica` (comparar España consigo misma no aporta información). Si son datasets distintos (caso de `riesgo_pobreza`, `ilc_peps11n` regional frente a `ilc_peps01n` nacional), el control **sí** se aplica comparando el dato de España en ambos.
- **Motivo**: METODOLOGIA §4 no cubría el caso de fuente única; sin esta regla el control daría siempre 0 % y ocultaría desniveles reales entre datasets.
- **Afecta a**: `estudios_superiores`, `riesgo_pobreza` y `tasa_empleo` (fase 1). Se implementa en fase 2.
- **Decide**: José Ramón.

## 2026-12-11 · Advertencia de edades en la tasa de paro

- **Decisión**: `tasa_paro` publica una advertencia visible que explica que Eurostat mide la población de 15 a 74 años y el Banco Mundial usa una estimación modelizada de la OIT para 15 años o más, además de aplicar el ajuste por diferencia.
- **Motivo**: son definiciones distintas; el ajuste corrige el nivel pero no la diferencia de población de referencia.
- **Decide**: José Ramón.

## 2026-12-11 · Versión del método

- **Decisión**: `version_metodo` arranca en `"1.0"` y sube (minor) cada vez que un cambio de método altere alguna cifra publicada; el cambio se explica en este registro.
- **Motivo**: SPECS §5.4 y METODOLOGIA §8 lo citan sin definir su valor inicial ni cuándo cambia.
- **Decide**: José Ramón.

## 2026-12-11 · Aclaraciones de alcance

- **Decisión**: la mención a `CLAUDE.md` en SPECS §6.1 no aplica a este repositorio y se ignora. Las imágenes Open Graph se deciden en la fase 4. "Entre 8 y 10 indicadores" es un objetivo revisable en la fase 2: si algún indicador queda en estado `bloqueo`, se revisa entonces sin bajar el listón de comparabilidad.
- **Motivo**: evitar trabajo sobre ficheros o requisitos que no forman parte de esta v1.
- **Decide**: José Ramón.

## 2026-12-11 · Especificación inicial

- **Decisión**: arrancar con 10 indicadores en fase 1 (ver `config/indicadores.yaml`), tres universos (Mundo, UE-27, OCDE) y método de ancla nacional para PIB per cápita y tasa de paro.
- **Motivo**: priorizar indicadores con dato regional NUTS 2 en Eurostat y equivalente nacional fiable; el IDH subnacional de Global Data Lab permite una comparación directa con el mismo método.
- **Pendiente**: verificar códigos de dataset y filtros (fase 1); elegir licencia (fase 5); revisión del euskera (fase 5).
- **Decide**: José Ramón.
