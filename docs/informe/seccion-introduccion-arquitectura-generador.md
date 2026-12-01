# Introducción, relación con CERN/HSF, arquitectura y generador

*Sección de Christian Bonifaz (CG-27). Complementa [seccion-validacion-ejecucion-llm.md](seccion-validacion-ejecucion-llm.md) y [seccion-mutacion-seguridad-limites.md](seccion-mutacion-seguridad-limites.md).*

## 1. Introducción y planteamiento del problema

La generación automática de pruebas unitarias, ya sea mediante plantillas deterministas o con modelos de lenguaje, suele evaluar su utilidad únicamente por volumen de código generado o por si compila y pasa sobre la implementación actual. Ese enfoque tiene tres riesgos conocidos en software científico y crítico: primero, generar pruebas con oráculos circulares que copian el comportamiento del código existente en lugar de verificar su contrato; segundo, descartar silenciosamente los candidatos malformados sin contabilizarlos en el denominador de validez; y tercero, conformarse con métricas de cobertura de líneas que no garantizan detección real de defectos lógicos.

**CodeGuard AI** aborda estos tres problemas mediante un pipeline reproducible de seis etapas que genera pruebas `pytest` a partir de especificaciones formales en YAML, filtra cada candidato con reglas explícitas registradas en un libro mayor (`ledger.jsonl`), ejecuta solo la suite válida sobre copias temporales aisladas, mide cobertura de líneas y ramas de forma separada, enfrenta las pruebas a un catálogo curado de mutantes y audita patrones de riesgo estático antes de consolidar reportes JSON y HTML.

El sistema toma como caso de estudio el paquete científico `reference/sciref/` (**6 funciones distribuidas en 3 módulos**):

| Módulo | Funciones | Propósito |
| --- | --- | --- |
| `sciref.numeric` | `weighted_mean`, `clamp`, `normalize_minmax` | Cálculo numérico y normalización en intervalo unitario |
| `sciref.signals` | `moving_average`, `threshold_crossings` | Procesamiento determinista de series y detección de cruces |
| `sciref.validation` | `validate_range` | Validación estricta de límites finitos y consistentes |

El núcleo obligatorio del pipeline opera **100 % en local, sin red y sin credenciales**, garantizando que cualquier evaluador externo pueda reproducir exactamente la misma corrida con un solo comando (`make all` o `codeguard all`).

## 2. Relación con CERN y la HEP Software Foundation (HSF)

Es necesario dejar explícito el alcance de esta referencia: **la relación de CodeGuard AI con el CERN y la HEP Software Foundation (HSF) es estrictamente una inspiración metodológica, y no representa una colaboración oficial, afiliación institucional ni aval de dichas organizaciones.**

En la ingeniería de software para física de altas energías y cómputo científico promovida por guías comunitarias de la HSF (*HSF Python Training* y buenas prácticas de reproducibilidad), se enfatizan cuatro principios que adoptamos directamente en el diseño de CodeGuard AI:

1. **Reproducibilidad bit a bit y control de entorno.** Fijar dependencias exactas en `uv.lock`, registrar versiones de Python y bibliotecas en `run_config.json`, fijar una semilla (`42`) y calcular resúmenes criptográficos SHA-256 del paquete bajo estudio (`reference/sciref.sha256`).
2. **Estandarización sobre `pytest` y cobertura con ramas.** Usar `pytest` con reporte JUnit XML estable y medir cobertura de líneas y ramas (`pytest-cov --cov-branch`) estrictamente limitada al código científico bajo evaluación, separándola de las pruebas propias de la herramienta.
3. **Inmutabilidad del código de referencia durante la verificación.** El código científico (`reference/sciref/`) se trata como un artefacto de solo lectura: nunca se modifica ni se ejecutan pruebas dentro de su directorio original; cada ejecución y cada mutante operan en copias temporales desechables con verificación SHA-256 antes y después.
4. **Trazabilidad desde el contrato hasta el resultado.** Cada prueba generada conserva el identificador de caso (`case_id`) del contrato origen, permitiendo auditar qué requisito o mutante testigo cubre cada archivo generado.

## 3. Arquitectura del sistema

CodeGuard AI se organiza en **seis etapas desacopladas** que se comunican exclusivamente mediante artefactos persistentes en `out/<run_id>/`. Esto permite ejecutar la cadena completa (`codeguard all`), inspeccionar cada etapa de manera aislada y repetir una corrida exacta sin estado oculto en memoria.

```text
specs/contracts.yaml + seeds_defective.yaml
        │
        ▼
  [1. generate] ──► out/<id>/proposals/ (test_*.py + manifest.json)
        │
        ▼
  [2. validate] ──► out/<id>/ledger.jsonl (48 propuestas: 46 válidas, 2 rechazadas)
        │
        ▼
  [3. run]      ──► out/<id>/junit.xml + coverage.json + coverage_html/ (en copia temporal)
        │
        ▼
  [4. mutate]   ──► out/<id>/mutants.json (13 mutantes sobre copias temporales)
        │
        ▼
  [5. scan]     ──► out/<id>/findings.json (reglas AST CG001 / CG002)
        │
        ▼
  [6. report]   ──► out/<id>/run_config.json + results.json + summary.json + report.html
```

Internamente, el código fuente (`src/codeguard/`) sigue una **arquitectura hexagonal (puertos y adaptadores)** para aislar la lógica del dominio de la infraestructura de archivos, subprocesos, plantillas o clientes LLM:

| Capa | Paquete | Responsabilidad |
| --- | --- | --- |
| **Dominio** | `codeguard.domain` | Modelos inmutables (`@dataclass(frozen=True)`), métricas (`RunMetrics`), ledger (`LedgerEntry`) y jerarquía de errores (`CodeGuardError`, `SpecError`, `IntegrityError`) |
| **Puertos** | `codeguard.ports` | Contratos `Protocol` para repositorio de contratos, fuente/escritura de propuestas, reglas de validación, ledger, ejecución, LLM y análisis estático |
| **Aplicación** | `codeguard.application` | Casos de uso desacoplados (`ListContracts`, `GenerateTests`, `ValidateProposals`, `RunSuite`, `ComputeMetrics`, `RunPipeline`, `compare_sources`) |
| **Adaptadores** | `codeguard.adapters` | Lectura YAML/Pydantic (`specs`), plantillas Jinja2 y semillas (`generation`), reglas AST (`validation`, `static`), ejecución en subproceso y cobertura (`execution`), copia temporal de mutantes (`mutation`), cliente Groq/replay (`llm`), HTML (`reporting`) y configuración (`codeguard.toml`) |
| **CLI y Plantillas** | `codeguard.cli`, `templates/` | Interfaz `Typer` (`list`, `generate`, `validate`, `run`, `mutate`, `scan`, `report`, `all`, `compare`) y plantillas `.j2` |

### Decisiones de diseño y endurecimiento clave

- **Tipado estricto y baja complejidad:** `domain/` y `application/` se verifican con `mypy` en modo estricto y todo el proyecto mantiene un límite de complejidad ciclomática `<= 10` en `ruff`.
- **Extensibilidad mediante patrones clásicos:** el origen de propuestas usa el patrón *Strategy* (`ProposalSource`), lo que permite intercambiar o combinar plantillas (`TemplateProposalSource`), semillas defectuosas (`DefectiveSeedProposalSource`) y LLM (`GroqProposalSource`) bajo exactamente el mismo validador.
- **Endurecimiento de ejecución (`PA 09`):** `ImportRule`, `ExpectationRule`, `PytestSubprocessRunner` y `mutant_workspace` ejecutan siempre sobre copias temporales en directorio efímero con límite de tiempo configurable en `codeguard.toml` (60 s para `pytest`, 10 s para importación). Además, `verify_sciref_integrity` compara los hashes SHA-256 de `reference/sciref/` antes y después de cada etapa protegida y aborta de inmediato con código `1` ante cualquier alteración.
- **Reporte HTML autocontenido:** la plantilla Jinja2 `report.html.j2` (con `autoescape=True`) genera `out/<run_id>/report.html` offline con tres secciones independientes: pruebas funcionales (ledger, JUnit y cobertura), mutación (con denominador explícito) y avisos estáticos.

## 4. El generador de pruebas y trazabilidad

El subsistema de especificación y generación transforma contratos revisados por humanos en propuestas ejecutables sin circularidad en el oráculo:

1. **Separación de roles para evitar oráculo circular:** quien implementó `reference/sciref/` (Christian) no escribió los valores esperados; Marcelo calculó a mano 44 de los 46 casos de `specs/contracts.yaml` a partir de las definiciones matemáticas; Abner los recalculó a mano al revisarlos y añadió los 2 restantes (`TC-07` y `VR-11`), también calculados a mano, antes de integrarlos.
2. **Validación estructural y de firma al cargar contratos (`YamlSpecRepository`):** antes de generar un solo archivo, el cargador valida `specs/contracts.yaml` con esquemas Pydantic (rechazando casos que definan `expected` y `raises` simultáneamente o tipos desconocidos) e inspecciona las firmas reales de `sciref` mediante `inspect.signature` y `bind()`. Cualquier desajuste de parámetros, valores por defecto o módulo inexistente falla de inmediato con `SpecError`.
3. **Plantillas deterministas por tipo de caso (`TemplateProposalSource`):** cada `ContractCase` selecciona automáticamente una de cuatro plantillas Jinja2 especializadas según su clase y expectativa:
   - `test_normal.py.j2`: aserción de igualdad exacta (`==`) o identidad booleana (`is True` / `is False`) para casos normales.
   - `test_boundary.py.j2`: aserciones para valores límite y colecciones de frontera.
   - `test_float.py.j2`: comparación tolerante con `pytest.approx(..., rel=1e-9)` y soporte seguro de `math.isnan` / `float("inf")` / `float("-inf")`.
   - `test_exception.py.j2`: verificación explícita de excepciones esperadas con `with pytest.raises(...)`.
4. **Semillas defectuosas en el denominador (`specs/seeds_defective.yaml`):** mediante `CompositeProposalSource`, el generador añade de manera explícita dos semillas defectuosas intencionales: `SEED-SYNTAX-01` (paréntesis sin cerrar sobre `weighted_mean`) y `SEED-TAUTOLOGY-01` (`assert True` sobre `clamp`). Con ello, toda corrida estándar produce **48 propuestas (46 válidas + 2 semillas)**, permitiendo verificar empíricamente que el validador rechaza ambas y mantiene la validez en **46/48 (95,8 %)** sin ocultar los fallos del denominador.
5. **Trazabilidad y protección contra sobrescritura:** cada archivo generado incorpora el `case_id` de origen en el nombre, en el docstring del test y en `out/<run_id>/proposals/manifest.json` (mapeando `proposal_id`, `case_ids`, módulo/función objetivo y origen). Además, `FileProposalWriter` rechaza escribir en un directorio de propuestas que ya contenga archivos previos, evitando mezclar artefactos entre corridas distintas.
6. **Clases de caso por función, con una excepción justificada:** la guía pide casos habituales, de frontera e inválidos para cada función. Cinco de las seis funciones tienen las tres clases. `threshold_crossings` tiene 2 casos normales y 5 de frontera, pero ninguno inválido: su contrato no define excepciones, toda serie numérica es una entrada válida y las series de 0 o 1 elemento devuelven `[]` (por eso son frontera). Preferimos no inventar un contrato más estricto solo para completar la clase; el tribunal puede preguntarlo y la respuesta está en la nota de esa función en `specs/contracts.yaml`.

## 5. Cómo reproducir esta etapa

Para inspeccionar los contratos validados, generar únicamente las propuestas o reproducir el pipeline completo con reporte HTML:

```bash
uv run codeguard list
uv run codeguard generate --run-id demo-gen
uv run codeguard all --run-id demo-full
```

Los artefactos verificables quedan en `out/demo-full/proposals/manifest.json` (trazabilidad de las 48 propuestas), `out/demo-full/run_config.json` (versiones, semilla, timeouts y hash SHA-256 de `sciref`) y `out/demo-full/report.html` (reporte consolidado).
