from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def normalized(value: dict) -> dict:
    value.pop("elapsed_seconds", None)
    environment = value.get("environment")
    if isinstance(environment, dict):
        environment.pop("python", None)
        environment.pop("platform", None)
    return value


def run_once(output: Path) -> dict:
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "run.py"),
            "--config",
            str(ROOT / "config.json"),
            "--output",
            str(output),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return normalized(json.loads(output.read_text(encoding="utf-8")))


def main() -> None:
    with tempfile.TemporaryDirectory() as directory:
        first = run_once(Path(directory) / "first.json")
        second = run_once(Path(directory) / "second.json")
    committed = normalized(
        json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    )
    assert first == second, "fixed-seed statistics are not deterministic"
    assert first == committed, "results.json is stale"
    checks = first["numerical_checks"]
    assert checks["solver_failures"] == 0
    assert checks["cap_violations"] == 0
    assert checks["metric_trust_ratio_violations"] == 0
    family = first["raco_optimal_unbounded_leakage_family"]
    assert family[-1]["low_weight_relative_amplification"] > 9999.0
    assert all(row["dual_solution"][1] > 1.0 - 1e-8 for row in family)
    assert all(row["dual_relative_objective_gap_bound"] < 1e-10 for row in family)
    assert first["aggregate"]["bm_raco_kappa_2"]["preference_leakage_p95"] <= 2.0 + 1e-9
    assert first["targeted_optimizer_mismatch_counterexample"][
        "weighted_descent_failed"
    ]
    targeted = first["targeted_optimizer_mismatch_counterexample"]
    assert targeted["dual_solution_distance_to_endpoint"] < 1e-8
    assert targeted["dual_relative_objective_gap_bound"] < 1e-10
    for rho in first["config"]["dual_gap_reduction_targets"]:
        row = first["aggregate"][f"pc_raco_rho_{rho:g}"]
        distribution = first["distributions"][f"pc_raco_rho_{rho:g}"]
        assert row["target_failed"] == 0.0
        assert row["dual_gap_reduction"] + 1e-8 >= rho
        assert row["relative_budget_bracket_width"] < 2e-3
        assert distribution["relative_budget_bracket_width"]["p95"] < 3e-4
        assert distribution["relative_budget_bracket_width"]["max"] < 5e-3
    assert checks["max_relative_objective_gap_bound"] <= (
        10.0 * first["config"]["solver_tolerance"]
    )
    print("determinism, solver, cap, trust-region, adaptive-budget, and counterexample checks passed")


if __name__ == "__main__":
    main()
