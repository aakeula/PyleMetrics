"""Slow immutable rendering and consistent backups away from the capture thread."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4
import io
import json
import sqlite3
import tempfile
import zipfile
from pylemetrics.infrastructure.project_store import atomic_write,digest,MAX_ARCHIVE_BYTES,safe_relative,now

class Jobs:
    def __init__(self):self.pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix="PyleMetrics documents");self.pending={};self.finished={}
    def submit(self,work,publish=lambda value:value):
        key=str(uuid4());self.pending[key]=(self.pool.submit(work),publish);return key
    def poll(self):
        for key,(future,publish) in list(self.pending.items()):
            if future.done():
                try:self.finished[key]=dict(status="saved",result=publish(future.result()))
                except Exception as error:self.finished[key]=dict(status="failed",error=str(error))
                del self.pending[key]
        return dict(self.finished)
    def busy(self):return bool(self.pending)
    def close(self):self.pool.shutdown(wait=False,cancel_futures=True)

def backup_snapshot(root,destination):
    """DB backup plus files referenced by that DB snapshot, never a moving current-file list."""
    root=Path(root).resolve();destination=Path(destination).resolve()
    if destination.exists():raise ValueError("Choose a new backup filename")
    if destination.is_relative_to(root) and not destination.is_relative_to(root/"backups"):
        raise ValueError("Choose an external backup destination")
    with tempfile.TemporaryDirectory(prefix="pylemetrics-live-backup-") as folder:
        db_path=Path(folder)/"project.sqlite"
        source=sqlite3.connect((root/"project.sqlite").as_uri()+"?mode=ro",uri=True)
        target=sqlite3.connect(db_path)
        try:
            source.backup(target,pages=128,sleep=.01)
            references=list(target.execute("SELECT relative_path,sha256 FROM attachments UNION SELECT relative_path,sha256 FROM reports"))
            if target.execute('PRAGMA user_version').fetchone()[0]>=4:
                references+=list(target.execute('SELECT relative_path,sha256 FROM report_artifacts'))
            if target.execute("SELECT COUNT(*) FROM operations").fetchone()[0]:raise ValueError("Pending staged operations: retry backup after recovery")
        finally:target.close();source.close()
        files={"project.sqlite":db_path.read_bytes(),"manifest.json":(root/"manifest.json").read_bytes()}
        for relative,checksum in references:
            safe_relative(relative);path=root/relative
            if not path.resolve().is_relative_to(root):raise ValueError("Unsafe evidence path")
            data=path.read_bytes()
            if digest(data)!=checksum:raise ValueError("Evidence checksum mismatch")
            files[relative]=data
        if sum(map(len,files.values()))>MAX_ARCHIVE_BYTES:raise ValueError("Backup exceeds 2 GiB limit")
        hashes={name:digest(data) for name,data in files.items()};buffer=io.BytesIO()
        with zipfile.ZipFile(buffer,"w",zipfile.ZIP_DEFLATED) as archive:
            for name,data in files.items():archive.writestr(name,data)
            archive.writestr("backup.json",json.dumps(dict(format="pylemetrics-backup",version=1,created_at=now(),files=hashes)))
        if destination.exists():raise ValueError("Backup destination appeared during generation")
        # Publish with no replacement, even if another process creates the destination now.
        candidate=destination.with_name(destination.name+"."+uuid4().hex+".tmp")
        try:
            atomic_write(candidate,buffer.getvalue());candidate.rename(destination)
        finally:candidate.unlink(missing_ok=True)
        with zipfile.ZipFile(destination) as archive:
            if archive.testzip():raise OSError("Backup CRC verification failed")
    return str(destination)
