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
