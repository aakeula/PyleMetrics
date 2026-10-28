"""Planning DTOs and a persist-before-transition physical execution service."""
from dataclasses import asdict
from copy import deepcopy
from datetime import datetime
from uuid import uuid4
from pylemetrics.domain.protocol import starter, resolve, validate_protocol
from pylemetrics.domain.timing import PhysicalState, Event, Stamp, Scheduler

def profile(name,swl=200): return starter(name,swl)
def preview(data): return resolve(data)

class Execution:
    def __init__(self, clock, persist, configuration, protocol_id, protocol_version, events=()):
        validate_protocol(configuration)
        import copy
        self.configuration=copy.deepcopy(configuration)
        self.protocol_id=protocol_id;self.protocol_version=protocol_version
        self.clock=clock;self.persist=persist
        self.state=PhysicalState(configuration["max_turnaround_seconds"])
        for item in events:
            stamp=item["stamp"]
            item=dict(item)
            if item.get("resolved_offsets") is not None:item["resolved_offsets"]=tuple(item["resolved_offsets"])
            if item.get("physical_stamp"):
                physical=item["physical_stamp"]
                item["physical_stamp"]=Stamp(datetime.fromisoformat(physical["utc"]),physical["monotonic"],physical["session"])
            event=Event(**dict(item,stamp=Stamp(datetime.fromisoformat(stamp["utc"]),stamp["monotonic"],stamp["session"])))
            self.state.accept(event)

    def record(self,kind,cycle,stage,note,slot=None,event_id=None,observation=None,physical_stamp=None):
        if not isinstance(stage,int) or isinstance(stage,bool) or not 1<=stage<=len(self.configuration["stages"]):
            raise ValueError("Select a stage in the frozen protocol")
        selected=self.configuration["stages"][stage-1]
        if cycle!=selected["cycle"]: raise ValueError("Stage belongs to a different cycle")
        if kind=="begin_cycle" and stage!=self.state.stage+1:
            raise ValueError("Begin the next configured cycle at its first stage")
        if kind not in ("begin_cycle","target_reached") and stage!=max(self.state.stage,1):
            raise ValueError("Physical event must reference the current stage")
        if kind=="peak_observation_complete" and selected["branch"]!="peak":
            raise ValueError("Peak completion requires a configured peak stage")
        if kind=="load_change_begun" and selected["branch"]=="peak":
            raise ValueError("Confirm peak observation completion and physical unloading separately")
        if kind=="inter_cycle_rest" and (selected["branch"]!="zero_recovery" or stage==len(self.configuration["stages"]) or self.configuration["stages"][stage]["cycle"]==cycle):
            raise ValueError("Inter-cycle rest requires the zero recovery before the next cycle")
        if kind=="complete" and stage!=len(self.configuration["stages"]):
            raise ValueError("Protocol has remaining stages")
        stamp=self.clock.stamp()
        resolved=None
        if kind=="target_reached":
            from pylemetrics.domain.protocol import offsets
            from zoneinfo import ZoneInfo
            resolved=tuple(offsets(selected,(physical_stamp or stamp).utc.astimezone(ZoneInfo(self.configuration["timezone"]))))
        event=Event(event_id or str(uuid4()),kind,cycle,stage,stamp,note,slot,resolved,deepcopy(observation),physical_stamp)
        self.state.validate(event)
        if kind in ("reading","missed_reading"):
            if slot>=len(self.state.resolved_offsets):
                raise ValueError("Reading slot outside the frozen protocol")
        if kind=="target_reached":
            if not 1<=stage<=len(self.configuration["stages"]) or self.configuration["stages"][stage-1]["cycle"]!=cycle:
                raise ValueError("Target not in frozen protocol cycle")
            if stage!=self.state.stage+1: raise ValueError("Confirm the next configured stage in sequence")
        value=asdict(event);value["stamp"]["utc"]=event.stamp.utc.isoformat()
        if physical_stamp:value["physical_stamp"]["utc"]=physical_stamp.utc.isoformat()
        # A rejected or uncertain write never changes state. The injected sink must commit durably.
        self.persist(value)
        self.state.accept(event)
        return value

    def turnaround(self):
        from pylemetrics.domain.timing import elapsed
        if self.state.unloading:return dict(self.state.turnaround_result,unloading_begun=True)
        if not self.state.peak:return self.state.turnaround_result
        seconds,uncertainty=elapsed(self.state.peak.physical_stamp or self.state.peak.stamp,self.clock.stamp())
        return dict(seconds=seconds,uncertainty=uncertainty,exceeded=None if uncertainty else seconds>self.state.maximum,
                    unloading_begun=self.state.unloading is not None)

    def schedule(self):
        if self.state.anchor is None: raise ValueError("No confirmed physical target anchor")
        scheduler=Scheduler(self.state.anchor,self.state.resolved_offsets)
        return scheduler.view(self.clock.stamp(),self.state.completed,self.state.missed,self.state.reminders_paused)
