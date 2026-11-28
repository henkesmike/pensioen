#!/usr/bin/env bash
set -euo pipefail

unit=pensioen-regelingen-api.service
override="/etc/systemd/system/$unit.d/90-backend-release.conf"
lib=/usr/local/lib/pensioen-backend-release
source_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

test "$(id -u)" = 0
test "$(hostname)" = myaiprojects-server
test "$(systemctl show "$unit" -p User --value)" = pensioen-deploy
systemctl is-active --quiet "$unit"
test -f "$override"
test ! -L "$override"
test ! -e /etc/systemd/system/pensioen-backend-release.timer
install -d -o root -g root -m 0755 "$lib" /opt/pensioen-backend
install -d -o root -g root -m 0700 /var/lib/pensioen-backend-release
install -o root -g root -m 0644 "$source_dir/backend_release.py" "$lib/backend_release.py"
cat > /etc/systemd/system/pensioen-backend-release.service <<EOF
[Unit]
Description=Controleer een vastgezette Pensioen-backendrelease
After=network-online.target

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 -B $lib/backend_release.py
UMask=0022
NoNewPrivileges=yes
PrivateTmp=yes
ProtectHome=yes
EOF
cat > /etc/systemd/system/pensioen-backend-release.timer <<'EOF'
[Unit]
Description=Controleer periodiek op een Pensioen-backendrelease

[Timer]
OnBootSec=2min
OnUnitInactiveSec=2min

[Install]
WantedBy=timers.target
EOF
systemd-analyze verify /etc/systemd/system/pensioen-backend-release.{service,timer}
systemctl daemon-reload
systemctl enable --now pensioen-backend-release.timer
systemctl is-active pensioen-backend-release.timer
