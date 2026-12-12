# TAREAS — Plan por fases

> El agente trabaja de arriba abajo, una casilla cada vez, y marca `[x]` al terminar.
> Al acabar cada fase, se detiene y pide conformidad antes de seguir.

## Fase 0 — Arranque del proyecto

- [x] Añadir a `docs/DECISIONES.md` una entrada con la pila técnica concreta (versiones de Python, Node y librerías principales).
- [x] Crear `pipeline/` con `pyproject.toml` (paquete `sieuskadi`, Python 3.12, dependencias: httpx, pandas, pydantic, pyyaml, typer; desarrollo: pytest, ruff) y un CLI vacío con los comandos `verificar` y `actualizar`.
- [x] Crear `web/` con Vite + TypeScript estricto, Observable Plot y Prettier; página "Hola" en `/es/` y `/eu/`.
- [x] Crear `data/public/.gitkeep`, `data/raw/` y `data/interim/` (estas dos ignoradas por git).
- [x] Workflow `.github/workflows/ci.yml`: `ruff`, `pytest`, `npm run check`, `npm run build` en cada *push* y *pull request*.
- [x] Comprobar que todo pasa en local y en CI.

## Fase 1 — Verificar fuentes

- [x] Módulo `geo.py`: conversión Eurostat (2 letras, con `EL` para Grecia) ↔ ISO3, y lista de economías del Banco Mundial excluyendo agregados.
- [x] Cliente Eurostat (`fuentes/eurostat.py`) con lector JSON-stat 2.0 y caché en `data/raw/`.
- [x] Cliente Banco Mundial (`fuentes/worldbank.py`) con paginación y caché.
- [x] Lector Global Data Lab SHDI (`fuentes/gdl.py`). Si la descarga requiere registro o aceptación de condiciones, **parar y pedirlo a la persona**.
- [x] Comando `sieuskadi verificar`: para cada indicador de fase 1, comprueba dataset, filtros y existencia de dato para `ES21` y `ES` (o `ESP`), e informa del último año disponible en cada fuente.
- [x] Corregir en `config/indicadores.yaml` los códigos o filtros que no funcionen y marcar `verificado: true`. Anotar cada cambio en DECISIONES.
- [x] Verificar `config/universos.yaml` (UE-27 y OCDE actuales) y marcar fecha.
- [x] Guardar respuestas reales recortadas como *fixtures* en `pipeline/tests/fixtures/`.
- [x] Entregar a la persona una tabla resumen: indicador · fuente regional · fuente mundial · último año común · estado.

## Fase 2 — Proceso de datos

- [x] `transformar.py`: todo a tabla larga `geo_iso3 | anio | valor | estado | fuente`.
- [x] `ajustar.py`: métodos `ninguno`, `ratio`, `diferencia` (METODOLOGIA §2), con pruebas de cada uno usando cifras inventadas.
- [x] Control de coherencia (METODOLOGIA §4) con estados `ok`, `aviso`, `bloqueo`, `no_aplica`.
- [x] `ranking.py`: universos, filtro de tamaño parecido, año de referencia y año sustituto, sentido, empates y vecinos (METODOLOGIA §3, §5, §6). Pruebas de cada regla.
- [x] Serie histórica del puesto de Euskadi (si hay al menos 5 años comparables).
- [x] `exportar.py`: un JSON por indicador con el esquema de SPECS §5.5, un CSV equivalente y `manifest.json`. Validación con modelos `pydantic`.
- [x] Comando `sieuskadi actualizar` de principio a fin.
- [x] Ejecutarlo con datos reales, revisar a mano 3 indicadores contra la web de la fuente y anotar la comprobación en DECISIONES.
- [x] Presentar a la persona un resumen con el puesto de Euskadi por indicador y universo, **antes** de construir la web.

## Fase 3 — Web

- [x] Datos para la web: `decimales`, rankings y series `completo`/`tamano_parecido`, `resumen.json` y `paises.json`.
- [x] Mapa de nombres de país desde CLDR, con script versionado y respaldo.
- [x] Sistema de idiomas (`es`, `eu`) con rutas `/es/...` y `/eu/...` y selector visible.
- [x] Generar en el build un HTML por ruta, con título y Open Graph, para que cada URL responda 200.
- [x] Carga de `manifest.json` y de cada indicador bajo demanda.
- [x] Página de inicio: titular, selector de universo, rejilla de tarjetas (SPECS §4.1).
- [x] Componente de frase resumen generada con la plantilla.
- [x] Gráfico de ranking (tira de puntos) con Euskadi y España resaltadas, tooltip y tabla equivalente accesible.
- [x] Página de indicador completa (SPECS §4.2): vecinos, evolución, ficha técnica, descargas, compartir.
- [x] Página "Cómo lo calculamos" a partir de `docs/METODOLOGIA.md` en lenguaje llano.
- [x] Diseño móvil primero; revisar a 360 px, 768 px y 1280 px.
- [x] Accesibilidad: teclado, contraste, `lang` correcto por página.
- [x] Correcciones de revisión: valores ajustados, años sustitutos, fechas localizadas y países faltantes.

## Fase 3b — Diseño

- [x] Pipeline: `puesto` por país, `porcentaje_por_detras`, `posicion_pct`, `posicion_espana_pct`, `parecido` y `escalera` por año, con el umbral del 50 % (METODOLOGIA §3.6).
- [x] Pruebas del pipeline para puestos, empates, parecido y umbral de la serie.
- [x] Banderas SVG de `flag-icons` (MIT) e ikurriña propia; copia en el *build* y licencia anotada.
- [x] Tarjetas: escala de posición, frase de porcentaje, banderas y animación breve del punto.
- [x] Indicador: escalera de puestos con reproducción, pausa, repetir y barra de años.
- [x] Comparación "Compara Euskadi con…" en portada y ficha.
- [x] Bloque "Euskadi se parece a…" con el país de valor más cercano.
- [x] Banderas en tablas, escalera y gráficos; leyenda del gráfico de ranking.
- [x] Movimiento reducido: estado final sin animaciones.
- [x] i18n ES/EU, `DECISIONES.md` y `SPECS.md` actualizados.
- [x] Accesibilidad AA, capturas a 360/768/1280 y Lighthouse ≥90.
- [x] Correcciones de revisión: tarjetas compactas, puesto principal, barra, leyenda única, nombres cortos, frase con nombre del valor, parecido simple, barras en la escalera y ranking en una línea.

## Fase 4 — Publicación y automatización

- [x] Workflow `desplegar.yml`: en cada *push* a `main`, compila la web y publica en GitHub Pages.
- [x] Workflow `actualizar-datos.yml`: el día 5 de cada mes (y manual), ejecuta `sieuskadi actualizar`; si `data/public/` cambia, abre una *pull request* con el resumen de cambios de puesto.
- [x] `sieuskadi actualizar` omite el IDH si falta el CSV del SHDI, conserva su JSON publicado y lo avisa en el cuerpo de la PR sin hacer fallar el workflow.
- [x] Imágenes Open Graph por indicador generadas en el *build*.
- [x] Lighthouse ≥ 90 en rendimiento y accesibilidad (anotar resultado en DECISIONES).
- [x] Ejecutar manualmente el workflow de datos una vez y comprobar el resultado (run 48897908015: sin cambios, sin PR; despliegue en Pages correcto).

## Fase 5 — Revisión y lanzamiento

- [ ] Revisión del euskera por una persona; quitar marcas `_revisar` y anotar en DECISIONES quién y cuándo.
- [ ] Revisión de la metodología por una segunda persona (idealmente con perfil estadístico).
- [ ] Quitar el bloqueo de indexación: cambiar `NOINDEX` a `false` en `web/src/config-publicacion.ts` para retirar el `noindex` de todas las páginas. El `robots.txt` ya permite el acceso.
- [ ] README final con capturas, enlace a la web y cómo citar los datos.
- [ ] Elegir licencia del código y de los datos derivados (pendiente de decisión).
- [ ] Etiqueta `v1.0.0` y nota de publicación.
