#!/usr/bin/env bash

set -Eeuo pipefail

PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

usage() {
  cat <<'EOF'
Uso: ./start.sh [--no-build]

Inicia todos los servicios de Oftalvista Sistema con Docker Compose.
  --no-build  Reutiliza las imagenes locales sin reconstruirlas.
EOF
}

fail() {
  printf 'Error: %s\n' "$1" >&2
  exit 1
}

generate_secret() {
  od -An -N32 -tx1 /dev/urandom | tr -d ' \n'
}

BUILD=true
if (( $# > 1 )); then
  usage >&2
  exit 2
fi

case "${1:-}" in
  "") ;;
  --no-build) BUILD=false ;;
  -h|--help)
    usage
    exit 0
    ;;
  *)
    usage >&2
    exit 2
    ;;
esac

command -v docker >/dev/null 2>&1 || fail "Docker no esta instalado o no esta disponible en PATH."
docker compose version >/dev/null 2>&1 || fail "Docker Compose no esta disponible."
docker info >/dev/null 2>&1 || fail "Docker no esta iniciado o tu usuario no puede acceder al daemon."

if [[ ! -f .env ]]; then
  [[ -f .env.example ]] || fail "No se encontro .env.example."
  umask 077

  postgres_password="$(generate_secret)"
  evolution_db_password="$(generate_secret)"
  django_secret="$(generate_secret)$(generate_secret)"
  evolution_api_key="$(generate_secret)"
  webhook_token="$(generate_secret)"

  sed \
    -e "s|^DJANGO_SECRET_KEY=.*$|DJANGO_SECRET_KEY=${django_secret}|" \
    -e "s|^DATABASE_URL=.*$|DATABASE_URL=postgresql://oftalvista:${postgres_password}@db:5432/oftalvista|" \
    -e "s|^POSTGRES_PASSWORD=.*$|POSTGRES_PASSWORD=${postgres_password}|" \
    -e "s|^EVOLUTION_DB_PASSWORD=.*$|EVOLUTION_DB_PASSWORD=${evolution_db_password}|" \
    -e "s|^EVOLUTION_API_KEY=.*$|EVOLUTION_API_KEY=${evolution_api_key}|" \
    -e "s|^WHATSAPP_WEBHOOK_TOKEN=.*$|WHATSAPP_WEBHOOK_TOKEN=${webhook_token}|" \
    .env.example > .env
  chmod 600 .env
  printf 'Se creo .env con credenciales aleatorias privadas.\n'
fi

docker compose config --quiet || fail "La configuracion de Docker Compose no es valida."

compose_args=(up -d --remove-orphans)
if [[ "$BUILD" == true ]]; then
  compose_args+=(--build)
fi

printf 'Iniciando Oftalvista Sistema...\n'
docker compose "${compose_args[@]}"

printf 'Esperando a que Django este disponible...\n'
ready=false
for _ in {1..60}; do
  if docker compose exec -T web python manage.py check >/dev/null 2>&1; then
    ready=true
    break
  fi
  sleep 2
done

if [[ "$ready" != true ]]; then
  docker compose ps
  docker compose logs --tail=80 web >&2
  fail "Django no estuvo disponible dentro del tiempo esperado."
fi

docker compose exec -T web python manage.py check
docker compose exec -T web python -c \
  "import urllib.request; response = urllib.request.urlopen('http://127.0.0.1:8000/ingresar/', timeout=10); assert response.status == 200"
docker compose ps

printf '\nOftalvista Sistema esta disponible en http://localhost:8000/ingresar/\n'
printf 'Evolution API esta disponible en http://localhost:8080/\n'
