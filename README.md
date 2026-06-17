# Drone Relay Tracking System

Tello 드론 3대가 릴레이(이어달리기) 방식으로 하나의 타겟을 추적하는 시스템입니다.
각 드론은 YOLO(TensorRT) + ByteTrack/BotSORT로 타겟을 탐지·고정 추적하며,
일정 시간 이상 타겟을 놓치면 UDP 신호로 다음 드론에 추적을 인계(handoff)합니다.

```
Drone1 ──(타겟 15초 이상 상실 시 "START" 전송)──▶ Drone2 ──(동일)──▶ Drone3 (마지막, 착륙)
```

## 동작 개요

- Drone1: 이륙 즉시 추적 시작. 타겟 ID를 최초 탐지 시 자동 고정.
- Drone2 / Drone3: 이륙 후 대기 상태로 호버링하다가, 이전 드론으로부터 `START` UDP 패킷을 받으면 전진(추격) 제어 활성화.
- 모든 드론: 타겟을 `LOST_TIME_LIMIT`초 이상 연속으로 놓치면 다음 드론에 핸드오프 신호를 보내고 자동 착륙 (Drone3는 다음 드론이 없으므로 바로 착륙).

## 레포 구조

```
.
├── scripts/
│   ├── config_loader.py     # .env 설정 로더 (공통)
│   ├── drone1_chase.py      # Drone1 실행 스크립트
│   ├── drone2_chase.py      # Drone2 실행 스크립트
│   └── drone3_chase.py      # Drone3 실행 스크립트 (마지막 드론)
├── setup/                   # Jetson Xavier 초기 셋팅 스크립트 (01~07 순서대로 실행)
├── config/
│   └── .env.example         # 환경설정 예시 (복사해서 .env로 사용)
├── docs/
│   └── jetson_setup.md      # 상세 셋팅 가이드 (수동 실행 시 참고)
├── requirements.txt
└── .gitignore
```

## 빠른 시작

### 1. 레포 클론

```bash
git clone https://github.com/<your-username>/drone-relay-tracking.git
cd drone-relay-tracking
```

### 2. Jetson Xavier 환경 셋팅

각 드론을 제어할 PC/Jetson 보드마다 아래 스크립트를 순서대로 실행합니다.
자세한 설명은 [`docs/jetson_setup.md`](docs/jetson_setup.md) 참고.

```bash
chmod +x setup/*.sh

./setup/01_setup_jetson_base.sh        # 시스템 업데이트 + VNC 원격 데스크톱
./setup/02_install_python_packages.sh  # djitellopy, ultralytics 등
./setup/03_build_torchvision.sh        # torchvision 0.13.0 빌드
./setup/04_build_opencv_cuda.sh        # OpenCV CUDA 빌드 (30~60분)
./setup/05_export_tensorrt_engine.sh path/to/best.onnx path/to/best.engine
./setup/06_set_max_performance.sh      # Jetson 최대 성능 모드 + 부팅 자동화
./setup/07_verify_install.sh           # 설치 확인
```

### 3. 환경설정 파일 만들기

```bash
cp config/.env.example config/.env
```

`config/.env`를 열어 본인 환경에 맞게 값을 채워주세요 (각 드론 PC마다 다르게 설정).

| 변수 | 설명 |
|---|---|
| `ENGINE_PATH` | 변환된 TensorRT 엔진(`best.engine`) 경로 |
| `TRACKER_MODE` | `bytetrack` 또는 `botsort` |
| `DRONE2_IP` | Drone1 → Drone2 핸드오프 대상 IP (Drone1 PC에서 설정) |
| `DRONE3_IP` | Drone2 → Drone3 핸드오프 대상 IP (Drone2 PC에서 설정) |
| `DRONE1_SEND_PORT`, `DRONE2_RECV_PORT`, `DRONE3_SEND_PORT`, `DRONE3_RECV_PORT` | UDP 핸드오프 포트 (기본 6000) |
| `KP_YAW`, `KP_UD`, `KP_FB`, `MAX_SPEED` | P-controller 게인 및 최대 속도 |
| `CONF_THRESH`, `TARGET_AREA`, `LOST_TIME_LIMIT` | 탐지 신뢰도 임계값 / 목표 면적 / 타겟 상실 허용 시간(초) |

> ⚠️ `config/.env`는 `.gitignore`에 등록되어 있어 커밋되지 않습니다. 실제 IP나 경로는 이 파일에만 적어주세요.

### 4. 실행

각 드론 PC에서 해당 스크립트를 실행합니다 (Wi-Fi로 각 Tello에 연결된 상태에서).

```bash
# Drone1 PC
python3 scripts/drone1_chase.py

# Drone2 PC
python3 scripts/drone2_chase.py

# Drone3 PC
python3 scripts/drone3_chase.py
```

실행 중 `q` 키를 누르면 해당 드론이 즉시 착륙합니다.

## 요구 사항

- Jetson Xavier (또는 동급 CUDA 지원 보드)
- Python 3.8
- PyTorch 1.12 + torchvision 0.13.0 (소스 빌드)
- OpenCV 4.8.0 (CUDA 빌드)
- TensorRT (Jetson에 기본 포함)
- DJI Tello 드론 × 3, 각 Tello와 1:1로 연결된 PC/보드 × 3

## 주의 사항

- 본 코드는 시야 내 단일 객체 추적을 위한 실험/연구용 코드입니다. 실제 비행 전에는 충분한 공간과 안전 거리를 확보하고, 비상 정지(`q` 키 또는 컨트롤러)가 가능한 상태에서만 운용하세요.
- 드론 비행은 해당 국가/지역의 항공법 및 비행 규정을 따라야 합니다.
- `CUDA_ARCH_BIN=7.2`는 Jetson Xavier 기준값입니다. 다른 보드를 사용한다면 본인 GPU의 Compute Capability를 확인 후 `setup/04_build_opencv_cuda.sh`의 값을 수정하세요.
