import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True

NATIVE_REPOSITORY = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(NATIVE_REPOSITORY))

from lab.native_disk import resolve_allowed_path
from lab.native_host import audit_launch_environment, native_process_environment

NATIVE_HOST_POLICY = audit_launch_environment()
if not NATIVE_HOST_POLICY["ready"]:
    import json
    print(json.dumps({"state": "blocked_host_policy", "host_policy": NATIVE_HOST_POLICY}, ensure_ascii=False))
    raise SystemExit(2)

NATIVE_PROCESS_ENVIRONMENT = native_process_environment()
for NATIVE_ENVIRONMENT_KEY in tuple(os.environ):
    if NATIVE_ENVIRONMENT_KEY.upper() == "PATH" or NATIVE_ENVIRONMENT_KEY.upper().startswith("LAB_"):
        del os.environ[NATIVE_ENVIRONMENT_KEY]
os.environ["PATH"] = NATIVE_PROCESS_ENVIRONMENT["PATH"]

NATIVE_REPOSITORY = resolve_allowed_path(NATIVE_REPOSITORY, label="native broker repository")
os.chdir(NATIVE_REPOSITORY)

from lab.native.cli import main


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
