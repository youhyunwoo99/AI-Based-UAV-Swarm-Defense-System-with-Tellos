#!/usr/bin/env bash
# ==============================================================
# 04_build_opencv_cuda.sh
# --------------------------------------------------------------
# Jetson Xavier 기본 환경 셋팅 (4/4)
# OpenCV CUDA 버전 빌드 (30~60분 소요)
#
# 주의: CUDA_ARCH_BIN=7.2 는 Jetson Xavier(NX/AGX) 기준입니다.
#       다른 보드를 쓴다면 NVIDIA 문서에서 본인 보드의 Compute
#       Capability를 확인 후 값을 변경하세요.
# ==============================================================
set -euo pipefail

echo "🧹 기존 OpenCV 제거..."
sudo dpkg --configure -a
sudo apt remove -y python3-opencv
pip3 uninstall -y opencv-python opencv-python-headless || true

echo "📦 빌드 의존성 설치..."
sudo apt-get install -y \
    cmake git libgtk2.0-dev pkg-config \
    libavcodec-dev libavformat-dev libswscale-dev \
    libtbb2 libtbb-dev libjpeg-dev libpng-dev \
    libtiff-dev libdc1394-22-dev

echo "📥 OpenCV 소스 클론 (4.8.0)..."
cd ~
if [[ ! -d opencv ]]; then
  git clone https://github.com/opencv/opencv.git
fi
if [[ ! -d opencv_contrib ]]; then
  git clone https://github.com/opencv/opencv_contrib.git
fi
cd opencv && git checkout 4.8.0
cd ../opencv_contrib && git checkout 4.8.0

echo "🔨 OpenCV 빌드 시작 (CUDA_ARCH_BIN=7.2 / Jetson Xavier 기준)..."
cd ~/opencv
mkdir -p build && cd build
cmake -D CMAKE_BUILD_TYPE=RELEASE \
      -D CMAKE_INSTALL_PREFIX=/usr/local \
      -D WITH_CUDA=ON \
      -D CUDA_ARCH_BIN=7.2 \
      -D WITH_CUDNN=ON \
      -D OPENCV_DNN_CUDA=ON \
      -D ENABLE_FAST_MATH=ON \
      -D CUDA_FAST_MATH=ON \
      -D WITH_CUBLAS=ON \
      -D OPENCV_EXTRA_MODULES_PATH=~/opencv_contrib/modules \
      -D BUILD_opencv_python3=ON \
      -D PYTHON3_EXECUTABLE=$(which python3) \
      ..

make -j4
sudo make install

echo "🐍 Python 경로 등록..."
PYTHON_SITE_PKG="/usr/local/lib/python3.8/site-packages"
if ! grep -q "$PYTHON_SITE_PKG" ~/.bashrc; then
  echo "export PYTHONPATH=${PYTHON_SITE_PKG}:\$PYTHONPATH" >> ~/.bashrc
fi
source ~/.bashrc

echo "✅ OpenCV CUDA 빌드 완료. 확인: python3 -c 'import cv2; print(cv2.cuda.getCudaEnabledDeviceCount())'"
