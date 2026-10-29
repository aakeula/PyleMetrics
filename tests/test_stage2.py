import json
import sqlite3
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile
import pytest
from pypdf import PdfReader
from pylemetrics.application.projects import ProjectService
from pylemetrics.infrastructure.project_store import ProjectBackend, ProjectStore, atomic_write, digest
from pylemetrics.infrastructure.setup_pdf import render_setup_pdf
from pylemetrics.domain.setup import validate

@pytest.fixture
def service(tmp_path):
    app=ProjectService(ProjectBackend(tmp_path/'recent.json'),render_setup_pdf)
    app.new(tmp_path/'Synthetic.pmetrics',{'name':'SYNTHETIC PROJECT','code':'DEMO','timezone':'Africa/Lagos'},'Synthetic operator')
    yield app
    app.close()

def pile(service):
    return service.save('pile',{'name':'SYNTHETIC P01','diameter_mm':'450','length_m':'12'},'Operator')

def test_reopen_revisions_immutable_activity_and_optimistic_conflict(service):
    first=pile(service)
    cutoff=service.activities()[0]
    record=service.records('pile')[0]
    assert record['acquired_at'] and record['entered_at'] and record['timezone']=='Africa/Lagos'
    with pytest.raises(ValueError,match='reason'):
        service.save('pile',dict(record['data'],length_m='14'),'Operator',first['id'],1)
    service.save('pile',dict(record['data'],length_m='14'),'Operator',first['id'],1,'Corrected synthetic length','2026-01-01T09:00:00+01:00')
    with pytest.raises(ValueError,match='changed'):
        service.save('pile',record['data'],'Operator',first['id'],1,'Stale change')
    assert service.activities()[-2]['snapshot']==cutoff['snapshot']
    with pytest.raises(sqlite3.IntegrityError,match='Immutable'):
        service.store.db.execute('UPDATE revisions SET author=?',('Changed',))
    service.store.db.rollback()
    path=service.path;service.close();service.open(path)
    assert service.records('pile')[0]['version']==2
    assert service.activities()[-2]['snapshot']['records'][-1]['data']['length_m']=='12'
    assert service.recent()[0]==path

def test_save_failure_rolls_back_prior_state(service,monkeypatch):
    initial=service.records()
    def fail(*args):raise OSError('Synthetic disk failure')
    monkeypatch.setattr(service.store,'_activity',fail)
    with pytest.raises(OSError,match='disk failure'):pile(service)
    assert service.records()==initial
    assert len(service.activities())==1

def test_query_only_failure_preserves_prior_data(service):
    service.store.db.execute('PRAGMA query_only=ON')
    with pytest.raises(sqlite3.OperationalError):pile(service)
    assert not service.records('pile')
    service.store.db.execute('PRAGMA query_only=OFF')

def test_second_process_writer_refused_and_reopen_after_release(service):
    script="from pylemetrics.infrastructure.project_store import ProjectStore; import sys; ProjectStore(sys.argv[1])"
    result=subprocess.run([sys.executable,'-c',script,service.path],capture_output=True,text=True,timeout=20)
    assert result.returncode and 'already open' in result.stderr
    path=service.path;service.close();service.open(path)

def test_attachment_deduplication_staged_recovery_and_hash_verification(service,tmp_path,monkeypatch):
    source=tmp_path/'synthetic-evidence.txt';source.write_text('SYNTHETIC evidence only')
    original=service.store.recover
    def crash():raise OSError('Synthetic interruption')
    monkeypatch.setattr(service.store,'recover',crash)
    # attach initially recovers old work; inject failure only after a journal row exists.
    calls=[0]
    def interrupt_second():
        calls[0]+=1
        if calls[0]>1:raise OSError('Synthetic interruption')
        return original()
    monkeypatch.setattr(service.store,'recover',interrupt_second)
    with pytest.raises(OSError,match='pending'):service.attach(source,'Operator')
    assert service.store.db.execute('SELECT COUNT(*) FROM operations').fetchone()[0]==1
    path=service.path;service.close();service.open(path)
    assert len(service.attachments())==1
    service.attach(source,'Operator')
    attachments=service.attachments()
    assert len(attachments)==2 and attachments[0]['relative_path']==attachments[1]['relative_path']
    assert len(list((Path(path)/'objects/sha256').iterdir()))==1
    assert source.read_text()=='SYNTHETIC evidence only'

def test_report_cutoff_issued_revision_export_and_register(service,tmp_path):
    pile(service);activity=service.activities()[0]
    first=service.generate_report(activity['id'],True)
    before=Path(service.report_path(first)).read_bytes()
    record=service.records('pile')[0]
    service.save('pile',dict(record['data'],length_m='13'),'Operator',record['id'],1,'Synthetic correction')
    second=service.generate_report(activity['id'],True)
    rows=service.reports()
    assert len(rows)==2 and {r['revision'] for r in rows}=={1,2}
    assert Path(service.report_path(first)).read_bytes()==before
    assert json.loads(rows[0]['snapshot'])['activity']==activity
    text='\n'.join(p.extract_text() for p in PdfReader(service.report_path(second)).pages)
    assert 'SYNTHETIC P01' in text and 'issued' in text.lower() and 'revision 2' in text
    destination=tmp_path/'external.pdf';service.save_report_as(second,destination)
    assert destination.read_bytes()==Path(service.report_path(second)).read_bytes()
    with pytest.raises(ValueError,match='outside'):service.save_report_as(first,Path(service.path)/'reports/copy.pdf')
    path=service.path;service.close();service.open(path)
    assert len(service.reports())==2

def test_consistent_backup_restore_and_existing_destination_refusal(service,tmp_path):
    pile(service)
    source=tmp_path/'evidence.txt';source.write_text('SYNTHETIC')
    service.attach(source,'Operator');service.generate_report(service.activities()[0]['id'],True)
    backup=tmp_path/'backup.zip';service.backup(backup)
    original_records=service.records();original_reports=service.reports()
    with pytest.raises(ValueError,match='new backup'):service.backup(backup)
    destination=tmp_path/'Restored.pmetrics'
    service.restore(backup,destination)
    with pytest.raises(ValueError,match='nonexistent'):service.restore(backup,destination)
    restored=ProjectStore(destination)
    try:
        assert restored.records()==original_records
        assert restored.reports()==original_reports
        assert len(restored.attachments())==1
        restored.verify_files()
        assert restored.db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    finally:restored.close()

@pytest.mark.parametrize('mode',['traversal','checksum','extra','backslash','duplicate'])
def test_bad_backup_refused_without_destination(service,tmp_path,mode):
    backup=tmp_path/'good.zip';service.backup(backup)
    with ZipFile(backup) as z:files={n:z.read(n) for n in z.namelist()}
    if mode=='traversal':files['../escape.txt']=b'x'
    if mode=='checksum':files['project.sqlite']=b'corrupted'
    if mode=='extra':files['unlisted.txt']=b'x'
    if mode=='backslash':files['..\\escape.txt']=b'x'
    if mode=='duplicate':files['MANIFEST.JSON']=files['manifest.json']
    bad=tmp_path/'bad.zip'
    with ZipFile(bad,'w') as z:
        for n,data in files.items():z.writestr(n,data)
    destination=tmp_path/'Bad.pmetrics'
    with pytest.raises((ValueError,KeyError)):service.restore(bad,destination)
    assert not destination.exists() and not (tmp_path/'escape.txt').exists()

def test_pre_migration_backup_and_newer_schema_refusal(service):
    path=Path(service.path);service.close()
    db=sqlite3.connect(path/'project.sqlite')
    db.execute('DROP INDEX activity_time');db.execute('DROP INDEX revision_kind');db.execute('DELETE FROM schema_migrations WHERE version>=2')
    db.execute('PRAGMA user_version=1');db.commit();db.close()
    manifest=json.loads((path/'manifest.json').read_text());manifest['schema_version']=1
    atomic_write(path/'manifest.json',json.dumps(manifest).encode())
    service.open(path)
    from pylemetrics.infrastructure.project_store import SCHEMA_VERSION
    assert service.store.db.execute('PRAGMA user_version').fetchone()[0]==SCHEMA_VERSION
    assert len(list((path/'backups').glob('pre-migration-*.zip')))==1
    service.close()
    db=sqlite3.connect(path/'project.sqlite');db.execute('PRAGMA user_version=99');db.close()
    before=(path/'project.sqlite').read_bytes()
    with pytest.raises(ValueError,match='newer'):service.open(path)
    assert (path/'project.sqlite').read_bytes()==before

def test_gauge_validation_and_calibration_direction(service):
    base={'name':'Synthetic gauges','convention':'absolute','positive_direction':'down'}
    for count in (0,17):
        with pytest.raises(ValueError,match='count'):validate('gauges',dict(base,channels=[{'name':str(i)} for i in range(count)]))
    valid=dict(base,channels=[{'name':f'G{i}','resolution_mm':'0.001','baseline_mm':None} for i in range(4)])
    validate('gauges',valid)
    calibration={'name':'Synthetic calibration','direction':'pressure_to_load','pressure_unit':'bar','input_unit':'bar','output_unit':'kN','coefficient':'2','offset':'0','range_min':'0','range_max':'100'}
    validate('calibration',calibration)
    with pytest.raises(ValueError,match='units'):validate('calibration',dict(calibration,input_unit='kN'))
    with pytest.raises(ValueError,match='unavailable'):
        validate('test',{'name':'Synthetic test','swl_kn':100,'planned_max_kn':200,'actual_load_kn':10})

def test_ui_forms_failure_retains_fields_and_native_pdf_preview(service,monkeypatch):
    from PySide6.QtWidgets import QApplication
    from pylemetrics.presentation.setup_workspace import SetupWorkspace,PdfPreview
    app=QApplication.instance() or QApplication([])
    workspace=SetupWorkspace(service);workspace.refresh()
    form=workspace.forms['pile'];form.controls['name'].setText('SYNTHETIC UI PILE')
    form.controls['diameter_mm'].setText('450');form.controls['length_m'].setText('12')
    form.author.setText('Synthetic operator')
    original=service.save
    monkeypatch.setattr(service,'save',lambda *a,**k:(_ for _ in ()).throw(OSError('Synthetic denied path')))
    assert not form.save() and form.controls['name'].text()=='SYNTHETIC UI PILE'
    assert 'NOT SAVED' in form.feedback.text()
    monkeypatch.setattr(service,'save',original)
    assert form.save()
    assert workspace.forms['gauges'].count.value()==4
    report=service.generate_report(service.activities()[0]['id'])
    preview=PdfPreview(service.report_path(report));preview.show();app.processEvents()
    assert preview.document.pageCount()>0
    preview.close();workspace.close()

def test_native_project_actions_and_save_as_cancel(service,tmp_path,monkeypatch):
    from PySide6.QtWidgets import QApplication,QMessageBox,QInputDialog,QFileDialog
    from pylemetrics.presentation.shell import MainWindow
    app=QApplication.instance() or QApplication([])
    messages=[]
    monkeypatch.setattr(QMessageBox,'question',lambda *a,**k:QMessageBox.StandardButton.Yes)
    monkeypatch.setattr(QMessageBox,'information',lambda *a,**k:messages.append(a[-1]))
    monkeypatch.setattr(QMessageBox,'warning',lambda *a,**k:messages.append(a[-1]))
    path=service.path
    window=MainWindow(service);window.show_project();window.show();app.processEvents()
    window.close_project();assert service.path is None
    monkeypatch.setattr(QInputDialog,'getItem',lambda *a,**k:(path,True))
    window.recent_projects();assert service.path==path
    # Cancellation never creates a report copy or changes the report register.
    report=service.generate_report(service.activities()[0]['id'])
    window.nav.setCurrentRow(9);window.report_workspace.refresh()
    monkeypatch.setattr(QFileDialog,'getSaveFileName',lambda *a,**k:('', ''))
    window.report_workspace.save_as()
    assert len(service.reports())==1
    backup=tmp_path/'native-backup.zip'
    monkeypatch.setattr(QFileDialog,'getSaveFileName',lambda *a,**k:(str(backup),''))
    window.backup_project();assert backup.exists()
    restored=tmp_path/'NativeRestored.pmetrics'
    monkeypatch.setattr(QFileDialog,'getOpenFileName',lambda *a,**k:(str(backup),''))
    monkeypatch.setattr(QFileDialog,'getSaveFileName',lambda *a,**k:(str(restored),''))
    window.restore_project();assert restored.exists()
    # A successful save in one tab does not discard drafts in another.
    setup=window.setup_workspace
    setup.forms['equipment'].controls['name'].setText('UNSAVED SYNTHETIC DRAFT')
    form=setup.forms['pile']
    form.controls['name'].setText('Synthetic native pile')
    form.controls['diameter_mm'].setText('400');form.controls['length_m'].setText('10');form.author.setText('Operator')
    assert form.save()
    assert setup.forms['equipment'].controls['name'].text()=='UNSAVED SYNTHETIC DRAFT'
    service.close();window.close()

def test_native_new_project_dialog_and_reopen(tmp_path,monkeypatch):
    from PySide6.QtWidgets import QApplication,QDialog,QLineEdit,QFileDialog,QMessageBox
    from pylemetrics.presentation.shell import MainWindow
    app=QApplication.instance() or QApplication([])
    service=ProjectService(ProjectBackend(tmp_path/'recent.json'),render_setup_pdf)
    window=MainWindow(service)
    errors=[]
    window.error=lambda error:errors.append(str(error))
    def accept(dialog):
        controls=dialog.findChildren(QLineEdit)
        for control,value in zip(controls,['SYNTHETIC NEW','DEMO','Synthetic site','Africa/Lagos','Synthetic author']):control.setText(value)
        return QDialog.DialogCode.Accepted
    monkeypatch.setattr(QDialog,'exec',accept)
    path=tmp_path/'NativeNew.pmetrics'
    monkeypatch.setattr(QFileDialog,'getSaveFileName',lambda *a,**k:(str(path),''))
    window.new_project()
    assert errors == []
    assert service.records('project')[0]['data']['name']=='SYNTHETIC NEW'
    service.close()
    monkeypatch.setattr(QFileDialog,'getExistingDirectory',lambda *a,**k:str(path))
    window.open_project()
    assert service.path==str(path)
    service.close();window.close()

def test_corrupted_evidence_refuses_open_and_archive_size_guard(service,tmp_path,monkeypatch):
    source=tmp_path/'evidence.txt';source.write_text('SYNTHETIC')
    service.attach(source,'Operator')
    backup=tmp_path/'backup.zip';service.backup(backup)
    import pylemetrics.infrastructure.project_store as module
    monkeypatch.setattr(module,'MAX_ARCHIVE_BYTES',1)
    with pytest.raises(ValueError,match='expanded'):service.restore(backup,tmp_path/'TooLarge.pmetrics')
    path=service.path
    row=service.attachments()[0]
    (Path(path)/row['relative_path']).write_text('tampered synthetic content')
    service.close()
    with pytest.raises(ValueError,match='checksum'):service.open(path)

def test_report_journal_recovery_and_external_export_failure(service,tmp_path,monkeypatch):
    activity=service.activities()[0]['id']
    original=service.store.recover
    # report_identity and add_report each recover before stage; interrupt publication.
    def recover():
        if service.store.db.execute('SELECT COUNT(*) FROM operations').fetchone()[0]:
            raise OSError('Synthetic report interruption')
        return original()
    monkeypatch.setattr(service.store,'recover',recover)
    with pytest.raises(OSError,match='pending'):service.generate_report(activity,True)
    path=service.path;service.close();service.open(path)
    assert len(service.reports())==1 and service.reports()[0]['status']=='issued'
    report=service.reports()[0]['id'];before=Path(service.report_path(report)).read_bytes()
    import pylemetrics.infrastructure.project_store as module
    def denied(*args):raise PermissionError('Synthetic denied destination')
    monkeypatch.setattr(module,'atomic_write',denied)
    with pytest.raises(PermissionError):service.save_report_as(report,tmp_path/'denied.pdf')
    assert Path(service.report_path(report)).read_bytes()==before

def test_bad_recent_settings_and_new_validation_do_not_create_directory(tmp_path):
    backend=ProjectBackend(tmp_path/'recent.json')
    backend.settings_path.write_text('[{}, null, "valid.pmetrics"]')
    assert backend.recent()==['valid.pmetrics']
    app=ProjectService(backend,render_setup_pdf)
    with pytest.raises(ValueError,match='author'):
        app.new(tmp_path/'Invalid.pmetrics',{'name':'Synthetic','timezone':'Africa/Lagos'},'')
    assert not (tmp_path/'Invalid.pmetrics').exists()

@pytest.mark.parametrize('value',['nan','inf','-1','not numeric'])
def test_invalid_finite_setup_numbers_rejected(value):
    with pytest.raises(ValueError):validate('pile',{'name':'Synthetic','diameter_mm':value,'length_m':12})

def test_duplicate_identifiers_refused_and_initial_save_failure_recoverable(service,tmp_path):
    pile(service)
    with pytest.raises(ValueError,match='already exists'):
        service.save('pile',{'name':'synthetic p01','diameter_mm':400,'length_m':10},'Operator')
    class ReadOnlyCreate(ProjectBackend):
        def create(self,path):
            store=super().create(path)
            store.db.execute('PRAGMA query_only=ON')
            return store
    app=ProjectService(ReadOnlyCreate(tmp_path/'initial-recent.json'),render_setup_pdf)
    path=tmp_path/'InitialFailure.pmetrics'
    with pytest.raises(OSError,match='Initial setup was not saved'):
        app.new(path,{'name':'Synthetic initial','timezone':'Africa/Lagos'},'Operator')
    assert app.path is None and path.exists()
    app.open(path)
    try:
        assert app.records()==[]
        with pytest.raises(ValueError,match='Complete the project'):pile(app)
        app.save('project',{'name':'Synthetic initial','timezone':'Africa/Lagos'},'Operator')
        assert len(app.activities())==1
    finally:app.close()
