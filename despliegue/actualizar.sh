#!/usr/bin/env bash
# SART · actualización automática desde main (RNF-P-1). instalar_vm.sh la deja en cron cada 5 minutos.
# Si main no cambió, sale sin escribir nada. Si la construcción falla, no marca el commit y reintenta en la
# vuelta siguiente; los contenedores anteriores siguen sirviendo mientras tanto.
set -euo pipefail

DIR=/opt/sart
MARCA=/var/lib/sart-desplegado     # último commit de main que quedó corriendo

exec 9>/run/sart-actualizar.lock
flock -n 9 || exit 0               # la vuelta anterior todavía está construyendo

cd "$DIR"
git fetch -q origin main
nuevo=$(git rev-parse origin/main)
[ "$nuevo" = "$(cat "$MARCA" 2>/dev/null)" ] && exit 0

echo "$(date -Is) actualizando a ${nuevo:0:7}"
git reset -q --hard "$nuevo"
docker compose up -d --build --remove-orphans
echo "$nuevo" > "$MARCA"
docker image prune -f > /dev/null
echo "$(date -Is) listo"
