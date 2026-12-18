from datetime import date, timedelta
from decimal import Decimal

import pytest
from qm.catalogue import FACTS, TOOLS, clean_link
from qm.decide import net_value, score
from qm.ingest import Mapping, ParseError, audit, read_statement
from qm.inputs import calendar_summary
from qm.sample import ANNUAL, START, activities, statement, workflow
from qm.workspace import Workspace, view


def test_sample_findings_and_decisions():
    result = view(Workspace(sample=True), START)
    assert result.audit.totals["USD"] == Decimal("402.00")
    assert {finding.kind for finding in result.audit.findings} == {"Idle", "Overlap", "Plan limit", "Renewal"}
    cards = {card.step.id: card for card in result.cards}
    assert cards["meetings"].winner.kind == "Consolidate"
    assert cards["support"].winner.kind == "By hand"
    assert cards["decks"].winner.kind == "Keep"
    assert cards["decks"].flip.volume == 3
    assert len(cards["decks"].options) == 5
    assert not result.market
    advanced = view(Workspace(sample=True, clock=START + timedelta(days=7)), START)
    assert advanced.market[0].workflow == "decks"
    assert advanced.market[0].title == "New Canva pitch workflow"


@pytest.mark.parametrize("hourly", [0, 30, 60, 180])
@pytest.mark.parametrize("hours", [-5, 0, 3, 10])
@pytest.mark.parametrize("switch", [0, 15, 120])
def test_value_units_and_monotonicity(hourly, hours, switch):
    inputs = tuple(map(Decimal, [hours, hourly, 8, 12, switch]))
    current = net_value(*inputs, 3)
    assert current == Decimal(hourly * hours + 4) - Decimal(switch) / 3
    assert net_value(inputs[0], inputs[1], inputs[2] + 5, inputs[3], inputs[4], 3) == current - 5


def test_deck_break_even_strictly_beats_tie():
    step = workflow(START)[1]
    assert score(step.model_copy(update={"volume": 2})).winner.kind == "Keep"
    assert score(step.model_copy(update={"volume": 3})).winner.kind == "Better"


@pytest.mark.parametrize("raw, reason", [
    (b"Date,Description,Amount\n01/04/2026,Canva,13\n", "date order"),
    (b"Date,Description,Amount\n2026-01-04,Canva,13\n2026-01-05,Canva,-13\n", "positive or negative"),
    (b"Date,Description,Amount\n2026-01-04,Canva,NaN\n", "Invalid amount"),
    (b"Date,Description,Amount\n2026-01-04,Canva,13,extra\n", "header"),
])
def test_ambiguous_and_invalid_statement_rows(raw, reason):
    with pytest.raises(ParseError, match=reason):
        read_statement(raw)


def test_manual_mapping_and_distinct_currency():
    data = b"posted;payee;debit;ccy\n14/12/2026;OTTER AI;-12;USD\n16/12/2026;OTTER AI;-12;EUR\n"
    mapping = Mapping(date="posted", merchant="payee", amount="debit", currency="ccy",
                      date_order="DMY", charge_sign="negative")
    lines = read_statement(data, mapping)
    assert audit(lines, START).totals == {"USD": Decimal("12.00"), "EUR": Decimal("12.00")}


def test_consenting_usage_evidence_is_required_for_idle():
    assert not any(f.kind == "Idle" for f in audit(statement(START), START).findings)
    with_usage = audit(statement(START), START, activities(START), annual=ANNUAL)
    assert any(f.kind == "Idle" for f in with_usage.findings)


def test_calendar_drops_attendees_and_titles():
    source = (b"BEGIN:VCALENDAR\nBEGIN:VEVENT\nSUMMARY:Customer Jane\nATTENDEE:mailto:jane@example.net\n"
              b"DTSTART:20261218T093000Z\nDTEND:20261218T100000Z\nEND:VEVENT\nEND:VCALENDAR")
    assert calendar_summary(source) == {"2026-W51 customer": 30}


@pytest.mark.parametrize("url", [
    "https://vendor.example/?ref=test", "https://partnerstack.com/x", "javascript:void(0)",
    "https://www.example.com/?utm_medium=affiliate", "https://www.example.com/?%61ff=test",
    "https://vendor.example/?via=test", "https://impact.com/tracker", "https://user@vendor.example/",
])
def test_affiliate_and_unsafe_links_rejected(url):
    assert not clean_link(url)


def test_catalogue_provenance():
    assert all(clean_link(str(tool.url)) for tool in TOOLS.values())
    # Facts carry their real retrieval date, which can be later than the fictional sample clock.
    assert all(fact.quote and clean_link(str(fact.url)) and fact.retrieved <= date.today() + timedelta(days=1)
               for fact in FACTS)  # one day of slack for UTC runners
    assert all(not fact.stale(fact.retrieved) and fact.stale(fact.retrieved + timedelta(days=fact.refresh_days))
               for fact in FACTS)
