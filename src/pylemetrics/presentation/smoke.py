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
