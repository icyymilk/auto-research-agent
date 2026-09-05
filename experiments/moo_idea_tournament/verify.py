from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def normalize(value: dict) -> dict:
    value.pop("elapsed_seconds", None)
    for regime in value["bs_raco"].values():
        regime.pop("bootstrap_runtime_seconds", None)
    return value


def run_once(path: Path) -> dict:
    subprocess.run(
        [sys.executable, str(ROOT / "run.py"), "--config", str(ROOT / "config.json"), "--output", str(path)],
        check=True,
        capture_output=True,
        text=True,
    )
    return normalize(json.loads(path.read_text(encoding="utf-8")))


def main() -> None:
    with tempfile.TemporaryDirectory() as directory:
        first = run_once(Path(directory) / "first.json")
        second = run_once(Path(directory) / "second.json")
    assert first == second, "fixed-seed statistics are not deterministic"
    committed = normalize(json.loads((ROOT / "results.json").read_text(encoding="utf-8")))
    assert first == committed, "committed results.json is stale"
    assert first["cam_dpo"]["0.8"]["source_accuracy"] <= first["cam_dpo"]["0.8"]["coefficient_cosine_baseline_accuracy"]
    assert first["bs_raco"]["gaussian"]["three_way_gate"]["uncertain_rate"] > 0.85
    assert first["cabs_dpo"]["joint_stratified"]["epoch_gradient_relative_bias"] < 1e-12
    assert first["cabs_dpo"]["joint_stratified"]["relative_gram_error"] < first["cabs_dpo"]["random"]["relative_gram_error"]
    for correlation in ("0.5", "0.8", "0.95"):
        assert first["sacr_dpo_sensitivity"][correlation]["0.0"]["utility_advantage_vs_raco"] < 0.0
    print("determinism and core numerical assertions passed")


if __name__ == "__main__":
    main()
