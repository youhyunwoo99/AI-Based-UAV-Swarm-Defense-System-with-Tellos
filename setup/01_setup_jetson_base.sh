#!/usr/bin/env bash
# ==============================================================
# setup_jetson_base.sh
# --------------------------------------------------------------
# Jetson Xavier 기본 환경 셋팅 (1/4)
#   - 시스템 업데이트
#   - 원격 데스크톱(VNC) 활성화
#
# 사용법:
#   chmod +x setup/01_setup_jetson_base.sh
#   VNC_PASSWORD=원하는비밀번호 ./setup/01_setup_jetson_base.sh
#
# VNC_PASSWORD를 지정하지 않으면 실행 시 직접 입력하라는 안내가 나옵니다.
# ==============================================================
set -euo pipefail

echo "🔧 시스템 패키지 업데이트..."
sudo apt update && sudo apt upgrade -y
sudo apt install -y curl wget git net-tools

echo "🖥  VNC(Vino) 서버 설치..."
sudo apt install -y vino

# --- VNC 비밀번호 ---------------------------------------------
if [[ -z "${VNC_PASSWORD:-}" ]]; then
  read -srp "VNC 접속 비밀번호를 입력하세요 (화면에 표시되지 않음): " VNC_PASSWORD
  echo
fi

if [[ -z "$VNC_PASSWORD" ]]; then
  echo "❌ 비밀번호가 비어 있습니다. 다시 실행해주세요."
  exit 1
fi

gsettings set org.gnome.Vino prompt-enabled false
gsettings set org.gnome.Vino require-encryption false
gsettings set org.gnome.Vino authentication-methods "['vnc']"
gsettings set org.gnome.Vino vnc-password "$(echo -n "$VNC_PASSWORD" | base64)"

mkdir -p ~/.config/autostart
cp /usr/share/applications/vino-server.desktop ~/.config/autostart/

echo "✅ 기본 셋팅 완료. 변경사항 적용을 위해 재부팅이 필요합니다."
read -rp "지금 재부팅할까요? [y/N] " do_reboot
if [[ "$do_reboot" =~ ^[Yy]$ ]]; then
  sudo reboot
else
  echo "ℹ️  나중에 'sudo reboot' 을 직접 실행해주세요."
fi
