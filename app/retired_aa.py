"""Remove retired Benchmark Heaven inputs from catalog snapshots (CR-933)."""

import argparse
import json
import re
from pathlib import Path


LEGACY_BENCHMARKS = frozenset({
    "aa_intelligence_index", "aa_coding_index", "aa_math_index", "aa_livecodebench",
    "aa_scicode", "aa_terminalbench_hard", "aa_tau2", "aa_gpqa", "aa_mmlu_pro",
    "aa_terminalbench_v2_1", "aa_hle", "aa_lcr", "aa_tau_banking",
})
LEGACY_MODEL_FIELDS = (
    "aa_metadata", "aa_intelligence", "aa_reference_price", "aa_speed", "aa_model_id",
    "open_weights", "deprecated", "featured",
)


def strip_document(document):
    model = document.get("model")
    if not isinstance(model, dict):
        return
    if model.get("aa_model_id") or model.get("aa_metadata"):
        model.pop("release_date", None)
    for key in LEGACY_MODEL_FIELDS:
        model.pop(key, None)
    if isinstance(model.get("benchmarks"), dict):
        for key in LEGACY_BENCHMARKS:
            model["benchmarks"].pop(key, None)
    efficiency = model.get("token_efficiency")
    if isinstance(efficiency, dict):
        efficiency.pop("aa", None)
        if isinstance(efficiency.get("attempts"), list):
            efficiency["attempts"] = [
                attempt for attempt in efficiency["attempts"]
                if not re.search(r"artificialanalysis\.ai|aa[-_ ]efficiency",
                                 f"{attempt.get('source', '')} {attempt.get('url', '')}", re.IGNORECASE)
            ]
        if not efficiency:
            model.pop("token_efficiency")


def strip_catalog(catalog):
    """Keep the observation timestamp, model IDs, offers and independent evidence."""
    for entry in catalog["models"]:
        document = entry.get("document")
        if document is None:
            continue
        model = document["model"]
        aa_context = (model.get("aa_metadata") or {}).get("context_window_tokens")
        if aa_context is not None and entry.get("context_tokens") == aa_context:
            offer_context = max((offer.get("context_length") or 0 for offer in model.get("offers", [])), default=0)
            if offer_context:
                entry["context_tokens"] = offer_context
            else:
                entry.pop("context_tokens", None)
        strip_document(document)


def strip_file(path):
    data = json.loads(path.read_text())
    if "documents" in data:
        for document in data["documents"].values():
            if isinstance(document, dict):
                strip_document(document)
    else:
        strip_catalog(data)
    path.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    strip_file(parser.parse_args().path)
