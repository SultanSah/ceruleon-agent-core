"""Verify the official v0.2.0 ZIP using Python 3.10+ and the standard library."""
import hashlib
import io
import json
import platform
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

EXPECTED = "ca516705f32a585a4ade9a3e352a2d6ae993c7d81ef2d90cbdd912fbd06f663c"


def main():
    data = Path(sys.argv[1]).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    result = dict(os=platform.system(), python=platform.python_version(),
                  sha256=digest, verified=digest == EXPECTED, tests={})
    if result["verified"]:
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                archive.extractall(tmp)
            root = Path(tmp) / "CERULEON-Agent-Core-v0.2.0"
            for name, args, count in [
                ("studio", ["studio/test_studio.py"], 12),
                ("research", ["-m", "unittest", "test_analysis", "test_study"], 9),
            ]:
                try:
                    run = subprocess.run([sys.executable, "-E", "-s", "-B", "-X", "utf8", *args],
                                         cwd=root, capture_output=True, timeout=90)
                    output = run.stderr.decode("utf8", "replace")
                    ok = (run.returncode == 0 and f"Ran {count} tests in " in output
                          and output.strip().endswith("OK"))
                    if not ok:
                        print(output, file=sys.stderr)
                    result["tests"][name] = dict(expected=count, passed=ok)
                except subprocess.TimeoutExpired:
                    result["tests"][name] = dict(passed=False, timeout=True)
    result["passed"] = result["verified"] and all(t["passed"] for t in result["tests"].values())
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
