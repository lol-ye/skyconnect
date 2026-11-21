"""P-12 tests for the simplified Part 117 rules (T4, T7, and T9)."""

from datetime import UTC, datetime, timedelta, timezone

import pytest

from app.compliance import api as compliance
from app.crew.api import DutyPeriod
from app.db import get_db


START = datetime(2026, 11, 22, 6, tzinfo=UTC)
END = START + timedelta(hours=8)
CREW_ID = 1


def _prior_duty(rest):
    prior_end = START - rest
    return DutyPeriod(prior_end - timedelta(hours=8), prior_end)


def _next_duty(rest):
    next_start = END + rest
    return DutyPeriod(next_start, next_start + timedelta(hours=8))


def _assert_result(result, status, rule=None):
    assert result.result == status
    assert result.rule == rule
    assert result.passed is (status == "pass")


def _assert_rule_message(message, expected_rule):
    if expected_rule is None:
        assert message is None
    else:
        assert isinstance(message, str) and message.strip()


@pytest.mark.parametrize(
    "overlap, expected_rule",
    [
        pytest.param(timedelta(minutes=1), compliance.RULE_OVERLAP, id="one-minute"),
        pytest.param(timedelta(), None, id="touching"),
    ],
)
def test_previous_duty_overlap_boundary(overlap, expected_rule):
    history = [_prior_duty(-overlap)]
    _assert_rule_message(compliance.rule_no_overlap(START, END, history), expected_rule)
    if expected_rule is not None:
        _assert_result(compliance.evaluate(START, END, history), "fail", expected_rule)


def test_duty_entirely_inside_existing_duty():
    history = [DutyPeriod(START - timedelta(hours=1), END + timedelta(hours=1))]

    assert compliance.rule_no_overlap(START, END, history)
    assert compliance.rule_min_rest(START, END, history) is None
    _assert_result(compliance.evaluate(START, END, history), "fail", compliance.RULE_OVERLAP)


@pytest.mark.parametrize(
    "rest, status, expected_rule",
    [
        pytest.param(timedelta(hours=9, minutes=59), "fail", compliance.RULE_REST, id="9h59"),
        pytest.param(timedelta(hours=10), "pass", None, id="10h00"),
        pytest.param(timedelta(hours=10, minutes=1), "pass", None, id="10h01"),
    ],
)
def test_rest_before_duty_boundary(rest, status, expected_rule):
    history = [_prior_duty(rest)]
    _assert_rule_message(compliance.rule_min_rest(START, END, history), expected_rule)
    _assert_result(compliance.evaluate(START, END, history), status, expected_rule)


@pytest.mark.parametrize(
    "rest, status, expected_rule",
    [
        pytest.param(timedelta(hours=9, minutes=59), "fail", compliance.RULE_REST, id="9h59"),
        pytest.param(timedelta(hours=10), "pass", None, id="10h00"),
    ],
)
def test_rest_before_next_duty_boundary(rest, status, expected_rule):
    history = [_next_duty(rest)]
    _assert_rule_message(compliance.rule_min_rest(START, END, history), expected_rule)
    _assert_result(compliance.evaluate(START, END, history), status, expected_rule)


def test_rest_uses_latest_earlier_duty():
    history = [_prior_duty(timedelta(days=2)), _prior_duty(timedelta(hours=9))]

    assert compliance.rule_min_rest(START, END, history)
    _assert_result(compliance.evaluate(START, END, history), "fail", compliance.RULE_REST)


@pytest.mark.parametrize(
    "duration, status, expected_rule",
    [
        pytest.param(timedelta(hours=12, minutes=59), "pass", None, id="12h59"),
        pytest.param(timedelta(hours=13), "pass", None, id="13h00"),
        pytest.param(timedelta(hours=13, minutes=1), "fail", compliance.RULE_FDP, id="13h01"),
    ],
)
def test_flight_duty_duration_boundary(duration, status, expected_rule):
    end = START + duration
    _assert_rule_message(compliance.rule_max_fdp(START, end), expected_rule)
    _assert_result(compliance.evaluate(START, end, []), status, expected_rule)


def test_eight_hour_duty_with_empty_history():
    _assert_result(compliance.evaluate(START, END, []), "pass")


@pytest.mark.parametrize(
    "include_overlap, first_rule",
    [
        pytest.param(True, compliance.RULE_OVERLAP, id="overlap-first"),
        pytest.param(False, compliance.RULE_REST, id="rest-first"),
    ],
)
def test_evaluate_reports_all_violations_in_rule_order(include_overlap, first_rule):
    end = START + timedelta(hours=13, minutes=1)
    history = [_prior_duty(timedelta(hours=9, minutes=59))]
    if include_overlap:
        history.append(DutyPeriod(START - timedelta(minutes=1), START + timedelta(minutes=1)))

    messages = [
        compliance.rule_min_rest(START, end, history),
        compliance.rule_max_fdp(START, end),
    ]
    if include_overlap:
        messages.insert(0, compliance.rule_no_overlap(START, end, history))
    assert all(isinstance(message, str) and message.strip() for message in messages)

    result = compliance.evaluate(START, end, iter(history))
    _assert_result(result, "fail", first_rule)
    assert result.details == "; ".join(messages)


@pytest.mark.parametrize(
    "start, status, expected_rule",
    [
        pytest.param(datetime(2026, 11, 22, 5, 59, tzinfo=UTC), "fail", compliance.RULE_REST, id="05h59"),
        pytest.param(datetime(2026, 11, 22, 6, tzinfo=UTC), "pass", None, id="06h00"),
    ],
)
def test_rest_crossing_utc_midnight(start, status, expected_rule):
    history = [
        DutyPeriod(
            datetime(2026, 11, 21, 12, tzinfo=UTC),
            datetime(2026, 11, 21, 20, tzinfo=UTC),
        )
    ]
    _assert_result(compliance.evaluate(start, END, history), status, expected_rule)


@pytest.mark.parametrize(
    "rest, status, expected_rule",
    [
        pytest.param(timedelta(hours=9, minutes=59), "fail", compliance.RULE_REST, id="fail"),
        pytest.param(timedelta(hours=10), "pass", None, id="pass"),
    ],
)
def test_utc_minus_five_matches_utc(rest, status, expected_rule):
    history = [_prior_duty(rest)]
    utc_minus_five = timezone(timedelta(hours=-5))

    utc_result = compliance.evaluate(START, END, history)
    offset_result = compliance.evaluate(
        START.astimezone(utc_minus_five), END.astimezone(utc_minus_five), history
    )
    _assert_result(utc_result, status, expected_rule)
    _assert_result(offset_result, utc_result.result, utc_result.rule)


@pytest.mark.parametrize(
    "start, end",
    [
        pytest.param(START.replace(tzinfo=None), END, id="naive-start"),
        pytest.param(START, END.replace(tzinfo=None), id="naive-end"),
        pytest.param(START, START, id="equal"),
        pytest.param(START, START - timedelta(minutes=1), id="end-before-start"),
    ],
)
def test_invalid_duty_window_raises_before_loading_history(app, monkeypatch, start, end):
    def unexpected_load(_crew_id):
        pytest.fail("Invalid duty windows must be rejected before loading history")

    monkeypatch.setattr("app.crew.api.duty_history", unexpected_load)

    with pytest.raises(ValueError):
        compliance.evaluate(start, end, [])
    with app.app_context(), pytest.raises(ValueError):
        compliance.check(CREW_ID, start, end)


@pytest.mark.parametrize("status", ["unknown", "fail"])
def test_nonpass_check_result_property(status):
    result = compliance.CheckResult(status, None, "Synthetic check result")
    assert result.passed is False


@pytest.fixture
def compliance_db_app(app, tmp_path, monkeypatch):
    monkeypatch.setitem(app.config, "DATABASE", str(tmp_path / "compliance.sqlite"))
    return app


def _create_crew_tables():
    db = get_db()
    with db:
        db.execute("CREATE TABLE crew_members (id INTEGER PRIMARY KEY, name TEXT)")
        db.execute(
            "CREATE TABLE duty_periods "
            "(id INTEGER PRIMARY KEY, crew_id INTEGER, duty_start TEXT, duty_end TEXT)"
        )
        db.execute(
            "INSERT INTO crew_members (id, name) VALUES (?, ?)", (CREW_ID, "Jordan Lee")
        )


def _insert_duty(crew_id, period):
    db = get_db()
    with db:
        db.execute(
            "INSERT INTO duty_periods (crew_id, duty_start, duty_end) VALUES (?, ?, ?)",
            (crew_id, period.start.isoformat(), period.end.isoformat()),
        )


def test_check_with_missing_tables_is_unknown(compliance_db_app):
    with compliance_db_app.app_context():
        result = compliance.check(CREW_ID, START, END)

    _assert_result(result, "unknown")


@pytest.mark.parametrize(
    "rest, status, expected_rule",
    [
        pytest.param(timedelta(hours=10), "pass", None, id="compliant-history"),
        pytest.param(timedelta(hours=9), "fail", compliance.RULE_REST, id="insufficient-rest"),
    ],
)
def test_check_with_existing_crew_history(compliance_db_app, rest, status, expected_rule):
    with compliance_db_app.app_context():
        _create_crew_tables()
        _insert_duty(CREW_ID, _prior_duty(rest))
        result = compliance.check(CREW_ID, START, END)

    _assert_result(result, status, expected_rule)


def test_check_with_unknown_crew_is_unknown(compliance_db_app):
    with compliance_db_app.app_context():
        _create_crew_tables()
        result = compliance.check(CREW_ID + 1, START, END)

    _assert_result(result, "unknown")


def test_check_with_history_loader_exception_is_unknown(app, monkeypatch):
    def boom(_crew_id):
        raise RuntimeError("Synthetic duty history failure")

    monkeypatch.setattr("app.crew.api.duty_history", boom)

    with app.app_context():
        result = compliance.check(CREW_ID, START, END)

    _assert_result(result, "unknown")
    assert result.details == "The compliance check could not run; try again later."
