from dataclasses import dataclass

@dataclass(frozen=True)
class SpikeSnapshot:
    identity: str = "SYNTHETIC-SPIKE-001"
    # Fixed illustrative values, not observations or calculated engineering results.
    points: tuple = ((0.0, 0.0), (50.0, 0.24), (100.0, 0.61), (50.0, 0.42), (0.0, 0.18))
    gauges: tuple = (0.20, 0.24, 0.26, 0.26)
