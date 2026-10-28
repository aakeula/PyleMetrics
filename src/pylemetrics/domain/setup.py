"""Setup validation only. No measurement interpretation or timing."""
from datetime import datetime
from math import isfinite

KINDS = ("project", "pile", "test", "equipment", "calibration", "gauges", "protocol", "execution")

def number(value, label, positive=False):
    if isinstance(value, bool):
        raise ValueError(f"{label} must be numeric")
    try:
        result = float(value)
    except (ValueError, TypeError):
        raise ValueError(f"{label} must be numeric") from None
    if not isfinite(result) or (positive and result <= 0):
        raise ValueError(f"{label} must be finite" + (" and positive" if positive else ""))
    return result

def aware_timestamp(text):
    value = datetime.fromisoformat(text)
    if value.utcoffset() is None:
        raise ValueError("Acquired time must include a UTC offset")
    return value

def validate(kind, data):
    if kind not in KINDS:
        raise ValueError("Unknown setup record type")
    if not str(data.get("name", "")).strip():
        raise ValueError("Name / identifier is required")
    if kind == "protocol":
        from pylemetrics.domain.protocol import validate_protocol
        validate_protocol(data)
    if kind == "execution":
        if not data.get("events") or not data.get("protocol_id") or not data.get("protocol_version"):
            raise ValueError("Execution requires frozen protocol lineage and immutable events")
    if kind == "project" and not data.get("timezone"):
        raise ValueError("Project timezone is required")
    if kind == "pile":
        number(data.get("diameter_mm"), "Diameter (mm)", True)
        number(data.get("length_m"), "Length (m)", True)
    if kind == "equipment" and data.get("capacity_kn") not in (None, ""):
        number(data["capacity_kn"], "Equipment capacity (kN)", True)
    if kind == "test":
        swl = number(data.get("swl_kn"), "SWL (kN)", True)
        maximum = number(data.get("planned_max_kn"), "Planned maximum (kN)", True)
        if maximum < swl:
            raise ValueError("Planned maximum must be at least SWL")
        if data.get("actual_load_kn") is not None or data.get("interpreted_failure_kn") is not None:
            raise ValueError("Actual load and interpreted failure load are unavailable during setup")
    if kind == "calibration":
        direction = data.get("direction")
        if direction not in ("pressure_to_load", "load_to_pressure"):
            raise ValueError("Select calibration direction")
        pressure = data.get("pressure_unit")
        if pressure not in ("bar", "MPa", "kPa"):
            raise ValueError("Select explicit pressure units")
        expected = (pressure, "kN") if direction == "pressure_to_load" else ("kN", pressure)
        if (data.get("input_unit"), data.get("output_unit")) != expected:
            raise ValueError("Calibration units do not match its direction")
        number(data.get("coefficient"), "Calibration coefficient", True)
        number(data.get("offset"), "Calibration offset")
        low = number(data.get("range_min"), "Calibration range minimum")
        high = number(data.get("range_max"), "Calibration range maximum")
        if high <= low:
            raise ValueError("Calibration range maximum must exceed minimum")
    if kind == "gauges":
        channels = data.get("channels", [])
        if not 1 <= len(channels) <= 16:
            raise ValueError("Gauge count must be between 1 and 16")
        names = [str(channel.get("name", "")).strip() for channel in channels]
        if not all(names) or len(names) != len(set(names)):
            raise ValueError("Gauge names must be nonempty and unique")
        if data.get("convention") not in ("absolute", "zero_referenced"):
            raise ValueError("Select the gauge reading convention")
        if data.get("positive_direction") not in ("down", "up"):
            raise ValueError("Select positive gauge direction")
        for channel in channels:
            number(channel.get("resolution_mm"), "Gauge resolution (mm)", True)
            if channel.get("baseline_mm") is not None:
                number(channel["baseline_mm"], "Baseline (mm)")
