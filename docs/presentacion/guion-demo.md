# Guion de demo (CG-28)

Duración objetivo: 12 a 15 minutos. Demo en vivo de una corrida completa, con cifras de la
corrida `real-jueves-plantillas` como respaldo si la red o la máquina fallan.

## Antes de la presentación

- Tener el repo en `main` y el entorno listo (`uv sync --frozen --group dev`).
- Tener preparada la carpeta de salida de la corrida de respaldo (`out/`, ignorada por git).
- No tener `.env` en la máquina de la demo: la corrida con plantillas no lo necesita.

## Plan de tiempos

| Minuto | Bloque | Qué se muestra |
| --- | --- | --- |
| 0:00 a 1:30 | Problema y objetivo | Pruebas que generamos sin revisión humana: ¿cómo sabemos que valen? |
| 1:30 a 3:00 | Contrato y oráculo | `specs/contracts.yaml`: entradas, salidas esperadas calculadas a mano |
| 3:00 a 5:00 | Generación y filtro | Propuestas, rechazos (`SYNTAX_ERROR`, `TAUTOLOGICAL_ASSERTION`) y `ledger.jsonl` |
| 5:00 a 7:00 | Ejecución y cobertura | Pruebas en copia temporal, 46 de 46, 100 % de líneas y ramas |
| 7:00 a 9:00 | Mutación | 13 mutantes, 12 detectados, M03 equivalente aparte |
| 9:00 a 10:30 | Alertas estáticas | CG001 y CG002 sobre `samples/security`, 4 de 4 |
| 10:30 a 12:00 | Reportes y reproducibilidad | `report.html`, CSV, `run_config.json` |
| 12:00 a 14:00 | Límites y decisiones | Falsos negativos de CG002, Bandit, Groq frente a plantillas |
| 14:00 a 15:00 | Cierre | Qué falta y qué sigue |

## Comandos de la demo

Un solo comando reproduce todo el pipeline (tarda cerca de un minuto):

```
codeguard all --run-id demo --scan-target samples/security
```

Mientras corre, mostrar un archivo generado, por ejemplo `out/demo/proposals/test_clamp_cl_01.py`:

```python
def test_clamp_cl_01() -> None:
    result = clamp(x=5, lo=0, hi=10)
    assert result == pytest.approx(5.0, rel=1e-9)
```

Su oráculo está en el comentario del archivo: 0 ≤ 5 ≤ 10, así que el resultado es 5.

## Cifras para decir en voz alta (corrida de respaldo)

| Indicador | Valor |
| --- | --- |
| Propuestas (incluye 2 semillas defectuosas) | 48 |
| Válidas | 46 (95,8 %) |
| Pruebas pasadas | 46 de 46 |
| Cobertura de líneas y ramas de `sciref` | 100 % y 100 % |
| Mutantes detectados | 12 de 12 válidos (100 %); M03 equivalente |
| Alertas estáticas | 4 (CG001 ×2, CG002 ×2), las 4 de los ejemplos inseguros |
| Tiempo total de la corrida | 58,6 s |

## Qué decir de los límites (obligatorio)

- Las reglas CG001 y CG002 no siguen alias ni importaciones directas: `from os import system`
  o `import os as o` no se detectan. Bandit sí. Ver `docs/contraste-bandit.md`.
- Bandit da falsos positivos con literales fijos (`eval("1 + 1")`). Nuestras reglas no.
- Con Groq, dos mutantes sobreviven (M02 y M11), frente a cero con plantillas. Ver
  `docs/informe/comparacion-plantillas-groq.md`.

## Cierre

Lo que se cumple: el pipeline completo es reproducible con un comando, el filtro rechaza lo
que debe rechazar y las pruebas se ejecutan en copias temporales sin tocar `sciref`.
Lo que falta: la integración final de la evaluación de mutantes en el pipeline (decisión
pendiente del equipo) y la revisión de los PRs abiertos.
