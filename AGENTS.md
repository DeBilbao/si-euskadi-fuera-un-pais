# AGENTS.md — Instrucciones para agentes de código

Este fichero lo lee OpenCode (y cualquier agente compatible con el estándar AGENTS.md). Es la referencia común: si algo cambia en la forma de trabajar, se cambia aquí.

## Proyecto en una frase

Web estática y bilingüe (castellano/euskera) que coloca a Euskadi en rankings de países con datos oficiales, mostrando siempre fuente, año y método.

## Antes de escribir código

Lee, en este orden:

1. `SPECS.md` — qué hay que construir y criterios de aceptación.
2. `docs/METODOLOGIA.md` — cómo se calcula todo. **Manda sobre cualquier otra cosa.**
3. `TAREAS.md` — plan por fases. Trabaja en la primera tarea sin marcar.
4. `docs/DECISIONES.md` — decisiones ya tomadas (créalo si no existe).
5. `config/indicadores.yaml` y `config/universos.yaml`.

## Forma de trabajar

- **Una tarea cada vez.** Al terminarla: pruebas en verde, marca la casilla en `TAREAS.md`, haz *commit*. No empieces la siguiente fase sin que la persona lo confirme.
- **Plan antes de cada fase.** Al empezar una fase, resume en 5–10 líneas qué vas a hacer y qué ficheros tocarás; espera conformidad.
- **Decisiones por escrito.** Cada vez que elijas algo que la especificación no fija (una librería, un código de dataset distinto al previsto, un umbral), añade una entrada a `docs/DECISIONES.md` con fecha, decisión y motivo.
- **Si dudas, pregunta.** Mejor una pregunta corta que una suposición silenciosa, sobre todo en metodología.

## Reglas sobre datos (no negociables)

1. **Nunca inventes ni escribas a mano una cifra.** Todo número de la web sale de `data/public/`, y todo lo de `data/public/` sale del proceso de datos.
2. **Nunca "arregles" un dato** para que cuadre. Si algo no cuadra, para, documenta y pregunta.
3. **Verifica antes de usar.** Los códigos de `config/indicadores.yaml` son candidatos. Antes de usar uno, consulta la API, confirma que hay dato para `ES21` y `ES`, y deja `verificado: true`.
4. **Trazabilidad.** Cada descarga guarda en `data/raw/` la respuesta tal cual y una entrada en `data/raw/manifest.json` con URL completa, fecha y hash SHA-256.
5. **Comparar lo comparable.** Aplica los métodos de ajuste y el control de coherencia de `docs/METODOLOGIA.md`. Un indicador en estado `bloqueo` no se exporta.
6. **Neutralidad.** Ningún texto de la interfaz valora políticamente los resultados. La frase resumen usa la plantilla de SPECS §4.2.

## Convenciones

- **Idioma**: documentación y mensajes de *commit* en castellano; identificadores de código en inglés salvo términos de dominio ya fijados en el esquema JSON (`anio`, `valor`, `puesto`…); textos de interfaz en `web/src/i18n/{es,eu}.json`.
- **Euskera**: puedes proponer traducciones, pero márcalas con `"_revisar": true` en el JSON o con `PENDIENTE DE TRADUCCIÓN`. Una persona las revisa antes de publicar.
- **Python**: 3.12, gestionado con `uv`. Formato y *lint* con `ruff`. Tipos con anotaciones; validación de datos con `pydantic`.
- **Web**: Vite + TypeScript estricto, sin framework pesado; gráficos con Observable Plot; CSS propio y sencillo. Formato con Prettier.
- **Commits**: estilo Conventional Commits con descripción en castellano (`feat: ranking por universos`, `fix: empate en vecinos`, `data: actualización enero 2027`).
- **Ramas**: trabaja en ramas `fase-N-descripcion`; `main` siempre publicable.

## Comandos

```bash
# Datos
cd pipeline
uv sync
uv run sieuskadi verificar          # comprueba códigos y filtros contra las APIs
uv run sieuskadi actualizar         # descarga → transforma → exporta a data/public
uv run pytest
uv run ruff check . && uv run ruff format .

# Web
cd web
npm install
npm run dev
npm run build
npm run check                       # tsc --noEmit + prettier --check
```

(Los comandos `sieuskadi ...` se crean en la fase 1 y 2; hasta entonces no existen.)

## Trampas conocidas

- **Eurostat usa códigos de 2 letras** que no siempre son ISO: Grecia es `EL`. Convierte siempre a ISO3 en un único módulo (`geo.py`).
- **Eurostat devuelve JSON-stat 2.0**: los valores vienen en un vector plano indexado por la combinación de dimensiones. Usa un lector probado y escribe una prueba con una respuesta guardada.
- **Valores con marcas** en Eurostat (`p` provisional, `e` estimado, `b` ruptura de serie): consérvalas en una columna `estado` y muéstralas en la ficha.
- **Banco Mundial**: la respuesta es `[metadatos, datos]` y pagina; pide `per_page=20000`. Excluye los agregados (región `NA`/"Aggregates") usando los metadatos de país.
- **Años**: aplica las reglas de METODOLOGIA §3; nunca mezcles años sin marcarlo.
- **NUTS**: Euskadi es `ES21` en NUTS 2021 y 2024. Si una tabla usa otra versión, compruébalo y anótalo.
- **Límites de las APIs**: cachea en `data/raw/` y no repitas descargas en cada prueba; las pruebas usan respuestas guardadas en `pipeline/tests/fixtures/`.

## Lo que no debes hacer

- Hacer `push` o publicar: la subida a GitHub la hace siempre la persona.
- Añadir analítica, cookies o servicios de terceros.
- Añadir dependencias grandes sin anotarlo en DECISIONES.
- Borrar `data/public/` de otra fecha sin que quede en el historial de git.
- Saltarte una prueba que falla con `skip` para avanzar.

## Definición de "terminado" para cualquier tarea

- [ ] Pruebas en verde y *lint* limpio.
- [ ] Sin cifras escritas a mano.
- [ ] Textos nuevos en `es.json` y `eu.json` (euskera marcado para revisar si no está revisado).
- [ ] Casilla marcada en `TAREAS.md` y decisión anotada si la hubo.
- [ ] *Commit* con mensaje claro.
