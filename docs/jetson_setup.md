# Jetson Xavier 상세 셋팅 가이드

`setup/` 폴더의 스크립트로 한 번에 실행할 수도 있지만, 각 단계에서 무엇을 하는지
확인하면서 수동으로 진행하고 싶다면 아래 가이드를 참고하세요.

## 0단계 - 시스템 업데이트 및 원격 데스크톱(VNC)

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install curl wget git net-tools -y
sudo apt install vino -y

gsettings set org.gnome.Vino prompt-enabled false
gsettings set org.gnome.Vino require-encryption false
gsettings set org.gnome.Vino authentication-methods "['vnc']"

# 'YOUR_PASSWORD'를 본인이 사용할 비밀번호로 바꿔서 실행하세요.
# 이 값을 깃허브에 그대로 커밋하지 마세요.
gsettings set org.gnome.Vino vnc-password $(echo -n 'YOUR_PASSWORD' | base64)

mkdir -p ~/.config/autostart
cp /usr/share/applications/vino-server.desktop ~/.config/autostart/
sudo reboot
```

> 보안 참고: 위 설정은 VNC를 암호화 없이 활성화합니다. 외부에 노출된 네트워크라면
> SSH 터널 또는 VPN을 통해서만 접속하는 것을 권장합니다.

## 1단계 - Python 패키지 설치

```bash
pip3 install djitellopy
pip3 install ultralytics
pip3 install numpy==1.23.5 --break-system-packages
pip3 install onnx --break-system-packages
pip3 install python-dotenv --break-system-packages
```

## 2단계 - torchvision 빌드 (PyTorch 1.12에 맞는 v0.13.0)

```bash
sudo apt-get install -y libjpeg-dev zlib1g-dev libpython3-dev libavcodec-dev libavformat-dev libswscale-dev

cd ~
git clone --branch v0.13.0 https://github.com/pytorch/vision torchvision
cd torchvision
export BUILD_VERSION=0.13.0
python3 setup.py install --user
cd ~
```

## 3단계 - OpenCV CUDA 버전 빌드

```bash
# 기존 OpenCV 제거
sudo dpkg --configure -a
sudo apt remove python3-opencv -y
pip3 uninstall opencv-python opencv-python-headless -y

# 의존성 설치
sudo apt-get install -y \
    cmake git libgtk2.0-dev pkg-config \
    libavcodec-dev libavformat-dev libswscale-dev \
    libtbb2 libtbb-dev libjpeg-dev libpng-dev \
    libtiff-dev libdc1394-22-dev

# 소스 클론
cd ~
git clone https://github.com/opencv/opencv.git
git clone https://github.com/opencv/opencv_contrib.git
cd opencv && git checkout 4.8.0
cd ../opencv_contrib && git checkout 4.8.0

# 빌드 (30~60분 소요)
cd ~/opencv
mkdir build && cd build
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

# Python 경로 설정
echo "export PYTHONPATH=/usr/local/lib/python3.8/site-packages:$PYTHONPATH" >> ~/.bashrc
source ~/.bashrc
```

`CUDA_ARCH_BIN=7.2`는 Jetson Xavier(NX/AGX) 기준입니다. 다른 보드를 사용한다면
[NVIDIA GPU Compute Capability 표](https://developer.nvidia.com/cuda-gpus)에서
본인 보드에 맞는 값을 확인하세요.

## 4단계 - TensorRT 엔진 변환

```bash
# best.onnx를 Jetson으로 전송한 뒤, 해당 경로에서:
cd ~/Desktop/drone_test
/usr/src/tensorrt/bin/trtexec \
    --onnx=best.onnx \
    --saveEngine=best.engine \
    --fp16
```

변환된 `best.engine` 경로를 `config/.env`의 `ENGINE_PATH`에 입력하세요.

## 5단계 - Jetson 최대 성능 모드

```bash
sudo nvpmodel -m 0
sudo jetson_clocks

# 부팅 시 자동 적용
sudo bash -c 'echo "nvpmodel -m 0" >> /etc/rc.local'
sudo bash -c 'echo "jetson_clocks" >> /etc/rc.local'
sudo chmod +x /etc/rc.local
```

## 6단계 - 설치 확인

```bash
# PyTorch CUDA 확인
python3 -c "import torch; print(torch.cuda.is_available())"
# → True

# OpenCV CUDA 확인
python3 -c "import cv2; print(cv2.cuda.getCudaEnabledDeviceCount())"
# → 1

# torchvision 확인
python3 -c "import torchvision; print(torchvision.__version__)"
# → 0.13.0
```

모두 정상이면 `config/.env` 설정 후 `scripts/drone{1,2,3}_chase.py`를 실행할 준비가 끝났습니다.
