#!/bin/bash
# AutoDL 实验执行脚本
# 用法: bash run_experiment.sh --exp <experiment_name> [--gpu 0] [--background]
set -euo pipefail

GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'
log()  { echo -e "${GREEN}[OK]${NC} $*"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $*"; }
err()  { echo -e "${RED}[ERR]${NC} $*"; exit 1; }

EXP_NAME=""; GPU_ID="0"; BACKGROUND="false"; EXTRA_ARGS=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --exp) EXP_NAME="$2"; shift 2 ;;
        --gpu) GPU_ID="$2"; shift 2 ;;
        --background) BACKGROUND="true"; shift ;;
        --) shift; EXTRA_ARGS="$*"; break ;;
        *) EXTRA_ARGS="$EXTRA_ARGS $1"; shift ;;
    esac
done

[ -z "$EXP_NAME" ] && err "请指定实验名: --exp <name>"

# 确定 vault 路径
VAULT_PATH="${OBSIDIAN_VAULT_PATH:-$HOME/论文阅读}"
EXP_DIR="$VAULT_PATH/experiments/$EXP_NAME"
PROJECT_DIR="${PROJECT_DIR:-$HOME/自动论文助手}"

[ ! -d "$EXP_DIR" ] && err "实验目录不存在: $EXP_DIR"

log "实验: $EXP_NAME"
log "GPU:  $GPU_ID"
log "目录: $EXP_DIR"

# 代码审阅（安全性检查 - 确保 GPU 不会白跑）
REVIEW_SCRIPT="$HOME/.claude/skills/code-review/scripts/check_imports.py"
if [ -f "$EXP_DIR/train.py" ] && [ -f "$REVIEW_SCRIPT" ]; then
    log "运行代码审阅..."
    python3 "$REVIEW_SCRIPT" --file "$EXP_DIR/train.py" --json > /tmp/review_${EXP_NAME}.json 2>/dev/null || true
    ERRORS=$(python3 -c "import json; d=json.load(open('/tmp/review_${EXP_NAME}.json')); print(d.get('stats',{}).get('error',0))" 2>/dev/null || echo "0")
    if [ "$ERRORS" -gt 0 ]; then
        warn "代码审阅发现 $ERRORS 个错误！查看: /tmp/review_${EXP_NAME}.json"
        warn "建议修复后再运行，或设置 SKIP_REVIEW=1 跳过"
        [ "${SKIP_REVIEW:-0}" != "1" ] && err "请先修复代码错误"
    else
        log "代码审阅通过"
    fi
fi

# 创建日志目录
LOG_DIR="$EXP_DIR/logs"
mkdir -p "$LOG_DIR"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
LOG_FILE="$LOG_DIR/train_${TIMESTAMP}.log"

# 设置 GPU
export CUDA_VISIBLE_DEVICES="$GPU_ID"

# 安装依赖（如有）
if [ -f "$EXP_DIR/requirements.txt" ]; then
    log "安装实验依赖..."
    pip install -r "$EXP_DIR/requirements.txt" --quiet
fi

# 运行训练
run_cmd() {
    echo "============================================"
    echo "  实验: $EXP_NAME"
    echo "  时间: $(date '+%Y-%m-%d %H:%M:%S')"
    echo "  GPU:  $CUDA_VISIBLE_DEVICES"
    echo "  $(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader 2>/dev/null || echo 'N/A')"
    echo "============================================"
    cd "$EXP_DIR"
    python3 train.py --config config.yaml $EXTRA_ARGS 2>&1
}

if [ "$BACKGROUND" = "true" ]; then
    log "后台运行，日志: $LOG_FILE"
    nohup bash -c "$(declare -f run_cmd); run_cmd" > "$LOG_FILE" 2>&1 &
    PID=$!
    echo "  PID: $PID"
    echo "  监控: tail -f $LOG_FILE"
    echo "  停止: kill $PID"
    echo "$PID" > "$EXP_DIR/.pid"
else
    run_cmd | tee "$LOG_FILE"
fi

# 保存退出码
EXIT_CODE=${PIPESTATUS[0]:-0}

# 更新实验状态
if [ -f "$EXP_DIR/experiment_note.md" ]; then
    if [ $EXIT_CODE -eq 0 ]; then
        sed -i 's/status: "running"/status: "completed"/' "$EXP_DIR/experiment_note.md" 2>/dev/null || true
    else
        sed -i 's/status: "running"/status: "failed"/' "$EXP_DIR/experiment_note.md" 2>/dev/null || true
    fi
fi

log "退出码: $EXIT_CODE"
exit $EXIT_CODE
