import json
from pathlib import Path

from app import retired_aa


def test_redaction_preserves_catalog_time_membership_and_independent_evidence():
    offer = {"input_per_1m": 1, "context_length": 8000}
    model = {
        "aa_metadata": {"context_window_tokens": 64000},
        "release_date": "2026-01-01",
        "open_weights": False,
        "benchmarks": {"aa_intelligence_index": 50, "aa_coding_agent_index": 60, "epoch_eci": 160},
        "token_efficiency": {
            "aa": {"value": 10}, "openrouter": {"value": 11},
            "attempts": [{"source": "aa_efficiency"}, {"source": "OpenRouter"}],
        },
        "offers": [offer],
    }
    entry = {"id": "example", "irp_aliases": ["alias"], "context_tokens": 64000, "document": {"model": model}}
    catalog = {"generated_at": "2026-12-04T15:23:02Z", "models": [entry]}
    retired_aa.strip_catalog(catalog)
    retired_aa.strip_catalog(catalog)
    assert catalog["generated_at"] == "2026-12-04T15:23:02Z"
    assert entry["id"] == "example" and entry["irp_aliases"] == ["alias"]
    assert entry["context_tokens"] == 8000
    assert model == {
        "benchmarks": {"aa_coding_agent_index": 60, "epoch_eci": 160},
        "token_efficiency": {"openrouter": {"value": 11}, "attempts": [{"source": "OpenRouter"}]},
        "offers": [offer],
    }


def test_package_snapshot_redaction_keeps_nonlegacy_fields(tmp_path):
    snapshot = tmp_path / "snapshot.json"
    data = {"fetched_at_epoch": 1234, "documents": {
        "/api/models/demo::low": {"model": {
            "release_date": "2026-09-16", "benchmarks": {"aa_tau2": 70, "epoch_eci": 150},
        }},
        "/api/model-prices": {"offers": [{"input_per_1m": 1}]},
    }}
    snapshot.write_text(json.dumps(data))
    retired_aa.strip_file(snapshot)
    data["documents"]["/api/models/demo::low"]["model"]["benchmarks"].pop("aa_tau2")
    assert json.loads(snapshot.read_text()) == data


def test_baked_catalog_has_no_retired_fields():
    path = Path(retired_aa.__file__).parent / "data" / "irp-catalog.json"
    before = json.loads(path.read_text())
    after = json.loads(path.read_text())
    retired_aa.strip_catalog(after)
    assert before == after
