#!/usr/bin/env bash
# ==============================================================
# 03_build_torchvision.sh
# --------------------------------------------------------------
# Jetson Xavier 기본 환경 셋팅 (3/4)
# torchvision 빌드 (PyTorch 1.12에 맞는 v0.13.0)
# ==============================================================
set -euo pipefail

echo "📦 torchvision 빌드 의존성 설치..."
sudo apt-get install -y libjpeg-dev zlib1g-dev libpython3-dev \
    libavcodec-dev libavformat-dev libswscale-dev

cd ~
if [[ ! -d torchvision ]]; then
  git clone --branch v0.13.0 https://github.com/pytorch/vision torchvision
fi
cd torchvision
export BUILD_VERSION=0.13.0
python3 setup.py install --user
cd ~

echo "✅ torchvision 빌드 완료. 확인: python3 -c 'import torchvision; print(torchvision.__version__)'"
