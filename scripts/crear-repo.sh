#!/usr/bin/env bash
# Crea el repositorio git local y lo sube a tu cuenta personal de GitHub.
# Uso: bash scripts/crear-repo.sh [nombre-del-repo]
set -euo pipefail

NOMBRE="${1:-si-euskadi-fuera-un-pais}"
DESCRIPCION="Si Euskadi fuera un país: Euskadi comparada con los países del mundo con datos oficiales abiertos"

cd "$(dirname "$0")/.."

# 1. Comprobaciones previas
for cmd in git gh; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "Falta '$cmd'. Instálalo y vuelve a ejecutar el script." >&2
    exit 1
  fi
done

if ! gh auth status >/dev/null 2>&1; then
  echo "No hay sesión iniciada en GitHub. Ejecuta primero: gh auth login" >&2
  exit 1
fi

USUARIO="$(gh api user --jq .login)"

if gh repo view "$USUARIO/$NOMBRE" >/dev/null 2>&1; then
  echo "Ya existe el repositorio $USUARIO/$NOMBRE en GitHub. Elige otro nombre." >&2
  exit 1
fi

# 2. Visibilidad
echo "Se va a crear el repositorio: $USUARIO/$NOMBRE"
echo "  1) Público  (necesario para GitHub Pages con cuenta gratuita)"
echo "  2) Privado"
read -r -p "Elige 1 o 2: " OPCION
case "$OPCION" in
  1) VISIBILIDAD="--public" ;;
  2) VISIBILIDAD="--private" ;;
  *) echo "Opción no válida. No se ha creado nada." >&2; exit 1 ;;
esac

read -r -p "¿Confirmas la creación de $USUARIO/$NOMBRE (${VISIBILIDAD#--})? [s/N] " OK
if [[ ! "$OK" =~ ^[sS]$ ]]; then
  echo "Cancelado. No se ha creado nada."
  exit 0
fi

# 3. Repositorio local
if [ ! -d .git ]; then
  git init -b main
fi

if [ -z "$(git config user.name || true)" ] || [ -z "$(git config user.email || true)" ]; then
  echo "Configura tu identidad de git antes de seguir:" >&2
  echo "  git config --global user.name \"Tu Nombre\"" >&2
  echo "  git config --global user.email \"tu@correo\"" >&2
  exit 1
fi

git add .
if ! git diff --cached --quiet; then
  git commit -m "chore: especificación inicial del proyecto"
fi

# 4. Repositorio remoto y subida
gh repo create "$NOMBRE" $VISIBILIDAD \
  --description "$DESCRIPCION" \
  --source=. --remote=origin --push

echo
echo "Listo: https://github.com/$USUARIO/$NOMBRE"
echo "Siguiente paso: abre Claude Code u OpenCode en esta carpeta y pega PROMPT_INICIAL.md"
