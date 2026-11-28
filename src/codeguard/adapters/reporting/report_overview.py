"""The opening of the HTML report: a plain-language verdict and the pipeline stages.

An evaluator opening ``report.html`` wants one answer first: can these generated tests be
trusted? The verdict is a sentence built from the run's own artifacts, and the stages show
where the proposals went, in the order the pipeline ran them. Both only mention what the run
actually has: a missing artifact is reported as such, never as a zero.

``state`` of a stage is ``ok``, ``attention`` (worth reading), ``fail``, ``info`` (neutral
count) or ``na`` (the run has no artifact for it).
"""

from codeguard.adapters.config.settings import DEFAULT_MIN_BRANCH_PCT, DEFAULT_MIN_LINE_PCT

_SOURCE_LABELS = {
    "template": "de plantillas",
    "groq": "de Groq",
    "defective_seed": "semillas defectuosas",
}


def build_overview(context: dict[str, object]) -> dict[str, object]:
    """``{"verdict": str, "stages": [...]}`` from the report context's sections."""
    ledger = _dict(context.get("ledger"))
    execution = _dict(context.get("execution"))
    coverage = _dict(context.get("coverage"))
    mutation = _dict(context.get("mutation"))
    static = _dict(context.get("static_analysis"))
    stages = [
        _proposals_stage(ledger),
        _filter_stage(ledger),
        _execution_stage(execution),
        _coverage_stage(coverage),
        _mutation_stage(mutation),
        _static_stage(static),
    ]
    sentences = [
        text
        for text in (
            _ledger_sentence(ledger),
            _execution_sentence(execution),
            _coverage_sentence(coverage),
            _mutation_sentence(mutation),
        )
        if text
    ]
    verdict = " ".join(sentences) or "Esta corrida todavía no tiene artefactos que resumir."
    return {"verdict": verdict, "stages": stages}


# ---------------------------------------------------------------- stages


def _stage(
    label: str, value: str, detail: str, state: str, ratio: float | None = None
) -> dict[str, object]:
    return {"label": label, "value": value, "detail": detail, "state": state, "ratio": ratio}


def _proposals_stage(ledger: dict[str, object]) -> dict[str, object]:
    if not ledger.get("available"):
        return _stage("Propuestas", "sin datos", "falta ledger.jsonl", "na")
    by_source = _dict(ledger.get("by_source"))
    parts = [f"{_int(n)} {_SOURCE_LABELS.get(kind, kind)}" for kind, n in by_source.items()]
    return _stage("Propuestas", str(_int(ledger.get("total"))), ", ".join(parts), "ok")


def _filter_stage(ledger: dict[str, object]) -> dict[str, object]:
    if not ledger.get("available"):
        return _stage("Filtro de validación", "sin datos", "falta ledger.jsonl", "na")
    total, valid = _int(ledger.get("total")), _int(ledger.get("valid"))
    seeds, seeds_valid = _seed_counts(ledger)
    unexpected = (total - valid) - (seeds - seeds_valid)  # rejected proposals that are not seeds
    if seeds:
        detail = f"sin las {seeds} semillas defectuosas: {valid - seeds_valid} de {total - seeds}"
    elif total == valid:
        detail = "ninguna propuesta rechazada"
    else:
        detail = f"{total - valid} rechazadas"
    state = "ok" if unexpected == 0 else "attention"
    return _stage(
        "Filtro de validación",
        f"{valid} de {total} válidas",
        detail,
        state,
        _num(ledger.get("validity_pct")),
    )


def _execution_stage(execution: dict[str, object]) -> dict[str, object]:
    if not execution.get("available"):
        return _stage("Ejecución", "sin datos", "falta junit.xml", "na")
    total, passed = _int(execution.get("total")), _int(execution.get("passed"))
    bad = _int(execution.get("failed")) + _int(execution.get("errors"))
    detail = "sin fallos" if bad == 0 else f"{bad} con fallo o error"
    state = "ok" if bad == 0 and total > 0 else "fail"
    return _stage(
        "Ejecución", f"{passed} de {total} aprobadas", detail, state, _ratio(passed, total)
    )


def _coverage_stage(coverage: dict[str, object]) -> dict[str, object]:
    if not coverage.get("available"):
        return _stage("Cobertura", "sin datos", "falta coverage.json", "na")
    line, branch = _num(coverage.get("line_pct")), _num(coverage.get("branch_pct"))
    met = line >= DEFAULT_MIN_LINE_PCT and branch >= DEFAULT_MIN_BRANCH_PCT
    state = "ok" if met else "attention"
    return _stage("Cobertura", f"{line:.2f}% de líneas", f"{branch:.2f}% de ramas", state, line)


def _mutation_stage(mutation: dict[str, object]) -> dict[str, object]:
    if not mutation.get("available"):
        return _stage("Mutantes", "sin datos", "falta mutants.json", "na")
    killed, den = _int(mutation.get("killed")), _int(mutation.get("valid_denominator"))
    survivors = _ids(mutation, "SURVIVED")
    invalid = _int(mutation.get("invalid"))
    aside = _int(mutation.get("equivalent")) + invalid
    if survivors:
        verb = "sobrevive" if len(survivors) == 1 else "sobreviven"
        detail = f"{verb} {', '.join(survivors)}"
    elif aside:
        detail = f"{aside} aparte (equivalentes o inválidos)"
    else:
        detail = "ninguno sobrevive"
    state = "attention" if survivors or invalid else "ok"
    return _stage("Mutantes", f"{killed} de {den} detectados", detail, state, _ratio(killed, den))


def _static_stage(static: dict[str, object]) -> dict[str, object]:
    if not static.get("available"):
        return _stage("Análisis estático", "sin datos", "falta findings.json", "na")
    by_rule = _dict(static.get("by_rule"))
    detail = ", ".join(f"{rule} x{_int(n)}" for rule, n in by_rule.items()) or "sin hallazgos"
    return _stage("Análisis estático", f"{_int(static.get('total'))} hallazgos", detail, "info")


# ---------------------------------------------------------------- verdict sentences


def _ledger_sentence(ledger: dict[str, object]) -> str:
    if not ledger.get("available"):
        return ""
    total, valid = _int(ledger.get("total")), _int(ledger.get("valid"))
    rejected = total - valid
    if rejected == 0:
        return f"Las {total} propuestas pasaron el filtro de validación."
    verb = "fue rechazada" if rejected == 1 else "fueron rechazadas"
    return f"De {total} propuestas, {valid} pasaron el filtro de validación y {rejected} {verb}."


def _execution_sentence(execution: dict[str, object]) -> str:
    if not execution.get("available"):
        return ""
    total, passed = _int(execution.get("total")), _int(execution.get("passed"))
    if total == 0:
        return "No se ejecutó ninguna prueba."
    if passed == total:
        return f"Se ejecutaron {total} pruebas y las {total} pasaron."
    return f"Se ejecutaron {total} pruebas y {total - passed} no pasaron."


def _coverage_sentence(coverage: dict[str, object]) -> str:
    if not coverage.get("available"):
        return ""
    line, branch = _num(coverage.get("line_pct")), _num(coverage.get("branch_pct"))
    return f"Cubren el {line:.2f}% de las líneas y el {branch:.2f}% de las ramas de sciref."


def _mutation_sentence(mutation: dict[str, object]) -> str:
    if not mutation.get("available"):
        return ""
    killed, den = _int(mutation.get("killed")), _int(mutation.get("valid_denominator"))
    survivors = _ids(mutation, "SURVIVED")
    text = f"Detectan {killed} de {den} mutantes válidos"
    if not survivors:
        return text + "."
    verb = "sobrevive" if len(survivors) == 1 else "sobreviven"
    return f"{text}: {verb} {', '.join(survivors)}."


# ---------------------------------------------------------------- helpers


def _seed_counts(ledger: dict[str, object]) -> tuple[int, int]:
    """``(defective seeds, how many of them were valid)``: seeds are rejected on purpose."""
    seeds = [
        _dict(entry)
        for entry in _list(ledger.get("entries"))
        if _dict(entry).get("source") == "defective_seed"
    ]
    return len(seeds), sum(1 for entry in seeds if entry.get("status") == "valid")


def _ids(mutation: dict[str, object], status: str) -> list[str]:
    return [
        str(_dict(outcome).get("mutant_id"))
        for outcome in _list(mutation.get("outcomes"))
        if _dict(outcome).get("status") == status
    ]


def _ratio(part: int, whole: int) -> float | None:
    return None if whole == 0 else part / whole * 100.0


def _dict(value: object) -> dict[str, object]:
    return value if isinstance(value, dict) else {}


def _list(value: object) -> list[object]:
    return value if isinstance(value, list) else []


def _num(value: object) -> float:
    return 0.0 if isinstance(value, bool) or not isinstance(value, int | float) else float(value)


def _int(value: object) -> int:
    return int(_num(value))
