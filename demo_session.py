"""A disposable SQLite workspace; no shared mutable database or cached session."""
from tempfile import TemporaryDirectory
from pathlib import Path
from database import initialize
from lifecycle import migrate

class DemoSession:
    def __init__(self):
        self._directory = TemporaryDirectory(prefix='project_d_demo_')
        self.path = Path(self._directory.name) / 'demo.db'
        initialize(self.path)
        migrate(self.path)

    def close(self):
        self._directory.cleanup()
