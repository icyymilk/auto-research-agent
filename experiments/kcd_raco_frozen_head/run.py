from __future__ import annotations

import argparse
import json
import os
import platform
import time
from pathlib import Path

import numpy as np


def sigmoid(x: np.ndarray) -> np.ndarray:
    positive = x >= 0
    out = np.empty_like(x, dtype=float)
    out[positive] = 1.0 / (1.0 + np.exp(-x[positive]))
    exp_x = np.exp(x[~positive])
    out[~positive] = exp_x / (1.0 + exp_x)
    return out


def summarize(values: list[float]) -> dict[str, float]:
    array = np.asarray(values, dtype=float)
    return {
        "mean": float(np.mean(array)),
        "median": float(np.median(array)),
        "std": float(np.std(array)),
        "min": float(np.min(array)),
        "max": float(np.max(array)),
    }


def conflict_statistics(reference: np.ndarray, estimate: np.ndarray) -> dict[str, float | int]:
    indices = np.triu_indices(reference.shape[0], k=1)
    truth = reference[indices] < 0
    predicted = estimate[indices] < 0
    tp = int(np.sum(truth & predicted))
    fp = int(np.sum(~truth & predicted))
    fn = int(np.sum(truth & ~predicted))
    tn = int(np.sum(~truth & ~predicted))
    precision = tp / (tp + fp) if tp + fp else float(not np.any(truth))
    recall = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2.0 * precision * recall / max(precision + recall, 1e-15)
    diagonal = np.sqrt(np.maximum(np.diag(reference), 0.0))
    scale = np.maximum(diagonal[indices[0]] * diagonal[indices[1]], 1e-15)
    normalized_margin = np.abs(reference[indices]) / scale
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "prevalence": float(np.mean(truth)),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "near_zero_margin_rate": float(np.mean(normalized_margin < 0.05)),
    }


def frozen_pair_features(
    rng: np.random.Generator,
    batch_size: int,
    input_dim: int,
    feature_dim: int,
) -> np.ndarray:
    chosen = rng.normal(size=(batch_size, input_dim))
    rejected = rng.normal(size=(batch_size, input_dim))
    first = rng.normal(scale=1.0 / np.sqrt(input_dim), size=(input_dim, feature_dim))
    bias = rng.normal(scale=0.1, size=feature_dim)
    chosen_features = np.tanh(chosen @ first + bias)
    rejected_features = np.tanh(rejected @ first + bias)
    pair_features = chosen_features - rejected_features
    return pair_features / np.maximum(
        np.linalg.norm(pair_features, axis=1, keepdims=True), 1e-12
    )


def dpo_case(
    rng: np.random.Generator,
    pair_features: np.ndarray,
    objectives: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    batch_size, feature_dim = pair_features.shape
    head = rng.normal(scale=0.5, size=feature_dim)
    margins = pair_features @ head
    base = rng.choice(np.array([-1.0, 1.0]), size=batch_size)
    rates = np.linspace(0.05, 0.45, objectives)
    signs = np.column_stack(
        [np.where(rng.random(batch_size) < rate, -base, base) for rate in rates]
    )
    coefficients = -signs * sigmoid(-signs * margins[:, None]) / batch_size
    return head, signs, coefficients


def dpo_losses(
    head: np.ndarray,
    pair_features: np.ndarray,
    signs: np.ndarray,
) -> np.ndarray:
    margins = pair_features @ head
    return np.mean(np.logaddexp(0.0, -signs * margins[:, None]), axis=0)


def finite_difference(
    head: np.ndarray,
    pair_features: np.ndarray,
    signs: np.ndarray,
    epsilon: float,
) -> np.ndarray:
    result = np.empty((head.size, signs.shape[1]))
    for coordinate in range(head.size):
        offset = np.zeros_like(head)
        offset[coordinate] = epsilon
        result[coordinate] = (
            dpo_losses(head + offset, pair_features, signs)
            - dpo_losses(head - offset, pair_features, signs)
        ) / (2.0 * epsilon)
    return result


def benchmark(operation, warmup: int, repeats: int) -> dict[str, float]:
    for _ in range(warmup):
        operation()
    samples: list[float] = []
    for _ in range(repeats):
        started = time.perf_counter_ns()
        operation()
        samples.append((time.perf_counter_ns() - started) / 1_000.0)
    return summarize(samples)


def benchmark_methods(
    operations: dict[str, object],
    rng: np.random.Generator,
    warmup: int,
    repeats: int,
) -> dict[str, dict[str, float]]:
    for operation in operations.values():
        for _ in range(warmup):
            operation()
    samples = {name: [] for name in operations}
    names = list(operations)
    for _ in range(repeats):
        rng.shuffle(names)
        for name in names:
            started = time.perf_counter_ns()
            operations[name]()
            samples[name].append((time.perf_counter_ns() - started) / 1_000.0)
    return {name: summarize(values) for name, values in samples.items()}


def direct_gradient_gram(features: np.ndarray, coefficients: np.ndarray) -> np.ndarray:
    gradients = features.T @ coefficients
    return gradients.T @ gradients


def explicit_kernel_gram(features: np.ndarray, coefficients: np.ndarray) -> np.ndarray:
    kernel = features @ features.T
    return coefficients.T @ kernel @ coefficients


def random_sketch_gram(
    features: np.ndarray,
    coefficients: np.ndarray,
    projection: np.ndarray,
) -> np.ndarray:
    projected = features @ projection
    compressed = projected.T @ coefficients
    return compressed.T @ compressed


def run(config: dict[str, object]) -> dict[str, object]:
    seed = int(config["seed"])
    input_dim = int(config["input_dim"])
    warmup = int(config["warmup"])
    repeats = int(config["repeats"])
    data_trials = int(config["data_trials"])
    sketch_trials = int(config["sketch_trials"])
    epsilon = float(config["finite_difference_epsilon"])
    requested_ranks = [int(rank) for rank in config["sketch_ranks"]]
    cases: list[dict[str, object]] = []
    finite_difference_errors: list[float] = []

    for feature_dim in map(int, config["feature_dims"]):
        for batch_size in map(int, config["batch_sizes"]):
            for objectives in map(int, config["objective_counts"]):
                for data_trial in range(data_trials):
                    case_seed = (
                        seed + feature_dim * 100_000 + batch_size * 100
                        + objectives * 10 + data_trial
                    )
                    rng = np.random.default_rng(case_seed)
                    features = frozen_pair_features(
                        rng, batch_size, input_dim, feature_dim
                    )
                    head, signs, coefficients = dpo_case(rng, features, objectives)
                    gradients = features.T @ coefficients
                    exact_gram = gradients.T @ gradients
                    denominator = max(float(np.linalg.norm(exact_gram)), 1e-15)

                    if feature_dim == 64 and batch_size == 32 and objectives in (2, 4):
                        numerical = finite_difference(
                            head, features, signs, epsilon
                        )
                        finite_difference_errors.append(
                            float(
                                np.linalg.norm(numerical - gradients)
                                / max(float(np.linalg.norm(gradients)), 1e-15)
                            )
                        )

                    operations = {
                        "direct": lambda: direct_gradient_gram(features, coefficients),
                        "explicit": lambda: explicit_kernel_gram(features, coefficients),
                    }
                    projections: dict[tuple[int, int], np.ndarray] = {}
                    maximum_rank = min(max(requested_ranks), feature_dim, batch_size)
                    for sketch_trial in range(sketch_trials):
                        projection_rng = np.random.default_rng(
                            case_seed + 1_000_000 + sketch_trial
                        )
                        base_projection = projection_rng.normal(
                            size=(feature_dim, maximum_rank)
                        )
                        for requested_rank in requested_ranks:
                            rank = min(requested_rank, feature_dim, batch_size)
                            projection = base_projection[:, :rank] / np.sqrt(rank)
                            projections[(requested_rank, sketch_trial)] = projection
                            operations[f"sketch_{requested_rank}_{sketch_trial}"] = (
                                lambda projection=projection: random_sketch_gram(
                                    features, coefficients, projection
                                )
                            )
                    timings = benchmark_methods(
                        operations,
                        np.random.default_rng(case_seed + 2_000_000),
                        warmup,
                        repeats,
                    )
                    left, singular_values, _ = np.linalg.svd(
                        features, full_matrices=False
                    )
                    ranks: dict[str, object] = {}
                    for requested_rank in requested_ranks:
                        rank = min(requested_rank, feature_dim, batch_size)
                        oracle = left[:, :rank] * singular_values[:rank]
                        oracle_gram = coefficients.T @ oracle @ oracle.T @ coefficients
                        sketch_results = []
                        for sketch_trial in range(sketch_trials):
                            projection = projections[(requested_rank, sketch_trial)]
                            sketch_gram = random_sketch_gram(
                                features, coefficients, projection
                            )
                            sketch_results.append(
                                {
                                    "sketch_trial": sketch_trial,
                                    "gram_relative_error": float(
                                        np.linalg.norm(exact_gram - sketch_gram)
                                        / denominator
                                    ),
                                    "conflict": conflict_statistics(
                                        exact_gram, sketch_gram
                                    ),
                                    "total_time_us": timings[
                                        f"sketch_{requested_rank}_{sketch_trial}"
                                    ],
                                }
                            )
                        ranks[str(requested_rank)] = {
                            "effective_rank": rank,
                            "nested_projection": True,
                            "sketch_trials": sketch_results,
                            "oracle_svd_gram_relative_error": float(
                                np.linalg.norm(exact_gram - oracle_gram) / denominator
                            ),
                            "oracle_svd_conflict": conflict_statistics(
                                exact_gram, oracle_gram
                            ),
                            "kernel_spectral_tail": float(
                                singular_values[rank] ** 2
                                if rank < singular_values.size
                                else 0.0
                            ),
                        }
                    cases.append(
                        {
                            "feature_dim": feature_dim,
                            "batch_size": batch_size,
                            "objectives": objectives,
                            "data_trial": data_trial,
                            "direct_gradient_gram_time_us": timings["direct"],
                            "explicit_kernel_gram_time_us": timings["explicit"],
                            "explicit_over_direct_median_ratio": (
                                timings["explicit"]["median"]
                                / timings["direct"]["median"]
                            ),
                            "ranks": ranks,
                        }
                    )

    aggregate_by_batch: dict[str, object] = {}
    for batch_size in map(int, config["batch_sizes"]):
        matching = [case for case in cases if case["batch_size"] == batch_size]
        rank_aggregates: dict[str, object] = {}
        for requested_rank in requested_ranks:
            ratios: list[float] = []
            errors: list[float] = []
            counts = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
            for case in matching:
                direct_median = case["direct_gradient_gram_time_us"]["median"]
                for sketch in case["ranks"][str(requested_rank)]["sketch_trials"]:
                    ratios.append(sketch["total_time_us"]["median"] / direct_median)
                    errors.append(sketch["gram_relative_error"])
                    for key in counts:
                        counts[key] += int(sketch["conflict"][key])
            precision = counts["tp"] / max(counts["tp"] + counts["fp"], 1)
            recall = counts["tp"] / max(counts["tp"] + counts["fn"], 1)
            rank_aggregates[str(requested_rank)] = {
                "sketch_over_direct_median_ratio": summarize(ratios),
                "sketch_gram_relative_error": summarize(errors),
                "conflict_counts": counts,
                "conflict_prevalence": (
                    (counts["tp"] + counts["fn"]) / max(sum(counts.values()), 1)
                ),
                "conflict_precision": precision,
                "conflict_recall": recall,
                "conflict_f1": (
                    2.0 * precision * recall / max(precision + recall, 1e-15)
                ),
            }
        aggregate_by_batch[str(batch_size)] = {
            "explicit_over_direct_median_ratio": summarize(
                [case["explicit_over_direct_median_ratio"] for case in matching]
            ),
            "ranks": rank_aggregates,
        }
    return {
        "experiment": "kcd-raco-frozen-head-v2",
        "config": config,
        "environment": {
            "platform": platform.platform(),
            "machine": platform.machine(),
            "cpu_count": os.cpu_count(),
            "numpy": np.__version__,
            "blas": np.__config__.CONFIG.get("Build Dependencies", {}).get(
                "blas", {}
            ),
        },
        "finite_difference_gradient_relative_error": summarize(
            finite_difference_errors
        ),
        "cases": cases,
        "aggregate_by_batch": aggregate_by_batch,
        "guardrails": [
            "This is a NumPy CPU operator benchmark, not Transformer autograd.",
            "Oracle SVD excludes decomposition time and is only an accuracy ceiling.",
            "Random sketch total time includes feature projection and Gram formation.",
            "Direct, explicit-kernel, and sketch timings are interleaved in random order.",
            "All methods start after the same frozen features and DPO coefficients exist.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    result = run(config)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
