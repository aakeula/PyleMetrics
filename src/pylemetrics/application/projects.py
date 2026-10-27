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
    def __call__(self, serialized_snapshot: str) -> bytes: ...

class ProjectService:
    def __init__(self, backend: ProjectBackend, renderer: PdfRenderer):
        self.backend = backend
        self.renderer = renderer
        self.store = None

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
            self.store.close()
            self.store = None

    def recent(self):
        return self.backend.recent()

    def records(self, kind=None):
        return self.require().records(kind)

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
        required_link = {"test":"pile_id", "calibration":"equipment_id", "gauges":"test_id"}.get(kind)
        if required_link and not data.get(required_link):
            raise ValueError("Select the related saved setup record")
        for field, target in {"pile_id":"pile", "test_id":"test", "equipment_id":"equipment"}.items():
            if field in data:
                if not any(row["id"] == data[field] for row in store.records(target)):
                    raise ValueError(f"Select a saved {target} record")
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

    def attachments(self):
        return self.require().attachments()

    def attach(self, path, author):
        if not author.strip():
            raise ValueError("Attachment author is required")
        return self.require().attach(path, author.strip())

    def reports(self):
        return self.require().reports()

    def generate_report(self, activity_id, issue=False):
        store = self.require()
        activity = next((a for a in store.activities() if a["id"] == activity_id), None)
        if activity is None:
            raise ValueError("Select a persisted activity")
        contract = SetupReportSnapshot(**store.report_identity(activity_id),
            status="issued" if issue else "draft", activity_json=json.dumps(activity,sort_keys=True,allow_nan=False))
        snapshot = asdict(contract)
        snapshot["activity"] = json.loads(snapshot.pop("activity_json"))
        # Renderer receives an immutable serialized snapshot, never a live DB handle.
        text = json.dumps(snapshot, sort_keys=True, allow_nan=False)
        return store.add_report(activity_id, text, self.renderer(text), snapshot["status"])

    def report_path(self, report_id):
        return str(self.require().report_path(report_id))

    def save_report_as(self, report_id, destination):
        self.require().export_report(report_id, destination)

    def backup(self, destination):
        self.require().backup(destination)

    def restore(self, archive, destination):
        return self.backend.restore(archive, destination)
