from collections.abc import Callable
from pathlib import Path
import os
import subprocess
import sys
from time import monotonic

import pytest


@pytest.fixture(scope="session")
def installed_cli() -> Callable[..., subprocess.CompletedProcess[str]]:
    executable = Path(sys.executable).with_name("rollpilot")
    if os.name == "nt":
        executable = executable.with_suffix(".exe")
    if not executable.is_file():
        pytest.fail("Install the project before running CLI checks (uv sync --locked).")

    def invoke(
        *args: str | Path, profile: Path | None = None, timings: list[float] | None = None
    ) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env["PATH"] = os.defpath
        env.pop("PYTHONPATH", None)
        env.pop("ROLLPILOT_PROFILE", None)
        if profile is not None:
            env["ROLLPILOT_PROFILE"] = str(profile)
        command = [str(executable), *(str(arg) for arg in args)]
        started = monotonic()
        try:
            return subprocess.run(
                command, env=env, capture_output=True, encoding="utf-8",
                check=False, timeout=30,
            )
        finally:
            if timings is not None:
                timings.append(monotonic() - started)

    return invoke
