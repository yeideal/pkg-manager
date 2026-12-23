#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
if [ -e .env ]; then
  printf '%s\n' 'Existing .env preserved; do not regenerate it after installation.'
  exit 0
fi
command -v openssl >/dev/null
tmp=$(mktemp .env.XXXXXX)
trap 'rm -f "$tmp"' EXIT HUP INT TERM
{
  printf 'DB_PASSWORD=%s\n' "$(openssl rand -hex 24)"
  printf 'DB_ROOT_PASSWORD=%s\n' "$(openssl rand -hex 24)"
  printf 'S3_ACCESS_KEY=%s\n' "$(openssl rand -hex 16)"
  printf 'S3_SECRET_KEY=%s\n' "$(openssl rand -hex 32)"
  printf 'S3_ADMIN_PASSWORD=%s\n' "$(openssl rand -hex 24)"
  printf 'ADMIN_PASSWORD=%s\n' "$(openssl rand -hex 20)"
  printf 'HTTP_PORT=8089\nBIND_ADDRESS=127.0.0.1\nTZ=Asia/Shanghai\n'
} > "$tmp"
# Atomic no-clobber, avoiding replacement of previously generated local credentials.
ln "$tmp" .env
printf '%s\n' 'Created .env (mode 600). The initial admin password is ADMIN_PASSWORD in this file.'
