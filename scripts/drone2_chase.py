"""
drone2_chase.py
------------------------------------------------------------
릴레이 추적 시스템 - Drone2 (중계 드론)

역할:
  - Drone1으로부터 UDP "START" 신호를 받기 전까지는 대기(전진 비활성)
  - START 수신 후 YOLO(TensorRT) + ByteTrack/BotSORT 로 타겟 추적 시작
  - LOST_TIME_LIMIT 초 이상 타겟을 놓치면 UDP로 Drone3에 "START" 전송 후 자동 착륙

설정값은 config/.env 파일에서 로드합니다.
------------------------------------------------------------
"""

from djitellopy import Tello
from ultralytics import YOLO
import cv2
import time
import numpy as np
import socket
import sys

from config_loader import load_config

cfg = load_config()

# ================================================================
# 설정 (config/.env 에서 로드)
# ================================================================
ENGINE_PATH     = cfg["ENGINE_PATH"]
TRACKER_MODE    = cfg["TRACKER_MODE"]
CONF_THRESH     = cfg["CONF_THRESH"]
TARGET_AREA     = cfg["TARGET_AREA"]
LOST_TIME_LIMIT = cfg["LOST_TIME_LIMIT"]

KP_YAW    = cfg["KP_YAW"]
KP_UD     = cfg["KP_UD"]
KP_FB     = cfg["KP_FB"]
MAX_SPEED = cfg["MAX_SPEED"]

# ================================================================
# UDP (Drone1 → Drone2 수신, Drone2 → Drone3 송신)
# ================================================================
RECV_PORT = cfg["DRONE2_RECV_PORT"]
NEXT_IP   = cfg["DRONE3_IP"]
SEND_PORT = cfg["DRONE3_SEND_PORT"]

recv_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
recv_sock.bind(("0.0.0.0", RECV_PORT))
recv_sock.setblocking(False)

send_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

# ================================================================
# TensorRT 모델 로드
# ================================================================
print("⏳ TensorRT engine loading...")
model = YOLO(ENGINE_PATH, task="detect")
print(f"✅ TensorRT engine loaded | tracker: {TRACKER_MODE.upper()}")

# ================================================================
# 핸드오프 함수
# ================================================================
def handle_lost():
    print("📡 Send START to Drone3 → handoff")
    send_sock.sendto(b"START", (NEXT_IP, SEND_PORT))
    tello.send_rc_control(0, 0, 0, 0)
    time.sleep(0.5)
    tello.land()
    cv2.destroyAllWindows()
    tello.streamoff()
    tello.end()
    sys.exit(0)

# ================================================================
# 드론
# ================================================================
tello = Tello()

started         = False
lost_start      = None
frame_count     = 0
fps_time        = time.time()
fps             = 0
target_id       = None
target_lost_cnt = 0
LOST_FRAME_GATE = 5

try:
    tello.connect()
    print("🔋 Battery:", tello.get_battery(), "%")
    tello.streamon()

    frame_read = tello.get_frame_read()
    print("📷 Waiting for frame...")
    while frame_read.frame is None:
        time.sleep(0.1)
    print("📷 Frame reception started!")

    tello.takeoff()
    time.sleep(3)
    tello.move_up(100)
    takeoff_time = time.time()
    last_rc_time = time.time()
    print(f"🛰 Drone2 [{TRACKER_MODE.upper()}] Waiting (fb activates after START)")

    while True:

        # ── START 수신 ────────────────────────────────────────
        try:
            data, _ = recv_sock.recvfrom(1024)
            if data == b"START":
                started         = True
                lost_start      = None
                target_lost_cnt = 0
                print("🚀 START received → fb activated")
        except BlockingIOError:
            pass

        frame = frame_read.frame
        if frame is None:
            continue

        frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        h, w, _ = frame.shape
        cx_frame = w // 2
        cy_frame = h // 2

        yaw = 0
        ud  = 0
        fb  = 0
        found_target  = False
        display_frame = frame.copy()

        # ── 트래킹 ───────────────────────────────────────────
        results = model.track(
            frame,
            conf=CONF_THRESH,
            imgsz=416,
            persist=True,
            verbose=False,
            device="cuda",
            tracker=f"{TRACKER_MODE}.yaml"
        )
        display_frame = results[0].plot()

        if results[0].boxes is not None and len(results[0].boxes) > 0:
            boxes = results[0].boxes
            if boxes.id is not None:
                ids   = boxes.id.cpu().numpy().astype(int)
                xyxys = boxes.xyxy.cpu().numpy()

                if target_id is None:
                    areas     = [(b[2]-b[0])*(b[3]-b[1]) for b in xyxys]
                    target_id = ids[int(np.argmax(areas))]
                    print(f"🎯 Target ID fixed: {target_id}")

                if target_id in ids:
                    idx = list(ids).index(target_id)
                    x1, y1, x2, y2 = map(int, xyxys[idx])
                    found_target = True

                    obj_cx = (x1 + x2) // 2
                    obj_cy = (y1 + y2) // 2
                    area   = (x2 - x1) * (y2 - y1)

                    cv2.rectangle(display_frame,(x1,y1),(x2,y2),(0,0,255),3)
                    cv2.putText(display_frame, f"TARGET ID:{target_id}",
                                (x1,y1-10), cv2.FONT_HERSHEY_SIMPLEX,
                                0.6, (0,0,255), 2)

                    error_x    = obj_cx - cx_frame
                    error_y    = obj_cy - cy_frame
                    error_area = area - TARGET_AREA

                    yaw = int(np.clip( error_x    * KP_YAW, -MAX_SPEED, MAX_SPEED))
                    ud  = int(np.clip(-error_y    * KP_UD,  -MAX_SPEED, MAX_SPEED))
                    fb  = int(np.clip(-error_area * KP_FB,  -MAX_SPEED, MAX_SPEED)) if started else 0

        # ── 타겟 상실 처리 (START 이후에만) ──────────────────
        if found_target:
            lost_start      = None
            target_lost_cnt = 0
        elif started:
            target_lost_cnt += 1

            if target_lost_cnt >= LOST_FRAME_GATE:
                if lost_start is None:
                    lost_start = time.time()
                    print("⚠ Target lost — timer started")
                elif time.time() - lost_start > LOST_TIME_LIMIT:
                    print(f"❌ {LOST_TIME_LIMIT}sec lost → handoff")
                    handle_lost()
                else:
                    elapsed = time.time() - lost_start
                    print(f"⚠ Target lost: {elapsed:.1f}sec / {LOST_TIME_LIMIT}sec")

            if lost_start and time.time() - lost_start > 2.0:
                target_id = None

        # ── RC 제어 ───────────────────────────────────────────
        if time.time() - takeoff_time > 5:
            if time.time() - last_rc_time > 0.05:
                tello.send_rc_control(0, fb, ud, yaw)
                last_rc_time = time.time()
        else:
            tello.send_rc_control(0, 0, 0, 0)

        # ── FPS 표시 ──────────────────────────────────────────
        frame_count += 1
        if frame_count % 30 == 0:
            fps      = 30 / (time.time() - fps_time)
            fps_time = time.time()
            print(f"📊 FPS: {fps:.1f}")
        cv2.putText(display_frame, f"FPS:{fps:.1f}", (10,60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,0), 2)

        status = "▶ Tracking" if started else "⏸ Waiting"
        cv2.putText(display_frame, f"Drone2 [{TRACKER_MODE.upper()}] {status}",
                    (10,30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,255), 2)
        cv2.imshow("Drone2 Tracking", display_frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            print("👋 Closing")
            break

except Exception as e:
    print("Error:", e)
    import traceback; traceback.print_exc()

finally:
    tello.send_rc_control(0, 0, 0, 0)
    time.sleep(0.5)
    tello.land()
    cv2.destroyAllWindows()
    tello.streamoff()
    tello.end()
