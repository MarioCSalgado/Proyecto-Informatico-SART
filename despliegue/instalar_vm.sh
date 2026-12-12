#!/usr/bin/env bash
# SART · instala el sistema en una VM Ubuntu 24.04 (RNF-P-1, RNF-S-3): Docker, el código de main, un .env de
# producción con secretos al azar, HTTPS con Caddy y la actualización automática cada 5 minutos.
#
# Uso, en la VM, desde esta carpeta:   sudo bash instalar_vm.sh [DOMINIO]
# Se puede repetir: no cambia un .env que ya existe ni toca la base.
#
# Después, una sola vez (datos/ no va en git: copiar antes los crudos a /opt/sart/datos/crudos):
#   cd /opt/sart && sudo docker compose exec api python -m sart.catalogo cargar \
#       --establecimientos /app/datos/crudos/establecimientos.csv ...   (ver docs/manual_operacion.md)
#   sudo docker compose exec api python -m sart.cuentas crear --rol administrador ...   (pide la clave)
set -euo pipefail

DOMINIO="${1:-sart.chilecentral.cloudapp.azure.com}"
REPO=https://github.com/MarioCSalgado/Proyecto-Informatico-SART.git
DIR=/opt/sart
AQUI="$(cd "$(dirname "$0")" && pwd)"

[ "$(id -u)" -eq 0 ] || { echo "Correr con sudo." >&2; exit 1; }

echo "== 1/5 Docker, Caddy y git"
apt-get update -q
DEBIAN_FRONTEND=noninteractive apt-get install -y -q docker.io docker-compose-v2 caddy git cron openssl
systemctl enable --now docker cron

echo "== 2/5 Código de main en $DIR"
[ -d "$DIR/.git" ] || git clone -q --branch main "$REPO" "$DIR"
mkdir -p "$DIR/datos" "$DIR/respaldos"
chown -R 1000:1000 "$DIR/datos" "$DIR/respaldos"   # el usuario «sart» de la imagen del backend

echo "== 3/5 .env de producción"
if [ ! -f "$DIR/.env" ]; then
	(
		umask 077
		cat > "$DIR/.env" <<EOF
# Generado por despliegue/instalar_vm.sh. NUNCA subir a git.
POSTGRES_USER=sart
POSTGRES_PASSWORD=$(openssl rand -hex 24)
POSTGRES_DB=sart
JWT_SECRET=$(openssl rand -hex 48)
# Producción: cookie solo por HTTPS; sin código MFA fijo ni fecha simulada (RNF-S-3, pendientes #49)
COOKIE_SEGURA=true
SART_URL_PUBLICA_COMPOSE=https://$DOMINIO
SMTP_FROM=sart@$DOMINIO
# Opcional: avisos al administrador por Healthchecks.io (RF-1 E1, pendientes #72)
HC_PING_URL=
# Opcional: boletín redactado por el LLM (RF-8); vacía, sale con la plantilla
ANTHROPIC_API_KEY=
EOF
	)
	echo "   creado con claves nuevas"
else
	echo "   ya existía: no se toca"
fi

echo "== 4/5 Contenedores (la primera construcción tarda unos minutos)"
cd "$DIR"
docker compose up -d --build
git rev-parse HEAD > /var/lib/sart-desplegado

echo "== 5/5 HTTPS y actualización automática"
sed "s/sart\.chilecentral\.cloudapp\.azure\.com/$DOMINIO/" "$AQUI/Caddyfile" > /etc/caddy/Caddyfile
systemctl enable caddy
systemctl restart caddy
install -m 755 "$AQUI/actualizar.sh" /usr/local/bin/sart-actualizar
echo "*/5 * * * * root /usr/local/bin/sart-actualizar >> /var/log/sart-actualizar.log 2>&1" > /etc/cron.d/sart

echo "Listo: https://$DOMINIO  (salud: https://$DOMINIO/api/salud)"
