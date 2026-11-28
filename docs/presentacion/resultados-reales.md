# Resultados reales: corrida `templates-01`

Corrida completa de `codeguard all` con plantillas, sin red ni clave de API, sobre `main`. Regenerada el 28/11/2026 con la etapa de mutantes ya integrada (CG-18).
Comando:

```
codeguard all --run-id templates-01 --scan-target samples/security --out <carpeta>
```

Artefactos generados: `results.json`, `mutants.json` y `mutants.csv`, `findings.json` y `findings.csv`,
`ledger.jsonl` y `ledger.csv`, `run_config.json`, `summary.json`, `report.html`, `junit.xml`, `coverage.json`.

## Validez de propuestas

| Indicador | Valor |
| --- | --- |
| Propuestas totales (denominador) | 48 (46 plantillas + 2 semillas defectuosas) |
| Válidas | 46 |
| Validez (todas) | 95,83 % |
| Rechazadas | `SYNTAX_ERROR` 1 · `TAUTOLOGICAL_ASSERTION` 1 (las dos semillas) |

## Ejecución y cobertura (solo sciref, suite base)

| Indicador | Valor |
| --- | --- |
| Pruebas pasadas | 46 de 46 |
| Cobertura de líneas | 100,0 % |
| Cobertura de ramas | 100,0 % |

## Mutantes (13 del catálogo)

| Resultado | Cantidad | Mutantes |
| --- | --- | --- |
| KILLED | 12 | M01, M02, M04 a M13 |
| EQUIVALENT (aparte, no cuenta) | 1 | M03 |
| SURVIVED | 0 | — |
| INVALID | 0 | — |

Puntuación de mutación: **100 %** (12 de 12 válidos).

## Análisis estático (`samples/security`)

| Regla | Archivo | Línea |
| --- | --- | --- |
| CG001 (HIGH) | `insecure_eval.py` | 5 |
| CG001 (HIGH) | `insecure_exec.py` | 6 |
| CG002 (HIGH) | `insecure_os_system.py` | 7 |
| CG002 (HIGH) | `insecure_shell_true.py` | 7 |

Hallazgos: 4. Coinciden con los 4 ejemplos inseguros; los 4 seguros no generan alertas.

## Tiempos (segundos)

generate 0,27 · validate 18,46 · run 2,77 · mutate 27,24 · scan 0,01 · report 0,60 · **total 49,35**

## Contraste con lo ya documentado

Las cifras coinciden con `docs/informe/comparacion-plantillas-groq.md` y con la sección de
`seccion-validacion-ejecucion-llm.md` para la corrida de plantillas (48 · 46 · 100 % · 12/12 válidos, 13 en el
catálogo). La generación es determinista, así que repetir el comando da las mismas propuestas, el mismo ledger y
los mismos mutantes.

Las corridas de Groq (`groq-01`, `groq-02`) no llaman a la API de nuevo: solo se volvió a ejecutar
`codeguard mutate` sobre sus propuestas ya generadas (las respuestas están en `out/<corrida>/llm/`) y dio lo mismo (10/12, sobreviven
M02 y M11).
