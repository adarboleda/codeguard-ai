"""UX regressions of the HTML report: hierarchy, responsive tables and accessibility.

Each test pins one decision found while reviewing the rendered report (desktop 1280 px and
mobile 390 px) so that a later template change cannot silently undo it.
"""

import re
from pathlib import Path

import pytest
from test_html_report import _populate_full_run

from codeguard.adapters.reporting import JinjaHtmlReportRenderer


@pytest.fixture
def html(tmp_path: Path) -> str:
    run_dir = tmp_path / "ux-run"
    _populate_full_run(run_dir)
    return JinjaHtmlReportRenderer().render_run(run_dir).report_path.read_text(encoding="utf-8")


def _row_tag(html: str, cell_text: str) -> str:
    """The opening ``<tr ...>`` tag of the table row that contains ``cell_text``."""
    start = html.rindex("<tr", 0, html.index(cell_text))
    return html[start : html.index(">", start) + 1]


def test_rejected_proposals_are_listed_before_valid_ones(html: str) -> None:
    assert html.index("SEED-SYNTAX-01") < html.index("tpl-clamp-cl_01")


def test_failing_tests_are_listed_before_passing_ones(html: str) -> None:
    assert html.index("test_clamp_cl_02::") < html.index("test_clamp_cl_01::")


def test_problem_rows_are_highlighted_and_healthy_rows_are_not(html: str) -> None:
    bad = '<tr class="row-bad">'

    assert _row_tag(html, "SEED-SYNTAX-01") == bad  # rejected proposal
    assert _row_tag(html, "test_clamp_cl_02::") == bad  # failing test
    assert _row_tag(html, "<code>M02</code>") == bad  # surviving mutant
    assert _row_tag(html, "tpl-clamp-cl_01") == "<tr>"
    assert _row_tag(html, "test_clamp_cl_01::") == "<tr>"
    assert _row_tag(html, "<code>M01</code>") == "<tr>"


def test_highlight_is_not_the_only_cue(html: str) -> None:
    """Colour alone must not carry the meaning: the status is also written as text."""
    rejected_row = html[html.index("SEED-SYNTAX-01") :].split("</tr>", 1)[0]

    assert "REJECTED".lower() in rejected_row.lower()
    assert "SYNTAX_ERROR" in rejected_row


def test_every_table_scrolls_inside_its_own_accessible_region(html: str) -> None:
    wrappers = re.findall(r'<div class="table-scroll"[^>]*>', html)

    assert len(wrappers) == html.count("<table>") == 5
    for wrapper in wrappers:
        assert 'role="region"' in wrapper
        assert 'tabindex="0"' in wrapper  # keyboard users can scroll it
        assert re.search(r'aria-label="[^"]+"', wrapper)


def test_table_headers_declare_their_scope(html: str) -> None:
    assert "<th>" not in html
    assert html.count('<th scope="col">') >= 20


def test_target_column_shows_the_function_with_the_full_name_as_tooltip(html: str) -> None:
    assert '<code title="sciref.numeric.clamp">clamp</code>' in html
    assert "<code>sciref.numeric.clamp</code>" not in html


def test_timestamp_is_human_readable(html: str) -> None:
    assert re.search(r"<dt>Generado</dt><dd>\d{4}-\d{2}-\d{2} \d{2}:\d{2} UTC</dd>", html)
    assert "+00:00" not in html


def test_responsive_print_and_focus_rules_are_present(html: str) -> None:
    assert '<meta name="viewport" content="width=device-width, initial-scale=1.0">' in html
    assert '<html lang="es">' in html
    assert "overflow-x: auto" in html  # wide tables never stretch the whole page
    assert "@media (max-width: 640px)" in html
    assert "@media print" in html
    assert ":focus-visible" in html


def test_code_is_not_broken_in_the_middle_of_words(html: str) -> None:
    """``word-break: break-word`` split names like ``weighted_mean`` into ``weighted_m / ean``."""
    assert "word-break" not in html
    assert ".nowrap code { overflow-wrap: normal; }" in html
