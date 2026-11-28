# Resultados reales: corrida `real-jueves-plantillas` (28/11/2026)

Corrida completa de `codeguard all` con plantillas, sin red ni clave de API, sobre `main` + CG-20.
Comando:

```
codeguard all --run-id real-jueves-plantillas --scan-target samples/security --out <carpeta>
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

generate 0,09 · validate 24,27 · run 4,86 · mutate 28,99 · scan 0,11 · report 0,27 · **total 58,58**

## Contraste con lo ya documentado

Las cifras coinciden con `docs/informe/comparacion-plantillas-groq.md` y con la sección de
`seccion-validacion-ejecucion-llm.md` para la corrida de plantillas (48 · 46 · 100 % · 12/13).
Las corridas de Groq (`groq-01`, `groq-02`) no se volvieron a ejecutar: necesitan red y la clave de API.
Sus cifras vienen de esos documentos del equipo y no de esta sesión.
