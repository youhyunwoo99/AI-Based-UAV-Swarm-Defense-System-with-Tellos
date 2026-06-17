#!/usr/bin/env bash
# ==============================================================
# 07_verify_install.sh
# --------------------------------------------------------------
# PyTorch / OpenCV / torchvision CUDA 빌드 확인
# ==============================================================
set -euo pipefail

echo "🔍 PyTorch CUDA 확인..."
python3 -c "import torch; print('torch.cuda.is_available():', torch.cuda.is_available())"

echo "🔍 OpenCV CUDA 확인..."
python3 -c "import cv2; print('cv2.cuda device count:', cv2.cuda.getCudaEnabledDeviceCount())"

echo "🔍 torchvision 버전 확인..."
python3 -c "import torchvision; print('torchvision:', torchvision.__version__)"

echo "✅ 모든 확인이 정상이라면 (True / 1 / 0.13.0) 셋팅이 완료된 것입니다."
