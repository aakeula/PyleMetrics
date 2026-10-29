"""Application workflows. Concrete storage/PDF implementations are injected."""
import json
from dataclasses import asdict
from datetime import datetime, timezone
from typing import Protocol
from zoneinfo import ZoneInfo
from pylemetrics.domain.setup import validate, aware_timestamp
from pylemetrics.domain.reports import SetupReportSnapshot

class ProjectBackend(Protocol):
    def open(self, path): ...
    def create(self, path): ...
    def restore(self, archive, destination): ...
    def recent(self): ...

class PdfRenderer(Protocol):
    def __call__(self, serialized_snapshot: str) -> bytes | dict[str, bytes]: ...

class ProjectService:
    def __init__(self, backend: ProjectBackend, renderer: PdfRenderer, clock=None):
        self.backend = backend
        self.renderer = renderer
        self.store = None
        self.clock = clock
        self.live = None
        self.jobs = None
        self.imports = None
        self.analysis = None
        self.assessments = None

    @property
    def path(self):
        return str(self.store.root) if self.store else None

    def require(self):
        if not self.store:
            raise ValueError("Open a project first")
        return self.store

    def new(self, path, data, author):
        validate("project", data)
        ZoneInfo(data["timezone"])
        if not author.strip():
            raise ValueError("Operator / author is required")
        if self.store:
            raise ValueError("Close the current project before creating another")
        self.store = self.backend.create(path)
        try:
            result = self.save("project", data, author)
        except Exception as error:
            self.close()
            raise OSError(f"Initial setup was not saved. Project directory remains at {path}; reopen it to complete project setup. {error}") from error
        self.backend.remember(path)
        return result

    def open(self, path):
        if self.store:
            raise ValueError("Close the current project first")
        store = self.backend.open(path)
        self.store = store
        self.backend.remember(path)

    def close(self):
        if self.store:
            if self.jobs:
                self.jobs.poll()
                if self.jobs.busy():raise ValueError("Background report/backup is running; capture remains available. Close after completion.")
            if self.live:self.live.close()
            self.store.close()
            self.store = None

    def recent(self):
        return self.backend.recent()

    def records(self, kind=None):
        return self.require().records(kind)

    def record_headers(self,kind=None):return self.require().record_headers(kind)
    def record(self,identity,version=None):return self.require().record(identity,version)

    def save(self, kind, data, author, entity_id=None, expected_version=0,
             reason="", acquired_at=None):
        store = self.require()
        validate(kind, data)
        if not author.strip():
            raise ValueError("Operator / author is required")
        if entity_id and not reason.strip():
            raise ValueError("A correction reason is required for a new revision")
        if any(row["id"] != entity_id and row["data"]["name"].strip().casefold() == data["name"].strip().casefold()
               for row in store.records(kind)):
            raise ValueError("Identifier already exists; select the saved record to create a correction revision")
        if kind == "project":
            ZoneInfo(data["timezone"])
        required_link = {"test":"pile_id", "calibration":"equipment_id", "gauges":"test_id", "protocol":"test_id"}.get(kind)
        if required_link and not data.get(required_link):
            raise ValueError("Select the related saved setup record")
        for field, target in {"pile_id":"pile", "test_id":"test", "equipment_id":"equipment"}.items():
            if field in data:
                if not any(row["id"] == data[field] for row in store.records(target)):
                    raise ValueError(f"Select a saved {target} record")
        if kind == "protocol":
            test = next(r for r in store.records("test") if r["id"] == data["test_id"])
            if float(data["reference_swl_kn"]) != float(test["data"]["swl_kn"]):
                raise ValueError("Starter load scale differs from this test SWL; select the test then reload the starter")
            if max(float(s["target_kn"]) for s in data["stages"]) > float(test["data"]["planned_max_kn"]):
                raise ValueError("A protocol target exceeds the saved planned maximum test load; review setup or targets")
        entered = datetime.now(timezone.utc).isoformat()
        acquired = acquired_at or entered
        if aware_timestamp(acquired) > aware_timestamp(entered):
            raise ValueError("Acquired time cannot be in the future")
        project = store.records("project")
        if kind != "project" and not project:
            raise ValueError("Complete the project setup record first")
        zone = data["timezone"] if kind == "project" else project[0]["data"]["timezone"]
        return store.save(kind, data, author.strip(), entity_id, expected_version,
                          reason, acquired, entered, zone)

    def activities(self):
        return self.require().activities()

    def activity_options(self,limit=None,offset=0):return self.require().activity_headers(limit,offset)
    def activity_count(self):return self.require().activity_count()

    def latest_activity(self,entity_id,version):return self.require().latest_activity(entity_id,version)

    def attachments(self):
        return self.require().attachments()

    def attach(self, path, author):
        if not author.strip():
            raise ValueError("Attachment author is required")
        return self.require().attach(path, author.strip())

    def reports(self):
        return self.require().reports()
    def report_headers(self):return self.require().report_headers()

    def generate_report(self, activity_id, issue=False, template='activity'):
        text=self.prepare_report(activity_id,issue,template)
        return self.publish_report(text,self.renderer(text))

    def prepare_report(self, activity_id, issue=False, template='activity'):
        store = self.require()
        activity = store.activity(activity_id,scoped=True)
        if activity is None:
            raise ValueError("Select a persisted activity")
        contract = SetupReportSnapshot(**store.report_identity(activity_id),
            status="issued" if issue else "draft", activity_json=json.dumps(activity,sort_keys=True,allow_nan=False))
        snapshot = asdict(contract)
        snapshot["activity"] = json.loads(snapshot.pop("activity_json"))
        if activity["kind"] == "protocol":
            from pylemetrics.domain.protocol import resolve, WARNING
            protocol = next(r for r in activity["snapshot"]["records"]
                            if r["id"] == activity["entity_id"])
            snapshot.update(report_type="protocol",protocol=protocol,
                            schedule=resolve(protocol["data"]),warning=WARNING)
        if activity["kind"]=="execution":
            execution=next(r for r in activity["snapshot"]["records"] if r["id"]==activity["entity_id"])
            snapshot.update(report_type="capture",execution=execution,
                warning="Captured observations and arithmetic only. Standard conformity, acceptance and failure interpretation not evaluated.")
        if activity['kind']=='historical_import':
            batch=next(r for r in activity['snapshot']['records'] if r['id']==activity['entity_id'])
            snapshot.update(report_type='historical_import',batch=batch,
                warning='Historical evidence only. No live clock or physical loading events inferred. Conformity and acceptance not evaluated.')
        if activity['kind']=='analysis':
            analysis=next(r for r in activity['snapshot']['records'] if r['id']==activity['entity_id'])
            snapshot.update(report_type='analysis',analysis=analysis,freshness=self.analysis.freshness(analysis['data']),
                warning='Traceable observational analysis only. No acceptance or failure interpretation.')
        if activity['kind']=='criteria':
            criterion=next(r for r in activity['snapshot']['records'] if r['id']==activity['entity_id'])
            snapshot.update(report_type='criteria',criterion=criterion)
        if activity['kind'] in ('assessment','assessment_review'):
            record=next(r for r in activity['snapshot']['records'] if r['id']==activity['entity_id'])
            review=record if activity['kind']=='assessment_review' else None
            if issue and (review is None or review['data']['status']!='issued'):
                raise ValueError('Issue the reviewed assessment in Results & Review, then generate from its issued review activity')
            assessment=review['data']['assessment'] if review else record
            freshness=self.assessments.freshness(assessment['data'])
            current_review=self.assessments.review_status(assessment['id'],assessment['version'])
            if issue and current_review!='issued':
                raise ValueError('Assessment is not currently issued; superseded reviews cannot create a new issued PDF')
            if issue and freshness['stale']:
                raise ValueError('Stale assessment cannot create a new issued PDF; existing issued artifacts remain available for Save As')
            snapshot.update(report_type='assessment',assessment=assessment,review=review,
                            freshness=freshness,current_review_status=current_review)
        if template != 'activity':
            from pylemetrics.application.reporting import freeze_content
            analytical=snapshot.get('assessment',{}).get('data',{}).get('analysis') or snapshot.get('analysis')
            source=analytical or snapshot.get('execution') or snapshot.get('batch')
            if source:
                setup_activity=store.activity(store.latest_activity(source['id'],source['version'] if analytical or source['kind']=='historical_import' else 1),scoped=True)
                snapshot['setup_records']=setup_activity['snapshot']['records']
            snapshot['issue_history']=[{k:r[k] for k in ('id','revision','status','created_at')} for r in store.report_headers() if r['activity_id']==activity_id]
            snapshot['report_template']=template
            snapshot['content']=freeze_content(snapshot,template)
            content=snapshot['content']
            configuration_records=content['records']+((content.get('assessment') or {}).get('data',{}).get('criteria',[]))
            content['setup_history']=store.setup_history({r['id']:r['version'] for r in configuration_records})
        # Renderer receives an immutable serialized snapshot, never a live DB handle.
        text = json.dumps(snapshot, sort_keys=True, allow_nan=False)
        return text

    def publish_report(self,text,data):
        snapshot=json.loads(text)
        return self.require().add_report(snapshot["activity"]["id"],text,data,snapshot["status"],identity=snapshot)

    def begin_report(self,activity_id,issue=False,template='activity'):
        if not self.jobs:return self.generate_report(activity_id,issue,template)
        text=self.prepare_report(activity_id,issue,template)
        return self.jobs.submit(lambda:self.renderer(text),lambda data:self.publish_report(text,data))

    def begin_backup(self,destination):
        if not self.jobs:return self.backup(destination)
        self.require().recover()
        work=self.backend.backup_work(self.path,destination)
        return self.jobs.submit(work)

    def begin_restore(self,archive,destination):
        if not self.jobs:return self.restore(archive,destination)
        return self.jobs.submit(lambda:self.backend.restore(archive,destination))

    def export_protocol_table(self, report_id, destination):
        import csv
        import io
        report = next(r for r in self.reports() if r["id"] == report_id)
        snapshot = json.loads(report["snapshot"])
        if snapshot.get("report_type") != "protocol":
            raise ValueError("Select a protocol report in the register")
        stream = io.StringIO(newline="")
        fields = ("report_id","report_revision","status","protocol_id","protocol_version","profile","configuration_json",
                  "stage","slot","cycle","branch","target_kn","hold_minutes","pattern","entered_intervals",
                  "stage_elapsed_seconds","elapsed_seconds","wall_time","due_utc","rest_before_seconds")
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        protocol=snapshot["protocol"]
        for row in snapshot["schedule"]:
            writer.writerow(dict(row,report_id=report_id,report_revision=snapshot["report_revision"],status=snapshot["status"],
                protocol_id=protocol["id"],protocol_version=protocol["version"],profile=protocol["data"]["profile"],
                configuration_json=json.dumps(protocol["data"],sort_keys=True)))
        self.require().export_bytes(stream.getvalue().encode("utf-8-sig"),destination)

    def execution(self, protocol_id, clock, author, execution_id=None, capture=None,current_record=None):
        """Open a frozen execution with an injected clock and optional capture setup."""
        from pylemetrics.application.protocols import Execution
        clock=clock or self.clock
        if clock is None:raise ValueError("Execution requires an injected clock")
        import copy
        store=self.require()
        current=(current_record or store.record(execution_id)) if execution_id else None
        if execution_id and current is None: raise ValueError("Unknown execution")
        if current:
            # A freshly read immutable revision is owned by this use case. Avoid
            # duplicating every observation again; configuration is frozen by Execution.
            data=current["data"]
            if data["protocol_id"] != protocol_id: raise ValueError("Execution protocol differs")
        else:
            protocol=next(r for r in store.records("protocol") if r["id"]==protocol_id)
            from uuid import uuid4
            data=dict(name="Execution "+str(uuid4()),protocol_id=protocol_id,protocol_version=protocol["version"],
                      configuration=copy.deepcopy(protocol["data"]),events=[])
            if capture:data["configuration"]["capture"]=copy.deepcopy(capture)
        identity = {"id":current["id"] if current else None,"version":current["version"] if current else 0}
        zone=store.records('project')[0]['data']['timezone']
        def persist(event):
            saved=store.append_execution({k:v for k,v in data.items() if k!='events'},event,author,identity['id'],identity['version'],zone)
            identity.update(saved)
        result=Execution(clock,persist,data["configuration"],protocol_id,data["protocol_version"],data["events"])
        result.identity=identity
        return result

    def report_formats(self,report_id):return self.require().report_formats(report_id)

    def report_filename(self,report_id,format='pdf'):
        import re
        record=next(r for r in self.report_headers() if r['id']==report_id)
        parts=record['names']+[record['template'],f"r{record['revision']}",record['created_at'][:10],report_id[:8]]
        return re.sub(r'[^\w.\-]+','_', '-'.join(p for p in parts if p))[:180]+'.'+format

    def report_path(self, report_id, format='pdf'):
        return str(self.require().report_path(report_id,format))

    def save_report_as(self, report_id, destination, format='pdf', overwrite=False):
        self.require().export_report(report_id, destination,format,overwrite)

    def backup(self, destination):
        self.require().backup(destination)

    def restore(self, archive, destination):
        return self.backend.restore(archive, destination)
