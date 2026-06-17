#!/usr/bin/env bash
# ==============================================================
# 02_install_python_packages.sh
# --------------------------------------------------------------
# Jetson Xavier 기본 환경 셋팅 (2/4) - Python 패키지 설치
# ==============================================================
set -euo pipefail

echo "🐍 Python 패키지 설치..."
pip3 install djitellopy
pip3 install ultralytics
pip3 install numpy==1.23.5 --break-system-packages
pip3 install onnx --break-system-packages
pip3 install python-dotenv --break-system-packages

echo "✅ Python 패키지 설치 완료"
