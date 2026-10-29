"""Physical event reducer and anchored timing. Neither drives pumps nor invents readings."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Protocol
from pylemetrics.domain.protocol import finite

@dataclass(frozen=True)
class Stamp:
    utc: datetime
    monotonic: float
    session: str

class Clock(Protocol):
    def stamp(self) -> Stamp: ...

class FakeClock:
    def __init__(self, utc=None, session="synthetic-session"):
        self.utc = utc or datetime(2026,1,1,tzinfo=timezone.utc)
        self.monotonic = 0.0
        self.session = session

    def stamp(self):
        return Stamp(self.utc,self.monotonic,self.session)

    def advance(self, seconds):
        finite(seconds,"Simulated seconds")
        self.utc += timedelta(seconds=seconds)
        self.monotonic += seconds

    def change_wall(self, seconds):
        self.utc += timedelta(seconds=seconds)

@dataclass(frozen=True)
class Event:
    id: str
    kind: str
    cycle: int
    stage: int
    stamp: Stamp
    note: str = ""
    slot: int | None = None
    resolved_offsets: tuple[float, ...] | None = None
    observation: dict | None = None
    physical_stamp: Stamp | None = None

def elapsed(anchor, current):
    if anchor.session != current.session:
        return None, "Restart uncertainty: monotonic clock belongs to another session"
    seconds = current.monotonic-anchor.monotonic
    drift = (current.utc-anchor.utc).total_seconds()-seconds
    if seconds < 0 or abs(drift) > 2:
        return max(0,seconds), "Clock/sleep uncertainty: UTC and monotonic elapsed differ"
    return seconds, ""

class Scheduler:
    def __init__(self, anchor, offsets_seconds):
        self.anchor = anchor
        self.offsets = tuple(offsets_seconds)
        if not self.offsets or self.offsets[0] != 0 or list(self.offsets) != sorted(set(self.offsets)):
            raise ValueError("Reading offsets must start at zero and strictly increase")
        for value in self.offsets: finite(value,"Deadline seconds")

    def view(self, current, completed=(), missed=(), reminders_paused=False):
        seconds, uncertainty = elapsed(self.anchor,current)
        rows=[]
        for index, offset in enumerate(self.offsets):
            remaining = None if seconds is None else offset-seconds
            status = ("recorded" if index in completed else "missed" if index in missed else
                      "uncertain" if seconds is None else "overdue" if remaining < 0 else
                      "due" if remaining == 0 else "pending")
            rows.append(dict(slot=index,due_utc=(self.anchor.utc+timedelta(seconds=offset)).isoformat(),
                             remaining_seconds=remaining,status=status,
                             remind=not reminders_paused and not uncertainty and status in ("due","overdue")))
        return dict(rows=rows,elapsed_seconds=seconds,uncertainty=uncertainty)

class PhysicalState:
    """Replayed immutable events. Caller persists before accepting each transition."""
    def __init__(self, maximum_turnaround=180):
        self.maximum = finite(maximum_turnaround,"Maximum turnaround",1)
        self.state="ready"
        self.cycle=0
        self.stage=0
        self.events=[]
        self.event_ids=set()
        self.peak=None
        self.unloading=None
        self.anchor=None
        self.resolved_offsets=None
        self.completed=set()
        self.missed=set()
        self.reminders_paused=False
        self.turnaround_result=None
        self.resume_state=None

    def validate(self,event):
        if event.kind not in ("target_reached","load_change_begun","peak_observation_complete","unloading_begun",
                              "reading","missed_reading","additional_reading","pause_reminders","resume_reminders",
                              "inter_cycle_rest","begin_cycle","complete","interrupt","abort","reconcile","observation","physical_exception"):
            raise ValueError("Unknown physical event")
        if not event.note.strip(): raise ValueError("Operator event note / attribution is required")
        if event.stamp.utc.utcoffset() is None or not is_valid_stamp(event.stamp):
            raise ValueError("Invalid clock stamp")
        if event.id in self.event_ids: raise ValueError("Duplicate event ID")
        if self.state in ("complete","aborted") and event.kind!="observation": raise ValueError("Execution has ended")
        if self.events:
            previous=self.events[-1].stamp
            if previous.session==event.stamp.session and event.stamp.monotonic < previous.monotonic:
                raise ValueError("Monotonic event order reversed")
            _,uncertainty=elapsed(previous,event.stamp)
            if uncertainty and event.kind not in ("interrupt","reconcile","abort","observation","physical_exception"):
                raise ValueError(uncertainty+"; reconcile explicitly before further events")
        if event.kind=="begin_cycle" and (self.state not in ("ready","inter_cycle_rest") or event.cycle<=self.cycle):
            raise ValueError("Begin a new cycle only from ready or separate inter-cycle rest")
        if event.kind not in ("begin_cycle","abort","interrupt","reconcile") and event.cycle!=self.cycle:
            raise ValueError("Physical events must belong to the active cycle")
        if event.kind=="target_reached" and (self.state not in ("changing_load","unloading") or event.stage<=self.stage):
            raise ValueError("Confirm a new target only after a physical load change")
        if event.kind=="target_reached":
            if event.resolved_offsets is None:raise ValueError("Persist resolved schedule offsets with the target anchor")
            Scheduler(event.stamp,event.resolved_offsets)
        if event.kind=="peak_observation_complete" and (self.state!="holding" or event.stage!=self.stage):
            raise ValueError("Peak completion requires the current holding stage")
        if event.kind=="load_change_begun" and (self.state!="holding" or event.stage!=self.stage):
            raise ValueError("Load change requires the current holding stage")
        if event.kind=="unloading_begun" and (self.state!="turnaround" or event.stage!=self.stage):
            raise ValueError("Record unloading start after peak observation completion")
        if event.kind in ("reading","missed_reading","additional_reading"):
            if self.state!="holding" or event.stage!=self.stage: raise ValueError("Select the current holding stage")
            if event.kind!="additional_reading" and (not isinstance(event.slot,int) or event.slot<0 or event.slot in self.completed|self.missed):
                raise ValueError("Select an unresolved reading slot")
        if event.kind=="inter_cycle_rest" and self.state!="holding": raise ValueError("Rest starts after a holding stage")
        if event.kind=="complete" and self.state!="holding": raise ValueError("Complete from a confirmed holding stage")
        if event.kind=="reconcile" and self.state!="interrupted": raise ValueError("Interrupt before explicit clock reconciliation")

    def accept(self,event):
        self.validate(event)
        kind=event.kind
        if kind=="begin_cycle":
            self.cycle=event.cycle;self.state="changing_load";self.peak=None;self.unloading=None;self.turnaround_result=None
        elif kind=="target_reached":
            if self.peak:
                seconds,uncertainty=elapsed(self.peak.physical_stamp or self.peak.stamp,event.physical_stamp or event.stamp)
                # Reaching the next target is a different physical endpoint from unloading begun.
                self.turnaround_result.update(next_target_reached_seconds=seconds,
                    next_target_reached_at=(event.physical_stamp or event.stamp).utc.isoformat(),next_target_uncertainty=uncertainty)
            self.peak=None;self.unloading=None
            self.stage=event.stage;self.anchor=event.physical_stamp or event.stamp;self.state="holding"
            self.resolved_offsets=tuple(event.resolved_offsets)
            self.completed=set();self.missed=set()
        elif kind=="peak_observation_complete": self.peak=event;self.state="turnaround"
        elif kind=="load_change_begun": self.state="changing_load"
        elif kind=="unloading_begun":
            self.unloading=event;self.state="unloading"
            seconds,uncertainty=elapsed(self.peak.physical_stamp or self.peak.stamp,event.physical_stamp or event.stamp)
            self.turnaround_result=dict(seconds=seconds,uncertainty=uncertainty,
                exceeded=None if uncertainty else seconds>self.maximum,
                peak_completed_at=(self.peak.physical_stamp or self.peak.stamp).utc.isoformat(),unloading_begun_at=(event.physical_stamp or event.stamp).utc.isoformat(),
                classification="procedural deviation only; no geotechnical interpretation")
        elif kind=="reading": self.completed.add(event.slot)
        elif kind=="missed_reading": self.missed.add(event.slot)
        elif kind=="observation":
            if event.observation and event.observation.get("consume_slot"):
                self.completed.add(event.observation["slot"])
        elif kind=="pause_reminders": self.reminders_paused=True
        elif kind=="resume_reminders": self.reminders_paused=False
        elif kind=="inter_cycle_rest": self.state="inter_cycle_rest";self.peak=None;self.unloading=None
        elif kind=="complete": self.state="complete"
        elif kind=="abort": self.state="aborted"
        elif kind=="interrupt":
            if self.state!="interrupted":self.resume_state=self.state
            self.state="interrupted"
        elif kind=="reconcile":
            # Preserve original physical anchors. Uncertain elapsed/deadlines stay labelled.
            self.state=self.resume_state or "ready"
        self.events.append(event)
        self.event_ids.add(event.id)

def is_valid_stamp(stamp):
    return bool(stamp.session) and isfinite_number(stamp.monotonic)

def isfinite_number(value):
    try:
        finite(value,"Monotonic seconds")
        return True
    except ValueError:
        return False
