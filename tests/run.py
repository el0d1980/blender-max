# SPDX-License-Identifier: GPL-3.0-or-later
"""Validate, install and exercise a packaged MaxFlow extension in a fresh profile."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile


def run(*args):
    result = subprocess.run([options.blender, "--offline-mode", *args], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, errors="replace", timeout=180)
    print(result.stdout, flush=True)
    result.check_returncode()
    if "Traceback (most recent call last)" in result.stdout:
        raise SystemExit("Blender reported a Python error")
    return result.stdout


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("archive", type=Path)
parser.add_argument("--blender", default="blender")
parser.add_argument("--gpu-backend")
options = parser.parse_args()

with tempfile.TemporaryDirectory(prefix="maxflow-") as profile:
    env = dict(os.environ, BLENDER_USER_RESOURCES=profile, TEMP=profile,
               TMP=profile, TMPDIR=profile)
    cli = ["-b", "--factory-startup", "--command", "extension"]
    run(*cli, "validate", options.archive.resolve())
    run(*cli, "install-file", "-r", "user_default", "-e", options.archive.resolve())
    run("-b", "--python-exit-code", "1", "--python", Path(__file__).with_name("modeling.py"))
    gpu = ["--gpu-backend", options.gpu_backend] if options.gpu_backend else []
    log = run(*gpu, "-noaudio", "-p", "30", "50", "1500", "960",
              "--python-exit-code", "1", "--python", Path(__file__).with_name("smoke.py"))
    if "MaxFlow smoke test passed" not in log:
        raise SystemExit("MaxFlow smoke test did not finish")
