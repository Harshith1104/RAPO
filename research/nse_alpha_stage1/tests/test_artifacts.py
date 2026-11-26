import json
from pathlib import Path

import pandas as pd

from research.nse_alpha_stage1.data import load_predictive_data
from research.nse_alpha_stage1.experiment import verify_preservation


ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / "outputs/nse_a3_4_stage1/v1"


def test_real_data_contract_preserves_uncertain_actions_and_no_2024_rows():
    config = json.loads((ROOT / "research/nse_alpha_stage1/configs/protocol_v1.json").read_text())
    data = load_predictive_data(ROOT, config)
    assert data.returns.shape[1] == 40 and data.returns.index.max() < pd.Timestamp("2024-01-01")
    assert pd.isna(data.returns.loc["2023-07-20", "RELIANCE"])
    assert data.corporate_actions.loc["2023-07-20", "RELIANCE"]
    assert data.audit.unverified_non_cash_action_returns_rejected.sum() == 6
    assert data.returns.isna().any().any()


def test_completed_registry_is_unique_and_accounts_for_every_frozen_trial():
    registry = json.loads((OUTPUT / "trial_registry.json").read_text())
    ids = [r["trial_id"] for r in registry["trials"]]
    assert len(ids) == len(set(ids)) == registry["completed_trial_count"] == 180
    assert all(t["status"] == "COMPLETED" for t in registry["trials"])
    assert registry["new_hmm_fits"] == 0 and registry["historical_execution"] == "BLOCKED"
    assert registry["pooled_summary_count"] == 60 and registry["paired_comparison_count"] == 8


def test_fold_labels_finish_before_declared_year_end():
    registry = json.loads((OUTPUT / "trial_registry.json").read_text())
    for trial in registry["trials"]:
        assert trial["train_end"] < trial["evaluation_start"]
        assert trial["last_label_end"] <= f"{trial['fold']}-12-31"
        assert trial["last_label_end"] < "2024-01-01"


def test_existing_research_archives_are_preserved():
    assert verify_preservation(ROOT, OUTPUT) >= 392


def test_frozen_output_is_predictive_not_portfolio_pnl():
    result = pd.read_csv(OUTPUT / "pooled_predictive_summary.csv")
    assert result.output_label.str.startswith("NON_EXECUTABLE_FIXED_PANEL").all()
    assert not any(word in c.lower() for c in result for word in ["sharpe", "nav", "profit", "pnl"])
    assert not list(OUTPUT.glob("*nav*"))


def test_required_original_reference_is_separately_registered_without_overwrite():
    registry = json.loads((ROOT / "A3_4_STAGE1_TRIAL_REGISTRY.json").read_text())
    assert registry["completed_trial_count"] == 180
    extra = registry["original_reference_supplement"]
    assert extra["completed_trial_count"] == 12
    combined = registry["trials"] + extra["trials"]
    assert len({trial["trial_id"] for trial in combined}) == 192
    assert registry["total_registered_fold_trials_including_required_original_reference"] == 192
    assert registry["total_pooled_tests_including_reference"] == 64
