import argparse
import sys
from multiprocessing import freeze_support
from importlib.resources import files
from pathlib import Path

def cli_main():
    freeze_support()
    return main()

def main():
    from pylemetrics.infrastructure.install_guard import hold_install_guard
    hold_install_guard()
    parser = argparse.ArgumentParser(description="PyleMetrics stage 10 development preview")
    parser.add_argument('--qualification-smoke',type=Path,help='Run three full-duration SYNTHETIC FakeClock profile workflows in a NEW folder')
    parser.add_argument('--alarm-smoke',type=Path,help='Observe a short real awake countdown and Qt sound dispatch in a NEW folder')
    parser.add_argument('--operator-smoke',type=Path,help='Create NEW synthetic native operator audit evidence and exit')
    parser.add_argument("--spike", type=Path, help="Write synthetic PDF/XLSX packaging samples and exit")
    parser.add_argument("--smoke", type=Path, help="Capture UI at multiple sizes and exit")
    parser.add_argument("--project-smoke", type=Path, help="Create a NEW synthetic project diagnostic directory, verify setup/report/backup and exit")
    parser.add_argument("--protocol-smoke", type=Path, help="Create a NEW synthetic protocol diagnostic directory and exit")
    parser.add_argument("--live-smoke",type=Path,help="Create a NEW synthetic live-capture diagnostic directory and exit")
    parser.add_argument('--import-smoke',type=Path,help='Create a NEW synthetic historical-import diagnostic directory and exit')
    parser.add_argument('--analysis-smoke',type=Path,help='Create a NEW synthetic analysis diagnostic directory and exit')
    parser.add_argument('--assessment-smoke',type=Path,help='Create a NEW synthetic criteria/review diagnostic directory and exit')
    parser.add_argument('--report-smoke',type=Path,help='Create NEW paired field/complete report diagnostics and exit')
    args = parser.parse_args()
    if args.qualification_smoke:
        from pylemetrics.infrastructure.qualification import qualify
        from pylemetrics.infrastructure.project_store import ProjectBackend
        from pylemetrics.infrastructure.setup_pdf import render_setup_pdf
        from pylemetrics.application.projects import ProjectService
        from pylemetrics.application.analysis import AnalysisService
        from pylemetrics.application.assessments import AssessmentService
        from pylemetrics.infrastructure.analysis_exports import export_analysis
        service=ProjectService(ProjectBackend(args.qualification_smoke.resolve().parent/'qualification-recent.json'),render_setup_pdf)
        service.analysis=AnalysisService(service,export_analysis)
        service.assessments=AssessmentService(service)
        try:qualify(service,args.qualification_smoke)
        finally:service.close()
        return 0
    if args.spike:
        from pylemetrics.infrastructure.exports import export_spike
        export_spike(args.spike)
        return 0
    from PySide6.QtWidgets import QApplication
    from pylemetrics.presentation.shell import MainWindow
    app = QApplication(sys.argv[:1])
    app.setApplicationName("PyleMetrics")
    app.setStyle("Fusion")
    app.setStyleSheet(files("pylemetrics.resources").joinpath("theme.qss").read_text())
    import os
    from pylemetrics.application.projects import ProjectService
    from pylemetrics.infrastructure.project_store import ProjectBackend
    from pylemetrics.infrastructure.setup_pdf import render_setup_pdf
    from pylemetrics.infrastructure.clock import SystemClock
    from pylemetrics.infrastructure.power import SleepLease
    from pylemetrics.infrastructure.jobs import Jobs
    from pylemetrics.application.live import LiveService
    from pylemetrics.application.imports import ImportService
    from pylemetrics.infrastructure.import_files import ImportFiles
    from pylemetrics.application.analysis import AnalysisService
    from pylemetrics.infrastructure.analysis_exports import export_analysis
    from pylemetrics.application.assessments import AssessmentService
    settings = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "PyleMetrics" / "recent.json"
    if args.project_smoke:
        settings = args.project_smoke.resolve().parent / "stage2-smoke-recent.json"
    if args.protocol_smoke:
        settings = args.protocol_smoke.resolve().parent / "stage3-smoke-recent.json"
    if args.live_smoke:settings=args.live_smoke.resolve().parent/"stage4-smoke-recent.json"
    if args.import_smoke:settings=args.import_smoke.resolve().parent/'stage5-smoke-recent.json'
    if args.analysis_smoke:settings=args.analysis_smoke.resolve().parent/'stage6-smoke-recent.json'
    if args.assessment_smoke:settings=args.assessment_smoke.resolve().parent/'stage7-smoke-recent.json'
    if args.report_smoke:settings=args.report_smoke.resolve().parent/'stage8-smoke-recent.json'
    if args.operator_smoke:settings=args.operator_smoke.resolve().parent/'stage9-smoke-recent.json'
    if args.alarm_smoke:settings=args.alarm_smoke.resolve().parent/'alarm-smoke-recent.json'
    service = ProjectService(ProjectBackend(settings), render_setup_pdf, SystemClock())
    service.jobs=Jobs()
    service.live=LiveService(service,service.clock,SleepLease())
    service.imports=ImportService(service,ImportFiles())
    service.analysis=AnalysisService(service,export_analysis)
    service.assessments=AssessmentService(service)
    app.aboutToQuit.connect(service.jobs.close)
    app.aboutToQuit.connect(service.live.power.release)
    window = MainWindow(service)
    from pylemetrics.infrastructure.display import high_contrast_enabled
    window.high_contrast_action.setChecked(high_contrast_enabled())
    window.show()
    if args.alarm_smoke:
        from pylemetrics.presentation.alarm_smoke import alarm_smoke
        alarm_smoke(app,window,service,args.alarm_smoke)
        return 0
    if args.operator_smoke:
        from pylemetrics.presentation.operator_smoke import operator_smoke
        operator_smoke(app,window,service,args.operator_smoke)
        return 0
    if args.report_smoke:
        from pylemetrics.presentation.report_smoke import report_smoke
        report_smoke(app,window,service,args.report_smoke)
        return 0
    if args.assessment_smoke:
        from pylemetrics.presentation.assessment_smoke import assessment_smoke
        assessment_smoke(app,window,service,args.assessment_smoke)
        return 0
    if args.analysis_smoke:
        from pylemetrics.presentation.analysis_smoke import analysis_smoke
        analysis_smoke(app,window,service,args.analysis_smoke)
        return 0
    if args.import_smoke:
        from pylemetrics.infrastructure.synthetic_imports import write_layouts
        from pylemetrics.presentation.import_smoke import import_smoke
        if args.import_smoke.exists():raise ValueError('Choose a NEW import diagnostic directory')
        paths=write_layouts(args.import_smoke/'sources')
        import_smoke(app,window,service,args.import_smoke,paths)
        return 0
    if args.live_smoke:
        from pylemetrics.presentation.smoke import live_smoke
        live_smoke(app,window,service,args.live_smoke)
        return 0
    if args.protocol_smoke:
        from pylemetrics.presentation.smoke import protocol_smoke
        protocol_smoke(app,window,service,args.protocol_smoke)
        return 0
    if args.project_smoke:
        from pylemetrics.presentation.smoke import project_smoke
        project_smoke(app, window, service, args.project_smoke)
        return 0
    if args.smoke:
        args.smoke.mkdir(parents=True, exist_ok=True)
        for width, height in ((1440, 900), (1280, 720), (900, 600)):
            window.resize(width, height)
            for index, route in enumerate(("start", "overview", "piles", "setup", "protocol", "live", "readings", "analysis", "results", "reports", "equipment", "audit")):
                window.nav.setCurrentRow(index)
                app.processEvents()
                assert window.stack.currentIndex() == index
                if not window.grab().save(str(args.smoke / f"{route}-{width}x{height}.png")):
                    raise OSError("Could not save UI smoke capture")
                if route == "live":
                    scroll = window.stack.currentWidget()
                    scroll.verticalScrollBar().setValue(scroll.verticalScrollBar().maximum())
                    app.processEvents()
                    if not window.grab().save(str(args.smoke / f"{route}-bottom-{width}x{height}.png")):
                        raise OSError("Could not save scrolled UI smoke capture")
                    scroll.verticalScrollBar().setValue(0)
        window.close()
        return 0
    return app.exec()
