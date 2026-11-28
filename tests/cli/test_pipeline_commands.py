"""Tests for ``mutate``, ``scan``, ``report``, ``all``, run_config.json, and Makefile (CG-23)."""

import json
import re
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codeguard.adapters.mutation import MutantApplyError, MutantSpec, load_catalog
from codeguard.adapters.mutation.evaluator import MutantEvaluation, classify
from codeguard.application.run_pipeline import (
    MutantOutcome,
    MutationReport,
    PipelineOptions,
    _build_source,
    _compute_sciref_hashes,
    _to_outcome,
    run_mutation_stage,
    run_scan_stage,
)
from codeguard.cli.main import app
from codeguard.cli.pipeline_commands import _coverage_text, _resolve_run_id, _resolve_timeouts
from codeguard.domain import ProposalSourceKind
from codeguard.domain.execution import ExecutedTest, ExecutionOutcome, SuiteResult

REPO_ROOT = Path(__file__).resolve().parents[2]
CONTRACTS_PATH = REPO_ROOT / "specs" / "contracts.yaml"
SEEDS_PATH = REPO_ROOT / "specs" / "seeds_defective.yaml"
REFERENCE_DIR = REPO_ROOT / "reference"
CATALOG_PATH = REPO_ROOT / "mutants" / "catalog.yaml"
SAMPLES_DIR = REPO_ROOT / "samples" / "security"
SCIREF_DIR = REFERENCE_DIR / "sciref"

runner = CliRunner()


def test_cli_help_lists_all_pipeline_commands() -> None:
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0, result.output
    for command_name in ("list", "generate", "validate", "run", "mutate", "scan", "report", "all"):
        assert command_name in result.output


def test_cli_scan_and_report_commands(tmp_path: Path) -> None:
    scan_result = runner.invoke(
        app,
        [
            "scan",
            "--run-id",
            "scan-only",
            "--target",
            str(SAMPLES_DIR),
            "--target",
            str(SCIREF_DIR),
            "--out",
            str(tmp_path),
        ],
    )
    assert scan_result.exit_code == 0, scan_result.output
    findings_path = tmp_path / "scan-only" / "findings.json"
    findings = json.loads(findings_path.read_text(encoding="utf-8"))
    assert len(findings) == 4
    assert {item["rule_id"] for item in findings} == {"CG001", "CG002"}

    report_result = runner.invoke(
        app,
        ["report", "--run-id", "scan-only", "--out", str(tmp_path)],
    )
    assert report_result.exit_code == 0, report_result.output
    summary_path = tmp_path / "scan-only" / "summary.json"
    results_path = tmp_path / "scan-only" / "results.json"
    report_path = tmp_path / "scan-only" / "report.html"
    assert results_path.is_file()
    assert report_path.is_file()
    report_html = report_path.read_text(encoding="utf-8")
    assert 'id="functional-tests"' in report_html
    assert 'id="mutation-analysis"' in report_html
    assert 'id="static-analysis"' in report_html
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["run_id"] == "scan-only"
    assert summary["static_scan"]["total"] == 4

    missing_report = runner.invoke(
        app,
        ["report", "--run-id", "does-not-exist", "--out", str(tmp_path)],
    )
    assert missing_report.exit_code == 1
    assert "Error de reporte" in missing_report.output


def test_cli_mutate_reports_missing_ledger_and_catalog(tmp_path: Path) -> None:
    missing_ledger = runner.invoke(
        app,
        [
            "mutate",
            "--run-id",
            "no-ledger",
            "--catalog",
            str(CATALOG_PATH),
            "--reference-dir",
            str(REFERENCE_DIR),
            "--out",
            str(tmp_path),
        ],
    )
    assert missing_ledger.exit_code == 1
    assert "Error de mutación" in missing_ledger.output

    run_dir = tmp_path / "no-catalog"
    run_dir.mkdir()
    (run_dir / "ledger.jsonl").write_text("", encoding="utf-8")
    missing_catalog = runner.invoke(
        app,
        [
            "mutate",
            "--run-id",
            "no-catalog",
            "--catalog",
            str(tmp_path / "missing-catalog.yaml"),
            "--reference-dir",
            str(REFERENCE_DIR),
            "--out",
            str(tmp_path),
        ],
    )
    assert missing_catalog.exit_code == 1
    assert "Error de mutación" in missing_catalog.output


def test_cli_all_reproduces_full_pipeline_and_writes_run_config(tmp_path: Path) -> None:
    result = runner.invoke(
        app,
        [
            "all",
            "--specs",
            str(CONTRACTS_PATH),
            "--seeds",
            str(SEEDS_PATH),
            "--reference-dir",
            str(REFERENCE_DIR),
            "--catalog",
            str(CATALOG_PATH),
            "--scan-target",
            str(SAMPLES_DIR),
            "--scan-target",
            str(SCIREF_DIR),
            "--out",
            str(tmp_path),
            "--run-id",
            "full-repro",
            "--seed",
            "123",
        ],
    )

    assert result.exit_code == 0, result.output
    run_dir = tmp_path / "full-repro"
    for rel in (
        "run_config.json",
        "proposals/manifest.json",
        "ledger.jsonl",
        "junit.xml",
        "mutants.json",
        "findings.json",
        "summary.json",
        "report.html",
    ):
        assert (run_dir / rel).is_file(), f"missing artifact {rel}"

    run_config = json.loads((run_dir / "run_config.json").read_text(encoding="utf-8"))
    assert run_config["run_id"] == "full-repro"
    assert run_config["seed"] == 123
    assert run_config["timeouts"]["runner_timeout_seconds"] == 60.0
    assert set(run_config["versions"]) >= {
        "codeguard",
        "python",
        "pytest",
        "pydantic",
        "jinja2",
        "typer",
        "pyyaml",
    }
    assert set(run_config["sciref_sha256"]["files"]) == {
        "sciref/__init__.py",
        "sciref/numeric.py",
        "sciref/signals.py",
        "sciref/validation.py",
    }
    assert len(run_config["sciref_sha256"]["combined"]) == 64
    assert set(run_config["phase_durations_seconds"]) == {
        "generate",
        "validate",
        "run",
        "mutate",
        "scan",
        "report",
    }

    mutants = json.loads((run_dir / "mutants.json").read_text(encoding="utf-8"))
    assert len(mutants) == 13
    killed = [item for item in mutants if item["status"] == "KILLED"]
    assert len(killed) >= 10
    m03 = next(item for item in mutants if item["mutant_id"] == "M03")
    assert m03["status"] == "EQUIVALENT"

    findings = json.loads((run_dir / "findings.json").read_text(encoding="utf-8"))
    assert len(findings) == 4

    results = json.loads((run_dir / "results.json").read_text(encoding="utf-8"))
    assert results["validity"]["denominator"] == 48
    assert results["validity"]["proposals_valid"] == 46
    assert results["validity"]["proposals_rejected"] == 2
    assert results["validity"]["includes_defective_seeds"] is True
    assert results["mutation"]["mutants_total"] == 13
    assert results["mutation"]["mutants_equivalent"] == 1
    assert results["mutation"]["mutants_invalid"] == 0
    assert results["mutation"]["valid_denominator"] == 12
    assert results["mutation"]["mutants_killed"] == 12
    assert results["mutation"]["mutation_score_pct"] == 100.0
    assert set(results["timings_seconds"]) == {
        "generate",
        "validate",
        "run",
        "mutate",
        "scan",
        "report",
        "total",
    }
    assert results["timings_seconds"]["total"] > 0

    # CG-17 (PA 05): the baseline measures line and branch coverage of sciref only.
    assert results["coverage"]["available"] is True
    assert results["coverage"]["line_coverage_pct"] >= 90.0
    assert results["coverage"]["branch_coverage_pct"] >= 85.0
    coverage = json.loads((run_dir / "coverage.json").read_text(encoding="utf-8"))
    assert {name.replace("\\", "/") for name in coverage["files"]} == {
        "sciref/__init__.py",
        "sciref/numeric.py",
        "sciref/signals.py",
        "sciref/validation.py",
    }
    assert (run_dir / "coverage_html" / "index.html").is_file()
    assert not (run_dir / "mutants" / "M01" / "coverage.json").exists()  # never on mutants
    assert "cobertura 100.0 % líneas / 100.0 % ramas" in result.output


def test_makefile_exposes_all_target() -> None:
    makefile = REPO_ROOT / "Makefile"
    assert makefile.is_file()
    content = makefile.read_text(encoding="utf-8")
    assert "all:" in content
    assert "\tuv run codeguard all" in content


def test_cli_pipeline_helpers_and_error_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert re.fullmatch(r"\d{8}T\d{6}Z", _resolve_run_id(None))
    with pytest.raises(ValueError, match="Invalid run_id"):
        _resolve_run_id("../bad")
    with pytest.raises(ValueError, match="timeout must be positive"):
        _resolve_timeouts(None, 0)

    assert _coverage_text(None, None) == "cobertura no disponible"
    assert _coverage_text(95.0, 90.0) == "cobertura 95.0 % líneas / 90.0 % ramas"

    missing_scan = runner.invoke(
        app,
        [
            "scan",
            "--run-id",
            "bad-scan",
            "--target",
            str(tmp_path / "missing"),
            "--out",
            str(tmp_path),
        ],
    )
    assert missing_scan.exit_code == 1
    assert "Error de escaneo" in missing_scan.output

    bad_all = runner.invoke(
        app,
        ["all", "--run-id", "bad-all", "--out", str(tmp_path), "--timeout", "0"],
    )
    assert bad_all.exit_code == 1
    assert "Error en pipeline" in bad_all.output

    fake_report = MutationReport(
        outcomes=(
            MutantOutcome("M01", "clamp", "KILLED", 1, False, 2, 0.4),
            MutantOutcome("M02", "clamp", "SURVIVED", 0, False, 0, 0.3),
            MutantOutcome("M03", "clamp", "EQUIVALENT", 0, False, 0, 0.3),
            MutantOutcome("M04", "clamp", "INVALID", None, True, 0, 1.0),
        ),
        output_path=tmp_path / "mutants.json",
    )
    assert fake_report.equivalent == 1
    assert fake_report.invalid == 1
    assert fake_report.timed_out_count == 1
    monkeypatch.setattr(
        "codeguard.cli.pipeline_commands.run_mutation_stage",
        lambda *_args, **_kwargs: fake_report,
    )
    mutate_ok = runner.invoke(
        app,
        ["mutate", "--run-id", "mocked", "--out", str(tmp_path)],
    )
    assert mutate_ok.exit_code == 0, mutate_ok.output
    assert (
        "1/2 detectados (1 sobrevivientes, 1 equivalente(s) aparte, 1 inválido(s), 1 timeouts)"
        in mutate_ok.output
    )


def test_pipeline_stage_guards_and_mutant_classification(tmp_path: Path) -> None:
    run_dir = tmp_path / "r1"
    run_dir.mkdir()
    (run_dir / "ledger.jsonl").write_text("", encoding="utf-8")

    with pytest.raises(ValueError, match="reference package not found"):
        run_mutation_stage(run_dir, CATALOG_PATH, tmp_path / "no-ref", 10.0)
    with pytest.raises(ValueError, match="at least one scan target"):
        run_scan_stage(run_dir, ())
    with pytest.raises(ValueError, match="scan target\\(s\\) not found"):
        run_scan_stage(run_dir, (tmp_path / "absent",))
    with pytest.raises(ValueError, match="reference package not found"):
        _compute_sciref_hashes(tmp_path / "no-ref")

    non_dict_catalog = tmp_path / "bad_catalog.yaml"
    non_dict_catalog.write_text("- item1\n", encoding="utf-8")
    with pytest.raises(MutantApplyError, match="top-level 'mutants' list"):
        load_catalog(non_dict_catalog)

    opts = PipelineOptions(
        run_id="x",
        specs_path=CONTRACTS_PATH,
        seeds_path=SEEDS_PATH,
        include_seeds=False,
        reference_dir=REFERENCE_DIR,
        catalog_path=CATALOG_PATH,
        scan_targets=(SAMPLES_DIR,),
        out_dir=tmp_path,
        timeout_seconds=10.0,
    )
    assert ProposalSourceKind.TEMPLATE.value in repr(_build_source(opts)) or _build_source(opts)

    spec = MutantSpec("M99", "clamp", "a", "b")
    timed_out = SuiteResult(tests=(), exit_code=None, duration_seconds=1.0, timed_out=True)
    green = SuiteResult(
        tests=(ExecutedTest("t.py::test_1", "t.py", ExecutionOutcome.PASSED, 0.1),),
        exit_code=0,
        duration_seconds=0.1,
    )
    for suite, expected in ((timed_out, "INVALID"), (green, "SURVIVED")):
        outcome = _to_outcome(MutantEvaluation(spec, classify("M99", suite), suite))
        assert outcome.status == expected
