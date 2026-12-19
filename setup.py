from pathlib import Path
from shutil import copy2

from setuptools import setup
from setuptools.command.build_py import build_py


class BuildPythonWithNarrationPreset(build_py):
    def run(self):
        super().run()
        source_preset = Path(__file__).resolve().parent / "config" / "narration.json"
        packaged_resources = Path(self.build_lib) / "viet_voice" / "resources"
        packaged_resources.mkdir(parents=True, exist_ok=True)
        copy2(source_preset, packaged_resources / "narration.json")


setup(cmdclass={"build_py": BuildPythonWithNarrationPreset})
