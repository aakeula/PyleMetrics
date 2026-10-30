"""SQLite revisions, OS writer locks and recoverable file publication."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
from datetime import datetime, timezone
from uuid import uuid4
import zipfile
import re
import time

SCHEMA_VERSION = 5
MAX_ARCHIVE_BYTES = 8 * 1024**3

def now():
    return datetime.now(timezone.utc).isoformat()

def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def file_digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def write_backup(files,destination,expected=None):
    """Stream immutable objects/closed DB snapshot; bounded memory and no overwrite."""
    if sum(path.stat().st_size for path in files.values())>MAX_ARCHIVE_BYTES:
        raise ValueError('Backup exceeds 8 GiB expanded limit')
    destination=Path(destination);candidate=destination.with_name(destination.name+'.'+uuid4().hex+'.tmp')
    hashes={}
    try:
        with zipfile.ZipFile(candidate,'x',zipfile.ZIP_DEFLATED) as archive:
            for name,path in files.items():
                hashes[name]=file_digest(path)
                if expected and name in expected and hashes[name]!=expected[name]:raise ValueError('Evidence checksum mismatch')
                archive.write(path,name)
            archive.writestr('backup.json',encode(dict(format='pylemetrics-backup',version=1,created_at=now(),files=hashes)))
        with candidate.open('r+b') as stream:os.fsync(stream.fileno())
        with zipfile.ZipFile(candidate) as written:
            if written.testzip():raise OSError('Backup CRC verification failed')
        if destination.exists():raise ValueError('Backup destination appeared during generation')
        candidate.rename(destination)
    finally:candidate.unlink(missing_ok=True)

def publish_directory(staging, destination):
    """Bounded retry for transient Windows scanner/share locks; never overwrite."""
    for delay in (0, .05, .1, .2, .4):
        if delay:
            time.sleep(delay)
        if destination.exists():
            raise ValueError("Destination already exists; it will not be replaced")
        try:
            staging.rename(destination)
            return
        except PermissionError:
            if delay == .4:
                raise

def cleanup_staging(staging, parent):
    if (staging.resolve().parent == parent.resolve()
            and staging.name.startswith((".pmetrics-create-", ".pmetrics-restore-"))
            and not staging.is_symlink()):
        shutil.rmtree(staging, ignore_errors=True)

def ensure_local(path):
    if str(path).startswith("\\\\"):
        raise ValueError("Use a local disk, not a network share")
    for variable in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer"):
        folder = os.environ.get(variable)
        if folder and path.is_relative_to(Path(folder).resolve()):
            raise ValueError("Choose a local directory outside the configured cloud-sync folder")

def atomic_write(path, data):
    path = Path(path)
    # Extended paths do not require a machine-wide LongPathsEnabled change.
    if os.name=='nt' and len(str(path.absolute()))>=240 and not str(path).startswith('\\\\?\\'):
        path=Path('\\\\?\\'+str(path.absolute()))
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + "." + uuid4().hex + ".tmp")
    try:
        with temp.open("xb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)

class WriterLock:
    def __init__(self, path):
        self.stream = Path(path).open("a+b")
        self.stream.seek(0, 2)
        if self.stream.tell() == 0:
            self.stream.write(b"0")
            self.stream.flush()
        self.stream.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(self.stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.stream.close()
            raise ValueError("Project is already open for writing in another session") from None

    def close(self):
        if self.stream.closed:
            return
        self.stream.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(self.stream.fileno(), msvcrt.LK_UNLCK, 1)
        self.stream.close()

BASE_SCHEMA = """
CREATE TABLE revisions(id TEXT NOT NULL, version INTEGER NOT NULL, kind TEXT NOT NULL,
 data TEXT NOT NULL, author TEXT NOT NULL, reason TEXT NOT NULL, acquired_at TEXT NOT NULL,
 entered_at TEXT NOT NULL, timezone TEXT NOT NULL, PRIMARY KEY(id,version));
CREATE TABLE activities(seq INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT UNIQUE NOT NULL,
 kind TEXT NOT NULL, entity_id TEXT, entity_version INTEGER, author TEXT NOT NULL,
 acquired_at TEXT NOT NULL, entered_at TEXT NOT NULL, timezone TEXT NOT NULL,
 reason TEXT NOT NULL, snapshot TEXT NOT NULL);
CREATE TABLE attachments(id TEXT PRIMARY KEY, name TEXT NOT NULL, sha256 TEXT NOT NULL,
 relative_path TEXT NOT NULL, author TEXT NOT NULL, entered_at TEXT NOT NULL);
CREATE TABLE reports(id TEXT PRIMARY KEY, activity_id TEXT NOT NULL REFERENCES activities(id),
 revision INTEGER NOT NULL, status TEXT NOT NULL, snapshot TEXT NOT NULL,
 relative_path TEXT NOT NULL, sha256 TEXT NOT NULL, created_at TEXT NOT NULL,
 UNIQUE(activity_id,revision));
CREATE TABLE operations(id TEXT PRIMARY KEY, staged_path TEXT NOT NULL, final_path TEXT NOT NULL,
 sha256 TEXT NOT NULL, kind TEXT NOT NULL, payload TEXT NOT NULL);
CREATE TABLE schema_migrations(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL);
"""

ARTIFACT_SCHEMA = """CREATE TABLE report_artifacts(report_id TEXT NOT NULL REFERENCES reports(id),
 format TEXT NOT NULL, relative_path TEXT NOT NULL UNIQUE, sha256 TEXT NOT NULL,
 PRIMARY KEY(report_id,format));"""

EVENT_SCHEMA = """CREATE TABLE IF NOT EXISTS execution_events(
 execution_id TEXT NOT NULL, ordinal INTEGER NOT NULL, data TEXT NOT NULL,
 PRIMARY KEY(execution_id,ordinal));
CREATE INDEX IF NOT EXISTS revision_latest ON revisions(id,version DESC);
CREATE INDEX IF NOT EXISTS activity_entity ON activities(entity_id,entity_version,seq DESC);
CREATE TABLE IF NOT EXISTS current_revisions(id TEXT PRIMARY KEY,version INTEGER NOT NULL,kind TEXT NOT NULL);
"""

CURRENT_TRIGGER = """CREATE TRIGGER IF NOT EXISTS maintain_current_revision AFTER INSERT ON revisions
BEGIN INSERT OR REPLACE INTO current_revisions VALUES(NEW.id,NEW.version,NEW.kind); END"""

REPORT_METADATA = "json_extract(snapshot,'$.report_template','$.report_type','$.content.project.data.name','$.content.pile.data.name','$.content.test.data.name')"

def safe_relative(name):
    if not name or "\\" in name or ":" in name or name.startswith("/"):
        raise ValueError("Unsafe archive/project path")
    parts = name.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError("Unsafe archive/project path")
    if any(part.endswith((" ", ".")) or part.split(".")[0].upper() in
           {"CON", "PRN", "AUX", "NUL", *[f"COM{i}" for i in range(1,10)], *[f"LPT{i}" for i in range(1,10)]} for part in parts):
        raise ValueError("Unsafe Windows file name")
    return name

class ProjectStore:
    def __init__(self, root):
        self.root = Path(root).resolve()
        ensure_local(self.root)
        if self.root.suffix.lower() != ".pmetrics" or not (self.root/"project.sqlite").is_file():
            raise ValueError("Select a managed .pmetrics project directory")
        if str(self.root).startswith("\\\\"):
            raise ValueError("Use a local disk project, not a network share")
        manifest = json.loads((self.root/"manifest.json").read_text(encoding="utf-8"))
        if manifest.get("format") != "pylemetrics" or manifest.get("schema_version", 999) > SCHEMA_VERSION:
            raise ValueError("Unsupported/newer project format; no changes made")
        self.lock = WriterLock(self.root/"writer.lock")
        self.db = None
        try:
            self.db = sqlite3.connect(self.root/"project.sqlite", timeout=5)
            self.db.row_factory = sqlite3.Row
            version = self.db.execute("PRAGMA user_version").fetchone()[0]
            if version > SCHEMA_VERSION or version < 1:
                raise ValueError("Unsupported/newer database schema; no changes made")
            if version < SCHEMA_VERSION:
                self.recover()
                backup = self.root/"backups"/f"pre-migration-{uuid4().hex}.zip"
                backup.parent.mkdir(exist_ok=True)
                self.backup(backup, recover=False)
                self._migrate(version)
                manifest["schema_version"] = SCHEMA_VERSION
                atomic_write(self.root/"manifest.json", encode(manifest).encode())
            self.db.execute("PRAGMA foreign_keys=ON")
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("PRAGMA synchronous=FULL")
            self._report_summary_index()
            self.recover()
            self.verify_files()
        except Exception:
            self.close()
            raise

    @classmethod
    def create(cls, root):
        root = Path(root).resolve()
        ensure_local(root)
        if root.suffix.lower() != ".pmetrics" or root.exists():
            raise ValueError("Choose a new, nonexistent .pmetrics project directory")
        if str(root).startswith("\\\\"):
            raise ValueError("Use a local disk project")
        staging = Path(tempfile.mkdtemp(prefix=".pmetrics-create-", dir=root.parent))
        try:
            db = sqlite3.connect(staging/"project.sqlite")
            try:
                db.executescript(BASE_SCHEMA)
                db.executescript(ARTIFACT_SCHEMA)
                db.executescript(EVENT_SCHEMA)
                db.execute(CURRENT_TRIGGER)
                for table in ("revisions", "activities", "attachments", "reports", "report_artifacts", "execution_events"):
                    for operation in ("UPDATE", "DELETE"):
                        db.execute(f"CREATE TRIGGER immutable_{table}_{operation} BEFORE {operation} ON {table} BEGIN SELECT RAISE(ABORT, 'Immutable record'); END")
                db.execute("INSERT INTO schema_migrations VALUES(1,?)", (now(),))
                db.execute("CREATE INDEX activity_time ON activities(entered_at)")
                db.execute("INSERT INTO schema_migrations VALUES(2,?)", (now(),))
                db.execute("CREATE INDEX revision_kind ON revisions(kind,id,version)")
                db.execute("INSERT INTO schema_migrations VALUES(3,?)", (now(),))
                db.execute("INSERT INTO schema_migrations VALUES(4,?)", (now(),))
                db.execute("INSERT INTO schema_migrations VALUES(5,?)", (now(),))
                db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
                db.commit()
            finally:
                db.close()
            for name in ("objects/sha256", "reports", "staging", "backups"):
                (staging/name).mkdir(parents=True, exist_ok=True)
            atomic_write(staging/"manifest.json", encode({"format":"pylemetrics", "schema_version":SCHEMA_VERSION,
                         "project_id":str(uuid4()), "created_at":now(), "app_version":"0.10.0"}).encode())
            # Windows rename refuses an existing destination. No existing project is overwritten.
            publish_directory(staging, root)
        except Exception:
            cleanup_staging(staging, root.parent)
            raise
        return cls(root)

    def _migrate(self, version):
        if version == 1:
            with self.db:
                self.db.execute("CREATE INDEX IF NOT EXISTS activity_time ON activities(entered_at)")
                self.db.execute("INSERT INTO schema_migrations VALUES(2,?)", (now(),))
                self.db.execute("PRAGMA user_version=2")
            version=2
        if version==2:
            with self.db:
                self.db.execute("CREATE INDEX IF NOT EXISTS revision_kind ON revisions(kind,id,version)")
                self.db.execute("INSERT INTO schema_migrations VALUES(3,?)",(now(),))
                self.db.execute("PRAGMA user_version=3")
            version=3
        if version==3:
            with self.db:
                self.db.execute(ARTIFACT_SCHEMA.replace('CREATE TABLE','CREATE TABLE IF NOT EXISTS'))
                for operation in ('UPDATE','DELETE'):
                    self.db.execute(f"CREATE TRIGGER IF NOT EXISTS immutable_report_artifacts_{operation} BEFORE {operation} ON report_artifacts BEGIN SELECT RAISE(ABORT, 'Immutable record'); END")
                self.db.execute("INSERT INTO schema_migrations VALUES(4,?)",(now(),))
                self.db.execute("PRAGMA user_version=4")
            version=4
        if version==4:
            # Legacy revisions and issued artifacts remain byte-for-byte unchanged.
            with self.db:
                for statement in EVENT_SCHEMA.split(';'):
                    if statement.strip():self.db.execute(statement)
                self.db.execute('INSERT OR REPLACE INTO current_revisions SELECT id,MAX(version),kind FROM revisions GROUP BY id')
                self.db.execute(CURRENT_TRIGGER)
                for operation in ('UPDATE','DELETE'):
                    self.db.execute(f"CREATE TRIGGER IF NOT EXISTS immutable_execution_events_{operation} BEFORE {operation} ON execution_events BEGIN SELECT RAISE(ABORT, 'Immutable record'); END")
                self.db.execute("INSERT INTO schema_migrations VALUES(5,?)",(now(),))
                self.db.execute("PRAGMA user_version=5")

    def close(self):
        if self.db is not None:
            self.db.close()
            self.db = None
        self.lock.close()

    def _report_summary_index(self):
        """Derived metadata index: frozen snapshots remain the report authority."""
        with self.db:
            self.db.execute('CREATE TABLE IF NOT EXISTS report_summaries(report_id TEXT PRIMARY KEY,metadata TEXT NOT NULL)')
            self.db.execute("CREATE TRIGGER IF NOT EXISTS summarize_report AFTER INSERT ON reports BEGIN INSERT INTO report_summaries VALUES(NEW.id,"+REPORT_METADATA.replace('snapshot','NEW.snapshot')+"); END")
            self.db.execute('INSERT INTO report_summaries SELECT id,'+REPORT_METADATA+' FROM reports r WHERE NOT EXISTS(SELECT 1 FROM report_summaries s WHERE s.report_id=r.id)')

    def records(self, kind=None):
        sql = "SELECT r.* FROM current_revisions c CROSS JOIN revisions r ON r.id=c.id AND r.version=c.version"
        rows = self.db.execute(sql + (" WHERE r.kind=?" if kind else "") + " ORDER BY r.entered_at,r.id", (kind,) if kind else ()).fetchall()
        return [self._record(row) for row in rows]

    def record(self, identity, version=None):
        row=self.db.execute('SELECT * FROM revisions WHERE id=?'+(' AND version=?' if version is not None else ' ORDER BY version DESC LIMIT 1'),(identity,version) if version is not None else (identity,)).fetchone()
        if row is None:raise ValueError('Unknown saved record')
        return self._record(row)

    def _record(self,row):
        data=json.loads(row['data'])
        if '_execution_base_version' in data:
            base=self.record(row['id'],data['_execution_base_version'])['data']
            events=base['events'];base=dict(base)
            base['events']=events+[json.loads(e[0]) for e in self.db.execute('SELECT data FROM execution_events WHERE execution_id=? AND ordinal>? AND ordinal<=? ORDER BY ordinal',(row['id'],len(events),data['_event_count']))]
            data=base
        return dict(row,data=data)

    def record_headers(self,kind=None):
        sql="SELECT r.id,r.version,r.kind,author,reason,acquired_at,entered_at,timezone,json_extract(data,'$.name') name,json_extract(data,'$._ended') ended FROM current_revisions c CROSS JOIN revisions r ON r.id=c.id AND r.version=c.version"
        return [dict(r,data={'name':r['name'] or 'Execution '+r['id'],'ended':bool(r['ended'])}) for r in self.db.execute(sql+(' WHERE r.kind=?' if kind else '')+' ORDER BY r.entered_at,r.id',(kind,) if kind else ())]

    def import_duplicate_index(self):
        result=[]
        for header in self.record_headers('historical_import'):
            source=self.db.execute("SELECT json_extract(data,'$.source.sha256') FROM revisions WHERE id=? AND version=?",(header['id'],header['version'])).fetchone()[0]
            rows=[dict(key=r[0],duplicate_key=r[1],status='accepted') for r in self.db.execute("SELECT json_extract(j.value,'$.key'),json_extract(j.value,'$.duplicate_key') FROM revisions r,json_each(r.data,'$.rows') j WHERE r.id=? AND r.version=? AND json_extract(j.value,'$.status')='accepted'",(header['id'],header['version']))]
            result.append(dict(id=header['id'],version=header['version'],data=dict(source=dict(sha256=source),rows=rows)))
        return result

    def append_execution(self,base,event,author,identity,expected_version,zone):
        """One immutable event and revision cutoff in the same FULL-sync transaction."""
        if not author.strip():raise ValueError('Operator is required')
        identity=identity or str(uuid4());entered=now()
        self.recover(include_reports=False)
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            row=self.db.execute("SELECT version,data FROM revisions WHERE id=? ORDER BY version DESC LIMIT 1",(identity,)).fetchone()
            if (row['version'] if row else 0)!=expected_version:raise ValueError('Record changed; reload before saving')
            if row:
                previous=json.loads(row['data'])
                base_version=previous.get('_execution_base_version',expected_version)
                count=previous.get('_event_count',len(previous.get('events',[])))+1
                ended=bool(previous.get('_ended')) or event['kind'] in ('complete','abort')
                data=dict(name=base['name'],_execution_base_version=base_version,_event_count=count,_ended=ended)
                self.db.execute('INSERT INTO execution_events VALUES(?,?,?)',(identity,count,encode(event)))
            else:
                data=dict(base,events=[event],_ended=event['kind'] in ('complete','abort'))
            version=expected_version+1;reason='Physical event: '+event['kind']
            self.db.execute('INSERT INTO revisions VALUES(?,?,?,?,?,?,?,?,?)',(identity,version,'execution',encode(data),author,reason,entered,entered,zone))
            self._activity('execution',identity,version,author,reason,entered,entered,zone)
        return dict(id=identity,version=version)

    def setup_history(self, versions):
        result=[]
        for identity,version in versions.items():
            for row in self.db.execute("SELECT * FROM revisions WHERE id=? AND version<=? AND kind IN ('project','pile','test','equipment','calibration','gauges','protocol','criteria') ORDER BY version",(identity,version)):
                result.append(dict(row,data=json.loads(row['data'])))
        return result

    def _activity(self, kind, entity_id, version, author, reason, acquired, entered, zone):
        activity_id = str(uuid4())
        self.db.execute("INSERT INTO activities(id,kind,entity_id,entity_version,author,acquired_at,entered_at,timezone,reason,snapshot) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (activity_id,kind,entity_id,version,author,acquired,entered,zone,reason,encode({"revision_cutoff":self.db.execute('SELECT MAX(rowid) FROM revisions').fetchone()[0], "attachments":self.attachments()})))
        return activity_id

    def save(self, kind, data, author, entity_id, expected_version, reason, acquired, entered, zone):
        # Report file publication is independent of durable observations/setup.
        # A denied report destination must not block otherwise writable capture storage.
        self.recover(include_reports=False)
        if not entity_id and kind == "project":
            entity_id = json.loads((self.root/"manifest.json").read_text(encoding="utf-8"))["project_id"]
        entity_id = entity_id or str(uuid4())
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            previous = self.db.execute("SELECT MAX(version),kind FROM revisions WHERE id=?", (entity_id,)).fetchone()
            current = previous[0] or 0
            if current != expected_version or (current and previous[1] != kind):
                raise ValueError("Record changed; reload before saving")
            if kind == "project" and not current and self.records("project"):
                raise ValueError("Project identity already exists; edit its revision")
            version = current+1
            self.db.execute("INSERT INTO revisions VALUES(?,?,?,?,?,?,?,?,?)", (entity_id,version,kind,encode(data),author,reason,acquired,entered,zone))
            self._activity(kind,entity_id,version,author,reason,acquired,entered,zone)
        return {"id":entity_id,"version":version}

    def activities(self):
        return [self.activity(row[0]) for row in self.db.execute("SELECT id FROM activities ORDER BY seq DESC")]

    def import_batch(self,path,data,author,identity,expected_versions):
        """Publish immutable evidence before one all-or-nothing import metadata transaction.

        A DB failure can leave an unreferenced hash object, never partial rows/attachments.
        Retrying the preview is safe; no recovery process silently commits a failed import.
        """
        return self.publish_import(self.prepare_import(path,data,author,identity,expected_versions))

    def prepare_import(self,path,data,author,identity,expected_versions):
        """Worker-safe immutable object preparation. Never touches the writer DB."""
        with Path(path).open('rb') as stream:source=stream.read(32*1024**2+1)
        if len(source)>32*1024**2:raise ValueError('Import exceeds 32 MiB')
        checksum=digest(source)
        if checksum!=data['source']['sha256']:raise ValueError('Source changed after preview')
        relative='objects/sha256/'+checksum;target=self.local_path(relative)
        if not target.exists():atomic_write(target,source)
        if digest(target.read_bytes())!=checksum:raise ValueError('Managed source checksum mismatch')
        entered=now();attachment_id=str(uuid4());data=dict(data,attachment_id=attachment_id)
        zone=data['options']['timezone']
        return dict(identity=identity,expected_versions=expected_versions,author=author,entered=entered,attachment_id=attachment_id,
                    checksum=checksum,relative=relative,zone=zone,name=data['source']['name'],serialized=encode(data))

    def publish_import(self,prepared):
        self.recover(include_reports=False)
        identity=prepared['identity'];entered=prepared['entered'];zone=prepared['zone'];author=prepared['author'];attachment_id=prepared['attachment_id']
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            current=[(r['id'],r['version']) for r in self.record_headers('historical_import')]
            if current!=[tuple(v) for v in prepared['expected_versions']]:raise ValueError('Historical records changed; validate duplicates again')
            if self.db.execute('SELECT 1 FROM revisions WHERE id=?',(identity,)).fetchone():raise ValueError('Import already saved')
            self.db.execute('INSERT INTO attachments VALUES(?,?,?,?,?,?)',(attachment_id,prepared['name'],prepared['checksum'],prepared['relative'],author,entered))
            self.db.execute('INSERT INTO revisions VALUES(?,?,?,?,?,?,?,?,?)',(identity,1,'historical_import',prepared['serialized'],author,'Reviewed historical import',entered,entered,zone))
            activity_id=self._activity('historical_import',identity,1,author,'Historical ingestion timestamp; observation times remain separate',entered,entered,zone)
        return dict(id=identity,version=1,activity_id=activity_id)

    def activity_headers(self,limit=None,offset=0):
        return [dict(row) for row in self.db.execute("SELECT seq,id,kind,entity_id,entity_version,author,acquired_at,entered_at,timezone,reason FROM activities ORDER BY seq DESC"+(' LIMIT ? OFFSET ?' if limit is not None else ''),(limit,offset) if limit is not None else ())]

    def activity_count(self):return self.db.execute('SELECT COUNT(*) FROM activities').fetchone()[0]

    def activity(self,activity_id,scoped=False):
        row=self.db.execute("SELECT * FROM activities WHERE id=?",(activity_id,)).fetchone()
        if row is None:raise ValueError("Select a persisted activity")
        snapshot=json.loads(row['snapshot'])
        if 'revision_cutoff' in snapshot:
            cutoff=snapshot.pop('revision_cutoff')
            identities=self.db.execute("SELECT id,kind FROM current_revisions"+(" WHERE id=? OR kind IN ('project','pile','test','equipment','calibration','gauges','protocol','criteria','historical_import')" if scoped else ''),(row['entity_id'],) if scoped else ()).fetchall()
            records=[]
            for identity,kind in identities:
                projection="*"
                if scoped and kind=='historical_import' and identity!=row['entity_id']:
                    projection="id,version,kind,author,reason,acquired_at,entered_at,timezone,json_object('name',json_extract(data,'$.name'),'source',json_extract(data,'$.source'),'row_count',json_array_length(data,'$.rows')) data"
                saved=self.db.execute('SELECT '+projection+' FROM revisions WHERE id=? AND rowid<=? ORDER BY version DESC LIMIT 1',(identity,cutoff)).fetchone()
                if saved is not None:records.append(self._record(saved))
            snapshot['records']=sorted(records,key=lambda r:(r['entered_at'],r['id']))
        elif scoped:
            snapshot['records']=[r for r in snapshot['records'] if r['id']==row['entity_id'] or r['kind'] in ('project','pile','test','equipment','calibration','gauges','protocol','criteria')]
        return dict(row,snapshot=snapshot)

    def latest_activity(self,entity_id,version):
        row=self.db.execute("SELECT id FROM activities WHERE entity_id=? AND entity_version=? ORDER BY seq DESC LIMIT 1",(entity_id,version)).fetchone()
        if row is None:raise ValueError("No saved activity for this revision")
        return row[0]

    def attachments(self):
        return [dict(row) for row in self.db.execute("SELECT * FROM attachments ORDER BY entered_at")]

    def reports(self):
        return [dict(row) for row in self.db.execute("SELECT * FROM reports ORDER BY created_at DESC")]

    def report_headers(self):
        rows=self.db.execute("SELECT r.id,activity_id,revision,status,relative_path,sha256,created_at,s.metadata FROM reports r JOIN report_summaries s ON s.report_id=r.id ORDER BY created_at DESC")
        result=[]
        for row in rows:
            values=json.loads(row['metadata']);result.append(dict(row,template=values[0] or 'activity',report_type=values[1] or 'setup',names=[v for v in values[2:] if v]))
        return result

    def local_path(self, relative):
        safe_relative(relative)
        path = self.root/relative
        # Reject symlink/junction traversal as well as lexical escapes.
        if not path.resolve().is_relative_to(self.root) or any(parent.is_symlink() for parent in [path,*path.parents] if parent != self.root.parent):
            raise ValueError("Unsafe managed project path")
        return path

    def stage(self, data, final, kind, payload):
        operation = str(uuid4())
        staged = "staging/"+operation
        atomic_write(self.local_path(staged), data)
        with self.db:
            self.db.execute("INSERT INTO operations VALUES(?,?,?,?,?,?)", (operation,staged,final,digest(data),kind,encode(payload)))
        try:
            self.recover()
        except Exception as error:
            raise OSError("File operation pending; reopen project to recover. " + str(error)) from error

    def recover(self,include_reports=True):
        for row in self.db.execute("SELECT * FROM operations").fetchall():
            if not include_reports and row['kind'] in ('report','report_bundle'):continue
            payload = json.loads(row["payload"])
            expected = ("objects/sha256/"+row["sha256"] if row["kind"] == "attachment"
                        else f"reports/{payload['id']}/setup.pdf" if row["kind"] == "report"
                        else f"reports/{payload['id']}/pending.zip" if row['kind']=='report_bundle' else None)
            if (row["final_path"] != expected
                    or not re.fullmatch(r"staging/[0-9a-f-]{36}", row["staged_path"])):
                raise ValueError("Invalid staged operation paths")
            if row['kind']=='report_bundle':
                if not re.fullmatch(r'[0-9a-f-]{36}',payload['id']) or sorted(a['format'] for a in payload['artifacts'])!=['json','pdf','xlsx']:
                    raise ValueError('Invalid bundle identity/formats')
                for a in payload['artifacts']:
                    filename='manifest.json' if a['format']=='json' else 'report.'+a['format']
                    if a['relative_path']!=f"reports/{payload['id']}/{filename}" or not re.fullmatch(r'[0-9a-f]{64}',a['sha256']):
                        raise ValueError('Invalid artifact path/hash')
            source, final = self.local_path(row["staged_path"]), self.local_path(row["final_path"])
            if not final.exists():
                if not source.exists() or digest(source.read_bytes()) != row["sha256"]:
                    raise ValueError("Staged file is missing or damaged; preserve project for recovery")
                final.parent.mkdir(parents=True, exist_ok=True)
                os.replace(source, final)
            if digest(final.read_bytes()) != row["sha256"]:
                raise ValueError("Managed file checksum mismatch")
            with self.db:
                if row["kind"] == "attachment":
                    self.db.execute("INSERT INTO attachments VALUES(?,?,?,?,?,?)", (payload["id"],payload["name"],row["sha256"],row["final_path"],payload["author"],payload["entered_at"]))
                    project = self.records("project")[0]
                    self._activity("attachment",payload["id"],1,payload["author"],"Evidence attached",payload["entered_at"],payload["entered_at"],project["data"]["timezone"])
                elif row["kind"] in ("report", "report_bundle"):
                    if row['kind']=='report_bundle':
                        # The durable ZIP journal is retained until every artifact is materialized.
                        with zipfile.ZipFile(final) as bundle:
                            for item in payload['artifacts']:
                                content=bundle.read(item['format'])
                                if digest(content)!=item['sha256']:raise ValueError('Report bundle checksum mismatch')
                                destination=self.local_path(item['relative_path'])
                                if destination.exists():
                                    if digest(destination.read_bytes())!=item['sha256']:raise ValueError('Immutable artifact conflict')
                                else:atomic_write(destination,content)
                        pdf=next(a for a in payload['artifacts'] if a['format']=='pdf')
                        report_path,report_hash=pdf['relative_path'],pdf['sha256']
                    else:report_path,report_hash=row['final_path'],row['sha256']
                    self.db.execute("INSERT INTO reports VALUES(?,?,?,?,?,?,?,?)", (payload["id"],payload["activity_id"],payload["revision"],payload["status"],payload["snapshot"],report_path,report_hash,payload["created_at"]))
                    for item in payload.get('artifacts',[]):
                        self.db.execute('INSERT INTO report_artifacts VALUES(?,?,?,?)',(payload['id'],item['format'],item['relative_path'],item['sha256']))
                else:
                    raise ValueError("Unknown staged operation")
                self.db.execute("DELETE FROM operations WHERE id=?", (row["id"],))
            source.unlink(missing_ok=True)
            if row['kind']=='report_bundle':
                # Registration is already durable. Cleanup failure cannot undo successful issue.
                try:final.unlink(missing_ok=True)
                except OSError:pass

    def attach(self, source, author):
        self.recover()
        source = Path(source)
        if source.stat().st_size > 256*1024**2:
            raise ValueError("Attachment exceeds 256 MiB limit")
        data = source.read_bytes()
        payload = {"id":str(uuid4()), "name":source.name, "author":author, "entered_at":now()}
        self.stage(data,"objects/sha256/"+digest(data),"attachment",payload)
        return payload["id"]

    def report_identity(self, activity_id):
        self.recover()
        revision = self.db.execute("SELECT COALESCE(MAX(revision),0)+1 FROM reports WHERE activity_id=?", (activity_id,)).fetchone()[0]
        return {"report_id":str(uuid4()), "report_revision":revision, "generated_at":now()}

    def add_report(self, activity_id, snapshot, data, status,identity=None):
        self.recover()
        revision = self.db.execute("SELECT COALESCE(MAX(revision),0)+1 FROM reports WHERE activity_id=?", (activity_id,)).fetchone()[0]
        identity = identity or json.loads(snapshot)
        if identity["report_revision"] != revision:
            raise ValueError("Report register changed; generate a new snapshot")
        report_id = identity["report_id"]
        payload = {"id":report_id,"activity_id":activity_id,"revision":revision,"status":status,"snapshot":snapshot,"created_at":now()}
        if isinstance(data,dict):
            if set(data)!={'pdf','xlsx'}:raise ValueError('A report bundle requires both PDF and XLSX')
            import io
            buffer=io.BytesIO();payload['artifacts']=[]
            with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED) as bundle:
                for format,content in data.items():
                    bundle.writestr(format,content)
                    payload['artifacts'].append(dict(format=format,relative_path=f'reports/{report_id}/report.{format}',sha256=digest(content)))
                manifest=encode(dict(report_id=report_id,snapshot_sha256=digest(snapshot.encode()),artifacts=payload['artifacts'])).encode()
                bundle.writestr('json',manifest)
            payload['artifacts'].append(dict(format='json',relative_path=f'reports/{report_id}/manifest.json',sha256=digest(manifest)))
            self.stage(buffer.getvalue(),f'reports/{report_id}/pending.zip','report_bundle',payload)
        else:self.stage(data,f"reports/{report_id}/setup.pdf","report",payload)
        return report_id

    def verify_files(self):
        for row in self.managed_files():
            if file_digest(self.local_path(row["relative_path"])) != row["sha256"]:
                raise ValueError("Evidence/report checksum mismatch; preserve files and restore a verified backup")

    def artifact_rows(self):
        if self.db.execute('PRAGMA user_version').fetchone()[0]<4:return []
        return [dict(r) for r in self.db.execute('SELECT * FROM report_artifacts')]

    def managed_files(self):
        reports=[dict(r) for r in self.db.execute('SELECT relative_path,sha256 FROM reports')]
        return self.attachments()+reports+self.artifact_rows()

    def report_formats(self,report_id):
        return [r['format'] for r in self.artifact_rows() if r['report_id']==report_id and r['format'] in ('pdf','xlsx')] or ['pdf']

    def report_path(self, report_id, format='pdf'):
        if format not in self.report_formats(report_id):raise ValueError('Format unavailable for this registered report')
        row = next((r for r in self.artifact_rows() if r['report_id']==report_id and r['format']==format),None)
        if row is None:
            row=self.db.execute('SELECT relative_path,sha256 FROM reports WHERE id=?',(report_id,)).fetchone()
            if row is None:raise ValueError('Unknown registered report')
        path = self.local_path(row["relative_path"])
        if digest(path.read_bytes()) != row["sha256"]:
            raise ValueError("Report checksum mismatch")
        return path

    def export_report(self, report_id, destination, format='pdf', overwrite=False):
        if Path(destination).exists() and not overwrite:raise FileExistsError('Destination exists; confirm overwrite or choose a new name')
        self.export_bytes(self.report_path(report_id,format).read_bytes(), destination)

    def export_bytes(self, data, destination):
        target = Path(destination).resolve()
        if target.is_relative_to(self.root):
            raise ValueError("Save external copies outside the managed project directory")
        atomic_write(target, data)

    def backup(self, destination, recover=True):
        destination = Path(destination).resolve()
        if destination.exists():
            raise ValueError("Choose a new backup filename; previous backups are preserved")
        if recover:
            self.recover()
        self.verify_files()
        with tempfile.TemporaryDirectory(prefix="pylemetrics-backup-") as directory:
            snapshot = Path(directory)/"project.sqlite"
            connection = sqlite3.connect(snapshot)
            try:
                self.db.backup(connection)
            finally:
                connection.close()
            files = {"project.sqlite":snapshot, "manifest.json":self.root/"manifest.json"}
            checksums={}
            for row in self.managed_files():
                files[row["relative_path"]] = self.local_path(row["relative_path"])
                checksums[row['relative_path']]=row['sha256']
            write_backup(files,destination,checksums)

class ProjectBackend:
    def backup_work(self,root,destination):
        from pylemetrics.infrastructure.jobs import backup_snapshot
        return lambda:backup_snapshot(root,destination)

    def __init__(self, settings_path):
        self.settings_path = Path(settings_path)

    def create(self, path):
        return ProjectStore.create(path)

    def open(self, path):
        return ProjectStore(path)

    def recent(self):
        try:
            items = json.loads(self.settings_path.read_text(encoding="utf-8"))
            return [item for item in items if isinstance(item, str)][:10] if isinstance(items,list) else []
        except (OSError, ValueError, TypeError):
            return []

    def remember(self, path):
        paths = [str(Path(path).resolve()), *self.recent()]
        # A settings failure must never invalidate a durable project save/open.
        try:
            atomic_write(self.settings_path,encode(list(dict.fromkeys(paths))[:10]).encode())
        except OSError:
            pass

    def restore(self, source, destination):
        destination = Path(destination).resolve()
        ensure_local(destination)
        if destination.exists() or destination.suffix.lower() != ".pmetrics":
            raise ValueError("Restore requires a new nonexistent .pmetrics destination")
        with zipfile.ZipFile(source) as archive:
            infos = archive.infolist()
            names = [info.filename for info in infos]
            if len(names) != len(set(n.casefold() for n in names)) or len(infos) > 10000:
                raise ValueError("Duplicate/excessive archive entries")
            if sum(info.file_size for info in infos) > MAX_ARCHIVE_BYTES:
                raise ValueError("Backup exceeds 8 GiB expanded limit")
            for info in infos:
                safe_relative(info.filename)
                if info.filename == "backup.json" and info.file_size > 1024**2:
                    raise ValueError("Backup descriptor exceeds 1 MiB limit")
                if (info.external_attr >> 16) & 0o170000 == 0o120000:
                    raise ValueError("Archive symlinks are prohibited")
            descriptor = json.loads(archive.read("backup.json"))
            if descriptor.get("format") != "pylemetrics-backup" or descriptor.get("version") != 1:
                raise ValueError("Unsupported backup format")
            hashes = descriptor["files"]
            if set(names) != set(hashes)|{"backup.json"} or not {"manifest.json","project.sqlite"} <= set(hashes):
                raise ValueError("Backup file manifest mismatch")
            staging = Path(tempfile.mkdtemp(prefix=".pmetrics-restore-",dir=destination.parent))
            try:
                for name, expected in hashes.items():
                    if name not in ("manifest.json","project.sqlite") and not re.fullmatch(r"objects/sha256/[0-9a-f]{64}|reports/[0-9a-f-]{36}/(?:setup\.pdf|report\.(?:pdf|xlsx)|manifest\.json)",name):
                        raise ValueError("Unexpected managed backup path")
                    target=staging/name;target.parent.mkdir(parents=True,exist_ok=True)
                    checksum=hashlib.sha256()
                    with archive.open(name) as source, target.open('xb') as output:
                        for chunk in iter(lambda:source.read(1024**2),b''):
                            checksum.update(chunk);output.write(chunk)
                        output.flush();os.fsync(output.fileno())
                    if checksum.hexdigest()!=expected:raise ValueError('Backup checksum mismatch')
                manifest = json.loads((staging/"manifest.json").read_text(encoding="utf-8"))
                if manifest.get("schema_version",999) > SCHEMA_VERSION:
                    raise ValueError("Backup uses a newer schema")
                connection = sqlite3.connect(staging/"project.sqlite")
                try:
                    if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                        raise ValueError("Backup database failed integrity check")
                    if connection.execute("PRAGMA user_version").fetchone()[0] > SCHEMA_VERSION:
                        raise ValueError("Backup database uses a newer schema")
                    tables=['attachments','reports']
                    if connection.execute('PRAGMA user_version').fetchone()[0]>=4:tables.append('report_artifacts')
                    for table in tables:
                        for relative, checksum in connection.execute(f"SELECT relative_path,sha256 FROM {table}"):
                            if relative not in hashes or hashes[relative] != checksum:
                                raise ValueError("Backup omits or changes referenced evidence")
                    if connection.execute("SELECT COUNT(*) FROM operations").fetchone()[0]:
                        raise ValueError("Backup contains unresolved staged operations")
                finally:
                    connection.close()
                publish_directory(staging, destination)
            except Exception:
                cleanup_staging(staging, destination.parent)
                raise
        return str(destination)
