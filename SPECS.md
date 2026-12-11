# SPECS — Si Euskadi fuera un país

> Especificación funcional y técnica. Es la fuente de verdad del producto.
> La metodología estadística está en `docs/METODOLOGIA.md` y el catálogo de indicadores en `config/indicadores.yaml`.

## 1. Qué es

Una web pública, gratuita y bilingüe (castellano y euskera) que responde con datos oficiales a una pregunta que se oye a menudo en Euskadi: **si Euskadi fuera un país, ¿dónde quedaría en el mundo?**

Para cada indicador (renta, esperanza de vida, paro, I+D, educación, desarrollo humano…) la web muestra:

- el valor de Euskadi y el año del dato;
- el **puesto** que ocuparía en un ranking de países (mundo, Unión Europea u OCDE);
- **entre qué dos países** quedaría ("entre Dinamarca y Países Bajos");
- un gráfico con todos los países y Euskadi destacada;
- la fuente exacta, el método aplicado y sus límites.

El tono es neutral e informativo: la web no opina sobre el debate político, solo da datos comparables y explica cómo se han calculado.

## 2. Para quién

| Público | Qué necesita |
| --- | --- |
| Ciudadanía | Una respuesta clara en una frase, con un gráfico que se entienda en cinco segundos |
| Periodistas y divulgadores | Cifras citables, año, fuente y enlace permanente a cada indicador |
| Administración y académicos | Método transparente, datos descargables (CSV/JSON) y código abierto |

## 3. Alcance de la versión 1 (MVP)

**Entra:**

1. Entre 8 y 10 indicadores del catálogo inicial (`config/indicadores.yaml`, campo `fase: 1`).
2. Tres universos de comparación: **Mundo**, **UE-27** y **OCDE**. Algunos indicadores solo admiten algunos universos (por disponibilidad o comparabilidad).
3. Filtro opcional **"países de tamaño parecido"** (entre 1 y 10 millones de habitantes).
4. Página de inicio con una tarjeta por indicador y la frase resumen.
5. Página por indicador con gráfico de ranking, vecinos, serie temporal de la posición de Euskadi (si hay datos) y nota metodológica.
6. Página "Cómo lo calculamos" con la metodología en lenguaje llano.
7. Descarga de los datos de cada indicador en CSV y JSON.
8. Interfaz en castellano y euskera (el euskera, revisado por una persona antes de publicar).
9. Actualización automática mensual de los datos mediante GitHub Actions, que abre una *pull request* para revisión humana.
10. Publicación en GitHub Pages.

**No entra en la v1** (ver §10, Ampliaciones):
comparación con regiones de otros países, PISA, datos municipales, mapas coropléticos del mundo, versión en inglés, asistente conversacional.

## 4. Experiencia de usuario

### 4.1 Inicio

- Titular: "Si Euskadi fuera un país…" / "Euskadi herrialde bat balitz…".
- Rejilla de tarjetas, una por indicador. Cada tarjeta: nombre, valor de Euskadi, puesto (p. ej. "Puesto 18 de 190 en el mundo") y la pareja de países vecinos.
- Selector de universo global (Mundo / UE / OCDE) que cambia todas las tarjetas.
- Enlace visible a "Cómo lo calculamos".

### 4.2 Página de indicador (`/indicador/<id>`)

1. **Frase resumen** generada desde los datos, nunca escrita a mano. Plantilla:
   "Con [valor] [unidad] en [año], Euskadi estaría en el puesto [N] de [M] [universo], entre [país anterior] y [país siguiente]."
2. **Gráfico de ranking**: tira horizontal de puntos (un punto por país, ordenados por valor), Euskadi resaltada y etiquetada; España también etiquetada como referencia. Al pasar el ratón, nombre y valor del país.
3. **Tabla de vecinos**: los 5 países por encima y los 5 por debajo.
4. **Evolución** (si hay al menos 5 años comparables): puesto de Euskadi por año.
5. **Ficha técnica**: fuentes con enlace, año, método de ajuste (ver METODOLOGIA), control de coherencia y advertencias.
6. Botones: descargar CSV/JSON, copiar enlace, compartir.

### 4.3 Cómo lo calculamos (`/metodologia`)

Versión divulgativa de `docs/METODOLOGIA.md`.

### 4.4 Requisitos transversales

- Diseño móvil primero; legible en una pantalla de 360 px.
- Accesibilidad WCAG 2.1 AA: contraste, navegación por teclado, textos alternativos en gráficos (tabla equivalente oculta para lectores de pantalla).
- Cada página tiene metadatos Open Graph con imagen generada para compartir en redes (estática, creada en el *build*).
- Sin cookies ni analítica de terceros en la v1.
- Carga inicial < 200 KB comprimidos sin contar datos; los datos se cargan por indicador.

## 5. Datos

### 5.1 Fuentes

| Fuente | Uso | Acceso |
| --- | --- | --- |
| Eurostat — API Statistics (JSON-stat 2.0) | Valores regionales de Euskadi (NUTS 2: `ES21`) y de España; valores nacionales europeos | `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{DATASET}?geo=ES21&...` · sin clave |
| Banco Mundial — API v2 | Valores de los países del mundo y metadatos de países (región, grupo de renta, agregados) | `https://api.worldbank.org/v2/country/all/indicator/{CODE}?format=json&per_page=20000` · sin clave |
| OCDE — API SDMX | Lista de países OCDE y, si hace falta, indicadores que el Banco Mundial no tiene | `https://sdmx.oecd.org/public/rest/...` · sin clave |
| Global Data Lab — Subnational HDI | Índice de Desarrollo Humano de Euskadi y de los países con el mismo método | Descarga CSV desde `https://globaldatalab.org/shdi/` (puede requerir registro gratuito) |
| Eustat — API de datos de alto valor | Contraste y, en fase 2, datos más recientes de Euskadi | `https://en.eustat.eus/daveweb/index.html` |

Todas las fuentes son abiertas. Ninguna requiere secretos en la v1. Si alguna pide registro, el agente se detiene y lo pide a la persona responsable.

### 5.2 Código geográfico de Euskadi

- Eurostat NUTS 2 (versión 2021 y 2024): `ES21` — País Vasco.
- España: `ES` (Eurostat) / `ESP` (Banco Mundial, ISO3).

### 5.3 Catálogo de indicadores

Vive en `config/indicadores.yaml`. Cada entrada define: identificador, nombres (es/eu), unidad, sentido ("más es mejor", "menos es mejor" o "neutral"), fuente regional, fuente mundial, filtros de dimensiones, método de ajuste, universos admitidos y fase. **Los códigos de dataset y filtros son candidatos y deben verificarse en la fase 1** (ver TAREAS.md).

### 5.4 Flujo de datos

```
fuentes (APIs) ──▶ data/raw/        (respuestas tal cual + manifest con URL, fecha y hash)
               ──▶ data/interim/    (tablas limpias: geo, año, valor, fuente)
               ──▶ data/public/     (JSON final por indicador, consumido por la web)
```

- `data/raw/` y `data/interim/` **no** se versionan (están en `.gitignore`); `data/public/` **sí**, para poder revisar los cambios de datos en cada *pull request*.
- `data/public/manifest.json`: lista de indicadores, fecha de actualización, versión del método y rutas a `resumen.json` y `paises.json`.
- `data/public/resumen.json`: datos compactos de las tarjetas de la portada, con rankings completos y de tamaño parecido.
- `data/public/paises.json`: `{iso3: {nombre, iso2}}` para los nombres de país y el respaldo de la web.
- `data/public/indicadores/<id>.json`: esquema en §5.5.

### 5.5 Esquema de `data/public/indicadores/<id>.json`

```json
{
  "id": "esperanza_vida",
  "nombre": { "es": "Esperanza de vida al nacer", "eu": "Jaiotzean bizi-itxaropena" },
  "unidad": { "es": "años", "eu": "urte" },
  "sentido": "mas_es_mejor",
  "decimales": 1,
  "metodo_ajuste": "ninguno",
  "actualizado": "2027-01-05",
  "euskadi": { "anio": 2023, "valor": 84.1, "valor_original": 84.1, "unidad_original": { "es": "años", "eu": "urte" }, "fuente": "eurostat:demo_r_mlifexp" },
  "control_coherencia": { "anio": 2023, "espana_fuente_regional": 83.8, "espana_fuente_mundial": 83.7, "diferencia_pct": 0.1, "estado": "ok", "bloquea": false, "detalle": null },
  "universos": {
    "mundo": {
      "completo": {
        "anio": 2023,
        "total": 190,
        "puesto": 4,
        "anterior": { "iso3": "CHE", "valor": 84.2 },
        "siguiente": { "iso3": "ESP", "valor": 83.7 },
        "empatados": [ { "iso3": "FRA", "valor": 84.1 } ],
        "paises": [ { "iso3": "JPN", "valor": 84.7, "anio": 2023, "anio_sustituto": false, "es_euskadi": false, "poblacion": 125000000 } ],
        "faltantes": [ { "iso3": "MLT", "motivo": "sin_datos" } ]
      },
      "tamano_parecido": { "anio": 2023, "total": 60, "puesto": 4, "anterior": null, "siguiente": null, "empatados": [], "paises": [], "faltantes": [] }
    }
  },
  "serie_puesto": {
    "completo": [ { "anio": 2015, "universo": "mundo", "puesto": 6, "total": 189 } ],
    "tamano_parecido": [ { "anio": 2015, "universo": "mundo", "puesto": 5, "total": 60 } ]
  },
  "advertencias": [ { "es": "texto", "eu": "testua" } ],
  "contrastes": [],
  "fuentes": [ { "nombre": "Eurostat demo_r_mlifexp", "url": "https://...", "consultado": "2027-01-05" } ]
}
```

(Los valores del ejemplo son ilustrativos, no datos reales.)

`decimales` fija la precisión publicada. `euskadi.unidad_original` es la unidad del dato regional antes del ajuste (por ejemplo, PPS por habitante en el PIB); en los indicadores sin ajuste coincide con `unidad`. Cada universo tiene dos variantes ya calculadas: `completo` y `tamano_parecido` (1–10 millones de habitantes, con España y Euskadi siempre incluidas). La web no filtra ni recalcula: elige una variante. `faltantes` recoge los países del universo que no entran en el ranking: `sin_datos` si no aparecen en la fuente para ese indicador y `sin_anio` si tienen datos pero no en el año de referencia ni en los dos anteriores. `serie_puesto` contiene la evolución de las dos variantes. `advertencias` es una lista de pares `es`/`eu`. Cada país de `paises` incluye su `poblacion` del año de referencia para mostrarla; Euskadi puede llevarla a `null`. `contrastes` (opcional) recoge valores de otras fuentes oficiales para el mismo indicador y año, con su enlace. Son informativos: no se usan en el cálculo ni en el ranking. Cada entrada tiene `fuente`, `anio`, `valor`, `puesto` (opcional), `publicado`, `consultado`, `url` y `nota` en `es`/`eu`.

`data/public/resumen.json` replica los datos de tarjeta: `metodo_ajuste`, `valor_original`, `unidad_original` y, por universo y variante, `anio_paises` (el año más frecuente de los países), `sustitutos_paises` (cuántos usan un año anterior) y los vecinos. La web usa `anio_paises` y `sustitutos_paises` para avisar de los años sustitutos sin cargar el JSON completo.

## 6. Arquitectura técnica

| Capa | Elección | Motivo |
| --- | --- | --- |
| Proceso de datos | Python 3.12 con `uv`; `httpx`, `pandas` (o `polars`), `pydantic` para validar, `pyjstat` o lector JSON-stat propio | Ecosistema estándar para datos; reproducible |
| Pruebas de datos | `pytest` | Comprobar ajustes, ranking, empates y años sustitutos |
| Web | Sitio estático con **Vite + TypeScript**, sin framework pesado; gráficos con **Observable Plot** | Ligero, rápido y fácil de mantener |
| Idiomas | Ficheros `web/src/i18n/es.json` y `eu.json`; rutas `/es/...` y `/eu/...` | Euskera como lengua de primer nivel |
| Publicación | GitHub Pages mediante GitHub Actions | Gratis y sin servidor |
| Actualización | Workflow mensual que ejecuta el proceso y abre una *pull request* si cambian los datos | Los datos nunca se publican sin revisión humana |

### 6.1 Estructura del repositorio

```
.
├── AGENTS.md  CLAUDE.md  SPECS.md  TAREAS.md  README.md
├── config/indicadores.yaml
├── docs/METODOLOGIA.md  docs/DECISIONES.md
├── pipeline/                 # paquete Python
│   ├── pyproject.toml
│   ├── src/sieuskadi/
│   │   ├── fuentes/          # eurostat.py, worldbank.py, oecd.py, gdl.py
│   │   ├── transformar.py    # limpieza a tabla larga
│   │   ├── ajustar.py        # métodos de ajuste (ninguno, ratio, diferencia)
│   │   ├── ranking.py        # universos, años, empates, vecinos
│   │   ├── exportar.py       # JSON y CSV públicos
│   │   └── cli.py            # `uv run sieuskadi actualizar`
│   └── tests/
├── data/{raw,interim,public}/
├── web/                      # Vite + TS
│   ├── src/{pages,components,charts,i18n}/
│   └── public/
├── scripts/crear-repo.sh
└── .github/workflows/{desplegar.yml,actualizar-datos.yml}
```

### 6.2 Comandos (objetivo)

```bash
# datos
cd pipeline && uv sync && uv run sieuskadi actualizar      # descarga, transforma, exporta
uv run pytest
# web
cd web && npm install && npm run dev                       # local
npm run build                                              # genera web/dist
```

## 7. Criterios de aceptación de la v1

1. `uv run sieuskadi actualizar` termina sin errores y genera un JSON válido por cada indicador de fase 1.
2. Todos los JSON pasan la validación de esquema (`pydantic`).
3. Para cada indicador, el control de coherencia (§ METODOLOGIA 4) está en estado `ok` o tiene una advertencia escrita.
4. Las pruebas cubren: ajuste por ratio, ajuste por diferencia, empates, sentido inverso ("menos es mejor"), año sustituto y exclusión de agregados del Banco Mundial.
5. Ninguna cifra está escrita a mano en la web: todo sale de `data/public/`.
6. La web compila, funciona en móvil y en escritorio, y pasa Lighthouse ≥ 90 en accesibilidad y rendimiento.
7. Las dos lenguas tienen todos los textos; el euskera está marcado como revisado en `docs/DECISIONES.md`.
8. El sitio se publica en GitHub Pages desde `main`.
9. El workflow mensual se ejecuta manualmente una vez con éxito y abre (o no, si no hay cambios) una *pull request*.

## 8. Principios no negociables

- **Trazabilidad**: cada número publicado enlaza a su fuente, dataset, filtros y fecha de consulta.
- **Comparar lo comparable**: si un indicador no es comparable entre fuentes, no se publica o se publica solo en el universo donde sí lo es.
- **Neutralidad**: sin adjetivos valorativos ni lectura política. La frase resumen es una plantilla fija.
- **Transparencia de límites**: cada indicador muestra sus advertencias.

## 9. Riesgos

| Riesgo | Mitigación |
| --- | --- |
| Códigos de dataset o filtros de Eurostat cambian | Verificación en fase 1, pruebas que fallan si falta `ES21`, registro en DECISIONES |
| Años desalineados entre fuentes | Regla de año común y año sustituto (METODOLOGIA 3) |
| Definiciones distintas entre fuentes | Control de coherencia con España y método de ajuste |
| Lectura política interesada | Tono neutral, método público, sin rankings "compuestos" propios |
| Traducción al euskera de baja calidad | Revisión humana obligatoria antes de publicar |

## 10. Ampliaciones (después de la v1)

1. PISA: Euskadi tiene muestra propia en PISA; conectar con el proyecto Atlas PISA.
2. Datos más recientes desde Eustat cuando adelanten a Eurostat.
3. "Euskadi frente a regiones": comparación con regiones europeas (NUTS 2).
4. Mapa mundial coroplético con Euskadi superpuesta.
5. Versión en inglés.
6. Tarjetas para redes generadas por indicador y por universo.
7. Asistente que responde preguntas en lenguaje natural sobre los datos publicados.
