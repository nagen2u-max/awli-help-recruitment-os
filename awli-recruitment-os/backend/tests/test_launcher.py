"""Regressions for a reproducible local runtime."""
import importlib.util
from pathlib import Path
import sys
import pytest

SPEC=importlib.util.spec_from_file_location('awli_local_launcher',Path(__file__).resolve().parents[2]/'scripts/run_local.py')
launcher=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(launcher)

def test_virtualenv_interpreter_symlink_is_preserved(tmp_path):
    executable=tmp_path/'python'
    executable.symlink_to(sys.executable)
    assert launcher.interpreter(str(executable))==executable
    assert str(launcher.interpreter(str(executable)))!=str(executable.resolve())

def test_missing_interpreter_fails_without_installing(tmp_path):
    with pytest.raises(RuntimeError,match='not found'):
        launcher.interpreter(str(tmp_path/'missing'))

def test_unverifiable_pid_is_not_signalled():
    assert launcher.owned_alive({'pid':999999999,'cwd':'/','start_ticks':''}) is False

def test_fresh_postgres_bootstrap_creates_referenced_tables_first():
    import re
    root=Path(__file__).resolve().parents[2]
    sql=(root/'migrations/001_bootstrap.sql').read_text()
    creation={m.group(1):m.start() for m in re.finditer(r'CREATE TABLE (\w+)\s*\(',sql)}
    for match in re.finditer(r'REFERENCES (\w+)\s*\(',sql):
        assert creation[match.group(1)]<match.start(),match.group(1)
    # Preserve the legacy artifact, but never execute it for a fresh database.
    assert '001_bootstrap.sql' in (root/'compose.yaml').read_text()
    assert '001_initial.sql:/' not in (root/'compose.yaml').read_text()
