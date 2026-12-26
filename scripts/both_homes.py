"""Development only. Opens both homes on a laptop: http://localhost:8180 is yours, http://localhost:8280 is his."""
import os
import runpy
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if len(sys.argv) > 1:  # one home
    name, port = sys.argv[1], int(sys.argv[2])
    os.environ |= {"COUSIN_SPRITE": name, "COUSIN_DATA": str(ROOT / "data" / name), "PORT": str(port), "FAMILY_PORT": str(port + 1), "COUSIN_URL": "http://127.0.0.1:8281"}
    for line in Path(os.environ["COUSIN_ENV"]).read_text(encoding="utf-8-sig").splitlines():
        if "=" in line and not line.startswith("#"):
            os.environ.setdefault(*[part.strip() for part in line.split("=", 1)])
    sys.path.insert(0, str(ROOT))
    runpy.run_module("cousin", run_name="__main__")
else:
    homes = [subprocess.Popen([sys.executable, __file__, name, port], cwd=ROOT) for name, port in (("perfect-home", "8180"), ("perfect-cousin", "8280"))]
    [home.wait() for home in homes]
