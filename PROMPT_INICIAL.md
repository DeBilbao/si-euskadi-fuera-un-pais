# Prompt inicial — OpenCode

## Antes de abrir OpenCode

1. Comprueba que OpenCode tiene acceso a OpenRouter: `opencode auth login` y elige OpenRouter, o exporta `OPENROUTER_API_KEY`.
2. Usa una clave de OpenRouter **solo para este proyecto y con límite de gasto** (por ejemplo, 10 $). Así el coste de la competición queda medido.
3. Abre OpenCode en la carpeta del repositorio (`opencode`) y confirma que el modelo activo es `openrouter/deepseek/deepseek-v4.1-flash-1017` (lo fija `opencode.json`).
4. Pulsa Tab para pasar al agente **plan** antes de pegar el prompt; vuelve al agente **build** cuando apruebes el plan.

## Primer mensaje (copiar y pegar)

---

Vamos a construir "Si Euskadi fuera un país", una web estática y bilingüe (castellano/euskera) que coloca a Euskadi en rankings de países con datos oficiales.

Antes de nada:

1. Lee AGENTS.md, SPECS.md, docs/METODOLOGIA.md, TAREAS.md y los ficheros de config/.
2. Resúmeme en 10 líneas como máximo qué has entendido del producto y del método, y señala cualquier contradicción o hueco que veas entre los documentos.
3. Propón el plan de la Fase 0 (qué ficheros vas a crear y qué comandos vas a ejecutar).

No escribas código hasta que yo dé el visto bueno al plan. Trabaja una casilla cada vez, haz commit al terminar cada una y detente al final de cada fase para que la revise.

Recuerda: ninguna cifra se escribe a mano, los códigos de config/indicadores.yaml son candidatos que hay que verificar contra las APIs, y cualquier decisión no prevista se anota en docs/DECISIONES.md.

---

## Mensajes estándar para el resto de fases

Usa exactamente los mismos textos en las dos herramientas (están en COMPETICION.md).
