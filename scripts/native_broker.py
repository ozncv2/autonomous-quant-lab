import os
from pathlib import Path
import sys


NATIVE_REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(NATIVE_REPOSITORY))
os.chdir(NATIVE_REPOSITORY)

from lab.native.cli import main


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
