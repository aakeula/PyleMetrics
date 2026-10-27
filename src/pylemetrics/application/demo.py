from pylemetrics.domain.snapshot import SpikeSnapshot

ROUTES = ("Overview", "Piles & Tests", "Setup", "Protocol", "Live Test", "Readings", "Analysis", "Results & Review", "Reports", "Equipment", "Audit & Files")
SNAPSHOT = SpikeSnapshot()
DESCRIPTIONS = {
    "Overview": "Synthetic demonstration project / DEMO-P01 / DEMO-T01. No project is open or saved.",
    "Piles & Tests": "Pile and test register will arrive with durable projects in Prompt 2.",
    "Setup": "Project, pile, equipment, calibration and baseline forms are planned for Prompt 2.",
    "Protocol": "Schedule preview only: successive gaps 5 / 10 / 15 min correspond to elapsed 0 / 5 / 15 / 30 min. No scheduler is running.",
    "Readings": "Illustrative records only. Capture and corrections are unavailable.",
    "Analysis": "No engineering analysis is implemented. The live-screen curve contains fixed synthetic points.",
    "Results & Review": "Not evaluated. No criteria, conformity, capacity or acceptance conclusion is available.",
    "Reports": "The command-line packaging spike exports one synthetic snapshot to PDF and XLSX. Persisted activity reports begin in Prompt 2.",
    "Equipment": "No equipment or calibration records have been saved.",
    "Audit & Files": "No audit trail or evidence store exists at this stage."
}
