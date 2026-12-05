import gzip
from pathlib import Path
from subprocess import CompletedProcess

import pytest

import pycdhit

DATA = Path(__file__).parent / "data"
# Three synthetic 90-base sequences; alpha and beta are identical.
FASTA = DATA / "clusters.fasta"


@pytest.fixture(autouse=True)
def isolated_programs(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PATH", "")
    monkeypatch.delenv("CD_HIT_DIR", raising=False)
    monkeypatch.delenv("CD_HIT_AUXTOOLS_DIR", raising=False)


def test_omit_none_options():
    res = pycdhit.cd_hit_est(i=FASTA, o="out", T=None)
    assert "-T" not in res.args


def test_gzip_openmp(tmp_path):
    source = tmp_path / "input with spaces.fa.gz"
    source.write_bytes(gzip.compress(FASTA.read_bytes()))
    output = tmp_path / "cluster results"
    res = pycdhit.cd_hit_est(i=source, o=output, T=2, M=512)
    assert isinstance(res, CompletedProcess)
    assert "(+OpenMP)" in res.stdout
    # Bioconda linux-64 cd-hit 4.8.1 h5ca1c30_13, -T 2 -M 512.
    assert (tmp_path / "cluster results.clstr").read_text() == (
        DATA / "clusters.clstr"
    ).read_text()
    assert list(pycdhit.read_fasta(output).identifier) == ["alpha", "gamma"]


@pytest.mark.parametrize(
    "run",
    [
        pycdhit.cd_hit,
        pycdhit.cd_hit_454,
        pycdhit.cd_hit_dup,
        pycdhit.cd_hit_lap,
    ],
)
def test_representatives(run):
    run(i=FASTA, o="out")
    assert list(pycdhit.read_fasta("out").identifier) == ["alpha", "gamma"]
    records = pycdhit.read_clstr("out.clstr")
    assert list(zip(records.identifier, records.cluster)) == [
        ("alpha", 0),
        ("beta", 0),
        ("gamma", 1),
    ]


@pytest.mark.parametrize("run", [pycdhit.cd_hit_2d, pycdhit.cd_hit_est_2d])
def test_two_databases(run):
    sequences = pycdhit.read_fasta(FASTA)
    pycdhit.write_fasta("reference.fa", sequences.iloc[:1])
    run(i="reference.fa", i2=FASTA, o="out")
    assert list(pycdhit.read_fasta("out").identifier) == ["gamma"]


def test_divide():
    pycdhit.cd_hit_div(i=FASTA, o="split", div=2)
    assert list(pycdhit.read_fasta("split-0").identifier) == ["alpha", "beta"]
    assert list(pycdhit.read_fasta("split-1").identifier) == ["gamma"]
    with pytest.warns(UserWarning, match="Warning"):
        pycdhit.cd_hit_div(i=FASTA, o="unused", div=1)


@pytest.mark.parametrize(
    ("run", "variable"),
    [
        (pycdhit.cd_hit, "CD_HIT_DIR"),
        (pycdhit.cd_hit_lap, "CD_HIT_AUXTOOLS_DIR"),
    ],
)
def test_directory_override(run, variable, monkeypatch, tmp_path):
    directory = tmp_path / "missing"
    monkeypatch.setenv(variable, str(directory))
    with pytest.raises(FileNotFoundError):
        run(i=FASTA, o="out")
