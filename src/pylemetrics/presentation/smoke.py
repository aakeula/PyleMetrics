"""Developer-only synthetic GUI/storage diagnostic; no dialogs fake a real save."""
import json
from pathlib import Path
from pylemetrics.application.synthetic import populate
from pylemetrics.presentation.setup_workspace import PdfPreview

def project_smoke(app,window,service,destination):
    destination=Path(destination).resolve()
    destination.mkdir(parents=True,exist_ok=False)
    service.new(destination/"Synthetic.pmetrics",{"name":"SYNTHETIC STAGE 2 PROJECT","code":"DEMO-STAGE2","location":"Synthetic site","timezone":"Africa/Lagos"},"Synthetic operator")
    populate(service)
    evidence=destination/"synthetic-evidence.txt"
    evidence.write_text("SYNTHETIC evidence fixture; no real project or calibration data.",encoding="utf-8")
    service.attach(evidence,"Synthetic operator")
    activity=service.activities()[0]["id"]
    service.generate_report(activity)
    report=service.generate_report(activity,True)
    service.save_report_as(report,destination/"setup-issued-copy.pdf")
    window.show_project()
    images=destination/"ui";images.mkdir()
    for width,height in ((1440,900),(1280,720),(900,600)):
        window.resize(width,height)
        window.nav.setCurrentRow(3)
        for index,kind in enumerate(window.setup_workspace.forms):
            window.setup_workspace.tabs.setCurrentIndex(index)
            form=window.setup_workspace.forms[kind]
            if form.selector.count()>1:form.selector.setCurrentIndex(1)
            app.processEvents()
            assert window.grab().save(str(images/f"setup-{kind}-{width}x{height}.png"))
        for index,name in ((1,"overview"),(9,"reports"),(11,"audit")):
            window.nav.setCurrentRow(index);app.processEvents()
            assert window.grab().save(str(images/f"{name}-{width}x{height}.png"))
    preview=PdfPreview(service.report_path(report),window)
    preview.show();app.processEvents()
    from PySide6.QtTest import QTest
    QTest.qWait(750)
    assert preview.document.pageCount()>0
    assert preview.grab().save(str(images/"pdf-preview.png"))
    preview.close()
    service.backup(destination/"synthetic-backup.zip")
    restored=destination/"Restored.pmetrics"
    service.restore(destination/"synthetic-backup.zip",restored)
    records=service.records();reports=service.reports()
    service.close();service.open(restored)
    assert service.records()==records and service.reports()==reports
    service.close()
    window.close()
    (destination/"result.json").write_text(json.dumps({"records":len(records),"reports":len(reports),"captures":len(list(images.glob("*.png"))),"backup_restore":"passed","preview_pages":preview.document.pageCount()}),encoding="utf-8")

def protocol_smoke(app,window,service,destination):
    from pylemetrics.application.protocols import profile
    from PySide6.QtTest import QTest
    destination=Path(destination).resolve();destination.mkdir(parents=True,exist_ok=False)
    stamp=service.clock.stamp()
    assert stamp.utc.utcoffset().total_seconds()==0 and stamp.session and stamp.monotonic>0
    service.new(destination/"Synthetic.pmetrics",dict(name="SYNTHETIC STAGE 3 PROJECT",timezone="Africa/Lagos"),"Synthetic operator")
    populate(service)
    test=service.records("test")[0]
    records=[]
    for name in ("Arowojobe","CHARVET","CHARVET five-minute unloading user variant"):
        data=profile(name,float(test["data"]["swl_kn"]))
        data.update(name="SYNTHETIC "+data["name"],test_id=test["id"],maximum_hold_confirmed=True,
                    confirmed_maximum_minutes=max(s["hold_minutes"] for s in data["stages"]),
                    confirmed_peak_holds=[dict(cycle=s["cycle"],target_kn=s["target_kn"],hold_minutes=s["hold_minutes"]) for s in data["stages"] if s["branch"]=="peak"],
                    confirmation_note="Synthetic reviewed planning example only; no standards approval")
        service.save("protocol",data,"Synthetic operator")
        records.append(next(r for r in service.records("protocol") if r["data"]["name"]==data["name"]))
    first=records[0]
    activity=next(a for a in service.activities() if a["entity_id"]==first["id"])
    report_id=service.generate_report(activity["id"],True)
    service.save_report_as(report_id,destination/"protocol-issued-copy.pdf")
    service.export_protocol_table(report_id,destination/"protocol-issued-table.csv")
    window.show_project();window.nav.setCurrentRow(4)
    widget=window.protocol_workspace;scroll=window.stack.widget(4)
    images=destination/"ui";images.mkdir()
    for width,height in ((1440,900),(1280,720),(900,600)):
        window.resize(width,height);app.processEvents()
        assert window.width()==width and window.height()==height
        for index,record in enumerate(records):
            widget.current=record;widget.load_data(record["data"])
            assert widget.resolve(),widget.feedback.text()
            for section in ("top","stages","resolved"):
                if section=="top":scroll.verticalScrollBar().setValue(0)
                elif section=="stages":scroll.ensureWidgetVisible(widget.stages,0,0)
                else:scroll.verticalScrollBar().setValue(scroll.verticalScrollBar().maximum())
                app.processEvents()
                assert window.grab().save(str(images/f"profile-{index}-{section}-{width}x{height}.png"))
    dialog=PdfPreview(service.report_path(report_id),window);dialog.show();app.processEvents();QTest.qWait(750)
    pages=dialog.document.pageCount();assert pages>0
    assert dialog.grab().save(str(images/"protocol-preview.png"));dialog.close()
    service.backup(destination/"synthetic-protocol-backup.zip")
    restored=destination/"Restored.pmetrics";service.restore(destination/"synthetic-protocol-backup.zip",restored)
    original=service.records("protocol");service.close();service.open(restored)
    assert service.records("protocol")==original and len(service.reports())==1
    service.close();window.close()
    (destination/"result.json").write_text(json.dumps(dict(protocols=3,reports=1,preview_pages=pages,
        captures=len(list(images.glob("*.png"))),backup_restore="passed")),encoding="utf-8")

def live_smoke(app,window,service,destination):
    """Real native callbacks and DB/files with a clearly synthetic accelerated clock."""
    from copy import deepcopy
    from pylemetrics.application.synthetic import capture_clock
    from pylemetrics.application.protocols import profile
    from PySide6.QtTest import QTest
    from PySide6.QtCore import Qt,QDateTime
    import time
    destination=Path(destination).resolve();destination.mkdir(parents=True,exist_ok=False)
    service.new(destination/"Synthetic.pmetrics",dict(name="SYNTHETIC STAGE 4 CAPTURE",timezone="Africa/Lagos"),"Synthetic operator")
    populate(service)
    gauges=service.records("gauges")[0];data=deepcopy(gauges["data"])
    for channel in data["channels"]:channel["baseline_mm"]="10"
    service.save("gauges",data,"Synthetic operator",gauges["id"],1,"Synthetic test-wide baselines")
    config=profile("Arowojobe");config.update(name="SYNTHETIC SHORT CAPTURE PLAN",profile="Custom synthetic accelerated diagnostic",
        test_id=service.records("test")[0]["id"],maximum_hold_confirmed=True,confirmed_maximum_minutes=1,
        confirmation_note="Synthetic short stages for diagnostic only; not a field procedure",basis="Synthetic shortened two-stage diagnostic")
    config["stages"]=[dict(cycle=1,branch="peak",target_kn=300,hold_minutes=1,pattern="gaps",intervals_minutes=[.1,.9],pattern_note="Synthetic checkpoints only"),
        dict(cycle=1,branch="zero_recovery",target_kn=0,hold_minutes=1,pattern="gaps",intervals_minutes=[.1,.9],pattern_note="Synthetic shortened recovery")]
    config["confirmed_peak_holds"]=[dict(cycle=1,target_kn=300,hold_minutes=1)]
    protocol=service.save("protocol",config,"Synthetic operator")
    clock=capture_clock();service.clock=clock;service.live.clock=clock
    window.show_project();live=service.live
    live.start(protocol["id"],gauges["id"],service.records("calibration")[0]["id"],"Synthetic operator",True,"Synthetic allow excluded gauge with reason")
    live.action("target_reached","Synthetic actual peak target")
    window.nav.setCurrentRow(5);widget=window.live_workspace;widget.configure()
    for field,value in zip(widget.gauges,("10.1","10.2","10.3","10.4")):field.setText(value)
    widget.slot.setCurrentIndex(widget.slot.findData(0));widget.load.setText("300");widget.notes.setText("SYNTHETIC immediate observation")
    assert widget.save(),widget.feedback.text()
    clock.advance(20);widget.new_entry()
    for field,value in zip(widget.gauges,("10.2","10.3","10.4","10.5")):field.setText(value)
    widget.slot.setCurrentIndex(widget.slot.findData(1));widget.load.setText("300");widget.notes.setText("SYNTHETIC late observation after midnight")
    assert widget.save(),widget.feedback.text()
    live.action("peak_observation_complete","Synthetic actual last peak observation complete")
    clock.advance(181);live.action("unloading_begun","Synthetic 181-second procedural overrun; not geotechnical failure")
    clock.advance(9);live.action("target_reached","Synthetic zero load target confirmed separately")
    clock.advance(10);widget.new_entry()
    for field,value in zip(widget.gauges,("10.05","10.06","10.07","10.08")):field.setText(value)
    widget.excluded[3].setChecked(True);widget.exclusion_reason.setText("SYNTHETIC channel fault");widget.load.setText("0");widget.notes.setText("SYNTHETIC recovery with explicit exclusion")
    assert widget.save(),widget.feedback.text()
    live.last_pulse=clock.stamp()
    images=destination/"ui";images.mkdir()
    for width,height in ((1440,900),(1280,720),(900,600)):
        window.resize(width,height);app.processEvents();assert window.width()==width and window.height()==height
        window.nav.setCurrentRow(5);scroll=window.stack.widget(5)
        for section in ("top","entry","bottom"):
            if section=="top":scroll.verticalScrollBar().setValue(0)
            elif section=="entry":scroll.ensureWidgetVisible(widget.capture_group,0,0)
            else:scroll.verticalScrollBar().setValue(scroll.verticalScrollBar().maximum())
            app.processEvents();assert window.grab().save(str(images/f"live-{section}-{width}x{height}.png"))
        for index,name in ((1,"overview-active-banner"),(6,"readings"),(9,"reports")):
            window.nav.setCurrentRow(index);app.processEvents()
            assert window.grab().save(str(images/f"{name}-{width}x{height}.png"))
    activity=service.activities()[0]["id"];job=service.begin_report(activity,True)
    deadline=time.monotonic()+20
    while job not in service.jobs.poll() and time.monotonic()<deadline:app.processEvents();QTest.qWait(10)
    assert service.jobs.finished[job]["status"]=="saved",service.jobs.finished[job]
    report=service.jobs.finished[job]["result"]
    service.save_report_as(report,destination/"capture-issued-copy.pdf")
    preview=PdfPreview(service.report_path(report),window);preview.show();app.processEvents();QTest.qWait(750)
    pages=preview.document.pageCount();assert pages>0
    assert preview.grab().save(str(images/"capture-pdf-preview.png"));preview.close()
    reading_count=len(live.readings());path=service.path;service.close();service.open(path)
    clock.session="synthetic-restarted";clock.advance(61);live.discover();live.resume("Synthetic recovery operator","SYNTHETIC physical load unchanged; UTC estimates acknowledged")
    assert live.view()["uncertainty"] and len(live.readings())==reading_count
    service.backup(destination/"synthetic-live-backup.zip")
    service.restore(destination/"synthetic-live-backup.zip",destination/"Restored.pmetrics")
    service.close();window.close()
    (destination/"result.json").write_text(json.dumps(dict(readings=reading_count,reports=1,preview_pages=pages,
        captures=len(list(images.glob("*.png"))),recovery="uncertain anchors preserved",backup_restore="passed",turnaround_seconds=181)),encoding="utf-8")
