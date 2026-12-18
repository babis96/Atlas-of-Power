"""Verify cross-model acceptance receipts against candidate bytes and the event ledger."""
import hashlib
import json

from autonomous_repair import COHORT
from engine import ROOT


def verify(root, state=None, *, include_context=False):
    if state is None:
        state = json.loads((root / "checkpoint.json").read_text())
    verified = []
    for task in sorted(COHORT):
        receipt = state.get("accepted", {}).get(task, {})
        author = receipt.get("repaired_from_model")
        if receipt.get("provider") != "local" or "repaired_from_model" not in receipt:
            continue
        model = receipt.get("model")
        if (not isinstance(author, str) or not author.strip()
                or not isinstance(model, str) or not model.strip()
                or model.strip() == author.strip()):
            raise ValueError(f"{task}: invalid independent model pair")
        digest = hashlib.sha256((root / "candidates" / (task + ".py.txt")).read_bytes()).hexdigest()
        if receipt.get("qa") != "isolated-pass" or receipt.get("sha256") != digest:
            raise ValueError(f"{task}: candidate digest or QA mismatch")
        expected = dict(task=task, provider="local", model=model, previous_model=author,
                        role="repair", status="candidate-pass")
        matching = [event for event in state.get("event_ledger", {}).values()
                    if all(event.get(k) == v for k, v in expected.items())]
        if not matching:
            raise ValueError(f"{task}: missing matching acceptance event")
        item = dict(task=task, previous_model=author, model=model, sha256=digest)
        if include_context:
            item["repair_context"] = next(
                (kind for kind in ("contract-only", "with-prior-source")
                 if all(event.get("repair_context") == kind for event in matching)),
                "unknown",
            )
        verified.append(item)
    return verified


if __name__ == "__main__":
    for receipt in verify(ROOT):
        print("ATLAS_VERIFIED_HANDOFF", json.dumps(receipt, sort_keys=True))
