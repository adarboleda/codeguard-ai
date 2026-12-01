# Matriz RF/PA ↔ evidencia

Cada requisito funcional (RF) y prueba de aceptación (PA) del proyecto, con las historias (CG-xx) que lo cubren,
los PRs fusionados en `main` y la evidencia que se puede reproducir.

**Convención:** ✅ cubierta y verificada · ⚠️ parcial o pendiente.

**Sobre los textos:** los textos de cada RF y PA vienen de la guía del curso (`docs/CERN_CodeGuard_AI.docx`,
secciones 7 y 9) y aquí se resumen. Revisadas contra esa guía el 30/11: ninguna fila queda por confirmar.

**Evidencia de corrida:** los artefactos `out/<run_id>/` no se versionan (`.gitignore`). La corrida de respaldo es
`templates-01` (28/11/2026), con las mismas cifras que el ensayo en limpio de ese día. Se reproduce con:

```
codeguard all --run-id demo --scan-target samples/security
```

## Requisitos funcionales

| RF | Tema | Historias | PRs | Evidencia reproducible | Estado |
| --- | --- | --- | --- | --- | --- |
| RF 01 | Especificaciones y contratos | CG-04, CG-05, CG-06 | #37, #38, #40, #41, #43 | `specs/contracts.yaml`; `codeguard list` | ✅ |
| RF 02 | Generación de propuestas | CG-07, CG-08 | #46, #47, #48 | 48 propuestas (46 plantillas + 2 semillas) | ✅ |
| RF 03 | Validación de propuestas | CG-09, CG-10, CG-11, CG-12 | #42, #44, #45, #59 | `ledger.jsonl`: 46 válidas, 2 rechazadas (`SYNTAX_ERROR`, `TAUTOLOGICAL_ASSERTION`) | ✅ |
| RF 04 | Ejecución y cobertura | CG-16, CG-17 | #53, #56, #57 | `junit.xml`: 46/46; cobertura 100 % líneas y ramas | ✅ |
| RF 05 | Mutación | CG-13, CG-14, CG-18 | #49, #50, #54, #67, #72 | `mutants.csv`: 12 KILLED, 1 EQUIVALENT (M03); `mutants.json` añade `killed_by` (la prueba que mató a cada mutante) | ✅ |
| RF 06 | Alertas estáticas | CG-15, CG-19 | #51, #66 | `findings.csv`: 4 de 4 ejemplos inseguros | ✅ |
| RF 07 | CLI, reportes y exportación | CG-20, CG-21, CG-22, CG-23 | #54, #55, #60, #65 | `results.json`, `report.html`, `mutants.csv`, `findings.csv`, `ledger.csv` | ✅ |
| RF 08 | Repositorio, CI, secretos y endurecimiento | CG-01, CG-02, CG-24, CG-32 | #36, #56, #61 | CI en Ubuntu y Windows; gitleaks; `uv.lock`; `run_config.json` | ⚠️ falta el ensayo con una persona distinta (CG-29) |

## Pruebas de aceptación

| PA | Tema | Historias | PRs | Evidencia reproducible | Estado |
| --- | --- | --- | --- | --- | --- |
| PA 01 | Especificaciones válidas y contratos | CG-04, CG-06 | #40, #41, #43 | `codeguard list` muestra 6 funciones con sus casos | ✅ |
| PA 02 | Generación de al menos 26 propuestas | CG-07 | #46, #48 | 46 propuestas de plantilla (meta ≥ 26) | ✅ |
| PA 03 | Filtro: sintaxis, aserciones y semillas | CG-08, CG-09, CG-11 | #42, #45, #47, #59 | 2 semillas rechazadas por el motivo correcto | ✅ |
| PA 04 | Ejecución en subproceso con timeout | CG-16 | #53, #56 | `junit.xml` con tiempos por prueba | ✅ |
| PA 05 | Cobertura de líneas y ramas de `sciref` | CG-17 | #57 | `coverage.json`: 100 % y 100 % | ✅ |
| PA 06 | Clasificación de mutantes con línea base verde | CG-18 | #67, #72 | `mutants.csv` con estado por mutante; errores de importación y timeouts como `INVALID` | ✅ |
| PA 07 | Ejemplos verificables de mutantes detectados y de alguno no detectado, si existe (guía, sección 9); tasa con denominador explícito | CG-18, CG-19 | #62, #67 | Detectados: `results.json` con `valid_denominator` 12 y `killed_by` en `mutants.json` (p. ej. M04 lo mata `test_clamp_cl_03`). No detectados, reproducible sin clave ni red: `codeguard generate --source groq --replay groq-01 --run-id groq-01-replay` y luego `validate`, `run` y `mutate`: 42/42 válidas, 98,1 % / 96,7 % de cobertura, 10/12 detectados, sobreviven M02 y M11 (verificado el 30/11). Con plantillas no sobrevive ninguno | ✅ |
| PA 08 | Reglas estáticas `CG001` y `CG002` | CG-15, CG-19 | #51, #66 | `findings.csv`: 4 alertas, 0 en ejemplos seguros | ✅ |
| PA 09 | Aislamiento y seguridad: copias temporales, hash, sin secretos | CG-14, CG-24, CG-32 | #36, #50, #56, #61 | Hash de `sciref` igual antes y después; gitleaks en CI | ✅ |
| PA 10 | Reproducibilidad: un comando, CI y configuración registrada | CG-02, CG-23, CG-26, CG-29 | #36, #54, #73, #75 | README con los pasos (#75); `run_config.json`; CI en verde; ensayo simulado en clona limpia sin `.env`: 46/46, 100 %, 12/12 | ⚠️ falta el ensayo con una persona distinta (CG-29) |

## Pendientes para cerrar la matriz

1. **PA 10 y RF 08:** ensayo de reproducción con una persona distinta del autor del README (CG-29).
2. **PA 07:** el replay necesita la carpeta `out/groq-01/llm/` (6 archivos, 7.517 tokens). `out/` no se versiona:
   adjuntarla al release `v1.0`, como pide el plan (CG-30), y guardar una copia aparte.
