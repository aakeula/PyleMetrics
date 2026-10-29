"""Durable attended capture, frozen setup and display DTOs. No Qt or pump control."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from pylemetrics.domain.timing import Stamp, elapsed
from pylemetrics.engineering.measurements import (decimal,convert,calibrated,movement,summary,change,rate,residual_and_recovery,METHOD_VERSION)

def text(value):return None if value is None else str(value)

def duration(seconds):
    if seconds is None:return "Uncertain"
    sign="-" if seconds<0 else ""
    seconds=int(abs(seconds));return f"{sign}{seconds//3600:02}:{seconds//60%60:02}:{seconds%60:02}"

def effective(readings):
    superseded={r.get("supersedes") for r in readings}
    return [r for r in readings if r["id"] not in superseded]

class LiveService:
    def __init__(self,projects,clock,power=None):
        self.projects=projects;self.clock=clock;self.power=power
        self.engine=None;self.author="";self.pending=None;self.last_pulse=None;self.alerted=set()

    def records(self):return self.projects.record_headers("execution")

    def discover(self):
        self.engine=None;self.pending=None;self.alerted=set();self.last_pulse=None
        for record in reversed(self.records()):
            if record['data'].get('ended'):continue
            record=self.projects.record(record['id'])
            from pylemetrics.application.protocols import Execution
            data=record["data"]
            replay=Execution(self.clock,lambda event:None,data["configuration"],data["protocol_id"],data["protocol_version"],data["events"])
            if replay.state.state not in ("complete","aborted"):
                self.pending=record
                return record
        return None

    def start(self,protocol_id,gauge_id,calibration_id,author,allow_reduced=False,policy=""):
        if self.engine and self.engine.state.state in ("complete","aborted"):self.engine=None
        if self.engine or self.discover():raise ValueError("Resume or close the existing active execution first")
        if not author.strip():raise ValueError("Operator is required")
        protocol=next(r for r in self.projects.records("protocol") if r["id"]==protocol_id)
        gauges=next(r for r in self.projects.records("gauges") if r["id"]==gauge_id)
        if gauges["data"]["test_id"]!=protocol["data"]["test_id"]:raise ValueError("Gauge arrangement belongs to another test")
        if allow_reduced and not policy.strip():raise ValueError("Document the reduced-channel policy")
        calibration=next((r for r in self.projects.records("calibration") if r["id"]==calibration_id),None)
        test=next(r for r in self.projects.records("test") if r["id"]==protocol["data"]["test_id"])
        capture=dict(gauges=gauges,calibration=calibration,test=test,allow_reduced=allow_reduced,policy=policy,
                     method_version=METHOD_VERSION)
        engine=self.projects.execution(protocol_id,self.clock,author,capture=capture)
        first=engine.configuration["stages"][0]
        engine.record("begin_cycle",first["cycle"],1,"Operator starts attended execution; no physical target is inferred")
        self.engine=engine;self.author=author.strip();self.last_pulse=self.clock.stamp()
        if self.power:self.power.acquire()
        return engine.identity["id"]

    def resume(self,author,note):
        if not author.strip() or not note.strip():raise ValueError("Operator and recovery acknowledgement are required")
        record=self.pending
        if not record:raise ValueError("No interrupted execution selected")
        engine=self.projects.execution(record["data"]["protocol_id"],self.clock,author,record["id"],current_record=record)
        stage=max(engine.state.stage,1);cycle=engine.configuration["stages"][stage-1]["cycle"]
        if engine.state.stage==0:
            # Before the first target: record restart and continue the existing requested stage.
            stage=1
        if engine.state.state!="interrupted":engine.record("interrupt",cycle,engine.state.stage or 1,note)
        engine.record("reconcile",cycle,engine.state.stage or 1,note+"; original anchors retained; wall elapsed is an estimate")
        self.engine=engine;self.author=author.strip();self.pending=None;self.last_pulse=self.clock.stamp()
        if self.power:self.power.acquire()
        return engine.identity["id"]

    def _reading_cache(self):
        key=(self.engine,len(self.engine.state.events) if self.engine else 0)
        if getattr(self,'_reading_key',None)!=key:
            self._reading_key=key
            self._readings=[e.observation for e in self.engine.state.events if e.kind=='observation'] if self.engine else []
            self._effective=effective(self._readings)
            means=[decimal(r['mean_mm']) for r in self._effective if r['mean_mm'] is not None]
            zero=[r for r in self._effective if self.engine.configuration['stages'][r['stage']-1]['branch']=='zero_recovery' and r['mean_mm'] is not None]
            latest=max(zero,key=lambda r:datetime.fromisoformat(r['acquired_at']),default=None)
            maximum=max(means) if means else None
            result=residual_and_recovery(maximum,latest['mean_mm'] if latest else None)
            self._summary=(text(maximum),text(result['residual']),text(result['recovered']))
        return self._readings

    def readings(self,offset=0,limit=None):
        rows=self._reading_cache()
        return deepcopy(rows[offset:offset+limit if limit is not None else None])

    def reading_count(self):return len(self._reading_cache())

    def select_execution(self,execution_id,author):
        if self.engine and self.engine.state.state not in ("complete","aborted"):raise ValueError("An active execution is already open")
        record=self.projects.record(execution_id)
        if not author.strip():raise ValueError("Operator is required")
        self.engine=self.projects.execution(record["data"]["protocol_id"],self.clock,author,record["id"],current_record=record)
        self.author=author.strip();self.last_pulse=self.clock.stamp()
        if self.engine.state.state not in ("complete","aborted"):
            self.pending=record;self.engine=None
            raise ValueError("Use Resume interrupted execution with a recovery acknowledgement")

    def capture(self,request,token):
        engine=self.require()
        if not isinstance(token,str) or not token.strip():raise ValueError("A stable observation entry ID is required")
        if token in engine.state.event_ids:raise ValueError("This entry was already saved; choose New observation")
        capture=engine.configuration.get("capture")
        if not capture:raise ValueError("Legacy execution has no frozen capture setup; preserve it and configure a new test")
        entered=self.clock.stamp();acquired=datetime.fromisoformat(request["acquired_at"])
        if acquired.utcoffset() is None or acquired>entered.utc:raise ValueError("Acquisition must be aware and not in the future")
        stage=int(request.get("stage") or engine.state.stage or 1)
        if not 1<=stage<=len(engine.configuration["stages"]):raise ValueError("Select a persisted stage")
        raw=request["raw"]
        channels=capture["gauges"]["data"]["channels"]
        if len(raw)!=len(channels):raise ValueError("Channel count differs from frozen setup")
        excluded=request.get("excluded",[])
        if any(not isinstance(i,int) or not 0<=i<len(channels) for i in excluded):raise ValueError("Unknown excluded gauge")
        if excluded and not request.get("exclusion_reason","").strip():raise ValueError("Document gauge exclusions")
        warnings=[];values=[];settings=capture["gauges"]["data"]
        for index,(value,channel) in enumerate(zip(raw,channels)):
            decimal(value)
            values.append(None if index in excluded else movement(value,channel["baseline_mm"],settings["convention"],settings["positive_direction"],request.get("gauge_unit","mm")))
        result=summary(values,capture["allow_reduced"],capture["policy"])
        if any(v is None for v in values) and result["mean"] is not None and not request.get("exclusion_reason","").strip():
            result["mean"]=None;result["spread"]=None
            warnings.append("Reduced-channel arithmetic unavailable until missing/excluded channels have a documented reason")
        if any(v is None for v in values):warnings.append("Missing/excluded gauge or baseline; missing is not zero")
        if result["mean"] is None:warnings.append("Mean unavailable: all active channels or a documented reduced-channel policy required")
        load=convert(request.get("actual_load"),request.get("load_unit","kN"),"kN")
        pressure=decimal(request.get("pressure"));pressure_unit=request.get("pressure_unit","bar")
        convert(pressure,pressure_unit,"bar")
        measured_source="direct measured load" if load is not None else "not measured"
        calibration=capture["calibration"]
        calculated_load=None
        if pressure is not None and calibration:
            output,unit,outside=calibrated(pressure,pressure_unit,calibration["data"])
            calculated_load=convert(output,unit,"kN")
            if outside:warnings.append("Pressure/load outside frozen calibration range - exception retained")
            if load is None:load=calculated_load;measured_source="derived from measured pressure and frozen calibration"
        elif pressure is not None:warnings.append("Pressure retained without a calibration; no load inferred")
        if load is None:warnings.append("Actual load missing; target is not actual load")
        slot=request.get("slot");anchor_event=next((e for e in reversed(engine.state.events) if e.kind=="target_reached" and e.stage==stage),None)
        due=None;late=None
        if slot is not None:
            if not anchor_event or not isinstance(slot,int) or not 0<=slot<len(anchor_event.resolved_offsets):raise ValueError("Select a valid anchored slot or Additional observation")
            anchor=anchor_event.physical_stamp or anchor_event.stamp
            due=anchor.utc+timedelta(seconds=anchor_event.resolved_offsets[slot]);late=(acquired-due).total_seconds()
        supersedes=request.get("supersedes")
        self._reading_cache();current=self._effective
        if any(r["stage"]==stage and datetime.fromisoformat(r["acquired_at"])==acquired for r in current):
            warnings.append("Duplicate acquisition time retained; review whether observations were sequential")
        if supersedes and not any(r["id"]==supersedes for r in current):raise ValueError("Select the current reading version to correct")
        if supersedes and not request.get("notes","").strip():raise ValueError("Correction reason is required")
        if slot is not None and not supersedes and any(r["stage"]==stage and r["slot"]==slot for r in current):
            raise ValueError("Slot already saved; select Additional or correct the saved reading")
        if (entered.utc-acquired).total_seconds()>60 and not request.get("notes","").strip():raise ValueError("Explain delayed acquisition / entry")
        if engine.state.state!="holding":warnings.append("Observation recorded outside holding state: "+engine.state.state)
        if stage!=engine.state.stage:warnings.append("Selected observation stage differs from the active confirmed stage; no physical transition is inferred")
        if late is not None and late>0:warnings.append(f"Late observation by {late:g} seconds; original deadline retained")
        uncertainty=self.view().get("uncertainty","")
        if uncertainty:warnings.append(uncertainty)
        used=result["used"]
        compatible=[r for r in current if r["id"]!=supersedes and r["stage"]==stage and r["used"]==used and r["mean_mm"] is not None and datetime.fromisoformat(r["acquired_at"])<acquired]
        compatible.sort(key=lambda r:datetime.fromisoformat(r["acquired_at"]))
        previous=compatible[-1] if compatible else None
        seconds=(acquired-datetime.fromisoformat(previous["acquired_at"])).total_seconds() if previous else None
        consume=slot is not None and stage==engine.state.stage and engine.state.state=="holding" and not supersedes and slot not in engine.state.missed
        reading=dict(id=token,supersedes=supersedes,method_version=METHOD_VERSION,stage=stage,cycle=engine.configuration["stages"][stage-1]["cycle"],
            acquired_at=acquired.isoformat(),entered_at=entered.utc.isoformat(),author=self.author,
            raw=list(raw),gauge_unit=request.get("gauge_unit","mm"),excluded=excluded,exclusion_reason=request.get("exclusion_reason",""),
            movements_mm=[text(v) for v in values],mean_mm=text(result["mean"]),spread_mm=text(result["spread"]),used=used,denominator=result["denominator"],
            policy=capture["policy"],actual_load_raw=request.get("actual_load"),actual_load_kn=text(load),load_source=measured_source,
            load_unit=request.get("load_unit","kN"),pressure_raw=request.get("pressure"),pressure_unit=pressure_unit,calculated_load_kn=text(calculated_load),
            target_kn=engine.configuration["stages"][stage-1]["target_kn"],slot=slot,due_utc=due.isoformat() if due else None,lateness_seconds=late,
            change_mm=text(change(result["mean"],previous["mean_mm"]) if previous else None),
            rate_mm_per_min=text(rate(result["mean"],previous["mean_mm"],seconds) if previous else None),
            comparison_reading_id=previous["id"] if previous else None,
            stage_increment_mm=text(change(result["mean"],compatible[0]["mean_mm"]) if compatible else None),
            notes=request.get("notes",""),warnings=warnings,consume_slot=consume)
        engine.record("observation",engine.state.cycle,max(engine.state.stage,1),self.author+": "+(reading["notes"] or "Manual observation"),event_id=token,observation=reading)
        return reading

    def require(self):
        if not self.engine:raise ValueError("Start or resume a persisted execution")
        return self.engine

    def begin_entry(self):return dict(token=str(uuid4()),acquired_at=self.clock.stamp().utc.isoformat())

    def start_options(self):
        return {kind:self.projects.records(kind) for kind in ("protocol","gauges","calibration")}

    def slot_options(self,stage):
        if not self.engine:return []
        event=next((e for e in reversed(self.engine.state.events) if e.kind=="target_reached" and e.stage==stage),None)
        return [] if not event else [dict(slot=i,due_utc=((event.physical_stamp or event.stamp).utc+timedelta(seconds=seconds)).isoformat()) for i,seconds in enumerate(event.resolved_offsets)]

    def mark_missed(self,stage,slot,note):
        engine=self.require()
        if stage!=engine.state.stage or slot is None:raise ValueError("Select an unresolved slot of the current holding stage")
        option=next((r for r in self.slot_options(stage) if r["slot"]==slot),None)
        if not option or datetime.fromisoformat(option["due_utc"])>=self.clock.stamp().utc:raise ValueError("A future reading cannot be marked missed")
        if not note.strip():raise ValueError("Document why the observation was missed")
        return engine.record("missed_reading",engine.state.cycle,stage,self.author+": "+note,slot=slot)

    def setup_view(self):
        if not self.engine:return None
        return deepcopy(self.engine.configuration)

    def create_report(self):
        identity=self.require().identity
        activity_id=self.projects.latest_activity(identity["id"],identity["version"])
        return self.projects.begin_report(activity_id)

    def action(self,kind,note,acquired_at=None):
        engine=self.require()
        if not note.strip():raise ValueError("Record an operator note / acknowledgement")
        stage=max(engine.state.stage,1)
        if kind in ("target_reached","begin_cycle"):stage=engine.state.stage+1
        if stage>len(engine.configuration["stages"]):raise ValueError("No next configured stage")
        cycle=engine.configuration["stages"][stage-1]["cycle"]
        physical=None
        if acquired_at and kind not in ("pause_reminders","resume_reminders","interrupt","reconcile","physical_exception"):
            now=self.clock.stamp();actual=datetime.fromisoformat(acquired_at)
            if actual.utcoffset() is None or actual>now.utc:raise ValueError("Physical acquisition time must be aware and not future")
            age=(now.utc-actual).total_seconds()
            physical=Stamp(actual,now.monotonic-age,now.session) if age<=now.monotonic else Stamp(actual,0,"uncertain-acquisition")
        return engine.record(kind,cycle,stage,self.author+": "+note,physical_stamp=physical)

    def pulse(self):
        if not self.engine:return
        now=self.clock.stamp()
        if self.last_pulse:
            seconds,warning=elapsed(self.last_pulse,now)
            if (warning or seconds is None or seconds>15) and self.engine.state.state not in ("interrupted","complete","aborted"):
                self.action("interrupt","Possible clock change/sleep or UI refresh gap; reconcile explicitly")
        self.last_pulse=now
        if self.engine.state.state in ("complete","aborted") and self.power:self.power.release()

    def view(self,prealert_seconds=None):
        if not self.engine:return dict(active=False,banner="Recovery required" if self.pending else "No active test",uncertainty="",alert=None)
        engine=self.engine;now=self.clock.stamp();state=engine.state
        uncertainty="";rows=[];stage_seconds=None;overall=None
        first=next((e for e in state.events if e.kind=="target_reached"),None)
        if first:
            anchor=first.physical_stamp or first.stamp;overall,uncertainty=elapsed(anchor,now)
            if overall is None:overall=(now.utc-anchor.utc).total_seconds()
        if state.anchor:
            schedule=engine.schedule();stage_seconds=schedule["elapsed_seconds"];uncertainty=schedule["uncertainty"] or uncertainty
            if stage_seconds is None:stage_seconds=(now.utc-state.anchor.utc).total_seconds()
            for row in schedule["rows"]:
                row=dict(row)
                if row["remaining_seconds"] is None:
                    row["remaining_seconds"]=(datetime.fromisoformat(row["due_utc"])-now.utc).total_seconds()
                    if row["status"]=="uncertain":row["status"]="overdue (UTC estimate)" if row["remaining_seconds"]<0 else "pending (UTC estimate)"
                rows.append(row)
        if state.state=="interrupted":uncertainty=uncertainty or "Interrupted: operator reconciliation required"
        unresolved=[r for r in rows if r["status"] not in ("recorded","missed")]
        next_due=unresolved[0] if unresolved else None
        active=state.state not in ("complete","aborted")
        alert=None
        if prealert_seconds is not None and next_due and active and state.state=="holding" and not state.reminders_paused and not uncertainty:
            remaining=next_due["remaining_seconds"]
            category="due" if remaining<=0 else "prealert" if 0<remaining<=prealert_seconds else None
            key=(state.stage,next_due["slot"],category)
            if category and key not in self.alerted:self.alerted.add(key);alert=category
        capture=engine.configuration.get("capture",{})
        test=capture.get("test",{}).get("data",{}).get("name",engine.configuration["name"])
        self._reading_cache();maximum,residual,recovered=self._summary
        turnaround=engine.turnaround()
        turnaround_text="Inactive outside peak-to-unloading boundary"
        if turnaround:
            turnaround_text=("Unloading begun" if state.unloading or not state.peak else "Awaiting physical unloading begun")+f" | elapsed {duration(turnaround['seconds'])} / limit {duration(state.maximum)}"
            if turnaround.get("uncertainty"):turnaround_text+=" | "+turnaround["uncertainty"]
            elif turnaround.get("exceeded"):turnaround_text+=" | PROCEDURAL OVERRUN (not geotechnical failure)"
            if "next_target_reached_seconds" in turnaround:turnaround_text+=" | Next target reached after "+duration(turnaround["next_target_reached_seconds"])
        return dict(active=active,banner=f"{test} | {state.state} | Cycle {state.cycle} / Stage {state.stage} | Protocol v{engine.protocol_version}",
            state=state.state,stage=state.stage,stage_elapsed=duration(stage_seconds),overall_elapsed=duration(overall),
            next_due=next_due,countdown=duration(next_due["remaining_seconds"]) if next_due else "No unresolved slot",
            uncertainty=uncertainty,rows=rows,reminders_paused=state.reminders_paused,turnaround=turnaround,turnaround_text=turnaround_text,alert=alert,
            maximum_mm=maximum,residual_mm=residual,recovered_mm=recovered)

    def close(self):
        try:
            if self.engine and self.engine.state.state not in ("complete","aborted","interrupted"):
                self.action("interrupt","Application/project closed; no reminders while closed; recovery required")
        finally:
            if self.power:self.power.release()
        self.engine=None;self.pending=None
