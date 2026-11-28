"""The opening of the HTML report: verdict sentence, pipeline stages and the mutant board."""

import json
from collections.abc import Mapping
from pathlib import Path

import pytest
from test_html_report import _populate_full_run

from codeguard.adapters.reporting import JinjaHtmlReportRenderer
from codeguard.adapters.reporting.report_overview import build_overview


def _stages(overview: dict[str, object]) -> dict[str, dict[str, object]]:
    stages = overview["stages"]
    assert isinstance(stages, list)
    return {str(stage["label"]): stage for stage in stages}


def _context(**sections: Mapping[str, object]) -> dict[str, object]:
    return dict(sections)


def test_run_without_artifacts_says_so_instead_of_inventing_zeros() -> None:
    overview = build_overview({})

    assert overview["verdict"] == "Esta corrida todavía no tiene artefactos que resumir."
    assert {stage["state"] for stage in _stages(overview).values()} == {"na"}
    assert all(stage["value"] == "sin datos" for stage in _stages(overview).values())


def test_defective_seeds_are_not_counted_as_unexpected_rejections() -> None:
    ledger = {
        "available": True,
        "total": 5,
        "valid": 3,
        "validity_pct": 60.0,
        "by_source": {"template": 3, "defective_seed": 2},
        "entries": [
            {"source": "template", "status": "valid"},
            {"source": "template", "status": "valid"},
            {"source": "template", "status": "valid"},
            {"source": "defective_seed", "status": "rejected"},
            {"source": "defective_seed", "status": "rejected"},
        ],
    }

    stage = _stages(build_overview(_context(ledger=ledger)))["Filtro de validación"]

    assert stage["value"] == "3 de 5 válidas"
    assert stage["state"] == "ok"
    assert stage["detail"] == "sin las 2 semillas defectuosas: 3 de 3"


def test_a_rejected_template_proposal_asks_for_attention() -> None:
    ledger = {
        "available": True,
        "total": 2,
        "valid": 1,
        "validity_pct": 50.0,
        "by_source": {"template": 2},
        "entries": [
            {"source": "template", "status": "valid"},
            {"source": "template", "status": "rejected"},
        ],
    }

    overview = build_overview(_context(ledger=ledger))

    assert _stages(overview)["Filtro de validación"]["state"] == "attention"
    assert "1 fue rechazada" in str(overview["verdict"])


def test_surviving_mutants_are_named_in_the_verdict_and_the_stage() -> None:
    mutation = {
        "available": True,
        "killed": 11,
        "valid_denominator": 12,
        "equivalent": 1,
        "invalid": 0,
        "outcomes": [{"mutant_id": "M02", "status": "SURVIVED"}],
    }

    overview = build_overview(_context(mutation=mutation))

    stage = _stages(overview)["Mutantes"]
    assert (stage["value"], stage["detail"], stage["state"]) == (
        "11 de 12 detectados",
        "sobrevive M02",
        "attention",
    )
    assert "Detectan 11 de 12 mutantes válidos: sobrevive M02." in str(overview["verdict"])


def test_invalid_mutants_never_make_the_mutation_stage_look_clean() -> None:
    mutation = {
        "available": True,
        "killed": 12,
        "valid_denominator": 12,
        "equivalent": 0,
        "invalid": 1,
        "outcomes": [],
    }

    assert _stages(build_overview(_context(mutation=mutation)))["Mutantes"]["state"] == "attention"


def test_failing_tests_turn_the_execution_stage_red() -> None:
    execution = {"available": True, "total": 4, "passed": 3, "failed": 1, "errors": 0}

    stage = _stages(build_overview(_context(execution=execution)))["Ejecución"]

    assert (stage["value"], stage["state"], stage["ratio"]) == ("3 de 4 aprobadas", "fail", 75.0)


def test_coverage_below_the_thresholds_asks_for_attention() -> None:
    coverage = {"available": True, "line_pct": 70.0, "branch_pct": 60.0}

    assert _stages(build_overview(_context(coverage=coverage)))["Cobertura"]["state"] == "attention"


@pytest.fixture
def html(tmp_path: Path) -> str:
    run_dir = tmp_path / "board-run"
    _populate_full_run(run_dir)
    mutants = json.loads((run_dir / "mutants.json").read_text(encoding="utf-8"))
    mutants[0]["killed_by"] = ["tests/test_a.py::test_one", "tests/test_b.py::test_two"]
    (run_dir / "mutants.json").write_text(json.dumps(mutants), encoding="utf-8")
    return JinjaHtmlReportRenderer().render_run(run_dir).report_path.read_text(encoding="utf-8")


def test_report_opens_with_the_verdict_and_the_six_stages(html: str) -> None:
    assert html.index('class="verdict"') < html.index('id="functional-tests"')
    assert html.count('class="stage stage-') == 6


def test_mutant_board_has_one_tile_per_mutant_with_a_text_cue(html: str) -> None:
    assert html.count('class="tile tile-') == 3  # M01, M02 and M03 of the fixture run
    assert "tile-survived" in html
    assert "tile-killed" in html
    assert 'class="sr-only">sobrevive<' in html  # colour alone is not the cue


def test_the_tests_that_killed_a_mutant_are_listed(html: str) -> None:
    assert "<code>tests/test_a.py::test_one</code>" in html
    assert "y 1 más" in html
