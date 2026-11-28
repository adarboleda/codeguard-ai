"""The mutation stage uses the CG-18 evaluator: INVALID is never a detection (PA 06/07)."""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codeguard.adapters.ledger import JsonlLedger
from codeguard.adapters.mutation.evaluator import BaselineNotGreenError
from codeguard.application.run_pipeline import run_mutation_stage
from codeguard.cli.main import app
from codeguard.domain import ProposalSourceKind
from codeguard.domain.ledger import LedgerEntry, ProposalStatus

REFERENCE_DIR = Path(__file__).resolve().parents[2] / "reference"
TIMEOUT = 60.0

GOOD_TEST = """\
from sciref.numeric import clamp


def test_clamp_above_hi() -> None:
    assert clamp(15, 0, 10) == 10.0
"""
WRONG_TEST = GOOD_TEST.replace("== 10.0", "== 999.0")

CATALOG = """\
version: 1
package: sciref
mutants:
  - id: M1
    function: clamp
    original: "return float(hi)"
    mutated: "return float(lo)"
    status: killable
  - id: X1
    function: clamp
    original: "return float(hi)"
    mutated: "return float(hi))"
    status: killable
  - id: E1
    function: clamp
    original: "if x < lo:"
    mutated: "if x <= lo:"
    status: equivalent
"""


def _run_dir(tmp_path: Path, test_code: str) -> Path:
    run_dir = tmp_path / "run"
    (run_dir / "proposals").mkdir(parents=True)
    (run_dir / "proposals" / "test_clamp_ok.py").write_text(test_code, encoding="utf-8")
    entry = LedgerEntry(
        proposal_id="p1",
        case_ids=("CL-03",),
        source=ProposalSourceKind.TEMPLATE,
        target="sciref.numeric.clamp",
        file_name="test_clamp_ok.py",
        status=ProposalStatus.VALID,
        reason=None,
        detail="",
        rule_name="",
        code_sha256="0" * 64,
    )
    JsonlLedger().write([entry], run_dir)
    return run_dir


@pytest.fixture
def catalog(tmp_path: Path) -> Path:
    path = tmp_path / "catalog.yaml"
    path.write_text(CATALOG, encoding="utf-8")
    return path


def test_each_mutant_gets_the_status_the_plan_requires(tmp_path: Path, catalog: Path) -> None:
    run_dir = _run_dir(tmp_path, GOOD_TEST)

    report = run_mutation_stage(run_dir, catalog, REFERENCE_DIR, TIMEOUT)

    by_id = {item.mutant_id: item for item in report.outcomes}
    assert {mid: item.status for mid, item in by_id.items()} == {
        "M1": "KILLED",
        "X1": "INVALID",  # breaks the import of sciref: not a defect the tests detected
        "E1": "EQUIVALENT",
    }
    assert (report.killed, report.survived, report.valid_denominator) == (1, 0, 1)
    assert (report.equivalent, report.invalid) == (1, 1)


def test_the_test_that_killed_a_mutant_is_recorded(tmp_path: Path, catalog: Path) -> None:
    run_dir = _run_dir(tmp_path, GOOD_TEST)

    run_mutation_stage(run_dir, catalog, REFERENCE_DIR, TIMEOUT)

    rows = {row["mutant_id"]: row for row in json.loads((run_dir / "mutants.json").read_text())}
    assert rows["M1"]["killed_by"] == ["tests/test_clamp_ok.py::test_clamp_above_hi"]
    assert rows["M1"]["detail"] == "detectado por fallo de prueba"
    assert rows["X1"]["killed_by"] == []
    assert "error" in rows["X1"]["detail"]
    assert rows["X1"]["failed"] > 0  # the suite errored, yet the mutant is not a detection


def test_rows_keep_the_fields_the_html_and_csv_readers_use(tmp_path: Path, catalog: Path) -> None:
    run_dir = _run_dir(tmp_path, GOOD_TEST)

    run_mutation_stage(run_dir, catalog, REFERENCE_DIR, TIMEOUT)

    rows = {row["mutant_id"]: row for row in json.loads((run_dir / "mutants.json").read_text())}
    for row in rows.values():
        assert {
            "function",
            "status",
            "exit_code",
            "timed_out",
            "failed",
            "duration_seconds",
        } <= set(row)
    equivalent = rows["E1"]  # not executed: no exit code, no failures, no time
    assert (equivalent["exit_code"], equivalent["failed"], equivalent["duration_seconds"]) == (
        None,
        0,
        0.0,
    )


def test_a_failing_baseline_stops_before_any_mutant_runs(tmp_path: Path, catalog: Path) -> None:
    run_dir = _run_dir(tmp_path, WRONG_TEST)

    with pytest.raises(BaselineNotGreenError, match="la línea base no está verde"):
        run_mutation_stage(run_dir, catalog, REFERENCE_DIR, TIMEOUT)

    assert not (run_dir / "mutants.json").exists()
    assert not (run_dir / "mutants" / "M1").exists()


def test_standalone_mutate_command_also_requires_a_green_baseline(
    tmp_path: Path, catalog: Path
) -> None:
    run_dir = _run_dir(tmp_path, WRONG_TEST)

    result = CliRunner().invoke(
        app,
        [
            "mutate",
            "--run-id",
            run_dir.name,
            "--out",
            str(run_dir.parent),
            "--catalog",
            str(catalog),
            "--reference-dir",
            str(REFERENCE_DIR),
        ],
    )

    assert result.exit_code == 1
    assert "Error de mutación: la línea base no está verde" in result.output


def test_mutate_command_reports_the_explicit_denominator(tmp_path: Path, catalog: Path) -> None:
    run_dir = _run_dir(tmp_path, GOOD_TEST)

    result = CliRunner().invoke(
        app,
        [
            "mutate",
            "--run-id",
            run_dir.name,
            "--out",
            str(run_dir.parent),
            "--catalog",
            str(catalog),
            "--reference-dir",
            str(REFERENCE_DIR),
        ],
    )

    assert result.exit_code == 0, result.output
    assert (
        "1/1 detectados (0 sobrevivientes, 1 equivalente(s) aparte, 1 inválido(s), 0 timeouts)"
        in result.output
    )
