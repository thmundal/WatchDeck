import os
import tempfile
from pathlib import Path

_tmp = Path(tempfile.mkdtemp(prefix="watchdeck-test-"))
os.environ["DB_PATH"] = str(_tmp / "test.db")
os.environ["TMDB_API_KEY"] = ""
