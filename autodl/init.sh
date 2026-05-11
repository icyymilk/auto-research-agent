#!/bin/bash
# AutoDL 一键初始化脚本
# 用法: bash init.sh [--git-url <repo_url>] [--vault-path <path>]
set -euo pipefail

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'
log()  { echo -e "${GREEN}[OK]${NC} $*"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $*"; }
err()  { echo -e "${RED}[ERR]${NC} $*"; exit 1; }

# ── 默认配置 ──────────────────────────────────────────
REPO_URL="${REPO_URL:-}"
VAULT_PATH="${VAULT_PATH:-$HOME/论文阅读}"
PROJECT_DIR="${PROJECT_DIR:-$HOME/自动论文助手}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
INSTALL_CLAUDE_CODE="${INSTALL_CLAUDE_CODE:-true}"

# ── 参数解析 ──────────────────────────────────────────
while [[ $# -gt 0 ]]; do
    case "$1" in
        --git-url) REPO_URL="$2"; shift 2 ;;
        --vault-path) VAULT_PATH="$2"; shift 2 ;;
        --project-dir) PROJECT_DIR="$2"; shift 2 ;;
        --no-claude-code) INSTALL_CLAUDE_CODE="false"; shift ;;
        -h|--help)
            echo "AutoDL 初始化脚本"
            echo "用法: bash init.sh [选项]"
            echo "  --git-url <url>      Git 仓库地址（必填）"
            echo "  --vault-path <path>  Obsidian vault 路径（默认 ~/论文阅读）"
            echo "  --project-dir <path> 项目目录（默认 ~/自动论文助手）"
            echo "  --no-claude-code     跳过 Claude Code 安装"
            exit 0
            ;;
        *) err "未知参数: $1" ;;
    esac
done

echo "======================================================"
echo "  自动科研助手 — AutoDL 初始化"
echo "  $(date '+%Y-%m-%d %H:%M')"
echo "======================================================"
echo ""

# ── Step 1: 系统信息 ─────────────────────────────────
log "检测系统环境..."
echo "  OS: $(cat /etc/os-release 2>/dev/null | grep PRETTY_NAME | cut -d= -f2 | tr -d '\"' || echo 'unknown')"
echo "  Python: $($PYTHON_BIN --version 2>/dev/null || echo 'not found')"
echo "  GPU: $(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo 'not detected')"
echo "  CUDA: $(nvcc --version 2>/dev/null | grep 'release' | awk '{print $5}' | tr -d ',' || echo 'not found')"

# ── Step 2: 环境变量 ─────────────────────────────────
log "配置环境变量..."
SHELL_RC="$HOME/.$(basename $SHELL)rc"
[[ "$SHELL" == *"zsh"* ]] && SHELL_RC="$HOME/.zshrc"
[[ "$SHELL" == *"bash"* ]] && SHELL_RC="$HOME/.bashrc"

for VAR in "OBSIDIAN_VAULT_PATH" "VAULT_PATH"; do
    if ! grep -q "export ${VAR}=" "$SHELL_RC" 2>/dev/null; then
        echo "export ${VAR}=\"$VAULT_PATH\"" >> "$SHELL_RC"
        log "已添加 export ${VAR}=$VAULT_PATH 到 $SHELL_RC"
    fi
done
export OBSIDIAN_VAULT_PATH="$VAULT_PATH"

# ── Step 3: 创建目录 ─────────────────────────────────
log "创建目录结构..."
mkdir -p "$VAULT_PATH"/{10_Daily,"20_Research/Papers",30_Ideas,"99_System/Config",experiments,papers_writing}
log "Vault 目录: $VAULT_PATH"

# ── Step 4: 克隆/更新仓库 ────────────────────────────
if [ -n "$REPO_URL" ]; then
    if [ -d "$PROJECT_DIR/.git" ]; then
        log "仓库已存在，更新..."
        cd "$PROJECT_DIR" && git pull --ff-only
    else
        log "克隆仓库: $REPO_URL"
        git clone "$REPO_URL" "$PROJECT_DIR"
    fi
elif [ -d "$PROJECT_DIR/.git" ]; then
    log "使用已有仓库: $PROJECT_DIR"
    cd "$PROJECT_DIR" && git pull --ff-only
else
    warn "未指定 Git 仓库地址（--git-url），跳过克隆"
fi

# ── Step 5: 安装 Skill ───────────────────────────────
if [ -d "$PROJECT_DIR/skills" ]; then
    log "安装 Skill 到 ~/.claude/skills/ ..."
    mkdir -p ~/.claude/skills/
    cp -r "$PROJECT_DIR/skills/"* ~/.claude/skills/ 2>/dev/null || true
    log "Skill 已安装: $(ls ~/.claude/skills/ | tr '\n' ' ')"
fi

# ── Step 6: Python 依赖 ──────────────────────────────
log "安装 Python 依赖..."
$PYTHON_BIN -m pip install --quiet --upgrade pip

# 基础依赖（所有 skill 共用）
$PYTHON_BIN -m pip install --quiet \
    pyyaml requests pyarrow

# ML 依赖（实验需要）
if python3 -c "import torch" 2>/dev/null; then
    log "PyTorch 已安装: $(python3 -c 'import torch; print(torch.__version__)')"
else
    warn "PyTorch 未安装，请手动安装对应 CUDA 版本:"
    echo "  pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121"
fi

# 可选的实验依赖
$PYTHON_BIN -m pip install --quiet \
    transformers peft datasets wandb evaluate 2>/dev/null || \
    warn "部分 ML 库安装失败，稍后可手动安装"

# ── Step 7: Claude Code ──────────────────────────────
if [ "$INSTALL_CLAUDE_CODE" = "true" ]; then
    if command -v claude &>/dev/null; then
        log "Claude Code 已安装: $(claude --version 2>/dev/null || echo 'ok')"
    else
        log "安装 Claude Code..."
        npm install -g @anthropic-ai/claude-code 2>/dev/null || \
            warn "Claude Code 安装失败，请手动安装: npm install -g @anthropic-ai/claude-code"
    fi
fi

# ── Step 8: Git 配置 ─────────────────────────────────
if [ -d "$PROJECT_DIR/.git" ]; then
    log "Git 配置..."
    cd "$PROJECT_DIR"
    git config user.name "${GIT_USER:-AutoDL Bot}"
    git config user.email "${GIT_EMAIL:-autodl-bot@example.com}"
fi

# ── 完成 ─────────────────────────────────────────────
echo ""
echo "======================================================"
echo -e "  ${GREEN}初始化完成!${NC}"
echo "======================================================"
echo ""
echo "  环境路径:"
echo "    Vault:     $VAULT_PATH"
echo "    Project:   $PROJECT_DIR"
echo "    Skills:    ~/.claude/skills/"
echo ""
echo "  下一步:"
echo "    1. exec \$SHELL -l                      # 重载环境变量"
echo "    2. cd $PROJECT_DIR                      # 进入项目目录"
echo "    3. claude                                # 启动 Claude Code"
echo "    4. 在 claude 中: /research-orchestrator 研究进度如何？"
echo ""
echo "  GPU 检查:"
echo "    python3 $HOME/.claude/skills/experiment-runner/scripts/gpu_check.py"
echo ""
