# Guion de demo (CG-28)

Duración objetivo: 12 a 15 minutos. Demo en vivo de una corrida completa, con cifras de la
corrida `templates-01` como respaldo si la red o la máquina fallan.

## Antes de la presentación

- Tener el repo en `main` y el entorno listo (`uv sync --frozen --group dev`).
- Tener preparada la carpeta de salida de la corrida de respaldo (`out/`, ignorada por git).
- No tener `.env` en la máquina de la demo: la corrida con plantillas no lo necesita.

## Plan de tiempos (14 diapositivas, unos 13 minutos)

| Diapositiva | Quién | Tiempo | Qué se muestra |
| --- | --- | --- | --- |
| 1 a 2 · Portada y problema | Christian | 1:15 | «Que las pruebas pasen no demuestra que sirvan»; `assert True` pasa siempre y el filtro lo rechaza con `TAUTOLOGICAL_ASSERTION` |
| 3 · Contrato y oráculo | Christian | 0:45 | `specs/contracts.yaml`: 46 casos con esperados calculados a mano |
| 4 · Arquitectura | Christian | 1:00 | Puertos y adaptadores, `Strategy`, cadena de reglas, `sciref` inmutable |
| 5 · Generación y filtro | Abner | 1:00 | 48 propuestas, 46 válidas, rechazos con motivo y `ledger.jsonl` |
| 6 · Ejecución y cobertura | Abner | 1:00 | 46 de 46, 100 % de líneas y ramas de `sciref` |
| 7 · Mutación | Marcelo | 1:15 | 13 mutantes, 12 detectados, M03 equivalente aparte |
| 8 · Alertas estáticas | Marcelo | 0:45 | CG001 y CG002, 4 de 4; son indicios, no OWASP |
| 9 · Demo | Los tres | 2:45 | Prueba generada, 46 de 46, M04 detectado, `report.html` |
| 10 · Plantillas frente a Groq | Abner | 1:00 | 12 de 12 frente a 10 de 12; la cobertura no basta |
| 11 · Reproducibilidad | Abner | 0:20 | Semilla 42, `uv.lock`, CI, `--replay` |
| 12 · Límites | Marcelo | 1:00 | No es *sandbox*, CG002 sin alias, muestra pequeña |
| 13 · Quién hizo qué | Los tres | 0:45 | Cada uno dice su contribución en 15 s |
| 14 · Cierre | Christian | 0:30 | Cumplido y trabajo futuro |

Las notas del orador (quién habla, tiempo y qué decir) están en cada diapositiva de
`CG-28-diapositivas.pptx`.

**Reparto de la demo (diapositiva 9):** Christian muestra `out/demo/proposals/test_clamp_cl_01.py` y su caso
CL-01; Abner abre `report.html` con 46 de 46 y la cobertura; Marcelo muestra M04 detectado por
`test_clamp_cl_03` y la sección de alertas. Respaldo: capturas en `docs/informe/capturas/`.

## Comandos de la demo

Un solo comando reproduce todo el pipeline (49 s en la corrida de respaldo; en otra máquina con
Windows 11 tardó 127 s el 29/11, así que conviene lanzarlo antes y enseñar el `out/` ya generado):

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
| Tiempo total de la corrida | 49,3 s en la corrida de respaldo; 127 s en otra máquina con Windows (depende del equipo y del antivirus) |

## Qué decir de los límites (obligatorio)

- Las reglas CG001 y CG002 no siguen alias ni importaciones directas: `from os import system`
  o `import os as o` no se detectan. Bandit sí. Ver `docs/contraste-bandit.md`.
- Bandit da falsos positivos con literales fijos (`eval("1 + 1")`). Nuestras reglas no.
- Con Groq, dos mutantes sobreviven (M02 y M11), frente a cero con plantillas. Ver
  `docs/informe/comparacion-plantillas-groq.md`.
- CodeGuard AI **no es una sandbox**: ejecuta las pruebas propuestas en subprocesos con copia temporal,
  límite de tiempo y verificación SHA-256, pero sin aislar la red ni el sistema de archivos. Solo se usa con
  código propio o autorizado, también con las pruebas de un modelo.
- `threshold_crossings` no tiene caso inválido porque su contrato no define excepciones: las series de 0 o 1
  elemento son casos frontera.

## Cierre

Lo que se cumple: el pipeline completo es reproducible con un comando, el filtro rechaza lo
que debe rechazar y las pruebas se ejecutan en copias temporales sin tocar `sciref`.
Trabajo futuro: seguir alias de importación en CG002, ampliar el catálogo de mutantes y comparar más modelos
con el mismo contrato.
