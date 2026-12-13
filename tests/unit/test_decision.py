import pytest

from rollpilot.decision import decide, validate_targets
from rollpilot.domain import RollPilotError, Slot


@pytest.mark.parametrize(("names", "outcome", "related", "reason"), [
    (("A", "B", "B", None, "B"), "stop", (1,), "Target found in slot 1."),
    (("A", "?", None, "A", "B"), "stop", (1, 4), "Target found in slots 1 and 4."),
    (("B", "B", "B", None, "B"), "reroll", (1, 2, 3, 4, 5),
     "Checked all five slots and found no target."),
    ((None, None, None, None, None), "reroll", (1, 2, 3, 4, 5),
     "Checked all five slots and found no target."),
    (("B", "?", None, "?", "B"), "insufficient_information", (2, 4),
     "Check slots 2 and 4 again."),
    (("A", "A", "A", "A", "A"), "stop", (1, 2, 3, 4, 5),
     "Target found in slots 1, 2, 3, 4 and 5."),
])
def test_decision(names, outcome, related, reason):
    slots = tuple(
        Slot(index, (index * 10, 0, 10, 10),
             "unknown" if name == "?" else "empty" if name is None else "champion",
             None if name == "?" else name)
        for index, name in enumerate(names, start=1)
    )
    result = decide(slots, ("A",))
    assert (result.outcome, result.related_slots, result.reason) == (outcome, related, reason)


def test_targets_preserve_canonical_spelling_and_first_seen_order():
    raw = (" ÉCHO'S  CALL ", "Straße", "echo", "STRASSE", "écho's  call")
    targets = validate_targets(raw, ("Echo", "Straße", "Écho's  Call"))
    assert targets.raw == raw
    assert targets.canonical == ("Écho's  Call", "Straße", "Echo")


@pytest.mark.parametrize(("raw", "invalid"), [
    ((), ()),
    ((" ",), (" ",)),
    (("Valid", " Écho's Call ", "  \\ ", "bogus"), (" Écho's Call ", "  \\ ", "bogus")),
])
def test_targets_reject_all_offending_raw_names(raw, invalid):
    with pytest.raises(RollPilotError) as error:
        validate_targets(raw, ("Valid", "Écho's  Call"))
    assert error.value.code == "invalid_targets"
    assert error.value.invalid_names == invalid
