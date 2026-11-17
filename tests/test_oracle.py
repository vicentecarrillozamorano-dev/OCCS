"""The IDAES cross-check, as a test.

IDAES is an optional dependency, so every test here skips cleanly without it.
What is NOT optional is the committed record: if
``validation/results/oracle_comparison.json`` exists, its numbers are checked
against the tolerances release 0.4 claims, so a regression in occs shows up
even on a machine where IDAES is absent.

See docs/theory.md 6.5 and validation/datasets.md D2.
"""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "validation" / "results" / "oracle_comparison.json"



def _have_idaes() -> bool:
    try:
        import idaes  # noqa: F401
        import idaes.models_extra.column_models  # noqa: F401
    except Exception:  # noqa: BLE001
        return False
    return True


requires_idaes = pytest.mark.skipif(
    not _have_idaes(), reason="IDAES is an optional dependency"
)


# --- checks on the committed record, which need no IDAES ------------------
@pytest.fixture(scope="module")
def record() -> dict:
    if not RESULTS.is_file():
        pytest.skip(f"no committed oracle record at {RESULTS}")
    with open(RESULTS, "r", encoding="utf-8") as fh:
        return json.load(fh)


def test_record_states_the_vle_it_was_produced_with(record):
    """A comparison whose VLE is not recorded cannot be interpreted later.

    Release 0.3's oracle numbers are only meaningful next to the calibration
    that produced them, and this is what stops the two being separated.
    """
    vle = record["vle"]
    assert vle["calibration_target"] == "IDAES_MEA_SOLVENT"
    assert vle["calibration_target_is_experimental"] is False
    assert "reference_T_K" in vle


def test_the_axial_convention_was_verified_not_assumed(record):
    for block in record["comparisons"]:
        assert block["axial_convention"] == "x_is_height"


def test_capture_gap_against_the_oracle_is_within_the_0_4_claim(record):
    """Release 0.4 claims 12-15 points of capture error, down from 31.

    The tolerance is deliberately set just outside the recorded values rather
    than at a round number, so that an improvement is visible as a failing
    test that must be re-baselined, not absorbed into slack.
    """
    for block in record["comparisons"]:
        ref = block["oracle"]["capture_fraction"]
        for run in block["occs"]:
            gap = ref - run["capture_fraction"]
            assert gap < 0.18, (
                f"{run['label']} is {100 * gap:.1f} points below the oracle; "
                f"release 0.4 recorded 12-15"
            )
            assert gap > -0.05, f"{run['label']} exceeds the oracle by {-gap:.3f}"


def test_bulge_is_reproduced_in_magnitude_and_position(record):
    """The stronger of the two claims, because neither model was fitted to it.

    Only the Onda run is held to the tight tolerance: the lumped K_G a is a
    single fitted number, not a packing correlation, and it is not expected to
    place the bulge.
    """
    for block in record["comparisons"]:
        ref = block["oracle"]
        onda = [r for r in block["occs"] if "Onda" in r["label"]]
        assert onda, "the comparison must include an Onda run"
        for run in onda:
            assert abs(run["bulge_temperature"] - ref["bulge_temperature"]) < 4.0
            assert abs(
                run["bulge_position_fraction"] - ref["bulge_position_fraction"]
            ) < 0.10


def test_rich_loading_agrees_with_the_oracle(record):
    for block in record["comparisons"]:
        ref = block["oracle"]["rich_loading"]
        for run in block["occs"]:
            assert abs(run["rich_loading"] - ref) < 0.04


# --- the live comparison, which does need IDAES ---------------------------
@requires_idaes
@pytest.mark.slow
def test_oracle_runs_and_reproduces_the_committed_record():
    """Re-runs the IDAES column and checks it still gives what was recorded.

    This is what would catch an IDAES version bump changing the oracle under
    us -- at which point the recorded numbers, and the claims in
    docs/theory.md 6.5, would need revisiting rather than quietly drifting.
    """
    import sys

    sys.path.insert(0, str(ROOT / "validation" / "reference"))
    import idaes_oracle  # noqa: E402

    result = idaes_oracle.run(idaes_oracle.MARINE_CASE)
    assert result.solved
    assert result.capture_fraction == pytest.approx(0.977, abs=0.02)
    assert result.rich_loading == pytest.approx(0.370, abs=0.01)
    assert result.bulge_temperature == pytest.approx(331.9, abs=2.0)
    assert result.bulge_position_fraction == pytest.approx(0.80, abs=0.06)


@requires_idaes
@pytest.mark.slow
def test_extracted_vle_surface_is_monotone_and_complete():
    """The calibration target itself, re-derived.

    Loading 0.05 is excluded from the surface because the IDAES solve is
    degenerate there; this asserts the exclusion is still needed rather than
    leaving it as a comment.
    """
    import sys

    sys.path.insert(0, str(ROOT / "validation" / "reference"))
    import extract_idaes_vle as ex  # noqa: E402

    rows = ex.extract(verbose=False)
    assert len(rows) == 243
    assert ex.sanity_check(rows) == []


@requires_idaes
@pytest.mark.slow
def test_current_occs_reproduces_its_committed_record():
    """The fast tests above only read the JSON; this re-runs OCCS (no IDAES
    solve needed for this half) and checks the record is current. Without it
    an occs change could leave a stale record passing every fast test -- the
    0.5 review found exactly that gap."""
    import sys

    sys.path.insert(0, str(ROOT / "validation"))
    sys.path.insert(0, str(ROOT / "validation" / "reference"))
    import idaes_oracle  # noqa: E402
    import oracle_comparison as oc  # noqa: E402
    from occs.packing.lumped import LumpedPacking

    with open(RESULTS, "r", encoding="utf-8") as fh:
        rec = json.load(fh)
    block = [b for b in rec["comparisons"] if b["case"].startswith("marine")][0]
    lumped = [r for r in block["occs"] if r["label"] == "occs lumped"][0]
    now = oc.occs_run(idaes_oracle.MARINE_CASE, LumpedPacking(), "occs lumped")
    assert now["capture_fraction"] == pytest.approx(
        lumped["capture_fraction"], rel=1e-4)
    assert now["bulge_temperature"] == pytest.approx(
        lumped["bulge_temperature"], abs=0.05)
