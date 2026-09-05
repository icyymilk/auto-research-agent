from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def sigmoid(x: np.ndarray) -> np.ndarray:
    positive = x >= 0
    out = np.empty_like(x, dtype=float)
    out[positive] = 1.0 / (1.0 + np.exp(-x[positive]))
    exp_x = np.exp(x[~positive])
    out[~positive] = exp_x / (1.0 + exp_x)
    return out


def project_simplex(vector: np.ndarray) -> np.ndarray:
    """Euclidean projection onto {x >= 0, sum(x) = 1}."""
    ordered = np.sort(vector)[::-1]
    cumulative = np.cumsum(ordered) - 1.0
    indices = np.arange(1, vector.size + 1)
    valid = ordered - cumulative / indices > 0
    rho = int(indices[valid][-1])
    threshold = cumulative[rho - 1] / rho
    return np.maximum(vector - threshold, 0.0)


def solve_cagrad_weights(
    gram: np.ndarray,
    weights: np.ndarray,
    c: float,
    steps: int,
    tolerance: float,
) -> tuple[np.ndarray, dict[str, float | int | bool]]:
    """Solve the convex objective-space subproblem with a KKT residual."""
    p = weights.copy()
    g0_norm = float(np.sqrt(max(weights @ gram @ weights, 0.0)))
    linear = gram @ weights
    learning_rate = 1.0
    residual = float("inf")
    for iteration in range(1, steps + 1):
        hp = gram @ p
        p_norm = float(np.sqrt(max(p @ hp, 0.0)))
        gradient = linear.copy()
        if p_norm > 1e-14:
            gradient += c * g0_norm * hp / p_norm
        residual = float(np.linalg.norm(p - project_simplex(p - gradient)))
        if residual <= tolerance:
            break
        current_value = cagrad_objective(p, gram, weights, c)
        for _ in range(60):
            candidate = project_simplex(p - learning_rate * gradient)
            delta = candidate - p
            upper = (
                current_value
                + float(gradient @ delta)
                + float(delta @ delta) / (2.0 * learning_rate)
                + 1e-15
            )
            candidate_value = cagrad_objective(candidate, gram, weights, c)
            if candidate_value <= upper:
                p = candidate
                learning_rate = min(learning_rate * 1.2, 100.0)
                break
            learning_rate *= 0.5
        else:
            break
    return p, {
        "iterations": iteration,
        "kkt_residual": residual,
        "converged": residual <= tolerance,
    }


def raco_direction(
    gradients: np.ndarray,
    gram_for_solver: np.ndarray,
    weights: np.ndarray,
    c: float,
    solver_steps: int,
    solver_tolerance: float,
) -> tuple[np.ndarray, np.ndarray, dict[str, float | int | bool]]:
    """Use a possibly approximate Gram to choose p, then exact gradients for d."""
    p, diagnostics = solve_cagrad_weights(
        gram_for_solver, weights, c, solver_steps, solver_tolerance
    )
    clipped = np.minimum(p, weights)
    g0 = gradients @ weights
    gp = gradients @ clipped
    g0_norm = float(np.linalg.norm(g0))
    gp_norm = float(np.linalg.norm(gp))
    if gp_norm <= 1e-14 or g0_norm <= 1e-14:
        return g0, p, diagnostics
    return g0 + c * g0_norm * gp / gp_norm, p, diagnostics


def cagrad_objective(
    p: np.ndarray,
    gram: np.ndarray,
    weights: np.ndarray,
    c: float,
) -> float:
    g0_norm = float(np.sqrt(max(weights @ gram @ weights, 0.0)))
    p_norm = float(np.sqrt(max(p @ gram @ p, 0.0)))
    return float(p @ gram @ weights + c * g0_norm * p_norm)


def correction_direction(
    gradients: np.ndarray,
    p: np.ndarray,
    weights: np.ndarray,
) -> np.ndarray:
    mixture = gradients @ np.minimum(p, weights)
    norm = float(np.linalg.norm(mixture))
    return mixture / norm if norm > 1e-14 else np.zeros_like(mixture)


def make_features(
    rng: np.random.Generator,
    regime: str,
    batch_size: int,
    parameter_dim: int,
) -> np.ndarray:
    if regime == "isotropic":
        features = rng.normal(size=(batch_size, parameter_dim))
    elif regime == "low_rank":
        latent_dim = 3
        latent = rng.normal(size=(batch_size, latent_dim))
        basis = rng.normal(size=(latent_dim, parameter_dim))
        features = latent @ basis + 0.03 * rng.normal(
            size=(batch_size, parameter_dim)
        )
    elif regime == "clustered":
        cluster_count = 6
        centers = rng.normal(size=(cluster_count, parameter_dim))
        assignments = np.arange(batch_size) % cluster_count
        rng.shuffle(assignments)
        features = centers[assignments] + 0.12 * rng.normal(
            size=(batch_size, parameter_dim)
        )
    else:
        raise ValueError(f"unknown regime: {regime}")
    row_norms = np.linalg.norm(features, axis=1, keepdims=True)
    return features / np.maximum(row_norms, 1e-12)


def make_dpo_case(
    rng: np.random.Generator,
    batch_size: int,
    objectives: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    logits = rng.normal(scale=0.9, size=batch_size)
    base = rng.choice(np.array([-1.0, 1.0]), size=batch_size)
    flip_rates = np.linspace(0.05, 0.45, objectives)
    signs = np.empty((batch_size, objectives))
    for objective, flip_rate in enumerate(flip_rates):
        flips = rng.random(batch_size) < flip_rate
        signs[:, objective] = np.where(flips, -base, base)
    # d[-log sigmoid(s*z)]/dz = -s*sigmoid(-s*z)
    coefficients = -signs * sigmoid(-signs * logits[:, None]) / batch_size
    return logits, signs, coefficients


def dpo_losses(
    theta: np.ndarray,
    jacobian: np.ndarray,
    base_logits: np.ndarray,
    signs: np.ndarray,
) -> np.ndarray:
    logits = base_logits + jacobian.T @ theta
    return np.mean(np.logaddexp(0.0, -signs * logits[:, None]), axis=0)


def finite_difference_gradients(
    jacobian: np.ndarray,
    base_logits: np.ndarray,
    signs: np.ndarray,
    epsilon: float,
) -> np.ndarray:
    parameter_dim = jacobian.shape[0]
    objectives = signs.shape[1]
    gradients = np.empty((parameter_dim, objectives))
    for coordinate in range(parameter_dim):
        offset = np.zeros(parameter_dim)
        offset[coordinate] = epsilon
        gradients[coordinate] = (
            dpo_losses(offset, jacobian, base_logits, signs)
            - dpo_losses(-offset, jacobian, base_logits, signs)
        ) / (2.0 * epsilon)
    return gradients


def off_diagonal_sign_accuracy(reference: np.ndarray, estimate: np.ndarray) -> float:
    count = reference.shape[0]
    mask = ~np.eye(count, dtype=bool)
    return float(np.mean(np.sign(reference[mask]) == np.sign(estimate[mask])))


def conflict_metrics(reference: np.ndarray, estimate: np.ndarray) -> dict[str, float]:
    indices = np.triu_indices(reference.shape[0], k=1)
    truth = reference[indices] < 0
    predicted = estimate[indices] < 0
    true_positive = int(np.sum(truth & predicted))
    false_positive = int(np.sum(~truth & predicted))
    false_negative = int(np.sum(truth & ~predicted))
    predicted_positive = true_positive + false_positive
    actual_positive = true_positive + false_negative
    precision = (
        true_positive / predicted_positive
        if predicted_positive
        else float(actual_positive == 0)
    )
    recall = (
        true_positive / actual_positive if actual_positive else 1.0
    )
    return {
        "prevalence": float(np.mean(truth)),
        "precision": precision,
        "recall": recall,
        "f1": 2.0 * precision * recall / max(precision + recall, 1e-15),
        "false_negative_rate": false_negative / actual_positive if actual_positive else 0.0,
    }


def margin_bucket_accuracy(
    reference: np.ndarray, estimate: np.ndarray
) -> dict[str, float | int | None]:
    indices = np.triu_indices(reference.shape[0], k=1)
    diagonal = np.sqrt(np.maximum(np.diag(reference), 0.0))
    scale = np.maximum(diagonal[indices[0]] * diagonal[indices[1]], 1e-15)
    margins = np.abs(reference[indices]) / scale
    correct = np.sign(reference[indices]) == np.sign(estimate[indices])
    buckets = {
        "0_to_0.05": margins < 0.05,
        "0.05_to_0.2": (margins >= 0.05) & (margins < 0.2),
        "0.2_plus": margins >= 0.2,
    }
    result: dict[str, float | int | None] = {}
    for name, mask in buckets.items():
        count = int(np.sum(mask))
        result[name] = float(np.mean(correct[mask])) if count else None
        result[f"{name}_count"] = count
    return result


def cosine(left: np.ndarray, right: np.ndarray) -> float | None:
    denominator = float(np.linalg.norm(left) * np.linalg.norm(right))
    if denominator <= 1e-14:
        return None
    return float(np.clip(left @ right / denominator, -1.0, 1.0))


def summarize(values: list[float]) -> dict[str, float | int | None]:
    if not values:
        return {"count": 0, "mean": None, "std": None, "min": None, "max": None}
    array = np.asarray(values, dtype=float)
    return {
        "count": int(array.size),
        "mean": float(np.mean(array)),
        "std": float(np.std(array)),
        "min": float(np.min(array)),
        "max": float(np.max(array)),
    }


def run(config: dict[str, object]) -> dict[str, object]:
    seed = int(config["seed"])
    trials = int(config["trials_per_regime"])
    batch_size = int(config["batch_size"])
    parameter_dim = int(config["parameter_dim"])
    objectives = int(config["objectives"])
    ranks = [int(rank) for rank in config["ranks"]]
    c = float(config["cagrad_c"])
    solver_steps = int(config["solver_steps"])
    solver_tolerance = float(config["solver_tolerance"])
    finite_difference_epsilon = float(config["finite_difference_epsilon"])
    weights = np.asarray(config["objective_weights"], dtype=float)
    weights /= np.sum(weights)
    regimes = ("isotropic", "low_rank", "clustered")

    algebra_identity_errors: list[float] = []
    finite_difference_errors: list[float] = []
    regime_results: dict[str, object] = {}
    for regime_index, regime in enumerate(regimes):
        exact_solver_residuals: list[float] = []
        proxy_metrics = {
            proxy: {
                metric: []
                for metric in (
                    "gram_relative_error", "conflict_sign_accuracy", "prevalence",
                    "precision", "recall", "f1", "false_negative_rate",
                    "margin_0_to_0.05", "margin_0_to_0.05_count",
                    "margin_0.05_to_0.2", "margin_0.05_to_0.2_count",
                    "margin_0.2_plus", "margin_0.2_plus_count",
                )
            }
            for proxy in ("identity_kernel", "pure_label")
        }
        rank_metrics = {
            rank: {
                "gram_relative_error": [],
                "conflict_sign_accuracy": [],
                "direction_cosine": [],
                "correction_cosine": [],
                "weight_l1_error": [],
                "cagrad_objective_gap_normalized": [],
                "worst_improvement_gap_normalized": [],
                "conflict_prevalence": [],
                "conflict_precision": [],
                "conflict_recall": [],
                "conflict_f1": [],
                "conflict_false_negative_rate": [],
                "certificate_coverage": [],
                "certificate_error_rate": [],
                "solver_kkt_residual": [],
                "solver_converged": [],
                "spectral_tail_epsilon": [],
                "certified_pair_count": [],
                "direction_zero_rate": [],
                "correction_zero_rate": [],
            }
            for rank in ranks
        }
        for trial in range(trials):
            case_rng = np.random.default_rng(seed + trial)
            base_logits, signs, coefficients = make_dpo_case(
                case_rng, batch_size, objectives
            )
            feature_rng = np.random.default_rng(
                seed + regime_index * 100_000 + trial + 50_000
            )
            jacobian = make_features(
                feature_rng, regime, batch_size, parameter_dim
            ).T
            gradients = jacobian @ coefficients
            finite_difference = finite_difference_gradients(
                jacobian, base_logits, signs, finite_difference_epsilon
            )
            finite_difference_errors.append(
                float(
                    np.linalg.norm(gradients - finite_difference)
                    / max(float(np.linalg.norm(gradients)), 1e-14)
                )
            )
            direct_gram = gradients.T @ gradients
            kernel = jacobian.T @ jacobian
            factored_gram = coefficients.T @ kernel @ coefficients
            denominator = max(float(np.linalg.norm(direct_gram)), 1e-14)
            algebra_identity_errors.append(
                float(np.linalg.norm(direct_gram - factored_gram) / denominator)
            )

            proxy_grams = {
                "identity_kernel": coefficients.T @ coefficients,
                "pure_label": signs.T @ signs / (batch_size * batch_size),
            }
            for proxy_name, proxy_gram in proxy_grams.items():
                conflict = conflict_metrics(direct_gram, proxy_gram)
                buckets = margin_bucket_accuracy(direct_gram, proxy_gram)
                values = proxy_metrics[proxy_name]
                values["gram_relative_error"].append(
                    float(np.linalg.norm(direct_gram - proxy_gram) / denominator)
                )
                values["conflict_sign_accuracy"].append(
                    off_diagonal_sign_accuracy(direct_gram, proxy_gram)
                )
                for key, value in conflict.items():
                    values[key].append(value)
                for key, value in buckets.items():
                    if value is not None:
                        values[f"margin_{key}"].append(float(value))

            exact_direction, exact_p, exact_diagnostics = raco_direction(
                gradients, direct_gram, weights, c, solver_steps, solver_tolerance
            )
            exact_solver_residuals.append(
                float(exact_diagnostics["kkt_residual"])
            )
            if not bool(exact_diagnostics["converged"]):
                raise RuntimeError("full-Gram CAGrad baseline did not converge")
            exact_correction = correction_direction(gradients, exact_p, weights)
            exact_subproblem = cagrad_objective(
                exact_p, direct_gram, weights, c
            )
            exact_improvements = gradients.T @ exact_direction
            eigenvalues, eigenvectors = np.linalg.eigh(kernel)
            order = np.argsort(eigenvalues)[::-1]
            eigenvalues = np.maximum(eigenvalues[order], 0.0)
            eigenvectors = eigenvectors[:, order]
            for requested_rank in ranks:
                rank = min(requested_rank, parameter_dim, batch_size)
                basis = eigenvectors[:, :rank]
                kernel_rank = (basis * eigenvalues[:rank]) @ basis.T
                gram_rank = coefficients.T @ kernel_rank @ coefficients
                approximate_direction, approximate_p, approximate_diagnostics = raco_direction(
                    gradients, gram_rank, weights, c, solver_steps, solver_tolerance
                )
                approximate_correction = correction_direction(
                    gradients, approximate_p, weights
                )
                approximate_improvements = gradients.T @ approximate_direction
                exact_worst = float(np.min(exact_improvements))
                approximate_worst = float(np.min(approximate_improvements))
                gap_scale = max(
                    float(np.linalg.norm(gradients) * np.linalg.norm(exact_direction)),
                    1e-12,
                )
                rank_metrics[requested_rank]["gram_relative_error"].append(
                    float(np.linalg.norm(direct_gram - gram_rank) / denominator)
                )
                rank_metrics[requested_rank]["conflict_sign_accuracy"].append(
                    off_diagonal_sign_accuracy(direct_gram, gram_rank)
                )
                conflict = conflict_metrics(direct_gram, gram_rank)
                for key, value in conflict.items():
                    rank_metrics[requested_rank][f"conflict_{key}"].append(value)
                epsilon = float(eigenvalues[rank]) if rank < len(eigenvalues) else 0.0
                rank_metrics[requested_rank]["spectral_tail_epsilon"].append(epsilon)
                indices = np.triu_indices(objectives, k=1)
                column_norms = np.linalg.norm(coefficients, axis=0)
                bounds = epsilon * column_norms[indices[0]] * column_norms[indices[1]]
                certified = np.abs(gram_rank[indices]) > bounds
                rank_metrics[requested_rank]["certificate_coverage"].append(
                    float(np.mean(certified))
                )
                certified_count = int(np.sum(certified))
                rank_metrics[requested_rank]["certified_pair_count"].append(
                    float(certified_count)
                )
                certified_errors = (
                    np.sign(direct_gram[indices]) != np.sign(gram_rank[indices])
                ) & certified
                if certified_count:
                    rank_metrics[requested_rank]["certificate_error_rate"].append(
                        float(np.sum(certified_errors) / certified_count)
                    )
                rank_metrics[requested_rank]["solver_kkt_residual"].append(
                    float(approximate_diagnostics["kkt_residual"])
                )
                converged = bool(approximate_diagnostics["converged"])
                rank_metrics[requested_rank]["solver_converged"].append(
                    float(converged)
                )
                direction_cosine = cosine(exact_direction, approximate_direction)
                correction_cosine = cosine(exact_correction, approximate_correction)
                rank_metrics[requested_rank]["direction_zero_rate"].append(
                    float(direction_cosine is None)
                )
                rank_metrics[requested_rank]["correction_zero_rate"].append(
                    float(correction_cosine is None)
                )
                if not converged:
                    continue
                if direction_cosine is not None:
                    rank_metrics[requested_rank]["direction_cosine"].append(
                        direction_cosine
                    )
                if correction_cosine is not None:
                    rank_metrics[requested_rank]["correction_cosine"].append(
                        correction_cosine
                    )
                rank_metrics[requested_rank]["weight_l1_error"].append(
                    float(np.sum(np.abs(exact_p - approximate_p)))
                )
                subproblem_scale = max(abs(exact_subproblem), 1e-12)
                rank_metrics[requested_rank][
                    "cagrad_objective_gap_normalized"
                ].append(
                    (
                        cagrad_objective(
                            approximate_p, direct_gram, weights, c
                        )
                        - exact_subproblem
                    )
                    / subproblem_scale
                )
                rank_metrics[requested_rank][
                    "worst_improvement_gap_normalized"
                ].append(
                    (approximate_worst - exact_worst) / gap_scale
                )

        regime_results[regime] = {
            "proxies": {
                proxy: {metric: summarize(values) for metric, values in metrics.items()}
                for proxy, metrics in proxy_metrics.items()
            },
            "exact_solver_kkt_residual": summarize(exact_solver_residuals),
            "low_rank": {
                str(rank): {
                    metric: summarize(values)
                    for metric, values in metrics.items()
                }
                for rank, metrics in rank_metrics.items()
            },
        }

    return {
        "experiment": "kcd-raco-micro-v2",
        "result_schema": "kcd-raco-micro.v2",
        "config": config,
        "algebra_identity_relative_error": summarize(algebra_identity_errors),
        "finite_difference_dpo_gradient_relative_error": summarize(
            finite_difference_errors
        ),
        "regimes": regime_results,
        "interpretation_guardrails": [
            "Finite differences independently validate the affine-margin toy DPO gradient.",
            "Low-rank directions use exact toy gradients after approximate Gram selection.",
            "Backward-equivalent savings require a practical kernel estimator.",
            "Elementwise sign certificates do not certify optimizer weights or directions.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    results = run(config)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
