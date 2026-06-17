#!/usr/bin/env bash
# ==============================================================
# 06_set_max_performance.sh
# --------------------------------------------------------------
# Jetson 최대 성능 모드 설정 + 부팅 시 자동 적용
# ==============================================================
set -euo pipefail

echo "⚡ 최대 성능 모드(nvpmodel -m 0) 적용..."
sudo nvpmodel -m 0
sudo jetson_clocks

echo "🔁 부팅 시 자동으로 최대 성능 모드가 적용되도록 등록..."
RC_LOCAL="/etc/rc.local"

if [[ ! -f "$RC_LOCAL" ]]; then
  sudo bash -c "echo '#!/bin/sh -e' > $RC_LOCAL"
fi

if ! grep -q "nvpmodel -m 0" "$RC_LOCAL"; then
  sudo bash -c "echo 'nvpmodel -m 0' >> $RC_LOCAL"
fi
if ! grep -q "jetson_clocks" "$RC_LOCAL"; then
  sudo bash -c "echo 'jetson_clocks' >> $RC_LOCAL"
fi
sudo chmod +x "$RC_LOCAL"

echo "✅ 설정 완료"
