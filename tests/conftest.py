import os
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("COUSIN_SPRITE", "perfect-cousin")


@pytest.fixture(autouse=True)
def own_data(tmp_path, monkeypatch):
    """Every test gets an empty Sprite with Sami's papers on it, and no internet."""
    from cousin import config
    monkeypatch.setattr(config, "DATA", tmp_path)
    shutil.copytree(ROOT / "papers", tmp_path / "papers")
