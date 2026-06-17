#!/usr/bin/env bash
# ==============================================================
# 05_export_tensorrt_engine.sh
# --------------------------------------------------------------
# best.onnx -> best.engine (TensorRT, FP16) 변환
#
# 사용법:
#   ./setup/05_export_tensorrt_engine.sh /path/to/best.onnx /path/to/best.engine
#
# 인자를 생략하면 기본값을 사용합니다:
#   ONNX_PATH   = ./best.onnx
#   ENGINE_PATH = ./best.engine
# ==============================================================
set -euo pipefail

ONNX_PATH="${1:-./best.onnx}"
ENGINE_PATH="${2:-./best.engine}"

if [[ ! -f "$ONNX_PATH" ]]; then
  echo "❌ ONNX 파일을 찾을 수 없습니다: $ONNX_PATH"
  echo "   best.onnx 를 Jetson으로 먼저 전송해주세요."
  exit 1
fi

echo "🔄 TensorRT 엔진 변환 중... (${ONNX_PATH} → ${ENGINE_PATH})"
/usr/src/tensorrt/bin/trtexec \
    --onnx="$ONNX_PATH" \
    --saveEngine="$ENGINE_PATH" \
    --fp16

echo "✅ 변환 완료: $ENGINE_PATH"
echo "ℹ️  config/.env 의 ENGINE_PATH 값을 이 경로로 업데이트하세요."
