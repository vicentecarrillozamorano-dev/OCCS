"""Enforce the project rule: no equation exists only in code.

Every ``E<n>`` tag that appears anywhere in ``src/occs`` must have an entry in
the equation register in ``docs/theory.md``, and every tag in the register must
be used somewhere in the code. This is what keeps the documentation from
drifting away from the implementation -- the usual fate of a theory manual.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "occs"
THEORY = ROOT / "docs" / "theory.md"

TAG = re.compile(r"\bE(\d{1,3}[a-c]?)\b")


def _tags(text: str) -> set[str]:
    return set(TAG.findall(text))


@pytest.fixture(scope="module")
def code_tags() -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for path in sorted(SRC.rglob("*.py")):
        found = _tags(path.read_text(encoding="utf-8"))
        if found:
            # as_posix: on Windows str() gives backslashes, and the list in
            # test_modules_carry_reference_sections is written with slashes
            out[path.relative_to(ROOT).as_posix()] = found
    return out


@pytest.fixture(scope="module")
def theory_tags() -> set[str]:
    text = THEORY.read_text(encoding="utf-8")
    # only count tags that appear in bold, i.e. as register entries
    return set(re.findall(r"\*\*E(\d{1,3}[a-c]?)\*\*", text))


def test_theory_document_exists():
    assert THEORY.is_file()
    assert len(THEORY.read_text(encoding="utf-8").splitlines()) > 200


def test_every_code_equation_is_documented(code_tags, theory_tags):
    used = set().union(*code_tags.values())
    missing = sorted(used - theory_tags, key=lambda t: (len(t), t))
    assert not missing, (
        f"equations {missing} appear in the code but have no register entry "
        f"in docs/theory.md"
    )


def test_every_documented_equation_is_used(code_tags, theory_tags):
    used = set().union(*code_tags.values())
    unused = sorted(theory_tags - used, key=lambda t: (len(t), t))
    assert not unused, (
        f"equations {unused} are in the register but referenced nowhere in the "
        f"code; either implement them or remove the entry"
    )


def test_register_entries_name_a_source():
    """Every register table row must cite something, even if only 'definition'."""
    text = THEORY.read_text(encoding="utf-8")
    rows = [
        ln for ln in text.splitlines()
        if ln.startswith("| **E") and ln.count("|") >= 4
    ]
    assert len(rows) >= 30, f"only {len(rows)} register rows found"
    for row in rows:
        cells = [c.strip() for c in row.split("|")[1:-1]]
        tag, source = cells[0], cells[2]
        assert source and source != "-", f"{tag} cites no source"


def test_provisional_elements_are_documented():
    text = THEORY.read_text(encoding="utf-8").lower()
    for topic in ("provisional", "k_g a", "water balance", "out of scope"):
        assert topic in text, f"theory.md does not discuss {topic!r}"


def test_modules_carry_reference_sections(code_tags):
    """Each physics module must state its references in its docstring."""
    physics = [
        "src/occs/fuel.py",
        "src/occs/conditioning.py",
        "src/occs/properties/gas.py",
        "src/occs/properties/mea_speciation.py",
        "src/occs/loop.py",
        "src/occs/capture/absorber_ntu.py",
        "src/occs/capture/membrane_ws.py",
        "src/occs/energy.py",
        "src/occs/storage.py",
    ]
    for rel in physics:
        assert rel in code_tags, f"{rel} carries no equation tags"
        text = (ROOT / rel).read_text(encoding="utf-8")
        head = text[: text.find('"""', 3) + 3]
        assert "E" in head, f"{rel} docstring does not tag its equations"
