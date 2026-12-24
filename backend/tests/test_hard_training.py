"""Hard-case training: the learned weights improve hard-case retrieval and are
picked up by the backend retrieval function."""
from __future__ import annotations

from app.hard_cases import HARD_CASES
from app.services import ai as ai_service
from app.services import hard_training, retrieval

from conftest import db_session


def test_hard_case_dataset_is_complete():
    ids = [c["id"] for c in HARD_CASES]
    assert len(ids) == len(set(ids))
    train_cases = [c for c in HARD_CASES if not c.get("holdout")]
    holdout_cases = [c for c in HARD_CASES if c.get("holdout")]
    assert len(train_cases) >= 32 and len(holdout_cases) >= 8
    for case in HARD_CASES:
        assert case["query_en"] and case["query_ar"] and case["expert_en"] and case["expert_ar"], case["id"]
        assert case["expected"], case["id"]


def test_training_improves_hard_cases_without_hurting_holdout(tmp_path):
    result = hard_training.train(iterations=2000, eval_every=50, output_dir=tmp_path, verbose=False)
    stats = result["stats"]
    assert stats["train_top1_after"] >= stats["train_top1_before"]
    assert stats["train_top1_after"] >= 0.95
    assert stats["holdout_top1_after"] >= stats["holdout_top1_before"]
    assert stats["holdout_top2_after"] >= stats["holdout_top2_before"]
    assert (tmp_path / retrieval.MODEL_FILENAME).is_file()
    assert stats["learned_tokens"] > 0


def test_backend_retrieval_uses_trained_weights(client, tmp_path, monkeypatch):
    settings = retrieval.get_settings()
    monkeypatch.setattr(settings, "storage_dir", tmp_path)
    retrieval.reset_cache()
    result = hard_training.train(iterations=2000, eval_every=50, output_dir=tmp_path, verbose=False)
    assert result["stats"]["train_top1_after"] > result["stats"]["train_top1_before"]
    db = db_session()
    try:
        case = next(c for c in HARD_CASES if c["id"] == "car-click-no-start-lights-dim")
        query = case["query_ar"]
        articles = ai_service.retrieve_knowledge(db, query, case["category"], limit=3)
        assert [a.slug for a in articles][0] == case["expected"][0]
        notes = retrieval.hard_case_notes(query, case["category"], "ar")
        assert notes and "البطارية" in notes
        block = ai_service._hard_case_block(query, case["category"], "ar")
        assert "TRAINED HARD-CASE NOTES" in block
    finally:
        db.close()
        retrieval.reset_cache()
