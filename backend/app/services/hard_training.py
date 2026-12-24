"""Train the local hard-case retrieval model.

Every training query is a natural user description (English and Iraqi Arabic) of
a hard fault. The model learns per-token weights over the knowledge articles for
words that the knowledge base does not contain (dialect words, indirect wording),
so hard questions map to the right article. Training uses projected stochastic
gradient descent on a softmax cross-entropy loss for the requested number of
iterations, and keeps the best checkpoint measured on the held-out hard cases
so training never makes retrieval worse.
"""
from __future__ import annotations

import json
import math
import random
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..config import get_settings
from ..hard_cases import HARD_CASES
from ..seed_knowledge import APP_ARTICLES, ARTICLES
from .retrieval import (
    LEARNED_MAX,
    LEARNED_MIN,
    MODEL_FILENAME,
    base_score,
    reset_cache,
    tokens,
)

MAX_TOKEN_WEIGHT = 0.5


def corpus() -> list[dict]:
    return ARTICLES + APP_ARTICLES


def build_samples() -> tuple[list[dict], list[dict], list[str]]:
    """Split the hard cases into training and holdout query samples (en + ar)."""
    articles = corpus()
    slugs = [a["slug"] for a in articles]
    slug_index = {s: i for i, s in enumerate(slugs)}
    train_samples: list[dict] = []
    holdout_samples: list[dict] = []
    for case in HARD_CASES:
        category = case["category"]
        expected = [s for s in case["expected"] if s in slug_index]
        if not expected:
            continue
        target = [0.0] * len(slugs)
        if len(expected) == 1:
            target[slug_index[expected[0]]] = 1.0
        else:
            target[slug_index[expected[0]]] = 0.7
            for extra in expected[1:]:
                target[slug_index[extra]] = 0.3 / (len(expected) - 1)
        for lang in ("en", "ar"):
            query = case[f"query_{lang}"]
            toks = sorted(tokens(query))
            sample = {
                "case": case,
                "lang": lang,
                "query": query,
                "tokens": toks,
                "base": [base_score(set(toks), a, category) for a in articles],
                "target": target,
                "expected": expected,
            }
            (holdout_samples if case.get("holdout") else train_samples).append(sample)
    return train_samples, holdout_samples, slugs


def trainable_vocabulary(train_samples: list[dict]) -> list[str]:
    """Words worth learning: not in any article, and tied to one article in training."""
    articles = corpus()
    corpus_tokens: set[str] = set()
    for article in articles:
        corpus_tokens |= tokens(" ".join([
            article["slug"], article["title_en"], article["title_ar"],
            article["summary_en"], article["summary_ar"],
            article["body_en"], article["body_ar"], " ".join(article["tags"] or []),
        ]))
    targets: dict[str, set[str]] = defaultdict(set)
    for sample in train_samples:
        for tok in sample["tokens"]:
            targets[tok].add(sample["expected"][0])
    return sorted(
        tok for tok, wanted in targets.items()
        if tok not in corpus_tokens and len(wanted) == 1
    )


def evaluate(W, samples: list[dict], token_index: dict[str, int], slugs: list[str]) -> dict[str, Any]:
    import numpy as np

    if not samples:
        return {"total": 0, "top1": 0, "top2": 0, "accuracy": 0.0, "top2_accuracy": 0.0, "misses": []}
    top1 = 0
    top2 = 0
    misses: list[dict[str, Any]] = []
    for sample in samples:
        known = [token_index[t] for t in sample["tokens"] if t in token_index]
        logits = np.asarray(sample["base"], dtype=np.float64).copy()
        if known:
            logits += np.clip(W[known].sum(axis=0), LEARNED_MIN, LEARNED_MAX)
        order = sorted(range(len(slugs)), key=lambda i: float(logits[i]), reverse=True)
        targets = {i for i, value in enumerate(sample["target"]) if value > 0}
        if order[0] in targets:
            top1 += 1
        else:
            misses.append({
                "lang": sample["lang"], "query": sample["query"],
                "expected": sample["expected"], "got": [slugs[i] for i in order[:2]],
            })
        if targets & set(order[:2]):
            top2 += 1
    total = len(samples)
    return {
        "total": total,
        "top1": top1,
        "top2": top2,
        "accuracy": round(top1 / total, 4),
        "top2_accuracy": round(top2 / total, 4),
        "misses": misses,
    }


def train(
    iterations: int = 40000,
    learning_rate: float = 0.25,
    weight_decay: float = 0.002,
    seed: int = 42,
    eval_every: int = 100,
    output_dir: str | Path | None = None,
    verbose: bool = True,
) -> dict[str, Any]:
    import numpy as np

    iterations = int(iterations)
    if iterations < 1:
        raise ValueError("iterations must be at least 1")
    eval_every = max(1, int(eval_every))
    started = time.perf_counter()
    train_samples, holdout_samples, slugs = build_samples()
    if not train_samples:
        raise RuntimeError("No hard-case training samples were found.")

    vocab = trainable_vocabulary(train_samples)
    token_index = {t: i for i, t in enumerate(vocab)}
    slug_count = len(slugs)
    W = np.zeros((len(vocab), slug_count), dtype=np.float64)

    before_train = evaluate(W, train_samples, token_index, slugs)
    before_holdout = evaluate(W, holdout_samples, token_index, slugs)
    # The baseline checkpoint is always allowed, so training can never make the
    # held-out hard cases worse than the untrained retrieval score.
    best_key = (before_train["accuracy"] + before_train["top2_accuracy"], 0.0)
    best_W = W.copy()
    best_step = 0
    best_train = before_train
    best_holdout = before_holdout

    if verbose:
        print(
            f"Hard-case dataset: {len(train_samples)} train queries, {len(holdout_samples)} holdout queries, "
            f"{slug_count} articles, {len(vocab)} learnable query words",
            flush=True,
        )
        print(
            f"Before training - train top-1: {before_train['accuracy']:.1%}, "
            f"holdout top-1: {before_holdout['accuracy']:.1%}",
            flush=True,
        )

    rng = random.Random(seed)
    order = list(range(len(train_samples)))
    cursor = 0
    loss_sum = 0.0
    loss_count = 0
    losses: list[float] = []
    report_every = max(eval_every, iterations // 8)
    next_eval = eval_every

    for step in range(iterations):
        if cursor == 0:
            rng.shuffle(order)
        sample = train_samples[order[cursor]]
        cursor = (cursor + 1) % len(order)
        idx = [token_index[t] for t in sample["tokens"] if t in token_index]
        if idx:
            base = np.asarray(sample["base"], dtype=np.float64)
            target = np.asarray(sample["target"], dtype=np.float64)
            progress = step / max(1, iterations - 1)
            lr = learning_rate * (0.05 + 0.95 * 0.5 * (1.0 + math.cos(math.pi * progress)))

            rows = W[idx]
            logits = base + np.clip(rows.sum(axis=0), LEARNED_MIN, LEARNED_MAX)
            logits -= logits.max()
            exp = np.exp(logits)
            probs = exp / exp.sum()
            loss_sum += float(-(target * np.log(np.clip(probs, 1e-12, 1.0))).sum())
            loss_count += 1

            grad = (probs - target) / max(1.0, len(idx) ** 0.5)
            rows -= lr * (grad[None, :] + weight_decay * rows)
            np.clip(rows, -MAX_TOKEN_WEIGHT, MAX_TOKEN_WEIGHT, out=rows)
            W[idx] = rows

        done = step + 1
        if done % report_every == 0:
            losses.append(round(loss_sum / max(1, loss_count), 4))
            if verbose:
                print(f"  iter {done:>6}/{iterations}  loss={loss_sum / max(1, loss_count):.4f}", flush=True)
            loss_sum = 0.0
            loss_count = 0

        if done >= next_eval or done == iterations:
            while next_eval <= done:
                next_eval += eval_every
            tr = evaluate(W, train_samples, token_index, slugs)
            ho = evaluate(W, holdout_samples, token_index, slugs)
            no_regression = (
                ho["accuracy"] >= before_holdout["accuracy"]
                and ho["top2_accuracy"] >= before_holdout["top2_accuracy"]
            )
            key = (tr["accuracy"] + tr["top2_accuracy"], ho["accuracy"] + ho["top2_accuracy"])
            if no_regression and key > best_key:
                best_key = key
                best_W = W.copy()
                best_step = done
                best_train = tr
                best_holdout = ho

    final_loss = round(loss_sum / loss_count, 4) if loss_count else (losses[-1] if losses else None)
    after_train = evaluate(best_W, train_samples, token_index, slugs)
    after_holdout = evaluate(best_W, holdout_samples, token_index, slugs)

    table: dict[str, list[float]] = {}
    for i, tok in enumerate(vocab):
        row = best_W[i]
        if float(np.abs(row).max()) >= 0.01:
            table[tok] = [round(float(x), 4) for x in row]

    stats: dict[str, Any] = {
        "iterations": iterations,
        "selected_step": best_step,
        "learning_rate": learning_rate,
        "weight_decay": weight_decay,
        "seed": seed,
        "train_queries": len(train_samples),
        "holdout_queries": len(holdout_samples),
        "learnable_words": len(vocab),
        "learned_tokens": len(table),
        "article_count": slug_count,
        "train_top1_before": before_train["accuracy"],
        "train_top1_after": after_train["accuracy"],
        "train_top2_before": before_train["top2_accuracy"],
        "train_top2_after": after_train["top2_accuracy"],
        "holdout_top1_before": before_holdout["accuracy"],
        "holdout_top1_after": after_holdout["accuracy"],
        "holdout_top2_before": before_holdout["top2_accuracy"],
        "holdout_top2_after": after_holdout["top2_accuracy"],
        "final_loss": final_loss,
        "duration_seconds": round(time.perf_counter() - started, 2),
    }
    model = {
        "version": 1,
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "slugs": slugs,
        "tokens": table,
        "stats": stats,
    }
    out_dir = Path(output_dir) if output_dir else Path(get_settings().storage_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / MODEL_FILENAME
    tmp_path = out_path.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(model, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp_path.replace(out_path)
    reset_cache()
    return {
        "model": model,
        "stats": stats,
        "path": str(out_path),
        "before_train": before_train,
        "after_train": after_train,
        "before_holdout": before_holdout,
        "after_holdout": after_holdout,
        "losses": losses,
    }
