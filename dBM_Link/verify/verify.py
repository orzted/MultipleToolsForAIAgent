#!/usr/bin/env python3
"""Behaviour verification harness for dBM_Link.

Usage: python3 verify.py [package_root]
  package_root defaults to the parent directory of this script's directory.

Checks:
  1. dbm_link.json validates against schemas/dbm_link.schema.json
     (jsonschema when importable; otherwise a minimal required-keys check).
  2. A fresh variable store built from the field list in dbm_link.json
     validates against schemas/dbm_link-vars.schema.json.
  3. The store merge discipline and the fatigue-band derivation behave
     exactly as dbm_link.json specifies. All thresholds are read FROM
     dbm_link.json at runtime; nothing is hardcoded here.
  4. The optional activity analysis capability (activity_analysis) is
     declared consistently: its store block exists, its weekly goal is a
     config parameter, and activity values never enter band derivation.
  5. The optional activity warning capability (activity_warning) is
     declared consistently: its trigger thresholds are config parameters
     with the specified defaults, its deduplication state lives in the
     variable store, its warning wording is deliberately not a fixed
     template, and its firing rule (band gate, total/delta thresholds,
     deduplication) behaves as specified. Its threshold policy
     (threshold_policy) is likewise declared: the fixed / baseline-derived
     modes with their config parameters, the baseline derivation and its
     floors, the insufficient-data fallback, the user override, the
     first-run consultation with provisional operation, and the recorded
     provenance of the effective thresholds. All thresholds are read FROM
     dbm_link.json / config at runtime.
  6. The v1.2.1 second trigger of the activity warning (late_night) is
     declared consistently: the trigger is an OR of the moving and
     late_night branches under the same band gate, the late-night hour is
     a config parameter judged by the local time at the place where the
     user is, the per-branch deduplication (once per night for the
     late-night branch) is recorded in the variable store, and its firing
     rule behaves as specified.

Standard library only (jsonschema is used opportunistically, never required).
"""

import copy
import json
import operator
import os
import sys
import tempfile

OPS = {
    ">=": operator.ge,
    ">": operator.gt,
    "<": operator.lt,
    "<=": operator.le,
    "==": operator.eq,
}

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print(("PASS" if ok else "FAIL") + ": " + name + ((" -- " + detail) if detail else ""))


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# --------------------------------------------------------------------------
# Store construction from the field list in dbm_link.json
# --------------------------------------------------------------------------

def build_default_store(defn):
    fields = defn["variable_store"]["fields"]

    def build(node):
        out = {}
        for key, spec in node.items():
            if isinstance(spec, dict) and "type" in spec:
                out[key] = spec.get("const")  # const value, else None
            elif isinstance(spec, dict):
                out[key] = build(spec)
            else:
                out[key] = None
        return out

    store = build(fields)
    # emotion.note is the fixed string defined in variable_store.emotion_note.
    if store.get("emotion", {}).get("note") is None:
        store["emotion"]["note"] = defn["variable_store"]["emotion_note"]
    return store


def load_or_create_store(path, defn):
    """Read the store; if missing or unreadable, recreate it from the
    fixed schema (all value fields null), per variable_store.write_discipline."""
    try:
        store = load_json(path)
        if not isinstance(store, dict) or store.get("schema") != defn["variable_store"]["schema_id"]:
            raise ValueError("not a valid store")
        return store
    except Exception:
        return build_default_store(defn)


# --------------------------------------------------------------------------
# Band derivation, driven entirely by dbm_link.json's fatigue_bands
# --------------------------------------------------------------------------

def criterion_value(field, vitals):
    if field == "deep_sleep_ratio":
        deep = vitals.get("sleep_deep_minutes")
        hours = vitals.get("sleep_hours_last_night")
        if deep is None or hours is None or hours <= 0:
            return None
        return deep / (hours * 60)
    return vitals.get(field)


def eval_criterion(crit, vitals):
    value = criterion_value(crit["field"], vitals)
    if value is None:
        return None  # null rule: the criterion is not evaluated
    return OPS[crit["op"]](value, crit["value"])


def derive_band(vitals, bands_def):
    for name in bands_def["evaluation_order"]:
        band = bands_def["bands"][name]
        match = band["match"]
        if match == "any":
            if any(eval_criterion(c, vitals) is True for c in band["criteria"]):
                return name
        elif match == "all":
            required = [eval_criterion(c, vitals) for c in band["required_criteria"]]
            conditional = [eval_criterion(c, vitals) for c in band.get("conditional_criteria", [])]
            if all(r is True for r in required) and all(c is not False for c in conditional):
                return name
        elif match == "fallback":
            return name
    return None


# --------------------------------------------------------------------------
# Merge discipline (read-modify-write)
# --------------------------------------------------------------------------

def merge_into_store(store, updates, now_iso, bands_def):
    def rec(dst, src):
        for key, val in src.items():
            if isinstance(val, dict) and isinstance(dst.get(key), dict):
                rec(dst[key], val)
            else:
                dst[key] = copy.deepcopy(val)

    rec(store, updates)
    store["updated_at"] = now_iso
    store["emotion"]["band"] = derive_band(store["vitals"], bands_def)
    return store


def blank_vitals(defn):
    return build_default_store(defn)["vitals"]


def vitals_with(defn, **kw):
    v = blank_vitals(defn)
    v.update(kw)
    return v


# --------------------------------------------------------------------------
# Schema validation
# --------------------------------------------------------------------------

def validate(instance, schema, label):
    try:
        import jsonschema
    except ImportError:
        jsonschema = None
    if jsonschema is not None:
        errors = sorted(jsonschema.Draft202012Validator(schema).iter_errors(instance),
                        key=lambda e: list(e.path))
        check(label + " (jsonschema)", not errors,
              "; ".join(e.message for e in errors[:3]))
    else:
        required = schema.get("required", [])
        missing = [k for k in required if k not in instance]
        check(label + " (minimal fallback check)", not missing,
              "missing keys: " + ", ".join(missing))


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def main():
    if len(sys.argv) > 1:
        root = os.path.abspath(sys.argv[1])
    else:
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    print("package root: " + root)
    defn = load_json(os.path.join(root, "dbm_link.json"))
    defn_schema = load_json(os.path.join(root, "schemas", "dbm_link.schema.json"))
    store_schema = load_json(os.path.join(root, "schemas", "dbm_link-vars.schema.json"))
    config = load_json(os.path.join(root, "config.example.json"))
    check("config.example.json parses", isinstance(config, dict))

    # 1. Definition validates against its schema.
    validate(defn, defn_schema, "dbm_link.json vs schemas/dbm_link.schema.json")

    # 2. A fresh store validates against the store schema.
    fresh = build_default_store(defn)
    check("fresh store schema id", fresh["schema"] == defn["variable_store"]["schema_id"])
    validate(fresh, store_schema, "fresh store vs schemas/dbm_link-vars.schema.json")

    bands = defn["fatigue_bands"]

    # 3. Band derivation cases (thresholds read from dbm_link.json).
    cases = [
        ("band: resting HR 71, sleep 10.77h, BB 85, stress 19 -> fatigued",
         vitals_with(defn, resting_heart_rate=71, sleep_hours_last_night=10.77,
                     body_battery_latest=85, stress_overall=19), "fatigued"),
        ("band: BB 6 alone -> critical",
         vitals_with(defn, body_battery_latest=6), "critical"),
        ("band: resting HR 75 alone -> critical",
         vitals_with(defn, resting_heart_rate=75), "critical"),
        ("band: sleep 4.5h alone -> critical",
         vitals_with(defn, sleep_hours_last_night=4.5), "critical"),
        ("band: sleep 8h, resting HR 65, deep ratio 0.15, BB 80, stress 20 -> good",
         vitals_with(defn, sleep_hours_last_night=8, resting_heart_rate=65,
                     sleep_deep_minutes=72, body_battery_latest=80,
                     stress_overall=20), "good"),
        ("band: sleep 7.5h, resting HR 68, BB 40, stress 30 -> normal",
         vitals_with(defn, sleep_hours_last_night=7.5, resting_heart_rate=68,
                     body_battery_latest=40, stress_overall=30), "normal"),
        ("band: BB 85 alone (all else null) -> normal",
         vitals_with(defn, body_battery_latest=85), "normal"),
        ("band: stress 80 alone -> critical",
         vitals_with(defn, stress_overall=80), "critical"),
    ]
    for name, vitals, expected in cases:
        got = derive_band(vitals, bands)
        check(name, got == expected, "got %r, expected %r" % (got, expected))

    # 4. Merge discipline.
    now1 = "2030-01-01T00:00:00+09:00"
    now2 = "2030-01-01T00:30:00+09:00"
    store = build_default_store(defn)
    merge_into_store(store, {"vitals": {
        "body_battery_latest": 85, "body_battery_charged": 36,
        "body_battery_drained": 3, "stress_overall": 19,
        "source_dates": {"supplementary_fetched_at": now1}}}, now1, bands)
    check("merge: supplementary fields written",
          store["vitals"]["body_battery_latest"] == 85
          and store["vitals"]["stress_overall"] == 19
          and store["vitals"]["source_dates"]["supplementary_fetched_at"] == now1)
    check("merge: updated_at set on write", store["updated_at"] == now1)
    merge_into_store(store, {"vitals": {
        "steps_today": 1234, "resting_heart_rate": 71}}, now2, bands)
    check("merge: partial primary update preserves supplementary fields",
          store["vitals"]["body_battery_latest"] == 85
          and store["vitals"]["steps_today"] == 1234
          and store["vitals"]["resting_heart_rate"] == 71)
    check("merge: untouched fields preserved (token block still null)",
          store["token"]["used_percent"] is None
          and store["vitals"]["latest_heart_rate"] is None)
    check("merge: band recomputed after merge (resting HR 71 -> fatigued)",
          store["emotion"]["band"] == "fatigued",
          "got %r" % store["emotion"]["band"])
    validate(store, store_schema, "merged store vs schemas/dbm_link-vars.schema.json")

    # 5. Missing / corrupt store is recreated from the fixed schema.
    with tempfile.TemporaryDirectory() as td:
        missing = os.path.join(td, "no-such-store.json")
        recreated = load_or_create_store(missing, defn)
        check("missing store recreated from fixed schema",
              recreated["schema"] == defn["variable_store"]["schema_id"]
              and recreated["vitals"]["body_battery_latest"] is None
              and recreated["emotion"]["band"] is None)
        corrupt = os.path.join(td, "corrupt.json")
        with open(corrupt, "w", encoding="utf-8") as f:
            f.write("{ this is not json")
        recreated2 = load_or_create_store(corrupt, defn)
        check("unreadable store recreated from fixed schema",
              recreated2["schema"] == defn["variable_store"]["schema_id"]
              and recreated2["token"]["checked_at"] is None)

    # 6. Optional activity analysis capability (dbm_link.json: activity_analysis).
    act = defn.get("activity_analysis")
    check("activity_analysis section present", isinstance(act, dict))
    if isinstance(act, dict):
        check("activity_analysis is an optional capability",
              act.get("kind") == "optional_capability")
        check("activity_analysis declares non-interference with fatigue_bands",
              "fatigue_bands" in act.get("non_interference", ""))
        check("activity_analysis weekly goal is a config parameter",
              act.get("weekly_intensity_goal", {}).get("config_key")
              == "config." + defn["config_bindings"].get(
                  "activity_weekly_intensity_goal_minutes",
                  "").replace("config.", "")
              and config.get("activity_weekly_intensity_goal_minutes")
              == act["weekly_intensity_goal"]["default_minutes"])
        prio = act.get("source_priority", [])
        check("activity_analysis source_priority has three ordered tiers",
              [t.get("rank") for t in prio] == [1, 2, 3],
              "ranks: %r" % [t.get("rank") for t in prio])
        check("activity_analysis fallback is tier-by-tier and keeps the source",
              "rank order" in act.get("fallback_rule", "")
              and "activity.source" in act.get("fallback_rule", ""))
    prim = defn["data_sources"]["primary"]
    check("primary source declares platform equivalents (iOS / Android)",
          prim.get("platform_equivalents", {}).get("ios") == "Apple Health"
          and prim.get("platform_equivalents", {}).get("android")
          == "Health Connect")
    act_fields = defn["variable_store"]["fields"].get("activity", {})
    check("variable_store.fields defines the activity block",
          "active_minutes_today" in act_fields
          and "intensity_minutes_total_7d" in act_fields
          and "latest_session" in act_fields)
    check("fresh store activity block starts null",
          fresh.get("activity", {}).get("active_minutes_today") is None
          and fresh.get("activity", {}).get("latest_session", {})
          .get("activity_type") is None)
    crit_fields = set()
    for band in bands["bands"].values():
        for crit in band.get("criteria", []) + band.get("required_criteria", []) \
                + band.get("conditional_criteria", []):
            crit_fields.add(crit["field"])
    check("no fatigue-band criterion reads an activity field",
          not (crit_fields & set(act_fields)))
    band_before = store["emotion"]["band"]
    merge_into_store(store, {"activity": {
        "as_of": now2, "source": "supplementary",
        "active_minutes_today": 95, "sedentary_minutes_today": 480,
        "intensity_minutes_total_7d": 120,
        "intensity_weekly_goal_minutes":
            config["activity_weekly_intensity_goal_minutes"],
        "steps_daily_7d": [4000, 5200, 6100, None, 7000, 8300, 6600],
        "latest_session": {"activity_type": "walking",
                           "duration_minutes": 42}}}, now2, bands)
    check("merge: activity fields written",
          store["activity"]["active_minutes_today"] == 95
          and store["activity"]["steps_daily_7d"][4] == 7000
          and store["activity"]["latest_session"]["activity_type"] == "walking")
    check("merge: activity update preserves vitals and leaves the band unchanged",
          store["vitals"]["body_battery_latest"] == 85
          and store["emotion"]["band"] == band_before,
          "band %r before and after" % band_before)
    validate(store, store_schema,
             "store with activity block vs schemas/dbm_link-vars.schema.json")

    # 7. Optional activity warning capability (dbm_link.json: activity_warning).
    warn = defn.get("activity_warning")
    check("activity_warning section present", isinstance(warn, dict))
    if isinstance(warn, dict):
        check("activity_warning is an optional capability",
              warn.get("kind") == "optional_capability")
        trig = warn.get("trigger", {})
        cb = trig.get("condition_bands", {})
        check("activity_warning condition_bands default to fatigued and critical",
              sorted(cb.get("default", [])) == ["critical", "fatigued"],
              "default: %r" % cb.get("default"))
        bindings = defn["config_bindings"]
        check("activity_warning condition_bands is a config parameter",
              cb.get("config_key")
              == "config." + bindings.get(
                  "activity_warning_condition_bands", "").replace("config.", "")
              and sorted(config.get("activity_warning_condition_bands", []))
              == sorted(cb.get("default", [])))
        for key, spec_key, spec_default in (
                ("activity_warning_steps_total_min", "steps_total_min", 3000),
                ("activity_warning_step_delta_min", "step_delta_min", 1500)):
            spec = trig.get(spec_key, {})
            check("activity_warning %s is a config parameter (default %d)"
                  % (spec_key, spec_default),
                  spec.get("config_key")
                  == "config." + bindings.get(key, "").replace("config.", "")
                  and spec.get("default_steps") == spec_default
                  and config.get(key) == spec_default,
                  "config_key %r, default %r, config %r"
                  % (spec.get("config_key"), spec.get("default_steps"),
                     config.get(key)))
        check("activity_warning wording is deliberately not a fixed template",
              "no template" in warn.get("warning", {}).get("wording", ""))
        check("activity_warning declares non-interference with fatigue_bands",
              "fatigue_bands" in warn.get("non_interference", ""))
        warn_fields = defn["variable_store"]["fields"].get("activity_warning", {})
        check("variable_store.fields defines the activity_warning dedup state",
              "last_warned_steps" in warn_fields
              and "last_warned_date" in warn_fields)
        check("fresh store activity_warning state starts null",
              fresh.get("activity_warning", {}).get("last_warned_steps") is None
              and fresh.get("activity_warning", {}).get("last_warned_date") is None)
        check("activity_warning has a store writer for its dedup state",
              "activity_warning.last_warned_steps"
              in defn["variable_store"]["writers"]
              .get("activity_warning", {}).get("writes", []))

        # Firing rule, driven by the configured thresholds.
        bands_on = set(config["activity_warning_condition_bands"])
        total_min = config["activity_warning_steps_total_min"]
        delta_min = config["activity_warning_step_delta_min"]

        def warning_fires(band, steps_total, steps_prev, last_warned_steps):
            if band not in bands_on:
                return False
            base = steps_total >= total_min \
                or (steps_total - steps_prev) >= delta_min
            if not base:
                return False
            if last_warned_steps is not None \
                    and (steps_total - last_warned_steps) < delta_min:
                return False  # deduplication: same accumulation, already warned
            return True

        warn_cases = [
            ("warn: fatigued, total 3500 >= 3000 -> fires",
             ("fatigued", 3500, 3400, None), True),
            ("warn: fatigued, total 2000, delta 1600 >= 1500 -> fires",
             ("fatigued", 2000, 400, None), True),
            ("warn: fatigued, total 2000, delta 500 -> silent",
             ("fatigued", 2000, 1500, None), False),
            ("warn: normal band, total 9000 -> silent",
             ("normal", 9000, 0, None), False),
            ("warn: good band, total 9000 -> silent",
             ("good", 9000, 0, None), False),
            ("warn: critical, total 3200 but only +200 since last warning -> suppressed",
             ("critical", 3200, 3100, 3000), False),
            ("warn: fatigued, total 5000, +2000 since last warning -> fires again",
             ("fatigued", 5000, 4900, 3000), True),
            ("warn: fatigued, total 4600, delta 1600 and +1600 since last warning -> fires",
             ("fatigued", 4600, 3000, 3000), True),
        ]
        for name, args, expected in warn_cases:
            got = warning_fires(*args)
            check(name, got == expected, "got %r, expected %r" % (got, expected))
        merge_into_store(store, {"activity_warning": {
            "last_warned_steps": 3000,
            "last_warned_date": "2030-01-01"}}, now2, bands)
        check("merge: activity_warning dedup state written, band unchanged",
              store["activity_warning"]["last_warned_steps"] == 3000
              and store["activity_warning"]["last_warned_date"] == "2030-01-01"
              and store["emotion"]["band"] == band_before)
        validate(store, store_schema,
                 "store with activity_warning state vs schemas/dbm_link-vars.schema.json")

        # Second trigger: late night (dbm_link.json: activity_warning.trigger,
        # v1.2.1). The trigger is an OR of the moving and late_night branches
        # under the same band gate.
        check("activity_warning trigger is an OR of moving / late_night branches",
              trig.get("branch_match") == "any"
              and "moving" in trig.get("branches", {})
              and "late_night" in trig.get("branches", {}))
        ln = trig.get("late_night_hour", {})
        check("activity_warning late_night_hour is a config parameter (default 23)",
              ln.get("config_key")
              == "config." + bindings.get(
                  "activity_warning_late_night_hour", "").replace("config.", "")
              and ln.get("default_hour") == 23
              and config.get("activity_warning_late_night_hour") == 23,
              "config_key %r, default %r, config %r"
              % (ln.get("config_key"), ln.get("default_hour"),
                 config.get("activity_warning_late_night_hour")))
        check("activity_warning late_night is judged by the local time at the user's location",
              "local time" in trig.get("branches", {}).get("late_night", "")
              and "local" in ln.get("meaning", "")
              and "UTC" in ln.get("meaning", ""))
        check("variable_store.fields defines the activity_warning branch state",
              "last_warned_branch" in warn_fields
              and "last_warned_at" in warn_fields)
        check("fresh store activity_warning branch state starts null",
              fresh.get("activity_warning", {}).get("last_warned_branch") is None
              and fresh.get("activity_warning", {}).get("last_warned_at") is None)
        check("activity_warning writer records the branch and the time",
              "activity_warning.last_warned_branch"
              in defn["variable_store"]["writers"]
              .get("activity_warning", {}).get("writes", [])
              and "activity_warning.last_warned_at"
              in defn["variable_store"]["writers"]
              .get("activity_warning", {}).get("writes", []))

        # Late-night firing rule, driven by the configured late-night hour.
        late_hour = config["activity_warning_late_night_hour"]

        def night_hour(local_hour):
            # Hours after midnight are the continuation of the same night.
            return local_hour if local_hour >= 12 else local_hour + 24

        def warning_fires_v2(band, steps_total, steps_prev, last_warned_steps,
                             local_hour=None, awake=False,
                             last_branch=None, same_night=False):
            if band not in bands_on:
                return False
            moving = steps_total >= total_min \
                or (steps_total - steps_prev) >= delta_min
            if moving and last_warned_steps is not None \
                    and (steps_total - last_warned_steps) < delta_min:
                moving = False  # step deduplication
            late = awake and local_hour is not None \
                and night_hour(local_hour) >= late_hour \
                and not (last_branch == "late_night" and same_night)
            return moving or late

        late_cases = [
            ("late: fatigued, few steps, 23:00 local and awake -> fires",
             ("fatigued", 300, 250, None),
             {"local_hour": 23, "awake": True}, True),
            ("late: fatigued, few steps, 22:00 local and awake -> silent",
             ("fatigued", 300, 250, None),
             {"local_hour": 22, "awake": True}, False),
            ("late: fatigued, few steps, 23:00 local but not awake -> silent",
             ("fatigued", 300, 250, None),
             {"local_hour": 23, "awake": False}, False),
            ("late: normal band, 23:00 local and awake -> silent",
             ("normal", 300, 250, None),
             {"local_hour": 23, "awake": True}, False),
            ("late: critical, 01:00 local (same night) and awake -> fires",
             ("critical", 300, 250, None),
             {"local_hour": 1, "awake": True}, True),
            ("late: fatigued, 23:00, already warned this night -> suppressed",
             ("fatigued", 300, 250, None),
             {"local_hour": 23, "awake": True,
              "last_branch": "late_night", "same_night": True}, False),
            ("late: fatigued, 23:00, warned on a previous night -> fires",
             ("fatigued", 300, 250, None),
             {"local_hour": 23, "awake": True,
              "last_branch": "late_night", "same_night": False}, True),
            ("late: fatigued, step warning suppressed but late night -> fires",
             ("fatigued", 3200, 3100, 3000),
             {"local_hour": 23, "awake": True}, True),
        ]
        for name, args, kwargs, expected in late_cases:
            got = warning_fires_v2(*args, **kwargs)
            check(name, got == expected, "got %r, expected %r" % (got, expected))
        merge_into_store(store, {"activity_warning": {
            "last_warned_branch": "late_night",
            "last_warned_at": "2030-01-01T23:30:00+09:00"}}, now2, bands)
        check("merge: activity_warning branch state written, band unchanged",
              store["activity_warning"]["last_warned_branch"] == "late_night"
              and store["activity_warning"]["last_warned_at"]
              == "2030-01-01T23:30:00+09:00"
              and store["emotion"]["band"] == band_before)
        validate(store, store_schema,
                 "store with activity_warning branch state vs schemas/dbm_link-vars.schema.json")

        # Threshold policy: modes, baseline derivation, user override,
        # first-run consultation (dbm_link.json: activity_warning.threshold_policy).
        tp = warn.get("threshold_policy", {})
        check("activity_warning threshold_policy present", isinstance(tp, dict) and bool(tp))
        mode_spec = tp.get("mode", {})
        check("activity_warning threshold mode is a config parameter (default fixed)",
              mode_spec.get("config_key")
              == "config." + bindings.get(
                  "activity_warning_threshold_mode", "").replace("config.", "")
              and mode_spec.get("default") == "fixed"
              and config.get("activity_warning_threshold_mode") == "fixed",
              "config_key %r, default %r, config %r"
              % (mode_spec.get("config_key"), mode_spec.get("default"),
                 config.get("activity_warning_threshold_mode")))
        base = tp.get("modes", {}).get("baseline_derived", {})
        for key, spec_key, spec_default in (
                ("activity_warning_baseline_window_days", "window_days", 28),
                ("activity_warning_baseline_min_days", "min_days", 7)):
            spec = base.get(spec_key, {})
            check("activity_warning baseline %s is a config parameter (default %d)"
                  % (spec_key, spec_default),
                  spec.get("config_key")
                  == "config." + bindings.get(key, "").replace("config.", "")
                  and spec.get("default_days") == spec_default
                  and config.get(key) == spec_default,
                  "config_key %r, default %r, config %r"
                  % (spec.get("config_key"), spec.get("default_days"),
                     config.get(key)))
        factors = base.get("factors", {})
        for key, spec_key, spec_default in (
                ("activity_warning_baseline_total_factor", "total_factor", 0.5),
                ("activity_warning_baseline_delta_factor", "delta_factor", 0.25)):
            spec = factors.get(spec_key, {})
            check("activity_warning baseline %s is a config parameter (default %s)"
                  % (spec_key, spec_default),
                  spec.get("config_key")
                  == "config." + bindings.get(key, "").replace("config.", "")
                  and spec.get("default") == spec_default
                  and config.get(key) == spec_default,
                  "config_key %r, default %r, config %r"
                  % (spec.get("config_key"), spec.get("default"),
                     config.get(key)))
        check("activity_warning baseline derivation consumes the mean of daily steps",
              "mean" in base.get("statistic", "")
              and "total_factor" in base.get("derivation", "")
              and "primary" in base.get("inputs", ""))
        floors = base.get("floors", {})
        check("activity_warning baseline derivation has floors (1000 / 500)",
              floors.get("steps_total_min") == 1000
              and floors.get("step_delta_min") == 500,
              "floors: %r" % floors)
        check("activity_warning baseline falls back to fixed values on insufficient data",
              "fewer than min_days" in base.get("insufficient_data", "")
              and "fixed" in base.get("insufficient_data", ""))
        check("activity_warning user override takes precedence at any time",
              "at any time" in tp.get("user_override", "")
              and "takes precedence" in tp.get("user_override", ""))
        consult = tp.get("first_run_consultation", {})
        check("activity_warning first-run consultation asks the user once",
              "asks the user" in consult.get("procedure", "")
              and "once" in consult.get("procedure", ""))
        check("activity_warning provisional operation uses the fixed defaults until consulted",
              "3000" in consult.get("provisional_operation", "")
              and "1500" in consult.get("provisional_operation", "")
              and "provisional" in consult.get("provisional_operation", ""))
        check("activity_warning provenance names the four threshold sources",
              sorted(tp.get("provenance", {}).get("source_values", {}).keys())
              == ["baseline_derived", "fixed_config",
                  "provisional_default", "user_instruction"],
              "sources: %r" % sorted(
                  tp.get("provenance", {}).get("source_values", {}).keys()))
        check("variable_store.fields defines the effective thresholds and their source",
              "effective_steps_total_min" in warn_fields
              and "effective_step_delta_min" in warn_fields
              and "thresholds_source" in warn_fields)
        check("fresh store activity_warning thresholds start null",
              fresh.get("activity_warning", {}).get("effective_steps_total_min") is None
              and fresh.get("activity_warning", {}).get("effective_step_delta_min") is None
              and fresh.get("activity_warning", {}).get("thresholds_source") is None)
        check("activity_warning has a store writer for its threshold state",
              "activity_warning.effective_steps_total_min"
              in defn["variable_store"]["writers"]
              .get("activity_warning_thresholds", {}).get("writes", []))

        # Threshold resolution, driven by the configured policy values.
        win_min_days = config["activity_warning_baseline_min_days"]
        tot_factor = config["activity_warning_baseline_total_factor"]
        dlt_factor = config["activity_warning_baseline_delta_factor"]
        floor_total = floors.get("steps_total_min", 1000)
        floor_delta = floors.get("step_delta_min", 500)

        def round100(x):
            return int(x / 100 + 0.5) * 100

        def resolve_thresholds(mode, daily_steps, user_total=None,
                               user_delta=None):
            if user_total is not None or user_delta is not None:
                return (user_total if user_total is not None else total_min,
                        user_delta if user_delta is not None else delta_min,
                        "user_instruction")
            if mode == "baseline_derived" and len(daily_steps) >= win_min_days:
                mean = sum(daily_steps) / len(daily_steps)
                return (max(floor_total, round100(mean * tot_factor)),
                        max(floor_delta, round100(mean * dlt_factor)),
                        "baseline_derived")
            return (total_min, delta_min, "fixed_config")

        threshold_cases = [
            ("thresholds: baseline mean 6000 -> derived 3000 / 1500",
             ("baseline_derived", [6000] * 28), {}, (3000, 1500, "baseline_derived")),
            ("thresholds: baseline mean 8000 -> derived 4000 / 2000",
             ("baseline_derived", [8000] * 28), {}, (4000, 2000, "baseline_derived")),
            ("thresholds: baseline mean 1200 -> floors 1000 / 500",
             ("baseline_derived", [1200] * 28), {}, (1000, 500, "baseline_derived")),
            ("thresholds: baseline with too few days -> fixed values",
             ("baseline_derived", [6000] * 3), {}, (3000, 1500, "fixed_config")),
            ("thresholds: fixed mode ignores the baseline",
             ("fixed", [8000] * 28), {}, (3000, 1500, "fixed_config")),
            ("thresholds: user instruction overrides the derivation",
             ("baseline_derived", [8000] * 28), {"user_total": 5000},
             (5000, 1500, "user_instruction")),
        ]
        for name, args, kwargs, expected in threshold_cases:
            got = resolve_thresholds(*args, **kwargs)
            check(name, got == expected, "got %r, expected %r" % (got, expected))
        merge_into_store(store, {"activity_warning": {
            "effective_steps_total_min": 3000,
            "effective_step_delta_min": 1500,
            "thresholds_source": "baseline_derived"}}, now2, bands)
        check("merge: activity_warning effective thresholds written, band unchanged",
              store["activity_warning"]["effective_steps_total_min"] == 3000
              and store["activity_warning"]["effective_step_delta_min"] == 1500
              and store["activity_warning"]["thresholds_source"] == "baseline_derived"
              and store["emotion"]["band"] == band_before)
        validate(store, store_schema,
                 "store with activity_warning thresholds vs schemas/dbm_link-vars.schema.json")

    failed = [r for r in RESULTS if not r[1]]
    print("")
    print("total: %d checks, %d passed, %d failed"
          % (len(RESULTS), len(RESULTS) - len(failed), len(failed)))
    if failed:
        print("RESULT: FAIL")
        return 1
    print("RESULT: ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
