from datetime import timedelta
from decimal import Decimal

from qm.sample import LAUNCH, RISK, START
from qm.triggers import INTERRUPT_AT, StageChange, make
from qm.workspace import Decision, Workspace, view


def kinds_on(day: int, ws: Workspace | None = None) -> dict[str, list[str]]:
    workspace = ws or Workspace(sample=True)
    workspace.clock = START + timedelta(days=day)
    result = view(workspace, START)
    out: dict[str, list[str]] = {}
    for item in [*result.interrupts, *result.brief]:
        out.setdefault(item.kind, []).append(item.title)
    return out


def test_score_is_value_times_confidence_times_urgency():
    trigger = make("Waste", "Idle", "No activity", Decimal(24), 0.8, 0.5)
    assert trigger.score == 9.6
    assert "$24.00 a month × 80% confidence × 50% urgency = 9.60" == trigger.why
    assert make("Stage change", "Stage", "x", None, 0.6, 0.5).score is None


def test_sample_fires_each_kind_on_schedule():
    start = kinds_on(0)
    assert {"Plan limit", "Waste", "Time creep", "Decision"} <= set(start)
    assert "Launch" not in start and "Risk" not in start
    after_launch = kinds_on((LAUNCH - START).days)
    assert after_launch["Launch"] == ["New Canva pitch workflow"]
    assert after_launch["Renewal"] == ["Loom"]
    assert kinds_on((RISK - START).days)["Risk"] == ["Otter policy change"]
    assert "Launch" not in kinds_on((LAUNCH - START).days + 30)


def test_interruptions_respect_threshold_and_weekly_budget():
    ws = Workspace(sample=True)
    for budget in (0, 1, 3):
        ws.profile.interruptions = budget
        result = view(ws, START)
        assert len(result.interrupts) == min(budget, sum((t.score or 0) >= INTERRUPT_AT for t in
                                                          [*result.interrupts, *result.brief]))
        assert all((item.score or 0) >= INTERRUPT_AT for item in result.interrupts)


def test_flip_condition_and_stage_change_become_triggers():
    ws = Workspace(sample=True)
    ws.decisions.append(Decision(workflow="meetings", action="Reject", option="Better", reason="Cost", at=START,
                                 volume=10, next_volume=20))
    ws.stage_changes.append(StageChange(at=START, before="Pre-seed", after="Seed"))
    fired = kinds_on(0, ws)
    assert fired["Flip reached"] == ["Consolidate customer call notes"]
    assert fired["Stage change"] == ["Stage changed to Seed"]


def test_shop_sample_runs_through_the_engine_and_scales_its_threshold():
    from qm.sample_shop import NAME, PROFILE
    from qm.triggers import threshold
    from qm.workspace import Profile
    ws = Workspace(sample=True, sample_kind="shop", profile=Profile(name=NAME, **PROFILE))
    result = view(ws, START)
    winners = {card.step.id: card.winner.kind for card in result.cards}
    assert winners == {"photos": "Consolidate", "descriptions": "Cheaper", "messages": "Keep"}
    assert {f.kind for f in result.audit.findings} == {"Plan limit", "Overlap"}
    assert threshold(PROFILE["budget"]) == 2.0 and threshold(None) == 10.0
    assert result.interrupts and all((t.score or 0) >= 2.0 for t in result.interrupts)
