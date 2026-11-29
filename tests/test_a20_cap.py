"""§16.18 A20 (R-AN-89 step 2, R-AN-39 step 2, R-AN-91): from MODE.json a20_from on the day cap is 16 instead of 10, in
R(T) (`run_window.py start`'s `day_cap` gate), in the closer's `skipped:day_cap` and in the watcher's fire guard (the
watcher's own tests cover it). Days before a20_from, and a MODE.json without it, keep A16's 10 (6 before a16_from).
`a20_from` is an operational key of the judge's verdict, as a16_from and a17_from are."""
import datetime as dt
from types import SimpleNamespace

from ga import merge, paths, state, wake

A15 = "2026-11-09"
A16 = "2026-11-16"
A20 = "2026-11-30"
BEFORE, ON = dt.date(2026, 11, 27), dt.date(2026, 11, 30)
UTC = dt.timezone.utc
MODE = {"mode": "canary", "a14_from": "2026-11-02", "a15_from": A15, "a16_from": A16, "a17_from": A16,
        "a20_from": A20}
NO20 = {k: v for k, v in MODE.items() if k != "a20_from"}


def test_the_start_day_of_a20():
    assert paths.a20_from(MODE) == ON
    assert paths.a20_applies(MODE, ON) and not paths.a20_applies(MODE, BEFORE)
    assert paths.a20_from(NO20) is None and not paths.a20_applies(NO20, dt.date(2026, 12, 1))
    assert paths.a20_from(None) is None and not paths.a20_applies(None, ON)


def test_the_cap_of_a_day():
    assert (wake.DAY_CAP, wake.DAY_CAP_A16, wake.DAY_CAP_A20) == (6, 10, 16)
    assert paths.day_cap(MODE, BEFORE) == 10 and paths.day_cap(MODE, ON) == 16
    assert paths.day_cap(MODE, ON + dt.timedelta(days=3)) == 16
    assert paths.day_cap(NO20, ON) == 10
    assert paths.day_cap({"mode": "canary"}, ON) == 6 and paths.day_cap(None, ON) == 6


def test_a20_from_is_an_operational_key():
    assert state.OPERATIONAL_A20 == ("a20_from",)
    assert state.operational("A20|a20_from|analyst/MODE.json|x")
    assert not state.operational("A20|anything_else|analyst/MODE.json|x")


def test_start_gives_the_rule_the_cap_of_its_day(tmp_path, monkeypatch):
    """`run_window.py start` of a trigger window passes its day's cap to R(T): 16 from a20_from on, else 10."""
    from harness import Harness
    from test_a14_session import T1100, UP
    seen = []
    real = wake.rule

    def spy(*a, **k):
        seen.append(a[6] if len(a) > 6 else k.get("cap", wake.DAY_CAP))
        return real(*a, **k)
    monkeypatch.setattr(wake, "rule", spy)
    for a20, cap in (("2026-11-10", 16), ("2026-11-11", 10), (None, 10)):
        h = Harness(tmp_path / f"{a20}", a14_from="2026-11-10", a15_from="2026-11-10", a16_from="2026-11-10",
                    a20_from=a20, m30=UP)
        h.at(2026, 11, 10, 11, 1, 10)
        assert h.run("start") == 0 and h.log[-1] == f"attempt_pushed {T1100} n=1 mode=canary"
        assert seen[-1] == cap, a20


def closer(mode_doc, n_earlier):
    """A Merge whose model day holds `n_earlier` earlier windows, each with an accepted attempt."""
    m = object.__new__(merge.Merge)
    m.mode_doc = mode_doc
    m.view = None
    m.earlier_of_day = lambda mode, w: [SimpleNamespace(call_id=f"x{i}", exit_utc=w.entry_utc) for i in
                                        range(n_earlier)]
    return m


def window(day):
    entry = dt.datetime(day.year, day.month, day.day, 16, 30, tzinfo=UTC)
    return SimpleNamespace(kind="second_look", call_id=f"{day}_W2b", day=day, entry_utc=entry)


def test_the_closer_skips_at_10_before_a20_from_and_at_16_from_it(monkeypatch):
    monkeypatch.setattr(merge.witness, "accepted_attempts", lambda view, mode, cid: [1])
    assert closer(MODE, 10)._skip_status("canary", window(BEFORE)) == ("skipped:day_cap", "10")
    assert closer(MODE, 10)._skip_status("canary", window(ON)) is None
    assert closer(MODE, 15)._skip_status("canary", window(ON)) is None
    assert closer(MODE, 16)._skip_status("canary", window(ON)) == ("skipped:day_cap", "16")
    assert closer(NO20, 10)._skip_status("canary", window(ON)) == ("skipped:day_cap", "10")
