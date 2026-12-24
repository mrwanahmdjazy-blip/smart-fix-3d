"""Train the AI retrieval layer on hard repair cases (default: 40,000 iterations).

Run from the backend folder:
    .venv/Scripts/python.exe scripts/train_hard_solutions.py --iterations 40000

The trained weights are saved to storage/retrieval_model.json and are picked up
by the backend on the next request (no restart needed).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.services import hard_training


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iterations", type=int, default=40000)
    parser.add_argument("--lr", type=float, default=0.25)
    parser.add_argument("--decay", type=float, default=0.002)
    parser.add_argument("--eval-every", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", default=None)
    args = parser.parse_args()

    result = hard_training.train(
        iterations=args.iterations,
        learning_rate=args.lr,
        weight_decay=args.decay,
        seed=args.seed,
        eval_every=args.eval_every,
        output_dir=args.output_dir,
    )
    stats = result["stats"]
    print()
    print("Training finished in", stats["duration_seconds"], "seconds")
    print("Model saved:", result["path"])
    print("Best validation checkpoint at iteration:", stats["selected_step"], "of", stats["iterations"])
    print("Train top-1 accuracy:  ", f"{stats['train_top1_before']:.1%}", "->", f"{stats['train_top1_after']:.1%}")
    print("Train top-2 accuracy:  ", f"{stats['train_top2_before']:.1%}", "->", f"{stats['train_top2_after']:.1%}")
    print("Holdout top-1 accuracy:", f"{stats['holdout_top1_before']:.1%}", "->", f"{stats['holdout_top1_after']:.1%}")
    print("Holdout top-2 accuracy:", f"{stats['holdout_top2_before']:.1%}", "->", f"{stats['holdout_top2_after']:.1%}")
    print("Learned word rows:", stats["learned_tokens"], "of", stats["learnable_words"])

    if result["after_train"]["misses"]:
        print("Remaining train misses:")
        for miss in result["after_train"]["misses"][:5]:
            print("  -", miss["lang"], miss["query"][:90], "| expected", miss["expected"], "| got", miss["got"])
    if result["after_holdout"]["misses"]:
        print("Holdout misses:")
        for miss in result["after_holdout"]["misses"][:5]:
            print("  -", miss["lang"], miss["query"][:90], "| expected", miss["expected"], "| got", miss["got"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
