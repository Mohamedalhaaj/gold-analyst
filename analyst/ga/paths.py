"""Record paths, modes and the owner/frozen config files (register R-AN-2, R-AN-5, R-AN-6, R-AN-7). FROZEN.

In canary mode every session- and script-created record goes under `analyst/canary/` with the same sub-path; in live
mode under `analyst/`.
"""
import datetime as dt

MODE_PATH = "analyst/MODE.json"
PARAMS_PATH = "analyst/PARAMS.json"
PINS_PATH = "analyst/PINS.json"
STATE_PATH = "analyst/STATE.json"
START_PATH = "analyst/START.json"
MANIFEST_PATH = "analyst/FROZEN_ANALYST.sha256"
ROUTINE_PROMPT_PATH = "analyst/ROUTINE_PROMPT.md"
EXAM_PROMPT_PATH = "analyst/exam/ROUTINE_PROMPT.md"
SCHEMA_PATH = "analyst/schema/plan.schema.json"
PROMPTS = {"system": "analyst/prompts/system.md", "lesson": "analyst/prompts/lesson.md",
           "revision": "analyst/prompts/revision.md"}
CANARY_SETTLED_FIXTURE = "analyst/tests/fixtures/canary_settled.json"
LEDGER_PATH = "analyst/ledger.csv"
MODES = ("canary", "live", "off")


def prefix(mode):
    if mode == "live":
        return "analyst/"
    if mode == "canary":
        return "analyst/canary/"
    raise ValueError(f"no record prefix for mode {mode!r}")


def attempt_path(mode, draw_id, n):
    return f"{prefix(mode)}attempts/{draw_id}_{n}.json"


def call_path(mode, call_id):
    return f"{prefix(mode)}calls/{call_id}.json"


def lesson_path(mode, call_id):
    return f"{prefix(mode)}lessons/{call_id}.json"


def playbook_path(mode, k):
    if k == 0:
        return "analyst/playbooks/v0.md"
    return f"{prefix(mode)}playbooks/v{k}.md"


def terminal_path(mode, call_id):
    return f"{prefix(mode)}terminal/{call_id}.json"


def witness_path(mode, seq):
    return f"{prefix(mode)}witness/{seq:06d}.json"


def revision_record_path(mode, iso_week):
    return f"{prefix(mode)}revisions/{iso_week}.json"


def settled_path(call_id, mode="live"):
    """`analyst/settled/<call_id>.json`; a canary settled record (§16.18 A15, R-AN-95) is under analyst/canary/."""
    return f"{prefix(mode)}settled/{call_id}.json"


def twin_path(call_id, mode="live"):
    return f"{prefix(mode)}twins/{call_id}.json"


def state_event_path(seq):
    return f"analyst/state/{seq:06d}.json"


def read_mode(view):
    m = view.read_json(MODE_PATH) or {"mode": "off"}
    if m.get("mode") not in MODES:
        raise ValueError(f"MODE.json mode {m.get('mode')!r}")
    return m


def mode_period(mode_doc, mode=None):
    """(first_day, last_day or None) of the expected windows of `mode` (default: the current mode; for `off`, the
    live period when live_from is set, else the canary period)."""
    mode = mode or mode_doc["mode"]
    if mode == "off":
        mode = "live" if mode_doc.get("live_from") else "canary"
    if mode == "canary":
        a, b = mode_doc.get("canary_from"), mode_doc.get("canary_to")
    else:
        a, b = mode_doc.get("live_from"), None
    if not a:
        return mode, None, None
    return mode, dt.date.fromisoformat(a), (dt.date.fromisoformat(b) if b else None)


def a14_from(mode_doc):
    """MODE.json `a14_from` as a date, or None (§16.18 A14, R-AN-5): the first model day with W1b, W2b and trigger
    windows."""
    v = (mode_doc or {}).get("a14_from")
    return dt.date.fromisoformat(v) if v else None


def a14_applies(mode_doc, day):
    a = a14_from(mode_doc)
    return a is not None and day >= a


def a15_from(mode_doc):
    """MODE.json `a15_from` as a date, or None (§16.18 A15, R-AN-5): the first model day with reviews, managed exits,
    overlap weights and canary settlement and learning (R-AN-92 to R-AN-95). Its validity (a14_from set, a15_from >=
    a14_from, the build and the watcher on inbox main the evening before) is the judge's A15 `a15_from` check; the
    code applies the value as written, as it does a14_from."""
    v = (mode_doc or {}).get("a15_from")
    return dt.date.fromisoformat(v) if v else None


def a15_applies(mode_doc, day):
    a = a15_from(mode_doc)
    return a is not None and day >= a


def a16_from(mode_doc):
    """MODE.json `a16_from` as a date, or None (§16.18 A16, R-AN-5): the first model day whose day cap (R-AN-89
    step 2, the closer's `skipped:day_cap`, the watcher's fire guard) is 10 instead of 6. Its validity (a15_from set,
    a16_from >= a15_from, the build and the watcher on inbox main the evening before) is the judge's A16 `a16_from`
    check; the code applies the value as written, as it does a15_from."""
    v = (mode_doc or {}).get("a16_from")
    return dt.date.fromisoformat(v) if v else None


def a16_applies(mode_doc, day):
    a = a16_from(mode_doc)
    return a is not None and day >= a


def a17_from(mode_doc):
    """MODE.json `a17_from` as a date, or None (§16.18 A17, R-AN-5): the first model day with time windows."""
    v = (mode_doc or {}).get("a17_from")
    return dt.date.fromisoformat(v) if v else None


def a17_applies(mode_doc, day):
    a = a17_from(mode_doc)
    return a is not None and day >= a


def a20_from(mode_doc):
    """MODE.json `a20_from` as a date, or None (§16.18 A20, R-AN-5): the first model day of amendment A20. Its
    validity (a17_from set, a20_from >= a17_from, the build and the watcher on inbox main the evening before) is the
    judge's A20 `a20_from` check; the code applies the value as written, as it does a17_from."""
    v = (mode_doc or {}).get("a20_from")
    return dt.date.fromisoformat(v) if v else None


def a20_applies(mode_doc, day):
    a = a20_from(mode_doc)
    return a is not None and day >= a


def day_cap(mode_doc, day):
    """R-AN-89 step 2's cap for model day `day`: 16 from a20_from on (§16.18 A20), 10 from a16_from on (§16.18 A16),
    else 6."""
    from . import wake
    if a20_applies(mode_doc, day):
        return wake.DAY_CAP_A20
    return wake.DAY_CAP_A16 if a16_applies(mode_doc, day) else wake.DAY_CAP


def read_params(view):
    return view.read_json(PARAMS_PATH)


def read_pins(view):
    return view.read_json(PINS_PATH)
