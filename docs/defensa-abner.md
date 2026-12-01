# Defensa: parte de Abner (ensayo 1 del domingo 29/11)

Según el cronograma, hoy (29/11) Abner hace dos cosas: **ensayar y cronometrar su bloque de ≈ 5 minutos**
(filtro de validación, demo de rechazo con motivo, ejecución y cobertura, y Groq frente a plantillas) y
**explicar en 3 minutos un módulo que no escribió: el generador de Christian**, respondiendo preguntas
como si fuera el tribunal. El lunes 30/11 se corrige lo detectado y se repite el ensayo con tiempo (≤ 5 min).

## 1. Bloque de 5 minutos

Corrida de referencia: `templates-01` (plantillas) y `groq-01` (Groq). Las cifras coinciden con
`docs/presentacion/resultados-reales.md` y con la sección del informe.

| Tiempo | Qué se muestra | Qué decir |
| --- | --- | --- |
| 0:00 a 1:00 | `ledger.jsonl`: 48 propuestas, 46 válidas, 2 rechazadas | Una propuesta es solo un candidato. Pasa por una cadena de 6 reglas y la primera que falla fija el motivo (Chain of Responsibility). Nada se descarta en silencio: el ledger guarda todas y las 2 semillas defectuosas entran en el denominador. |
| 1:00 a 2:00 | Rechazo con motivo: `SEED-SYNTAX-01` → `SYNTAX_ERROR` y `SEED-TAUTOLOGY-01` → `TAUTOLOGICAL_ASSERTION` (`assert True`) | Validez 95,8 % (46/48); sin las semillas, 100 %. Damos ambas cifras: el 95,8 % mide que el filtro detecta lo que debe, no que el generador sea perfecto. |
| 2:00 a 3:00 | `codeguard run`: 46 de 46 pasan; `coverage.json` 100 % líneas y 100 % ramas de `sciref` | Se ejecuta en copia temporal con timeout de 60 s, el SHA-256 de `sciref` se verifica antes y después. Cobertura solo de `reference/sciref`. |
| 3:00 a 4:30 | Tabla Groq frente a plantillas (`docs/informe/comparacion-plantillas-groq.md`) | Validez 100 % (42/42) frente a 95,8 %; cobertura 98,1 % / 96,7 % frente a 100 % / 100 %; **mutantes detectados 83,3 % (10/12) frente a 100 % (12/12)**. Sobreviven M02 y M11, en las dos corridas: puntos ciegos, no azar. Con 12 mutantes válidos, cada uno pesa 8,3 puntos: son dos mutantes, no una estadística general. |
| 4:30 a 5:00 | Límites y cierre | Un modelo, un prompt, dos corridas; temperatura 0 no es repetible (8 de 42 archivos coinciden entre `groq-01` y `groq-02`), por eso se guardan las respuestas y `--replay` regenera las mismas pruebas sin clave ni red. |

**Si sobra tiempo** (o para un ensayo de 3 minutos): quitar el apartado de límites del bloque y pasarlo a
preguntas.

### Las 6 reglas, en orden

| Orden | Regla | Motivo de rechazo |
| --- | --- | --- |
| 1 | Error de generación | `GENERATION_ERROR` |
| 2 | Sintaxis (`ast.parse` + `compile`) | `SYNTAX_ERROR` |
| 3 | Importación (subproceso aislado, copia temporal, timeout) | `IMPORT_ERROR` |
| 4 | Correspondencia (llama a la función real; argumentos con `inspect.signature().bind`) | `TARGET_NOT_CALLED`, `INVALID_SIGNATURE` |
| 5 | Aserciones útiles (`assert` que depende de la salida de la función) | `NO_ASSERTION`, `TAUTOLOGICAL_ASSERTION` |
| 6 | Valores esperados (solo propuestas de Groq; deben pasar sobre el código original) | `WRONG_EXPECTATION`, `COLLECTION_ERROR` |

Código: `src/codeguard/adapters/validation/` y `application/validation_chain.py`.

## 2. Módulo que Abner explica (3 minutos): el generador de Christian

Archivos: `src/codeguard/adapters/generation/template_source.py`, `defective_seeds.py`,
`application/generate_tests.py` y las plantillas en `src/codeguard/templates/test_*.py.j2`.

Guion:

1. **Entrada.** `contracts.yaml` define 6 funciones y 46 casos con oráculo calculado a mano
   (`kind`: normal, frontera, inválido). El generador no ejecuta `sciref`.
2. **Un caso, una propuesta.** `TemplateProposalSource.generate` recorre cada contrato y cada caso y
   renderiza un archivo `test_<función>_<caso>.py`. El `proposal_id` es `tpl-<función>-<caso>` y guarda el
   `case_id` de origen (trazabilidad).
3. **Cuatro plantillas Jinja2**, elegidas por `_select_template`:
   - caso que espera excepción → `test_exception` (`pytest.raises`);
   - valor esperado con `float` → `test_float` (`pytest.approx(rel=1e-9)`);
   - frontera → `test_boundary`;
   - el resto → `test_normal`.
   Los booleanos se comparan con `is`, no con `==`.
4. **Determinista.** `StrictUndefined` hace fallar el render si falta una variable; los literales (NaN,
   ±inf, tuplas, dicts) se formatean con funciones propias. Dos ejecuciones dan los mismos archivos, byte a
   byte.
5. **Semillas defectuosas.** `DefectiveSeedProposalSource` carga `specs/seeds_defective.yaml` (2 propuestas
   rotas a propósito) y `CompositeProposalSource` las junta con las de plantilla. Así el filtro se prueba
   con casos conocidos y el denominador de validez es honesto.
6. **Caso de uso.** `GenerateTests.execute` carga contratos, pide propuestas al `ProposalSource`, comprueba
   que no haya `proposal_id` duplicados y las escribe en `out/<run_id>/proposals/`. Depende del puerto
   (`Protocol`), no de Jinja2: por eso Groq se enchufa sin tocar nada más (Strategy).

Preguntas que probablemente le hagan:

| Pregunta | Respuesta corta |
| --- | --- |
| ¿Por qué plantillas y no un LLM? | Determinismo y reproducibilidad sin red ni clave; el LLM queda como extensión opcional con el mismo filtro. |
| ¿Por qué 46 propuestas? | Una por caso del contrato (46 casos); más 2 semillas = 48. |
| ¿Qué pasa si falta un campo en el contrato? | El cargador de specs (pydantic) falla con un mensaje claro antes de generar. |
| ¿Cómo evitan nombres duplicados? | `_require_unique_ids` y `generate` se niega a reutilizar un `run_id`. |
| ¿Por qué `pytest.approx` y no `==` en floats? | Evita falsos fallos por redondeo; tolerancia relativa 1e-9, configurable por caso. |
| ¿Qué limita al generador? | Solo traduce casos del contrato a pruebas: no descubre casos nuevos. Eso lo cubre la comparación con Groq. |

## 3. Preguntas del tribunal para el bloque de Abner

| Pregunta | Respuesta corta |
| --- | --- |
| ¿Por qué filtrar si las plantillas salen de un oráculo? | El filtro es el mismo para toda fuente; con plantillas rechaza las semillas, con Groq protege de pruebas sin sentido o con valores inventados. |
| ¿Cómo evitaron el oráculo circular? | Valores esperados calculados a mano por Marcelo, revisados por mí (recalculé a mano 44 casos y añadí 2), sin llamar a `sciref`. |
| ¿La cobertura demuestra que las pruebas sirven? | No: `groq-02` llega a 100 % de líneas y ramas y aun así deja sobrevivir M02 y M11. |
| ¿Groq genera mejores pruebas que las plantillas? | Con nuestros datos no: igual validez y cobertura similar, pero detecta 10/12 frente a 12/12. Un modelo, un prompt, dos corridas. |
| ¿Y si Groq inventa un valor esperado? | La regla 6 lo rechaza con `WRONG_EXPECTATION` sobre el código original y sigue contando en el denominador (pasó en `groq-02`: 2 pruebas de `threshold_crossings`). |
| ¿El filtro se equivocó alguna vez? | Sí: rechazó 1 de 42 pruebas correctas de `groq-01` (comprobaba que `normalize_minmax` no muta su entrada). Se corrigió y se añadieron pruebas de regresión (#59). |
| ¿Cómo protegieron la clave? | `.env` ignorado, `.env.example` vacío, gitleaks (en el hook de commit y en la CI) con regla propia para `gsk_`; el código no imprime la clave. Las corridas con Groq se hicieron en local y la CI nunca llama a Groq. |
| ¿Se reproduce sin la clave? | Sí: `codeguard all` usa plantillas; con Groq, `--replay` regenera las pruebas desde las respuestas guardadas. |
| ¿Por qué temperatura 0 no es repetible? | El proveedor no garantiza determinismo; por eso se guardan las respuestas crudas. |
| ¿Qué pasa si el pytest de una propuesta se cuelga? | Timeout de 60 s por ejecución; un timeout nunca cuenta como detección de un mutante. |
| ¿Es seguro ejecutar pruebas generadas por un modelo? | No es una sandbox: corren en subprocesos con copia temporal, límite de tiempo y verificación SHA-256, pero sin aislar la red ni el sistema de archivos. Solo se usa con código propio o autorizado y las pruebas del modelo pasan antes por el filtro. |
| ¿Por qué `threshold_crossings` no tiene caso inválido? | Su contrato no define excepciones: toda serie es una entrada válida y las de 0 o 1 elemento devuelven `[]` (son frontera, 5 casos). No inventamos un contrato más estricto para completar la clase; la nota está en `specs/contracts.yaml`. |
| ¿La CI ejecuta todo el pipeline? | No: ejecuta `ruff`, `mypy`, `pytest` con cobertura ≥ 80 % (98,29 % hoy) y `gitleaks`, en Ubuntu y Windows. El pipeline completo se verificó a mano y en el ensayo en limpio. |
| ¿Dónde está la inversión de dependencias? | `GenerateTests`, `ValidateProposals` y `ValidationChain` dependen de puertos (`Protocol`) y se prueban con dobles. `RunPipeline` y los casos de uso de reporte importan adaptadores: hacen de raíz de composición. Es deuda asumida, no se refactorizó tras el feature freeze. |

## 4. Riesgos y pendientes detectados en la revisión

- [x] **Respuestas de Groq para el replay.** Recuperadas el 30/11: `out/groq-01/llm/` tiene las 6
      respuestas (`openai/gpt-oss-120b`, temperatura 0, 25/11, **7.517 tokens**, la cifra del informe).
      Replay verificado sin clave ni red (`env -u GROQ_API_KEY`): 42 propuestas, 42/42 válidas, cobertura
      98,1 % / 96,7 %, **10/12 detectados, sobreviven M02 y M11**, idéntico a la tabla del informe.
      **Falta:** guardar una copia fuera de `out/` (no se versiona) y adjuntarla al release `v1.0`;
      pasarle la carpeta a Marcelo, cuyo bloque usa M02.
- [x] **Ejemplo desactualizado en el README** (línea 97): corregido a «12/12 mutantes válidos detectados
      (13 en el catálogo)».
- [x] **Tiempo de la demo.** 49 s en la corrida de respaldo y 127 s en otra máquina con Windows (validate
      87 s, mutate 33 s, run 7 s). Corregido en el informe y en el guion. En la defensa no ejecutar
      `codeguard all` en directo sin avisar: usar el `out/` ya generado o decir «≈ 2 minutos en Windows».
- [ ] **Cuatro integrantes.** La guía del curso habla de cuatro estudiantes y de la intervención obligatoria
      de los cuatro; el equipo es de tres. Confirmar con el docente y guardar la autorización por escrito.
- [ ] **Informe E9:** la guía pide 4 a 6 páginas. La versión final está en LaTeX
      (`docs/informe/informe_codeguard.tex`, con capturas en `docs/informe/capturas/`); compilarla en Overleaf
      y comprobar que el cuerpo (de la introducción a las recomendaciones) no pase de 6 páginas.
- [ ] Revisión final del informe contra el `out/` de v1.0 (cifras de la sección de Abner).
- [ ] 1/12: CI en verde en `v1.0` y `gitleaks detect` limpio. 2/12: `make all` en la máquina de la defensa.
- [ ] Marcar en la hoja de cálculo del cronograma el estado de las actividades de hoy cuando estén hechas.

## 5. Comandos para ensayar

```bash
uv sync --frozen --group dev
uv run codeguard all --run-id demo --scan-target samples/security
# artefactos: out/demo/ledger.jsonl, junit.xml, coverage.json, mutants.csv, findings.csv, report.html
```
