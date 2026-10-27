from multiprocessing import freeze_support
from pathlib import Path
import os
import traceback
from pylemetrics.bootstrap import main

if __name__ == "__main__":
    freeze_support()
    try:
        raise SystemExit(main())
    except Exception:
        # Last-resort startup diagnostics outside the installation directory.
        directory = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "PyleMetrics"
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "startup-error.log").write_text(traceback.format_exc(), encoding="utf-8")
        raise
