"""
config_loader.py
------------------------------------------------------------
.env 파일에서 설정값을 읽어오는 공통 모듈.
각 drone*_chase.py 스크립트에서 import 하여 사용합니다.

사용법:
    from config_loader import load_config
    cfg = load_config()
    print(cfg["ENGINE_PATH"])
------------------------------------------------------------
"""

import os
from pathlib import Path

# python-dotenv가 있으면 사용, 없으면 간단한 자체 파서로 대체
try:
    from dotenv import load_dotenv
    _HAS_DOTENV = True
except ImportError:
    _HAS_DOTENV = False


def _simple_env_parser(env_path: Path) -> None:
    """python-dotenv가 설치되지 않은 환경을 위한 대체 파서."""
    if not env_path.exists():
        return
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())


def load_config(env_path: str = None) -> dict:
    """
    .env 파일을 로드하고 타입 변환된 설정 딕셔너리를 반환합니다.
    env_path를 지정하지 않으면 ../config/.env 를 기본으로 사용합니다.
    """
    if env_path is None:
        env_path = Path(__file__).resolve().parent.parent / "config" / ".env"
    else:
        env_path = Path(env_path)

    if _HAS_DOTENV:
        load_dotenv(dotenv_path=env_path)
    else:
        _simple_env_parser(env_path)

    if not env_path.exists():
        print(f"⚠ 설정 파일을 찾을 수 없습니다: {env_path}")
        print("  config/.env.example 을 복사해서 config/.env 를 만들어주세요.")

    def _get(key, default, cast=str):
        raw = os.environ.get(key, default)
        try:
            return cast(raw)
        except (TypeError, ValueError):
            return default

    return {
        "ENGINE_PATH":      _get("ENGINE_PATH", "your engine path", str),
        "TRACKER_MODE":     _get("TRACKER_MODE", "bytetrack", str),
        "CONF_THRESH":      _get("CONF_THRESH", 0.4, float),
        "TARGET_AREA":      _get("TARGET_AREA", 999999999, int),
        "LOST_TIME_LIMIT":  _get("LOST_TIME_LIMIT", 15, int),
        "KP_YAW":           _get("KP_YAW", 0.10, float),
        "KP_UD":            _get("KP_UD", 0.10, float),
        "KP_FB":            _get("KP_FB", 0.0002, float),
        "MAX_SPEED":        _get("MAX_SPEED", 20, int),

        "DRONE1_SEND_PORT": _get("DRONE1_SEND_PORT", 6000, int),
        "DRONE2_IP":        _get("DRONE2_IP", "127.0.0.1", str),

        "DRONE2_RECV_PORT": _get("DRONE2_RECV_PORT", 6000, int),
        "DRONE3_IP":        _get("DRONE3_IP", "127.0.0.1", str),
        "DRONE3_SEND_PORT": _get("DRONE3_SEND_PORT", 6000, int),

        "DRONE3_RECV_PORT": _get("DRONE3_RECV_PORT", 6000, int),
    }
