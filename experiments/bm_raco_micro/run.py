from __future__ import annotations

import argparse
import json
import platform
import time
from pathlib import Path

import numpy as np


def project_capped_simplex(vector: np.ndarray, upper: np.ndarray) -> np.ndarray:
    """Project onto {q >= 0, q <= upper, sum(q)=1}."""
    if float(np.sum(upper)) < 1.0 - 1e-12:
        raise ValueError("capped simplex is empty")
    low = float(np.min(vector - upper)) - 1.0
    high = float(np.max(vector)) + 1.0
    for _ in range(100):
        midpoint = (low + high) / 2.0
        projected = np.clip(vector - midpoint, 0.0, upper)
        if float(np.sum(projected)) > 1.0:
            low = midpoint
        else:
            high = midpoint
    projected = np.clip(vector - (low + high) / 2.0, 0.0, upper)
    total = float(np.sum(projected))
    if abs(total - 1.0) > 1e-10:
        raise RuntimeError(f"projection sum error: {total}")
    return projected / total


def objective(q: np.ndarray, gram: np.ndarray, weights: np.ndarray, c: float) -> float:
    base_norm = np.sqrt(max(float(weights @ gram @ weights), 0.0))
    mix_norm = np.sqrt(max(float(q @ gram @ q), 0.0))
    return float(q @ gram @ weights + c * base_norm * mix_norm)


def objective_gradient(
    q: np.ndarray, gram: np.ndarray, weights: np.ndarray, c: float
) -> np.ndarray:
    base_norm = np.sqrt(max(float(weights @ gram @ weights), 0.0))
    gram_q = gram @ q
    mix_norm = np.sqrt(max(float(q @ gram_q), 0.0))
    gradient = gram @ weights
    if mix_norm > 1e-14:
        gradient = gradient + c * base_norm * gram_q / mix_norm
    return gradient


def linear_minimizer(gradient: np.ndarray, upper: np.ndarray) -> np.ndarray:
    """Minimize a linear objective over a capped simplex by greedy filling."""
    output = np.zeros_like(gradient)
    remaining = 1.0
    for index in np.argsort(gradient):
        amount = min(float(upper[index]), remaining)
        output[index] = amount
        remaining -= amount
        if remaining <= 1e-14:
            break
    if remaining > 1e-10:
        raise RuntimeError("linear minimizer received an empty capped simplex")
    return output


def frank_wolfe_gap(
    q: np.ndarray, gram: np.ndarray, weights: np.ndarray, c: float, upper: np.ndarray
) -> tuple[float, float]:
    gradient = objective_gradient(q, gram, weights, c)
    atom = linear_minimizer(gradient, upper)
    gap = max(float(gradient @ (q - atom)), 0.0)
    relative = gap / (1.0 + abs(objective(q, gram, weights, c)))
    return gap, relative


def solve_mixture(
    gram: np.ndarray,
    weights: np.ndarray,
    c: float,
    kappa: float | None,
    steps: int,
    tolerance: float,
) -> tuple[np.ndarray, dict[str, float | int | bool]]:
    upper = np.ones_like(weights) if kappa is None else np.minimum(kappa * weights, 1.0)
    q = project_capped_simplex(weights.copy(), upper)
    base_norm = np.sqrt(max(float(weights @ gram @ weights), 0.0))
    learning_rate = 1.0
    residual = float("inf")
    for iteration in range(1, steps + 1):
        gradient = objective_gradient(q, gram, weights, c)
        residual = float(
            np.linalg.norm(q - project_capped_simplex(q - gradient, upper))
        )
        if residual <= tolerance:
            break
        current = objective(q, gram, weights, c)
        for _ in range(60):
            candidate = project_capped_simplex(q - learning_rate * gradient, upper)
            delta = candidate - q
            upper_model = current + float(gradient @ delta) + float(delta @ delta) / (
                2.0 * learning_rate
            )
            if objective(candidate, gram, weights, c) <= upper_model + 1e-14:
                q = candidate
                learning_rate = min(learning_rate * 1.2, 100.0)
                break
            learning_rate *= 0.5
        else:
            break
    gap, relative_gap = frank_wolfe_gap(q, gram, weights, c, upper)
    return q, {
        "iterations": iteration,
        "projected_kkt_residual": residual,
        "frank_wolfe_objective_gap_bound": gap,
        "relative_objective_gap_bound": relative_gap,
        "converged": residual <= tolerance and relative_gap <= 10.0 * tolerance,
    }


def solve_just_enough(
    gram: np.ndarray,
    weights: np.ndarray,
    c: float,
    unconstrained: np.ndarray,
    reduction_target: float,
    steps: int,
    tolerance: float,
    bisection_steps: int,
) -> tuple[np.ndarray, dict[str, object]]:
    """Bracket the smallest budget that removes a target fraction of the dual gap."""
    baseline = objective(weights, gram, weights, c)
    optimum = objective(unconstrained, gram, weights, c)
    gap = max(baseline - optimum, 0.0)
    target_value = baseline - reduction_target * gap
    if gap <= 1e-12:
        return weights.copy(), {
            "kappa": 1.0,
            "dual_gap_reduction": 1.0,
            "target_satisfied": True,
            "relative_budget_bracket_width": 0.0,
            "inner_diagnostics": [],
        }
    low = 1.0
    high = max(1.0, float(np.max(unconstrained / weights)))
    best = unconstrained.copy()
    diagnostics: list[dict[str, float | int | bool]] = []
    for _ in range(bisection_steps):
        midpoint = np.sqrt(low * high)
        candidate, inner = solve_mixture(
            gram, weights, c, midpoint, steps, tolerance
        )
        diagnostics.append(inner)
        value = objective(candidate, gram, weights, c)
        lower_bound = value - float(inner["frank_wolfe_objective_gap_bound"])
        if value <= target_value:
            high = midpoint
            best = candidate
        elif lower_bound > target_value:
            low = midpoint
        else:
            break
    achieved = objective(best, gram, weights, c)
    reduction = (baseline - achieved) / gap
    return best, {
        "kappa": high,
        "dual_gap_reduction": reduction,
        "target_satisfied": reduction + 1e-10 >= reduction_target,
        "relative_budget_bracket_width": (high - low) / max(high, 1.0),
        "inner_diagnostics": diagnostics,
    }


def make_gradients(
    rng: np.random.Generator, parameter_dim: int, objectives: int
) -> np.ndarray:
    raw = rng.normal(size=(parameter_dim, objectives))
    centered = raw - 0.72 * np.mean(raw, axis=1, keepdims=True)
    scales = np.exp(rng.normal(scale=0.45, size=objectives))
    centered /= np.maximum(np.linalg.norm(centered, axis=0, keepdims=True), 1e-15)
    return centered * scales


def make_preconditioner(
    rng: np.random.Generator, parameter_dim: int, condition: float
) -> np.ndarray:
    diagonal = np.geomspace(1.0, condition, parameter_dim)
    rng.shuffle(diagonal)
    return np.diag(diagonal)


def make_weights(
    rng: np.random.Generator, objectives: int, alpha: float, floor: float
) -> np.ndarray:
    weights = rng.dirichlet(np.full(objectives, alpha))
    weights = np.maximum(weights, floor)
    return weights / np.sum(weights)


def actual_direction(
    gradients: np.ndarray,
    preconditioner: np.ndarray,
    weights: np.ndarray,
    mixture: np.ndarray,
    c: float,
    metric_aware: bool,
) -> np.ndarray:
    weighted = gradients @ weights
    mixed = gradients @ mixture
    if metric_aware:
        base_squared = float(weighted @ preconditioner @ weighted)
        mix_squared = float(mixed @ preconditioner @ mixed)
        if mix_squared <= 1e-20 or base_squared <= 1e-20:
            return preconditioner @ weighted
        return preconditioner @ weighted + c * np.sqrt(base_squared) * (
            preconditioner @ mixed
        ) / np.sqrt(mix_squared)
    base_norm = float(np.linalg.norm(weighted))
    mix_norm = float(np.linalg.norm(mixed))
    pre_direction = weighted
    if mix_norm > 1e-14 and base_norm > 1e-14:
        pre_direction = weighted + c * base_norm * mixed / mix_norm
    return preconditioner @ pre_direction


def metrics(
    gradients: np.ndarray,
    preconditioner: np.ndarray,
    weights: np.ndarray,
    mixture: np.ndarray,
    direction: np.ndarray,
) -> dict[str, float | bool]:
    weighted = gradients @ weights
    improvements = gradients.T @ direction
    direction_norm = max(float(np.linalg.norm(direction)), 1e-15)
    normalized = improvements / np.maximum(
        np.linalg.norm(gradients, axis=0) * direction_norm, 1e-15
    )
    inverse = np.diag(1.0 / np.diag(preconditioner))
    base = preconditioner @ weighted
    base_metric_norm = np.sqrt(max(float(base @ inverse @ base), 1e-20))
    correction_metric_norm = np.sqrt(
        max(float((direction - base) @ inverse @ (direction - base)), 0.0)
    )
    return {
        "weighted_directional_improvement": float(weighted @ direction),
        "weighted_descent_failed": bool(float(weighted @ direction) <= 0.0),
        "worst_normalized_objective_improvement": float(np.min(normalized)),
        "mean_normalized_objective_improvement": float(np.mean(normalized)),
        "preference_leakage": float(np.max(mixture / weights)),
        "minimum_user_weight": float(np.min(weights)),
        "actual_metric_correction_ratio": float(
            correction_metric_norm / base_metric_norm
        ),
    }


def summarize(rows: list[dict[str, float | bool]]) -> dict[str, float]:
    keys = [key for key in rows[0] if key != "weighted_descent_failed"]
    output = {key: float(np.mean([float(row[key]) for row in rows])) for key in keys}
    output["weighted_descent_failure_rate"] = float(
        np.mean([bool(row["weighted_descent_failed"]) for row in rows])
    )
    output["preference_leakage_p95"] = float(
        np.quantile([float(row["preference_leakage"]) for row in rows], 0.95)
    )
    return output


def run(config: dict[str, object]) -> dict:
    rng = np.random.default_rng(int(config["seed"]))
    parameter_dim = int(config["parameter_dim"])
    trials = int(config["trials_per_cell"])
    c = float(config["c"])
    steps = int(config["solver_steps"])
    tolerance = float(config["solver_tolerance"])
    reduction_targets = [float(x) for x in config["dual_gap_reduction_targets"]]
    weight_regimes = list(config["weight_regimes"])
    budget_bisection_steps = int(config["budget_bisection_steps"])
    cells = {}
    solver_residuals = []
    solver_relative_gaps = []
    solver_failures = 0
    cap_violations = 0
    trust_violations = 0
    raw_by_method: dict[str, list[dict[str, float | bool]]] = {}
    for objectives in [int(x) for x in config["objectives"]]:
        for condition in [float(x) for x in config["preconditioner_conditions"]]:
          for weight_regime in weight_regimes:
            method_rows: dict[str, list[dict[str, float | bool]]] = {
                "weighted": [],
                "raco_euclidean_executed_by_p": [],
                "metric_cagrad": [],
            }
            for kappa in [float(x) for x in config["kappas"]]:
                method_rows[f"bm_raco_kappa_{kappa:g}"] = []
            for reduction_target in reduction_targets:
                method_rows[f"pc_raco_rho_{reduction_target:g}"] = []
            objective_regrets = {key: [] for key in method_rows if key.startswith("bm_raco")}
            for _ in range(trials):
                gradients = make_gradients(rng, parameter_dim, objectives)
                preconditioner = make_preconditioner(rng, parameter_dim, condition)
                weights = make_weights(
                    rng,
                    objectives,
                    float(weight_regime["dirichlet_alpha"]),
                    float(weight_regime["floor"]),
                )
                euclidean_gram = gradients.T @ gradients
                metric_gram = gradients.T @ preconditioner @ gradients

                p, diagnostic = solve_mixture(
                    euclidean_gram, weights, c, None, steps, tolerance
                )
                solver_residuals.append(float(diagnostic["projected_kkt_residual"]))
                solver_relative_gaps.append(float(diagnostic["relative_objective_gap_bound"]))
                solver_failures += int(not diagnostic["converged"])
                clipped = np.minimum(p, weights)
                raco_q = clipped / max(float(np.sum(clipped)), 1e-15)

                metric_q, diagnostic = solve_mixture(
                    metric_gram, weights, c, None, steps, tolerance
                )
                solver_residuals.append(float(diagnostic["projected_kkt_residual"]))
                solver_relative_gaps.append(float(diagnostic["relative_objective_gap_bound"]))
                solver_failures += int(not diagnostic["converged"])
                metric_optimum = objective(metric_q, metric_gram, weights, c)

                weighted_direction = preconditioner @ (gradients @ weights)
                method_rows["weighted"].append(
                    metrics(
                        gradients,
                        preconditioner,
                        weights,
                        weights,
                        weighted_direction,
                    )
                )
                raco_direction = actual_direction(
                    gradients, preconditioner, weights, raco_q, c, False
                )
                method_rows["raco_euclidean_executed_by_p"].append(
                    metrics(
                        gradients, preconditioner, weights, raco_q, raco_direction
                    )
                )
                metric_direction = actual_direction(
                    gradients, preconditioner, weights, metric_q, c, True
                )
                method_rows["metric_cagrad"].append(
                    metrics(
                        gradients,
                        preconditioner,
                        weights,
                        metric_q,
                        metric_direction,
                    )
                )

                for kappa in [float(x) for x in config["kappas"]]:
                    q, diagnostic = solve_mixture(
                        metric_gram, weights, c, kappa, steps, tolerance
                    )
                    solver_residuals.append(float(diagnostic["projected_kkt_residual"]))
                    solver_relative_gaps.append(float(diagnostic["relative_objective_gap_bound"]))
                    solver_failures += int(not diagnostic["converged"])
                    cap_violations += int(np.any(q > kappa * weights + 1e-9))
                    direction = actual_direction(
                        gradients, preconditioner, weights, q, c, True
                    )
                    row = metrics(
                        gradients, preconditioner, weights, q, direction
                    )
                    trust_violations += int(
                        abs(float(row["actual_metric_correction_ratio"]) - c) > 1e-8
                    )
                    key = f"bm_raco_kappa_{kappa:g}"
                    method_rows[key].append(row)
                    objective_regrets[key].append(
                        objective(q, metric_gram, weights, c) - metric_optimum
                    )
                for reduction_target in reduction_targets:
                    q, diagnostic = solve_just_enough(
                        metric_gram,
                        weights,
                        c,
                        metric_q,
                        reduction_target,
                        steps,
                        tolerance,
                        budget_bisection_steps,
                    )
                    direction = actual_direction(
                        gradients, preconditioner, weights, q, c, True
                    )
                    row = metrics(
                        gradients, preconditioner, weights, q, direction
                    )
                    row["selected_kappa"] = float(diagnostic["kappa"])
                    row["dual_gap_reduction"] = float(diagnostic["dual_gap_reduction"])
                    row["relative_budget_bracket_width"] = float(
                        diagnostic["relative_budget_bracket_width"]
                    )
                    row["target_failed"] = bool(not diagnostic["target_satisfied"])
                    for inner in diagnostic["inner_diagnostics"]:
                        solver_residuals.append(float(inner["projected_kkt_residual"]))
                        solver_relative_gaps.append(float(inner["relative_objective_gap_bound"]))
                        solver_failures += int(not inner["converged"])
                    key = f"pc_raco_rho_{reduction_target:g}"
                    method_rows[key].append(row)
            cell = {key: summarize(rows) for key, rows in method_rows.items()}
            for key, rows in method_rows.items():
                raw_by_method.setdefault(key, []).extend(rows)
            for key, regrets in objective_regrets.items():
                cell[key]["dual_objective_regret_vs_metric_cagrad"] = float(
                    np.mean(regrets)
                )
            cells[
                f"m={objectives},cond={condition:g},weights={weight_regime['name']}"
            ] = cell

    aggregate: dict[str, list[dict[str, float]]] = {}
    for cell in cells.values():
        for method, row in cell.items():
            aggregate.setdefault(method, []).append(row)
    aggregate_summary = {
        method: {
            key: float(np.mean([row[key] for row in rows]))
            for key in rows[0]
        }
        for method, rows in aggregate.items()
    }
    distributions = {}
    for method, rows in raw_by_method.items():
        distributions[method] = {}
        for key in (
            "preference_leakage",
            "worst_normalized_objective_improvement",
            "minimum_user_weight",
            "selected_kappa",
            "dual_gap_reduction",
            "relative_budget_bracket_width",
        ):
            if key not in rows[0]:
                continue
            values = np.array([float(row[key]) for row in rows])
            distributions[method][key] = {
                "median": float(np.median(values)),
                "p25": float(np.quantile(values, 0.25)),
                "p75": float(np.quantile(values, 0.75)),
                "p90": float(np.quantile(values, 0.90)),
                "p95": float(np.quantile(values, 0.95)),
                "max": float(np.max(values)),
            }
    family = []
    family_gradients = np.array([[1.0, -0.5]])
    family_gram = family_gradients.T @ family_gradients
    for epsilon in (1e-1, 1e-2, 1e-3, 1e-4):
        family_weights = np.array([1.0 - epsilon, epsilon])
        family_p, family_diagnostic = solve_mixture(
            family_gram, family_weights, c, None, steps, tolerance
        )
        solver_residuals.append(float(family_diagnostic["projected_kkt_residual"]))
        solver_relative_gaps.append(
            float(family_diagnostic["relative_objective_gap_bound"])
        )
        solver_failures += int(not family_diagnostic["converged"])
        family_clipped = np.minimum(family_p, family_weights)
        family_q = family_clipped / np.sum(family_clipped)
        family.append(
            {
                "epsilon": epsilon,
                "dual_solution": family_p.tolist(),
                "normalized_clipped_mixture": family_q.tolist(),
                "low_weight_relative_amplification": float(
                    family_q[1] / family_weights[1]
                ),
                "dual_relative_objective_gap_bound": float(
                    family_diagnostic["relative_objective_gap_bound"]
                ),
            }
        )
    targeted_gradients = np.array(
        [[0.419167706434157, -0.2842663623758098],
         [0.0777296248752184, -0.9675270427104292]]
    )
    targeted_weights = np.array([0.9999735047717127, 2.649522828740002e-05])
    targeted_gram = targeted_gradients.T @ targeted_gradients
    targeted_p, targeted_diagnostic = solve_mixture(
        targeted_gram, targeted_weights, c, None, steps, tolerance
    )
    solver_residuals.append(float(targeted_diagnostic["projected_kkt_residual"]))
    solver_relative_gaps.append(
        float(targeted_diagnostic["relative_objective_gap_bound"])
    )
    solver_failures += int(not targeted_diagnostic["converged"])
    targeted_clipped = np.minimum(targeted_p, targeted_weights)
    targeted_q = targeted_clipped / np.sum(targeted_clipped)
    targeted_preconditioner = np.diag([1.0, 1_000_000.0])
    targeted_direction = actual_direction(
        targeted_gradients,
        targeted_preconditioner,
        targeted_weights,
        targeted_q,
        c,
        False,
    )
    targeted_score = float(
        (targeted_gradients @ targeted_weights) @ targeted_direction
    )
    return {
        "raco_optimal_unbounded_leakage_family": family,
        "targeted_optimizer_mismatch_counterexample": {
            "weights": targeted_weights.tolist(),
            "normalized_clipped_mixture": targeted_q.tolist(),
            "preconditioner_diagonal": np.diag(targeted_preconditioner).tolist(),
            "weighted_directional_improvement": targeted_score,
            "weighted_descent_failed": targeted_score <= 0.0,
            "dual_solution_distance_to_endpoint": float(
                np.linalg.norm(targeted_p - np.array([0.0, 1.0]))
            ),
            "dual_relative_objective_gap_bound": float(
                targeted_diagnostic["relative_objective_gap_bound"]
            ),
        },
        "cells": cells,
        "aggregate": aggregate_summary,
        "distributions": distributions,
        "numerical_checks": {
            "solver_calls": len(solver_residuals),
            "solver_failures": solver_failures,
            "max_projected_kkt_residual": max(solver_residuals),
            "max_relative_objective_gap_bound": max(solver_relative_gaps),
            "cap_violations": cap_violations,
            "metric_trust_ratio_violations": trust_violations,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--config", type=Path, default=Path(__file__).with_name("config.json")
    )
    parser.add_argument(
        "--output", type=Path, default=Path(__file__).with_name("results.json")
    )
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    started = time.perf_counter()
    result = {
        "config": config,
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "numpy": np.__version__,
            "device": "CPU",
        },
        **run(config),
    }
    result["elapsed_seconds"] = time.perf_counter() - started
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
