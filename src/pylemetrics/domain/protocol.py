"""Versioned planning contracts and pure schedule resolution; no physical automation."""
from datetime import datetime, timedelta, timezone
from math import isfinite
from zoneinfo import ZoneInfo

WARNING = "Project workflow - standard conformity not verified"
BRANCHES = ("initial", "loading", "peak", "unloading", "zero_recovery")

def finite(value, label, minimum=0):
    if isinstance(value, bool):
        raise ValueError(label + " must be numeric")
    try:
        result = float(value)
    except (ValueError, TypeError):
        raise ValueError(label + " must be numeric") from None
    if not isfinite(result) or result < minimum:
        raise ValueError(label + " must be finite and >= " + str(minimum))
    return result

def offsets(stage, anchor):
    """Seconds from target reached. Gaps accumulate; checkpoints do not."""
    duration = finite(stage["hold_minutes"], "Hold minutes") * 60
    if duration > 366 * 86400 or len(stage["intervals_minutes"]) > 10000:
        raise ValueError("Planning resource limit: one year per stage and 10000 intervals")
    values = [finite(v, "Reading interval", .000001) * 60 for v in stage["intervals_minutes"]]
    mode = stage["pattern"]
    result = [0.0]
    if mode == "gaps":
        for gap in values:
            result.append(result[-1] + gap)
    elif mode == "checkpoints":
        result += values
        if result != sorted(set(result)):
            raise ValueError("Elapsed checkpoints must be strictly increasing")
    elif mode == "clock_aligned":
        if len(values) != 1 or values[0] not in (60, 300, 600, 900, 1800, 3600):
            raise ValueError("Clock alignment requires one interval: 1, 5, 10, 15, 30 or 60 minutes")
        if not stage.get("pattern_note", "").strip():
            raise ValueError("Document the clock-aligned planning pattern")
        # Boundaries in the selected local clock hour, carried forward in UTC.
        local = anchor
        seconds = local.minute * 60 + local.second + local.microsecond / 1e6
        first = values[0] - seconds % values[0]
        result += [first + i * values[0] for i in range(int(duration // values[0]) + 1)
                   if first + i * values[0] <= duration]
    else:
        raise ValueError("Select gaps, checkpoints or clock_aligned")
    if result[-1] > duration:
        raise ValueError("Reading schedule exceeds the configured hold")
    return result

def validate_protocol(data):
    if data.get("format_version") != 1 or not data.get("name", "").strip():
        raise ValueError("Protocol name and supported format version are required")
    if data.get("status") not in ("draft", "reviewed_plan"):
        raise ValueError("Select draft or reviewed_plan (not standards approval)")
    if not data.get("maximum_hold_confirmed") or not data.get("confirmation_note", "").strip():
        raise ValueError("Explicitly confirm the new-test maximum hold and record its basis")
    finite(data.get("max_turnaround_seconds"), "Maximum turnaround seconds", 1)
    finite(data.get("inter_cycle_rest_minutes"), "Inter-cycle rest minutes")
    ZoneInfo(data["timezone"])
    start = datetime.fromisoformat(data["preview_start"])
    if start.utcoffset() is None:
        raise ValueError("Preview start must include a UTC offset")
    stages = data.get("stages", [])
    if not 1 <= len(stages) <= 200:
        raise ValueError("Provide 1 to 200 stages")
    previous_cycle = 0
    for stage in stages:
        cycle = stage["cycle"]
        if isinstance(cycle, bool) or not isinstance(cycle, int) or cycle < 1 or cycle < previous_cycle:
            raise ValueError("Cycles must be positive integers in sequence")
        previous_cycle = cycle
        if stage["branch"] not in BRANCHES:
            raise ValueError("Select a documented branch")
        finite(stage["target_kn"], "Target load kN")
        offsets(stage, start.astimezone(ZoneInfo(data["timezone"])))
    maximum = max(float(s["hold_minutes"]) for s in stages)
    if float(data.get("confirmed_maximum_minutes", -1)) != maximum:
        raise ValueError("Maximum hold changed; confirm the new maximum explicitly")
    peak_holds=[dict(cycle=s["cycle"],target_kn=s["target_kn"],hold_minutes=s["hold_minutes"])
                for s in stages if s["branch"]=="peak"]
    if data.get("confirmed_peak_holds")!=peak_holds:
        raise ValueError("Maximum-load hold settings changed; explicitly confirm every peak hold")

def resolve(data):
    validate_protocol(data)
    zone = ZoneInfo(data["timezone"])
    start = datetime.fromisoformat(data["preview_start"]).astimezone(timezone.utc)
    cursor = start
    previous = data["stages"][0]["cycle"]
    rows = []
    for index, stage in enumerate(data["stages"]):
        rest = float(data["inter_cycle_rest_minutes"]) * 60 if stage["cycle"] != previous else 0
        cursor += timedelta(seconds=rest)
        slots = offsets(stage, cursor.astimezone(zone))
        if len(rows)+len(slots)>50000:
            raise ValueError("Planning resource limit: 50000 resolved observations")
        for slot, seconds in enumerate(slots):
            due = cursor + timedelta(seconds=seconds)
            rows.append({"stage":index + 1, "slot":slot, "cycle":stage["cycle"], "branch":stage["branch"],
                         "target_kn":float(stage["target_kn"]), "hold_minutes":float(stage["hold_minutes"]),
                         "pattern":stage["pattern"], "entered_intervals":stage["intervals_minutes"],
                         "stage_elapsed_seconds":seconds, "elapsed_seconds":(due-start).total_seconds(),
                         "wall_time":due.astimezone(zone).isoformat(), "due_utc":due.isoformat(),
                         "rest_before_seconds":rest})
        cursor += timedelta(minutes=float(stage["hold_minutes"]))
        previous = stage["cycle"]
    return rows

def starter(profile, swl_kn=200):
    """Public source-derived timing metadata, synthetic load scale. No client originals."""
    swl = finite(swl_kn, "SWL", .000001)
    stages = []
    def add(cycle, branch, percentage, hold, pattern="gaps", intervals=None, note=""):
        stages.append(dict(cycle=cycle, branch=branch, target_kn=swl*percentage/100,
                           hold_minutes=hold, pattern=pattern, intervals_minutes=intervals or [], pattern_note=note))
    if profile == "Arowojobe":
        add(1,"initial",0,10,intervals=[10],note="Initial zero observation period: endpoint plan")
        for cycle, peak in ((1,100),(2,150)):
            for percent in range(25 if cycle==1 else 100,peak+1,25):
                add(cycle,"peak" if percent==peak else "loading",percent,360 if percent==peak else 30,
                    intervals=[5,10,15,30,60,60,60,60,60] if percent==peak else [5,10,15],
                    note="Source-derived peak elapsed checkpoints: 0,5,15,30,60,120,180,240,300,360 min" if percent==peak else "")
            for percent in range(peak-25,0,-25):
                add(cycle,"unloading",percent,10,intervals=[5,5])
            add(cycle,"zero_recovery",0,60,intervals=[5,10,15,30])
        basis = "Source schedule: initial zero 10; loading 30; peaks 360; unloading 10; zero recovery 60 minutes. Rest is separately chosen."
    elif profile in ("CHARVET", "CHARVET five-minute unloading user variant", "Custom"):
        add(1,"initial",0,0,note="Custom zero baseline anchor; duration must be reviewed for the project")
        # Provisional planning values are intentionally unconfirmed; observed spans are not required holds.
        for percent in range(25,151,25):
            add(1,"peak" if percent==150 else "loading",percent,60,"clock_aligned",[10],
                "Clock-aligned 10-minute observations. 60-minute hold is a provisional custom plan, not the observed 59-minute span or an ASTM requirement.")
        for percent in range(125,-1,-25):
            if "five-minute" in profile:
                add(1,"zero_recovery" if percent==0 else "unloading",percent,60 if percent==0 else 10,
                    "gaps",[5,10,15,30] if percent==0 else [5,5],
                    "USER VARIANT: zero recovery elapsed 0,5,15,30,60; separate from source clock alignment" if percent==0 else
                    "USER VARIANT: unloading immediate then elapsed 5,10; 10-minute short hold is editable")
            else:
                add(1,"zero_recovery" if percent==0 else "unloading",percent,60,"clock_aligned",[10],
                    "Historical 10-minute observation spacing; custom hold requires confirmation.")
        basis = "CHARVET observed 59-minute intermediate span and overnight peak are evidence, not required holds. Confirm all custom planning durations."
        if "five-minute" in profile:
            basis += " USER VARIANT: short unloading 10 min with 5/5 gaps; zero recovery 60 min with 5/10/15/30 gaps. These replace the source unloading pattern."
        if profile == "Custom":
            stages = stages[:1]
            basis = "Custom project plan; enter the adopted procedure and timing basis."
    else:
        raise ValueError("Unknown starter profile")
    return dict(format_version=1,name=profile+" plan",profile=profile,status="draft",test_id=None,reference_swl_kn=swl,
                timezone="Africa/Lagos",preview_start="2026-01-01T14:41:00+01:00",stages=stages,
                inter_cycle_rest_minutes=0,max_turnaround_seconds=180,maximum_hold_confirmed=False,
                confirmed_maximum_minutes=None,confirmed_peak_holds=[],confirmation_note="",basis=basis,warning=WARNING)
