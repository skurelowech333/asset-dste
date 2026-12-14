"""Standard paths for mission-run artifacts."""

from pathlib import Path


class ArtifactStore:
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        self.directory.mkdir(parents=True, exist_ok=True)

    @property
    def solution(self):
        return self.directory / "solution.csv"

    @property
    def report(self):
        return self.directory / "solution.report.json"

    @property
    def manifest(self):
        return self.directory / "run.manifest.json"

    def continuation_stage(self, value):
        return self.directory / f"continuation_scale_{float(value):g}.csv"
