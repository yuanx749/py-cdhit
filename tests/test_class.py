from pathlib import Path

import pandas as pd
import pytest

from pycdhit import CDHIT, CommandBase, read_fasta


def test_invalid_name():
    with pytest.raises(ValueError):
        CDHIT(prog="")


def test_help(capsys):
    CDHIT().help()
    assert "Usage" in capsys.readouterr().out


def test_cluster(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PATH", "")
    monkeypatch.delenv("CD_HIT_DIR", raising=False)
    sequences = read_fasta(Path(__file__).parent / "data" / "clusters.fasta")
    command = CDHIT("cd-hit-est").set_options(c=0.9, n=8, T=None, M=None, d=0)
    fasta, clstr = command.cluster(sequences)
    assert "-T" not in command.subprocess.args
    assert "-M" not in command.subprocess.args
    assert command.options == {"c": 0.9, "n": 8, "d": 0}
    assert isinstance(fasta, pd.DataFrame)
    assert isinstance(clstr, pd.DataFrame)
    assert list(fasta.identifier) == ["alpha", "gamma"]
    assert list(clstr.is_representative) == [True, False, True]


def test_clear_options():
    command = CDHIT().set_options(T=4, o="saved")
    command.set_options(T=None, o=None)
    assert command.options == {}


def test_explicit_directory_wins(tmp_path, monkeypatch):
    monkeypatch.setenv("CD_HIT_DIR", str(tmp_path / "environment"))
    command = CDHIT(path=str(tmp_path))
    assert command._prog.parent == tmp_path
    assert CDHIT()._prog.parent == tmp_path / "environment"


def test_custom_command_uses_path():
    assert CommandBase("custom-command")._prog == "custom-command"
