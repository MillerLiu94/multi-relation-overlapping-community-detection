import json
import os
import subprocess
import venv
from pathlib import Path

import pytest


@pytest.mark.skipif(os.name != 'nt', reason='Windows virtual environment launcher')
def test_worker_completes_when_started_through_windows_venv(tmp_path):
    environment = tmp_path / 'venv'
    venv.create(environment, system_site_packages=True)
    python = environment / 'Scripts' / 'python.exe'
    root = Path(__file__).resolve().parents[1]
    snapshot = root / 'tests' / 'fixtures' / 'reference.ttl'
    output, stage = tmp_path / 'result.json', tmp_path / 'stage'
    result = subprocess.run([str(python), '-m', 'app.lattices.worker', str(snapshot),
                             str(output), str(stage), str(os.getpid())],
                            cwd=root, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    assert set(json.loads(output.read_text(encoding='utf-8'))) == {'people', 'courses', 'communities'}
