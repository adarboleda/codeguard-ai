# CodeGuard AI: informe técnico

*Christian Bonifaz, Marcelo Acuña y Abner Arboleda. Versión consolidada de las secciones de `docs/informe/` (E9), pensada para 4 a 6 páginas. Cifras de la corrida de respaldo `templates-01` (plantillas, sin red) y de las corridas `groq-01` y `groq-02` (25 y 26/11/2026). CodeGuard AI se inspira en las prácticas de la HEP Software Foundation (HSF); no es una colaboración ni cuenta con el aval del CERN ni de la HSF.*

## 1. Problema y objetivo

Una prueba generada automáticamente, por una plantilla o por un modelo de lenguaje, solo es un candidato. Si se juzga por el volumen de código o por si pasa sobre la implementación actual, aparecen tres riesgos conocidos en software científico: oráculos circulares que copian el comportamiento del código en lugar de su contrato; candidatos defectuosos descartados en silencio, que inflan la tasa de validez; y cobertura de líneas alta con pruebas que no detectan defectos.

**CodeGuard AI** responde con un pipeline reproducible que genera pruebas `pytest` a partir de contratos escritos a mano, filtra cada candidato con reglas explícitas y registradas, ejecuta solo las válidas en copias temporales, mide cobertura de líneas y ramas por separado, las enfrenta a un catálogo de mutantes y revisa patrones de riesgo estático. El caso de estudio es el paquete `reference/sciref/`, con 6 funciones en 3 módulos:

| Módulo | Funciones |
| --- | --- |
| `sciref.numeric` | `weighted_mean`, `clamp`, `normalize_minmax` |
| `sciref.signals` | `moving_average`, `threshold_crossings` |
| `sciref.validation` | `validate_range` |

El núcleo obligatorio funciona **sin red ni credenciales** y se reproduce con un comando (`codeguard all`). La extensión con Groq es opcional y está apagada por defecto.

## 2. Relación con CERN y HSF

La relación es una inspiración metodológica. Adoptamos cuatro principios de las guías de la HSF: (1) **reproducibilidad**, con dependencias fijas en `uv.lock`, semilla 42, versiones registradas en `run_config.json` y SHA-256 del paquete bajo estudio; (2) **estandarización sobre `pytest`**, con JUnit XML y cobertura de líneas y ramas limitada al código científico; (3) **inmutabilidad del código de referencia**: `sciref` es de solo lectura y cada ejecución y cada mutante operan en copias temporales, con el hash verificado antes y después; (4) **trazabilidad**: cada prueba conserva el `case_id` de su contrato.

## 3. Arquitectura

Seis etapas desacopladas que se comunican por artefactos en `out/<run_id>/`:

```text
specs/contracts.yaml + seeds_defective.yaml
  [1 generate] -> proposals/ (test_*.py + manifest.json)
  [2 validate] -> ledger.jsonl (48 propuestas: 46 válidas, 2 rechazadas)
  [3 run]      -> junit.xml + coverage.json (en copia temporal)
  [4 mutate]   -> mutants.json (13 mutantes)
  [5 scan]     -> findings.json (reglas CG001 y CG002)
  [6 report]   -> results.json + report.html + run_config.json
```

El código (`src/codeguard/`) sigue una arquitectura de puertos y adaptadores: el **dominio** (modelos inmutables, métricas, ledger, errores) no depende de nada; los **puertos** son contratos `Protocol`; la **aplicación** agrupa los casos de uso (`GenerateTests`, `ValidateProposals`, `RunSuite`, `ComputeMetrics`, `RunPipeline`); los **adaptadores** implementan YAML, plantillas Jinja2, reglas AST, subprocesos, cobertura, Groq y HTML. El origen de las propuestas usa el patrón *Strategy* (`ProposalSource`), y el filtro, *Chain of Responsibility*.

Una desviación asumida: `RunPipeline`, `RunSuite`, `ComputeMetrics` y `compare_sources` importan adaptadores concretos y hacen de raíz de composición, en lugar de recibirlos inyectados. Los casos de uso centrales (`GenerateTests`, `ValidateProposals`) sí dependen solo de puertos y se prueban con dobles. No lo refactorizamos tras el congelamiento de funcionalidades.

## 4. El generador y el oráculo

1. **Sin oráculo circular.** Christian implementó `sciref` pero no escribió los valores esperados. Marcelo calculó a mano 44 de los 46 casos de `specs/contracts.yaml` a partir de las definiciones matemáticas. Abner los recalculó a mano y añadió los 2 restantes (`TC-07` y `VR-11`).
2. **Contratos validados al cargar.** Un esquema Pydantic rechaza casos con `expected` y `raises` a la vez, y `inspect.signature` comprueba que cada caso encaje con la firma real de la función.
3. **Cuatro plantillas por tipo de caso:** igualdad exacta o identidad booleana, valores frontera, comparación con `pytest.approx(rel=1e-9)` (con `nan` e infinitos) y excepciones con `pytest.raises`.
4. **Semillas defectuosas en el denominador.** Se añaden dos candidatos defectuosos a propósito: `SEED-SYNTAX-01` (paréntesis sin cerrar) y `SEED-TAUTOLOGY-01` (`assert True`). Una corrida produce **48 propuestas**, de las que 46 deben ser válidas.
5. **Trazabilidad.** El `case_id` aparece en el nombre del archivo, en el docstring y en `manifest.json`. El escritor se niega a reutilizar un directorio con archivos previos.
6. **Clases de caso.** Cinco de las seis funciones tienen casos normales, de frontera e inválidos. `threshold_crossings` tiene 2 normales y 5 de frontera, pero ninguno inválido: su contrato no define excepciones y las series de 0 o 1 elemento devuelven `[]`. No inventamos un contrato más estricto solo para completar la clase.

## 5. El filtro de validación

La primera regla que falla fija el motivo del rechazo:

| Orden | Regla | Rechaza si… | Motivo |
| --- | --- | --- | --- |
| 1 | Error de generación | la llamada al modelo falló | `GENERATION_ERROR` |
| 2 | Sintaxis | no pasa `ast.parse` ni `compile` | `SYNTAX_ERROR` |
| 3 | Importación | no se importa en un subproceso aislado, con tiempo límite | `IMPORT_ERROR` |
| 4 | Correspondencia | no llama a la función objetivo o con argumentos que no encajan | `TARGET_NOT_CALLED`, `INVALID_SIGNATURE` |
| 5 | Aserciones útiles | no verifica el resultado (`assert True`, `assert x == x`…) | `NO_ASSERTION`, `TAUTOLOGICAL_ASSERTION` |
| 6 | Valores esperados | (solo modelo) falla sobre el código original | `WRONG_EXPECTATION`, `COLLECTION_ERROR` |

Ninguna propuesta se descarta en silencio: `ledger.jsonl` guarda todas, con fuente, estado, motivo y SHA-256 del código. Con plantillas, **46 de 48 propuestas son válidas (95,8 %)**, por encima de la meta del 90 %. Las dos rechazadas son las semillas, cada una por el motivo correcto. Sin contarlas, la validez es del 100 %. Damos ambas cifras porque el 95,8 % mide que el filtro detecta lo que debe, no que el generador sea perfecto.

El filtro también se equivocó una vez: rechazó 1 de 42 pruebas correctas de Groq porque comprobaba que `normalize_minmax` no modifica su entrada y la regla de aserciones solo miraba el resultado. Se corrigió (una variable pasada a la función cuenta como observada) y se añadieron pruebas de regresión; después, 42/42.

## 6. Ejecución, cobertura y reproducibilidad

Solo las propuestas válidas llegan a `pytest`. Se copian con el paquete a una carpeta temporal y se ejecutan en un subproceso con límite de tiempo (60 s). **Con plantillas se ejecutaron 46 pruebas y pasaron las 46.** La cobertura se mide solo sobre `sciref`, con líneas y ramas por separado: **100 % de líneas y 100 % de ramas** (54 sentencias, 30 ramas), frente a la meta del 90 % y 85 %.

Una corrida completa de `codeguard all` tardó 49 s en la corrida de respaldo y 127 s el 29/11 en otra máquina con Windows 11 (validar 87 s, mutar 33 s, ejecutar 7 s). Depende de la máquina y del antivirus, porque la validación lanza un Python nuevo por propuesta. Las cifras de calidad fueron idénticas en ambas.

- **Un comando** repite el experimento y guarda `run_config.json` (semilla 42, versiones, límites y SHA-256 de cada archivo de `sciref`). Las dependencias exactas están en `uv.lock`.
- **Determinista:** dos ejecuciones de `generate` con plantillas producen los mismos archivos, byte a byte.
- **Verificable:** la CI ejecuta lint, tipos y pruebas en Ubuntu y Windows, exige el 80 % de cobertura de `src/codeguard` (hoy 98,29 %, 502 pruebas) y busca secretos con gitleaks, con una regla propia para claves de Groq.
- **Sin red ni credenciales** en el pipeline obligatorio; la clave solo vive en `.env`, ignorado por git.

## 7. Mutación

El catálogo tiene 13 mutantes sobre las 6 funciones. Cada uno se aplica en su propia copia temporal y se ejecuta la suite validada. La línea base debe estar en verde antes de mutar. Un mutante que rompe la importación o agota el tiempo es `INVALID` y nunca cuenta como detectado. Para cada mutante detectado, `mutants.json` guarda las pruebas que fallaron (`killed_by`).

Con plantillas, **12 de 12 mutantes válidos son detectados (100 %)**. M03 (`clamp`) es equivalente: con `x == lo` ambos caminos devuelven `lo`, así que ninguna prueba puede distinguirlo. Se marca a mano en el catálogo y queda fuera del denominador. La tasa es detectados / (detectados + sobrevivientes).

## 8. Alertas estáticas

CG001 (`eval` y `exec` con argumento no literal) y CG002 (`subprocess` con `shell=True` y `os.system`) se evalúan sobre `samples/security`: los 4 ejemplos inseguros generan una alerta cada uno en la línea correcta, y los 4 seguros no generan ninguna. Contra Bandit 1.8.6, coincide en las 4 líneas inseguras, pero Bandit da 2 falsos positivos de severidad media en los ejemplos seguros (`eval("1 + 1")` y `exec("VALUE = 42")`) y detecta alias que nosotros no seguimos. Por eso CG001 y CG002 son un complemento y no reemplazan un análisis más completo.

## 9. Extensión con un modelo de lenguaje

`GroqProposalSource` implementa el mismo puerto que las plantillas, de modo que sus pruebas pasan por el mismo filtro, ejecutor y mutantes. El *prompt* es de caja negra: lleva la firma, el docstring y el contrato, nunca el código ni los valores esperados. Se usa `openai/gpt-oss-120b` con temperatura 0, una llamada por función (6 por corrida). Cada respuesta cruda se guarda en `out/<run_id>/llm/` con modelo, *prompt*, fecha y tokens, y `--replay` regenera las mismas pruebas sin clave ni red. El modelo no es el oráculo: la regla 6 rechaza lo que falle sobre el código original.

| Indicador | Plantillas | Groq (`groq-01`) |
| --- | --- | --- |
| Propuestas · válidas | 48 · 46 | 42 · 42 |
| Validez | 95,8 % | 100,0 % |
| Cobertura de líneas · ramas | 100 % · 100 % | 98,1 % · 96,7 % |
| Mutantes detectados | **12/12 (100 %)** | **10/12 (83,3 %)** |
| Sobrevivientes | — | M02, M11 |
| Tokens por corrida | — | 7.517 |

La segunda corrida (`groq-02`) dio 43 propuestas, 41 válidas (95,3 %), 100 % de líneas y ramas, 10/12 mutantes y 7.749 tokens. Lo que aprendimos:

1. **Detectando defectos ganan las plantillas.** En validez y cobertura son comparables.
2. **Los dos mutantes que sobreviven son los mismos en ambas corridas: puntos ciegos, no azar.** M02 omite la comprobación de peso negativo, y Groq usa pesos `[1, -1]`, de suma 0, así que el original y el mutante lanzan `ValueError` por otra razón. M11 hace que el bucle empiece en 0 y solo se delata con una serie como `[5, 0]` con umbral 3; ninguna prueba de Groq la usa.
3. **La cobertura no basta.** `groq-02` alcanza el 100 % de líneas y ramas y aun así deja sobrevivir M02 y M11.
4. **Hay que verificar al modelo.** En `groq-02` calculó mal dos valores esperados de `threshold_crossings` (`[3]` en lugar de `[2]`); la regla 6 los rechazó con `WRONG_EXPECTATION` y siguen en el denominador.
5. **Con temperatura 0 el resultado no es repetible:** solo 8 de 42 archivos coinciden entre las dos corridas. Por eso se guardan las respuestas.

El replay de `groq-01` se verificó el 30/11 sin clave ni red: 42/42 válidas, cobertura 98,1 % y 96,7 %, 10/12 mutantes, con M02 y M11 como sobrevivientes. La extensión se integra apagada por defecto y no sustituye a las plantillas ni al oráculo.

## 10. Límites

- **No es una sandbox.** Las pruebas propuestas, también las de un modelo, se ejecutan en subprocesos con copia temporal, límite de tiempo y verificación SHA-256 de `sciref`, pero sin aislar la red ni el sistema de archivos. Solo debe usarse con código propio o autorizado.
- **Muestra pequeña.** Un modelo, un *prompt* y dos corridas. Con 12 mutantes válidos cada uno pesa 8,3 puntos: 83,3 % frente a 100 % son dos mutantes, no una estadística general.
- **Catálogo acotado.** 13 mutantes elegidos a mano sobre 6 funciones pequeñas. El programa no descubre solo los equivalentes.
- **Validez en parte por construcción.** La de las plantillas se apoya en un oráculo hecho a mano y en plantillas deterministas.
- **Heurística estática.** La regla de aserciones analiza el código sin ejecutarlo y puede equivocarse, como ocurrió una vez.
- **Falsos negativos de CG002.** No sigue alias ni importaciones directas (`from os import system`, `import os as o`). Bandit sí.
- **Alcance.** Funciones con contrato; no cubre efectos secundarios, código de terceros ni una certificación OWASP.
- **Dependencia del proveedor.** `--replay` conserva las pruebas, no el comportamiento del modelo.

## 11. Cómo reproducir

```bash
uv sync --frozen --group dev
uv run codeguard all --run-id demo --scan-target samples/security

# con las respuestas guardadas de Groq, sin clave ni red:
uv run codeguard generate --source groq --replay groq-01 --run-id groq-01-replay
uv run codeguard validate --run-id groq-01-replay
uv run codeguard run --run-id groq-01-replay
uv run codeguard mutate --run-id groq-01-replay
uv run codeguard compare --templates demo --groq groq-01-replay
```

Los artefactos quedan en `out/<run_id>/`: `ledger.jsonl`, `junit.xml`, `coverage.json`, `mutants.json`, `mutants.csv`, `findings.csv`, `results.json`, `run_config.json` y `report.html`.
