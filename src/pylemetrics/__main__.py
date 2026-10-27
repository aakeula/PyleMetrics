from multiprocessing import freeze_support
from pylemetrics.bootstrap import main

if __name__ == "__main__":
    freeze_support()
    raise SystemExit(main())
