# Si Euskadi fuera un país · Euskadi herrialde bat balitz

¿Dónde quedaría Euskadi en el mundo si se comparase con los países? Esta web responde con datos oficiales (Eurostat, Banco Mundial, OCDE, Global Data Lab), indicador a indicador, mostrando siempre la fuente, el año y cómo se ha hecho la comparación.

> Estado: en construcción. Plan de trabajo en [TAREAS.md](TAREAS.md).

## Qué hay en este repositorio

| Fichero | Para qué sirve |
| --- | --- |
| [SPECS.md](SPECS.md) | Qué se construye: alcance, pantallas, datos, arquitectura y criterios de aceptación |
| [docs/METODOLOGIA.md](docs/METODOLOGIA.md) | Cómo se compara una región con países sin sesgos: ajustes, años, rankings |
| [TAREAS.md](TAREAS.md) | Plan por fases con casillas, para trabajar con un agente de código |
| [AGENTS.md](AGENTS.md) | Instrucciones para el agente (OpenCode lo lee automáticamente) |
| [config/indicadores.yaml](config/indicadores.yaml) | Catálogo de indicadores y fuentes (códigos a verificar en la fase 1) |
| [config/universos.yaml](config/universos.yaml) | Listas de países UE-27 y OCDE |
| [opencode.json](opencode.json) | Modelo (DeepSeek V4.1 Flash vía OpenRouter) y permisos del agente |
| [PROMPT_INICIAL.md](PROMPT_INICIAL.md) | Primer mensaje para arrancar el agente |
| [scripts/crear-repo.sh](scripts/crear-repo.sh) | Crea el repositorio local y lo sube a tu cuenta de GitHub |

## Puesta en marcha

### 1. Requisitos

- `git` y la CLI de GitHub `gh`, con sesión iniciada (`gh auth login`).
- Python 3.12 y [`uv`](https://docs.astral.sh/uv/).
- Node.js 24.
- OpenCode.

### 2. Crear el repositorio y subirlo a GitHub

```bash
cd si-euskadi-fuera-un-pais
bash scripts/crear-repo.sh                 # nombre por defecto: si-euskadi-fuera-un-pais
# o con otro nombre:
bash scripts/crear-repo.sh otro-nombre
```

El script pregunta si el repositorio será **público** o **privado** antes de crearlo. Si quieres publicar la web en GitHub Pages con una cuenta gratuita, el repositorio tiene que ser público.

Sin el script, los pasos equivalentes son:

```bash
git init -b main
git add . && git commit -m "chore: especificación inicial del proyecto"
gh repo create si-euskadi-fuera-un-pais --public --source=. --remote=origin --push
```

### 3. Arrancar el agente

```bash
opencode
```

y pega el contenido de [PROMPT_INICIAL.md](PROMPT_INICIAL.md).

## Principios

- Cada cifra enlaza a su fuente y a su fecha de consulta.
- Solo se compara lo que es comparable; los ajustes y límites se explican.
- Tono neutral: datos, no opiniones.

## Licencia

Pendiente de decidir (código y datos derivados). Los datos de origen mantienen las licencias de sus fuentes.
