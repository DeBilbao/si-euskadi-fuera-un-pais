# Registro de decisiones

> Una entrada por decisión no prevista en SPECS o METODOLOGIA. La más reciente arriba.
> Formato: fecha · decisión · motivo · quién decide.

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
