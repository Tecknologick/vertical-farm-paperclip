#!/usr/bin/env bash
# Camera node one-shot setup for Raspberry Pi OS Bookworm (64-bit, Lite)
# Run as: bash install.sh
set -euo pipefail

echo "=== Farming Robots — Camera Node Setup ==="

# 1. Enable CSI camera
sudo raspi-config nonint do_camera 0
echo "CSI camera enabled"

# 2. System packages (picamera2 and OpenCV from apt — do NOT pip-install these)
sudo apt update -q
sudo apt install -y python3-picamera2 python3-opencv python3-numpy

# 3. pip packages
pip3 install paho-mqtt --break-system-packages

# 4. Frame archive directory
sudo mkdir -p /data/frames
sudo chown pi:pi /data/frames

# 5. Deploy code
DEPLOY_DIR=/opt/farming-robots/camera_node
sudo mkdir -p "$DEPLOY_DIR"
sudo cp camera_node.py plant_cv.py mqtt_client.py "$DEPLOY_DIR/"
sudo chown -R pi:pi "$DEPLOY_DIR"

# 6. Config — must be filled in before starting service
if [ ! -f "$DEPLOY_DIR/config.json" ]; then
    cp config.example.json "$DEPLOY_DIR/config.json"
    echo ""
    echo "*** ACTION REQUIRED: edit $DEPLOY_DIR/config.json and set mqtt_pass ***"
fi

# 7. systemd service
sudo tee /etc/systemd/system/camera-node.service > /dev/null <<'EOF'
[Unit]
Description=Farming Robots Camera Node
After=network-online.target
Wants=network-online.target

[Service]
ExecStart=/usr/bin/python3 /opt/farming-robots/camera_node/camera_node.py
WorkingDirectory=/opt/farming-robots/camera_node
Restart=always
RestartSec=15
User=pi
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable camera-node

# 8. Daily frame prune cron
CRON_LINE="0 3 * * * find /data/frames -name '*.jpg' -mtime +7 -delete"
( crontab -l 2>/dev/null | grep -qF "$CRON_LINE" ) || \
    ( crontab -l 2>/dev/null; echo "$CRON_LINE" ) | crontab -

echo ""
echo "=== Setup complete ==="
echo "Verify camera: libcamera-hello --list-cameras"
echo "Edit config:   $DEPLOY_DIR/config.json"
echo "Start service: sudo systemctl start camera-node"
echo "Watch logs:    journalctl -u camera-node -f"
