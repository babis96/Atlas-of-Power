"""Known-good and known-bad fixtures for the real Docker acceptance gate."""
from engine import qa, validate

good = """
import unicodedata
def normalize_name(value):
    if not isinstance(value, str):
        raise TypeError("expected str")
    normalized = unicodedata.normalize("NFKD", value)
    cleaned = "".join(c for c in normalized if not unicodedata.combining(c))
    return " ".join(cleaned.casefold().split())
"""
bad = "def normalize_name(value):\n    return 'wrong'\n"
if not qa(validate(good), "IAI-001"):
    raise SystemExit("sandbox failed a known-good fixture")
if qa(validate(bad), "IAI-001"):
    raise SystemExit("sandbox accepted a known-bad fixture")
print("Docker QA smoke: positive and negative controls passed")

from engine import diagnose, AcceptanceFailure
try:
    diagnose(validate(bad), "IAI-001")
except AcceptanceFailure as error:
    assert "Acceptance.test_greek" in error.checks
    print("Docker diagnostic identified failing test_greek")
else:
    raise RuntimeError("known-bad candidate passed diagnostic QA")
