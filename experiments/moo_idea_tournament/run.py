from __future__ import annotations

import argparse
import json
import platform
import time
from pathlib import Path

import numpy as np


def project_simplex(vector: np.ndarray) -> np.ndarray:
    ordered = np.sort(vector)[::-1]
    cumulative = np.cumsum(ordered) - 1.0
    indices = np.arange(1, vector.size + 1)
    valid = ordered - cumulative / indices > 0
    rho = int(indices[valid][-1])
    threshold = cumulative[rho - 1] / rho
    return np.maximum(vector - threshold, 0.0)


def cagrad_objective(
    p: np.ndarray, gram: np.ndarray, weights: np.ndarray, c: float
) -> float:
    g0_norm = float(np.sqrt(max(weights @ gram @ weights, 0.0)))
    p_norm = float(np.sqrt(max(p @ gram @ p, 0.0)))
    return float(p @ gram @ weights + c * g0_norm * p_norm)


def raco_direction(
    gradients: np.ndarray, weights: np.ndarray, c: float = 0.4
) -> np.ndarray:
    gram = gradients.T @ gradients
    p = weights.copy()
    g0_norm = float(np.sqrt(max(weights @ gram @ weights, 0.0)))
    step_size = 1.0
    for _ in range(3000):
        hp = gram @ p
        p_norm = float(np.sqrt(max(p @ hp, 0.0)))
        gradient = gram @ weights
        if p_norm > 1e-14:
            gradient = gradient + c * g0_norm * hp / p_norm
        residual = float(np.linalg.norm(p - project_simplex(p - gradient)))
        if residual < 1e-9:
            break
        current = cagrad_objective(p, gram, weights, c)
        for _ in range(50):
            candidate = project_simplex(p - step_size * gradient)
            delta = candidate - p
            upper = current + float(gradient @ delta) + float(delta @ delta) / (
                2.0 * step_size
            )
            if cagrad_objective(candidate, gram, weights, c) <= upper + 1e-14:
                p = candidate
                step_size = min(step_size * 1.15, 100.0)
                break
            step_size *= 0.5
    clipped = np.minimum(p, weights)
    g0 = gradients @ weights
    gp = gradients @ clipped
    if np.linalg.norm(gp) < 1e-14 or np.linalg.norm(g0) < 1e-14:
        return g0
    return g0 + c * np.linalg.norm(g0) * gp / np.linalg.norm(gp)


def noisy_proxy(
    rng: np.random.Generator, features: np.ndarray, correlation: float
) -> np.ndarray:
    noise = rng.normal(size=features.shape)
    noise *= np.linalg.norm(features) / max(np.linalg.norm(noise), 1e-15)
    return correlation * features + np.sqrt(max(1.0 - correlation**2, 0.0)) * noise


def make_attribution_case(
    rng: np.random.Generator, source: str, batch_size: int = 48
) -> tuple[np.ndarray, np.ndarray]:
    if source == "diagonal":
        features = np.eye(batch_size) + 0.025 * rng.normal(
            size=(batch_size, batch_size)
        )
        a0 = rng.normal(size=batch_size)
        a1 = a0.copy()
        conflict_rows = rng.choice(batch_size, size=batch_size // 3, replace=False)
        a1[conflict_rows] *= -3.4
        coefficients = np.column_stack([a0, a1])
    elif source == "cross":
        parameter_dim = 16
        direction = rng.normal(size=parameter_dim)
        direction /= np.linalg.norm(direction)
        orthogonal = rng.normal(size=parameter_dim)
        orthogonal -= direction * float(direction @ orthogonal)
        orthogonal /= np.linalg.norm(orthogonal)
        second_direction = -0.55 * direction + np.sqrt(1.0 - 0.55**2) * orthogonal
        features = 0.08 * rng.normal(size=(batch_size, parameter_dim))
        first = np.arange(0, batch_size // 3)
        second = np.arange(batch_size // 3, 2 * batch_size // 3)
        features[first] += direction
        features[second] += second_direction
        coefficients = np.zeros((batch_size, 2))
        coefficients[first, 0] = rng.uniform(0.7, 1.3, size=first.size)
        coefficients[second, 1] = rng.uniform(0.7, 1.3, size=second.size)
        coefficients += 0.005 * rng.normal(size=coefficients.shape)
    else:
        raise ValueError(source)
    coefficients /= np.linalg.norm(coefficients, axis=0, keepdims=True)
    return features, coefficients


def attribution_terms(
    features: np.ndarray, coefficients: np.ndarray
) -> tuple[float, float, float]:
    kernel = features @ features.T
    diagonal_kernel = np.diag(np.diag(kernel))
    diagonal = float((coefficients.T @ diagonal_kernel @ coefficients)[0, 1])
    cross = float(
        (coefficients.T @ (kernel - diagonal_kernel) @ coefficients)[0, 1]
    )
    return diagonal, cross, diagonal + cross


def run_attribution(config: dict[str, object], rng: np.random.Generator) -> dict:
    correlations = [float(x) for x in config["proxy_correlations"]]
    trials = int(config["attribution_trials_per_source"])
    output: dict[str, object] = {}
    for correlation in correlations:
        rows = []
        for source in ("diagonal", "cross"):
            accepted = 0
            attempts = 0
            while accepted < trials and attempts < trials * 5:
                attempts += 1
                features, coefficients = make_attribution_case(rng, source)
                true_diagonal, true_cross, total = attribution_terms(
                    features, coefficients
                )
                true_source = (
                    "diagonal"
                    if abs(min(true_diagonal, 0.0)) >= abs(min(true_cross, 0.0))
                    else "cross"
                )
                if total >= -1e-5 or true_source != source:
                    continue
                proxy = noisy_proxy(rng, features, correlation)
                est_diagonal, est_cross, _ = attribution_terms(proxy, coefficients)
                predicted = (
                    "diagonal"
                    if abs(min(est_diagonal, 0.0)) >= abs(min(est_cross, 0.0))
                    else "cross"
                )
                coefficient_cosine = float(
                    coefficients[:, 0] @ coefficients[:, 1]
                    / max(
                        np.linalg.norm(coefficients[:, 0])
                        * np.linalg.norm(coefficients[:, 1]),
                        1e-15,
                    )
                )
                label_only_predicted = (
                    "diagonal" if coefficient_cosine < -0.01 else "cross"
                )
                true_share = abs(min(true_cross, 0.0)) / max(
                    abs(min(true_diagonal, 0.0)) + abs(min(true_cross, 0.0)), 1e-15
                )
                est_share = abs(min(est_cross, 0.0)) / max(
                    abs(min(est_diagonal, 0.0)) + abs(min(est_cross, 0.0)), 1e-15
                )
                rows.append(
                    (
                        source,
                        predicted,
                        label_only_predicted,
                        abs(true_share - est_share),
                    )
                )
                accepted += 1
            if accepted < trials:
                raise RuntimeError(f"not enough attribution cases for {source}")
        accuracy = np.mean([truth == predicted for truth, predicted, _, _ in rows])
        label_accuracy = np.mean(
            [truth == predicted for truth, _, predicted, _ in rows]
        )
        diagonal_recall = np.mean(
            [predicted == "diagonal" for truth, predicted, _, _ in rows if truth == "diagonal"]
        )
        cross_recall = np.mean(
            [predicted == "cross" for truth, predicted, _, _ in rows if truth == "cross"]
        )
        output[str(correlation)] = {
            "cases": len(rows),
            "source_accuracy": float(accuracy),
            "balanced_accuracy": float((diagonal_recall + cross_recall) / 2.0),
            "cross_share_mae": float(np.mean([row[3] for row in rows])),
            "diagonal_only_baseline_accuracy": 0.5,
            "coefficient_cosine_baseline_accuracy": float(label_accuracy),
        }
    return output


def binary_metrics(truth: np.ndarray, predicted: np.ndarray) -> dict[str, float]:
    tp = int(np.sum(truth & predicted))
    fp = int(np.sum(~truth & predicted))
    fn = int(np.sum(truth & ~predicted))
    tn = int(np.sum(~truth & ~predicted))
    return {
        "false_positive_rate": fp / max(fp + tn, 1),
        "false_negative_rate": fn / max(fn + tp, 1),
        "precision": tp / max(tp + fp, 1),
        "recall": tp / max(tp + fn, 1),
        "accuracy": (tp + tn) / max(tp + fp + fn + tn, 1),
    }


def make_gradient_samples(
    rng: np.random.Generator, conflict: bool, regime: str, n: int = 64, p: int = 12
) -> tuple[np.ndarray, np.ndarray]:
    first = rng.normal(size=p)
    first /= np.linalg.norm(first)
    orthogonal = rng.normal(size=p)
    orthogonal -= first * float(first @ orthogonal)
    orthogonal /= np.linalg.norm(orthogonal)
    cosine = -0.28 if conflict else 0.28
    second = cosine * first + np.sqrt(1.0 - cosine**2) * orthogonal
    truth = np.column_stack([first, second])
    if regime == "gaussian":
        noise = rng.normal(scale=2.2, size=(n, p, 2))
    elif regime == "heavy_tail":
        noise = rng.standard_t(df=3, size=(n, p, 2)) * 1.35
    elif regime == "cyclic_flip":
        noise = rng.normal(scale=1.7, size=(n, p, 2))
    else:
        raise ValueError(regime)
    samples = truth[None, :, :] + noise
    if regime == "cyclic_flip":
        mask = rng.random(n) < 0.18
        samples[mask, :, 1] *= -1.0
    return truth, samples


def run_bootstrap(config: dict[str, object], rng: np.random.Generator) -> dict:
    trials = int(config["bootstrap_trials_per_regime"])
    replicates = int(config["bootstrap_replicates"])
    output = {}
    for regime in ("gaussian", "heavy_tail", "cyclic_flip"):
        truth_values = []
        raw_values = []
        margin_values = []
        bootstrap_values = []
        nonconflict_values = []
        ci_widths = []
        start = time.perf_counter()
        for trial in range(trials):
            conflict = trial % 2 == 0
            truth, samples = make_gradient_samples(rng, conflict, regime)
            estimate = np.mean(samples, axis=0)
            dot = float(estimate[:, 0] @ estimate[:, 1])
            norms = np.linalg.norm(estimate, axis=0)
            normalized_dot = dot / max(float(norms[0] * norms[1]), 1e-15)
            boot = np.empty(replicates)
            for index in range(replicates):
                selected = rng.integers(0, samples.shape[0], size=samples.shape[0])
                mean_gradient = np.mean(samples[selected], axis=0)
                denominator = max(
                    float(np.linalg.norm(mean_gradient[:, 0]) * np.linalg.norm(mean_gradient[:, 1])),
                    1e-15,
                )
                boot[index] = float(
                    mean_gradient[:, 0] @ mean_gradient[:, 1] / denominator
                )
            lower, upper = np.quantile(boot, [0.05, 0.95])
            truth_values.append(float(truth[:, 0] @ truth[:, 1]) < 0.0)
            raw_values.append(normalized_dot < 0.0)
            margin_values.append(normalized_dot < -0.10)
            bootstrap_values.append(upper < 0.0)
            nonconflict_values.append(lower > 0.0)
            ci_widths.append(float(upper - lower))
        elapsed = time.perf_counter() - start
        truth_array = np.asarray(truth_values, dtype=bool)
        output[regime] = {
            "single_sign": binary_metrics(truth_array, np.asarray(raw_values)),
            "fixed_margin_0.10": binary_metrics(truth_array, np.asarray(margin_values)),
            "bootstrap_90pct": binary_metrics(
                truth_array, np.asarray(bootstrap_values)
            ),
            "three_way_gate": {
                "stable_conflict_rate": float(np.mean(bootstrap_values)),
                "stable_nonconflict_rate": float(np.mean(nonconflict_values)),
                "uncertain_rate": float(
                    np.mean(
                        ~np.asarray(bootstrap_values, dtype=bool)
                        & ~np.asarray(nonconflict_values, dtype=bool)
                    )
                ),
            },
            "mean_ci_width": float(np.mean(ci_widths)),
            "bootstrap_runtime_seconds": elapsed,
            "cached_resample_multiplier": replicates,
        }
    return output


def round_robin_partition(
    rng: np.random.Generator, labels: np.ndarray, batch_count: int
) -> list[np.ndarray]:
    buckets: list[list[int]] = [[] for _ in range(batch_count)]
    offset = 0
    for label in np.unique(labels):
        members = np.flatnonzero(labels == label)
        rng.shuffle(members)
        for index, member in enumerate(members):
            buckets[(offset + index) % batch_count].append(int(member))
        offset = (offset + len(members)) % batch_count
    return [np.asarray(bucket, dtype=int) for bucket in buckets]


def batching_metrics(samples: np.ndarray, batches: list[np.ndarray]) -> dict[str, float]:
    full = np.mean(samples, axis=0)
    full_gram = full.T @ full
    grams = []
    gradients = []
    sign_errors = []
    indices = np.triu_indices(full_gram.shape[0], k=1)
    for batch in batches:
        gradient = np.mean(samples[batch], axis=0)
        gram = gradient.T @ gradient
        gradients.append(gradient)
        grams.append(np.linalg.norm(gram - full_gram) / max(np.linalg.norm(full_gram), 1e-15))
        sign_errors.append(np.mean(np.sign(gram[indices]) != np.sign(full_gram[indices])))
    epoch_average = np.mean(np.stack(gradients), axis=0)
    return {
        "relative_gram_error": float(np.mean(grams)),
        "conflict_sign_error": float(np.mean(sign_errors)),
        "batch_gradient_variance": float(
            np.mean([np.linalg.norm(item - full) ** 2 for item in gradients])
        ),
        "epoch_gradient_relative_bias": float(
            np.linalg.norm(epoch_average - full) / max(np.linalg.norm(full), 1e-15)
        ),
    }


def make_batched_case(
    rng: np.random.Generator, n: int = 192, p: int = 12, objectives: int = 3
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    strata = np.arange(n) % 12
    rng.shuffle(strata)
    geometry_labels = strata // 2
    preference_labels = strata % 2
    centers = rng.normal(scale=0.45, size=(6, p, objectives))
    shared = rng.normal(size=(p, objectives))
    centers += shared[None, :, :]
    preference_shift = rng.normal(scale=0.65, size=(2, p, objectives))
    samples = np.empty((n, p, objectives))
    for index in range(n):
        samples[index] = (
            centers[geometry_labels[index]]
            + preference_shift[preference_labels[index]]
            + rng.normal(scale=1.15, size=(p, objectives))
        )
    return samples, preference_labels, strata


def run_batching(config: dict[str, object], rng: np.random.Generator) -> dict:
    trials = int(config["batching_trials"])
    aggregate = {name: [] for name in ("random", "label_stratified", "joint_stratified")}
    for _ in range(trials):
        samples, label, joint = make_batched_case(rng)
        batch_count = 12
        random_indices = rng.permutation(samples.shape[0])
        partitions = {
            "random": list(np.split(random_indices, batch_count)),
            "label_stratified": round_robin_partition(rng, label, batch_count),
            "joint_stratified": round_robin_partition(rng, joint, batch_count),
        }
        for name, batches in partitions.items():
            if any(len(batch) != 16 for batch in batches):
                raise RuntimeError(f"unbalanced {name} partition")
            aggregate[name].append(batching_metrics(samples, batches))
    output = {}
    for name, rows in aggregate.items():
        output[name] = {
            key: float(np.mean([row[key] for row in rows])) for key in rows[0]
        }
    baseline = output["random"]
    joint = output["joint_stratified"]
    output["joint_vs_random_reduction"] = {
        "relative_gram_error": 1.0 - joint["relative_gram_error"] / baseline["relative_gram_error"],
        "conflict_sign_error": 1.0 - joint["conflict_sign_error"] / baseline["conflict_sign_error"],
        "batch_gradient_variance": 1.0 - joint["batch_gradient_variance"] / baseline["batch_gradient_variance"],
    }
    return output


def unit_direction(direction: np.ndarray) -> np.ndarray:
    return direction / max(float(np.linalg.norm(direction)), 1e-15)


def action_scores(
    features: np.ndarray,
    coefficients: np.ndarray,
    penalty: float,
) -> dict[str, dict[str, float]]:
    gradients = features.T @ coefficients
    # Unequal user weights expose the weak-objective failure that equal weights
    # hide in a symmetric two-objective construction.
    weights = np.array([0.8, 0.2])
    conflicting_rows = coefficients[:, 0] * coefficients[:, 1] < 0.0
    softened = coefficients.copy()
    softened[conflicting_rows] *= 0.1
    soft_gradients = features.T @ softened
    directions = {
        "weighted": gradients @ weights,
        "soft_downweight": soft_gradients @ weights,
        "raco": raco_direction(gradients, weights),
    }
    costs = {"weighted": 1.0, "soft_downweight": 1.2, "raco": 2.0}
    output = {}
    for name, direction in directions.items():
        improvements = gradients.T @ unit_direction(direction)
        worst = float(np.min(improvements))
        output[name] = {
            "worst_improvement": worst,
            "mean_improvement": float(np.mean(improvements)),
            "cost": costs[name],
            "utility": worst - penalty * costs[name],
        }
    return output


def run_routing(config: dict[str, object], rng: np.random.Generator) -> dict:
    trials = int(config["routing_trials_per_source"])
    correlation = float(config["routing_proxy_correlation"])
    penalty = float(config["utility_cost_penalty"])
    strategy_rows = {name: [] for name in ("weighted", "soft_downweight", "raco", "router", "oracle")}
    router_correct = []
    selections = {"soft_downweight": 0, "raco": 0}
    by_source = {
        source: {name: [] for name in strategy_rows}
        for source in ("diagonal", "cross")
    }
    for source in ("diagonal", "cross"):
        accepted = 0
        while accepted < trials:
            features, coefficients = make_attribution_case(rng, source)
            true_diagonal, true_cross, total = attribution_terms(features, coefficients)
            true_source = "diagonal" if abs(min(true_diagonal, 0.0)) >= abs(min(true_cross, 0.0)) else "cross"
            if total >= -1e-5 or true_source != source:
                continue
            scores = action_scores(features, coefficients, penalty)
            proxy = noisy_proxy(rng, features, correlation)
            est_diagonal, est_cross, _ = attribution_terms(proxy, coefficients)
            predicted_source = "diagonal" if abs(min(est_diagonal, 0.0)) >= abs(min(est_cross, 0.0)) else "cross"
            selected = "soft_downweight" if predicted_source == "diagonal" else "raco"
            oracle = max(scores, key=lambda name: scores[name]["utility"])
            for fixed in ("weighted", "soft_downweight", "raco"):
                strategy_rows[fixed].append(scores[fixed])
            strategy_rows["router"].append(scores[selected])
            strategy_rows["oracle"].append(scores[oracle])
            for fixed in ("weighted", "soft_downweight", "raco"):
                by_source[source][fixed].append(scores[fixed])
            by_source[source]["router"].append(scores[selected])
            by_source[source]["oracle"].append(scores[oracle])
            selections[selected] += 1
            router_correct.append(predicted_source == true_source)
            accepted += 1
    output = {}
    for name, rows in strategy_rows.items():
        output[name] = {
            key: float(np.mean([row[key] for row in rows])) for key in rows[0]
        }
        output[name]["negative_worst_improvement_rate"] = float(
            np.mean([row["worst_improvement"] < 0.0 for row in rows])
        )
    output["router_source_accuracy"] = float(np.mean(router_correct))
    output["router_selections"] = selections
    output["router_utility_regret_vs_oracle"] = output["oracle"]["utility"] - output["router"]["utility"]
    output["by_source_utility"] = {
        source: {
            name: float(np.mean([row["utility"] for row in rows]))
            for name, rows in strategies.items()
        }
        for source, strategies in by_source.items()
    }
    return output


def run_routing_sensitivity(
    config: dict[str, object], root_seed: int
) -> dict[str, dict[str, dict[str, float]]]:
    output = {}
    trials = int(config["routing_sensitivity_trials_per_source"])
    correlations = [float(x) for x in config["routing_sensitivity_correlations"]]
    penalties = [float(x) for x in config["routing_sensitivity_cost_penalties"]]
    # Reuse the same random stream seed for every grid point so the underlying
    # cases are paired; only proxy correlation and utility penalty change.
    for correlation in correlations:
        output[str(correlation)] = {}
        for penalty in penalties:
            local = dict(config)
            local["routing_trials_per_source"] = trials
            local["routing_proxy_correlation"] = correlation
            local["utility_cost_penalty"] = penalty
            result = run_routing(local, np.random.default_rng(root_seed))
            output[str(correlation)][str(penalty)] = {
                "source_accuracy": result["router_source_accuracy"],
                "utility_advantage_vs_raco": result["router"]["utility"]
                - result["raco"]["utility"],
                "utility_regret_vs_oracle": result[
                    "router_utility_regret_vs_oracle"
                ],
                "worst_improvement_advantage_vs_raco": result["router"][
                    "worst_improvement"
                ]
                - result["raco"]["worst_improvement"],
            }
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("config.json"))
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("results.json"))
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    seed = int(config["seed"])
    root_rng = np.random.default_rng(seed)
    child_seeds = root_rng.integers(0, 2**32 - 1, size=5)
    started = time.perf_counter()
    result = {
        "config": config,
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "numpy": np.__version__,
            "device": "CPU",
        },
        "cam_dpo": run_attribution(config, np.random.default_rng(child_seeds[0])),
        "bs_raco": run_bootstrap(config, np.random.default_rng(child_seeds[1])),
        "cabs_dpo": run_batching(config, np.random.default_rng(child_seeds[2])),
        "sacr_dpo": run_routing(config, np.random.default_rng(child_seeds[3])),
        "sacr_dpo_sensitivity": run_routing_sensitivity(
            config, int(child_seeds[4])
        ),
    }
    result["elapsed_seconds"] = time.perf_counter() - started
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
