"""System clock adapter; session identity changes on process startup."""
from datetime import datetime, timezone
from time import monotonic
from uuid import uuid4
from pylemetrics.domain.timing import Stamp

class SystemClock:
    def __init__(self): self.session=str(uuid4())
    def stamp(self): return Stamp(datetime.now(timezone.utc),monotonic(),self.session)
