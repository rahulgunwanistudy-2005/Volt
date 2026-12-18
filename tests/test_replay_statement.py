from datetime import timedelta

import pytest
from qm.replay_statement import read_labels, replay
from qm.sample import START, statement

CUTOFF = START - timedelta(days=100)


def lumen_dropping(*merchants: str):
    return [line for line in statement(START) if not (line.descriptor in merchants and line.date > CUTOFF)]


def test_a_dropped_overlapping_tool_is_a_hit_and_kept_overlaps_are_false_alarms():
    result = replay(lumen_dropping("OTTER AI"), CUTOFF, START)
    meeting = next(flag for flag in result.flags if flag.title == "Meeting notes")
    assert meeting.result == "hit"
    assert result.hits == 1 and result.false_alarms == len(result.flags) - 1
    assert result.misses == 0
    assert next(row for row in result.observed if row.name == "Otter").inferred == "stopped"
    assert result.unconfirmed == 1


def test_a_dropped_tool_without_a_flag_is_a_miss_and_labels_override_inference():
    result = replay(lumen_dropping("CALENDLY"), CUTOFF, START)
    assert result.missed == ["Calendly"]
    relabelled = replay(lumen_dropping("CALENDLY"), CUTOFF, START,
                        labels=read_labels("merchant,outcome,note\ncalendly,unrelated,Card replaced\n"))
    assert relabelled.misses == 0 and relabelled.unconfirmed == 0


def test_replay_needs_history_and_a_follow_up_window():
    with pytest.raises(ValueError, match="45 days"):
        replay(statement(START), START - timedelta(days=10), START)
    with pytest.raises(ValueError, match="Use one of"):
        read_labels("merchant,outcome\notter,deleted\n")
