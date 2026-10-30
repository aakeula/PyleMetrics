"""Qualification claims and installer/source safety contracts."""
from pathlib import Path
from pylemetrics.application.projects import ProjectService
from pylemetrics.application.analysis import AnalysisService
from pylemetrics.application.assessments import AssessmentService
from pylemetrics.infrastructure.project_store import ProjectBackend
from pylemetrics.infrastructure.setup_pdf import render_setup_pdf
from pylemetrics.infrastructure.analysis_exports import export_analysis
from pylemetrics.infrastructure.qualification import qualify

def test_three_full_duration_workflows(tmp_path):
    service=ProjectService(ProjectBackend(tmp_path/'recent.json'),render_setup_pdf)
    service.analysis=AnalysisService(service,export_analysis)
    service.assessments=AssessmentService(service)
    try: results=qualify(service,tmp_path/'qualified')
    finally: service.close()
    assert [r['observations'] for r in results]==[76,85,63]
    assert [r['simulated_seconds'] for r in results]==[65760,43511,28511]
    assert all(r['physical_attendance'] is False for r in results)
    assert not results[0]['deviations']
    assert all('Procedural deviation, not geotechnical failure' in r['deviations'][0] for r in results[1:])

def test_installer_never_deletes_projects_or_closes_capture():
    recipe=(Path(__file__).resolve().parents[1]/'packaging/windows/installer.iss').read_text()
    assert '[UninstallDelete]' not in recipe and '[InstallDelete]' not in recipe
    assert 'CloseApplications=no' in recipe and 'RestartApplications=no' in recipe
    assert 'AppMutex=Local\\PyleMetrics.Preview.Running' in recipe
    assert 'PrivilegesRequired=lowest' in recipe
