from dataclasses import dataclass

@dataclass(frozen=True)
class SetupReportSnapshot:
    """Immutable report contract; activity_json freezes the complete saved cutoff."""
    report_id: str
    report_revision: int
    generated_at: str
    status: str
    activity_json: str
    warning: str = "Setup record only. No live test, interpretation or standard conformity."
    format_version: int = 1

    def __post_init__(self):
        if self.status not in ("draft", "issued") or self.report_revision < 1:
            raise ValueError("Invalid report revision/status")
