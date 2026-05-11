#!/usr/bin/env python3
"""GPU 资源检测脚本"""

import json
import sys
import subprocess
import platform


def check_nvidia_gpu():
    """检查 NVIDIA GPU"""
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total,memory.free",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0 and result.stdout.strip():
            lines = result.stdout.strip().split("\n")
            gpus = []
            for i, line in enumerate(lines):
                parts = [p.strip() for p in line.split(",")]
                if len(parts) >= 3:
                    gpus.append({
                        "index": i,
                        "name": parts[0],
                        "memory_total_mb": int(parts[1]),
                        "memory_free_mb": int(parts[2]),
                    })
            return {
                "available": True,
                "backend": "cuda",
                "gpus": gpus,
                "total_vram_gb": sum(g["memory_total_mb"] for g in gpus) / 1024,
                "free_vram_gb": sum(g["memory_free_mb"] for g in gpus) / 1024,
            }
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return {"available": False}


def check_mps_gpu():
    """检查 Apple Silicon GPU (MPS)"""
    if platform.system() != "Darwin":
        return {"available": False}

    try:
        result = subprocess.run(
            ["sysctl", "-n", "machdep.cpu.brand_string"],
            capture_output=True, text=True, timeout=5
        )
        cpu = result.stdout.strip()
        if "Apple" not in cpu:
            return {"available": False}

        # 检测 Apple Silicon 型号
        is_apple_silicon = any(
            chip in cpu for chip in ["M1", "M2", "M3", "M4", "M5"]
        )

        if not is_apple_silicon:
            return {"available": False}

        # 估算可用内存 (macOS 使用统一内存架构)
        try:
            mem_result = subprocess.run(
                ["sysctl", "-n", "hw.memsize"],
                capture_output=True, text=True, timeout=5
            )
            total_ram_gb = int(mem_result.stdout.strip()) / (1024**3)
        except Exception:
            total_ram_gb = 16  # 保守估计

        # 检查和估计 MPS 可用性
        try:
            import_test = subprocess.run(
                [sys.executable, "-c",
                 "import torch; print(torch.backends.mps.is_available())"],
                capture_output=True, text=True, timeout=30
            )
            mps_available = "True" in import_test.stdout
        except Exception:
            mps_available = False

        return {
            "available": mps_available,
            "backend": "mps",
            "chip": cpu,
            "total_ram_gb": total_ram_gb,
            "usable_for_training": total_ram_gb >= 16,
            "pytorch_mps": mps_available,
        }
    except Exception:
        return {"available": False}


def check_pytorch():
    """检查 PyTorch 安装状态"""
    try:
        result = subprocess.run(
            [sys.executable, "-c",
             "import torch; print(torch.__version__); print('CUDA:', torch.cuda.is_available()); print('MPS:', torch.backends.mps.is_available() if hasattr(torch.backends, 'mps') else 'N/A')"],
            capture_output=True, text=True, timeout=30
        )
        lines = result.stdout.strip().split("\n")
        return {
            "installed": True,
            "version": lines[0] if lines else "unknown",
            "cuda_available": "True" in lines[1] if len(lines) > 1 else False,
            "mps_available": "True" in lines[2] if len(lines) > 2 else False,
        }
    except Exception:
        return {"installed": False}


def recommend_setup(gpu_info, pytorch_info):
    """根据硬件给出推荐"""
    nvidia = gpu_info.get("nvidia", {})
    mps = gpu_info.get("mps", {})

    if nvidia.get("available"):
        vram = nvidia.get("free_vram_gb", 0)
        if vram >= 40:
            return {
                "tier": "cloud_grade",
                "recommendation": "local",
                "can_train_7b": True,
                "can_train_1b": True,
                "suggestion": f"本地 {vram:.0f}GB VRAM，可训练 7B 模型（LoRA/全量微调）"
            }
        elif vram >= 16:
            return {
                "tier": "mid_grade",
                "recommendation": "local",
                "can_train_7b": "lora_only",
                "can_train_1b": True,
                "suggestion": f"本地 {vram:.0f}GB VRAM，可 LoRA 微调 7B，全量微调 1B 以下"
            }
        else:
            return {
                "tier": "entry_grade",
                "recommendation": "local_and_cloud",
                "can_train_7b": False,
                "can_train_1b": "lora_only",
                "suggestion": "显存较小，建议小规模验证后上云"
            }

    if mps.get("available"):
        ram = mps.get("total_ram_gb", 16)
        return {
            "tier": "apple_silicon",
            "recommendation": "local_and_cloud",
            "can_train_7b": False,
            "can_train_1b": True,
            "suggestion": f"Apple {mps.get('chip', 'Silicon')} + {ram:.0f}GB 统一内存。可 LoRA 微调 1B 以下模型、推理评测。7B+ 模型需云 GPU。"
        }

    return {
        "tier": "no_gpu",
        "recommendation": "cloud",
        "can_train_7b": False,
        "can_train_1b": False,
        "suggestion": "无可用 GPU。建议使用 AutoDL（国内）/ Lambda Labs（国外）租用 GPU。"
    }


def main():
    nvidia = check_nvidia_gpu()
    mps = check_mps_gpu()
    pytorch = check_pytorch()

    gpu_info = {
        "nvidia": nvidia,
        "mps": mps,
    }

    has_any_gpu = nvidia["available"] or mps["available"]
    recommendation = recommend_setup(gpu_info, pytorch)

    output = {
        "has_gpu": has_any_gpu,
        "platform": platform.system(),
        "gpu_info": gpu_info,
        "pytorch": pytorch,
        "recommendation": recommendation,
        "cloud_options": [
            {"name": "AutoDL", "url": "https://www.autodl.com", "avg_price": "¥2-8/小时"},
            {"name": "恒源云", "url": "https://www.hengyuancloud.com", "avg_price": "¥3-10/小时"},
            {"name": "Lambda Labs", "url": "https://lambdalabs.com", "avg_price": "$1-3/小时"},
        ]
    }

    print(json.dumps(output, ensure_ascii=False, indent=2))
    return output


if __name__ == "__main__":
    main()
