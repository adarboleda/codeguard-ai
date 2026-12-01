# **Guía de CodeGuard AI: del contrato a la defensa**

> Estado (29/11): CodeGuard AI funciona de principio a fin con un comando: genera pruebas `pytest` desde contratos YAML, las filtra, las ejecuta con cobertura de líneas y ramas, las enfrenta a 13 mutantes controlados y emite alertas estáticas (`eval`, `exec`, `shell=True`, `os.system`). Todo se exporta a JSON, CSV y HTML. Esta guía cubre la instalación, la comprobación y un recorrido para explicarlo etapa por etapa. Todo se ejecuta en la terminal (PowerShell) y se mira en el navegador. No hay servidor ni dashboard.
>
> **Qué se comprobó el 29/11** (Windows 11, Python 3.12.16 con uv 0.13.7): `ruff check` y `ruff format --check` limpios, `mypy` sin errores (124 archivos), **502 pruebas pasadas con 98,29 % de cobertura de `src/codeguard`** (la CI exige 80 %), el pipeline completo (`codeguard all`) y cada etapa por separado. El 30/11 se verificó además el modo `--replay` con las respuestas reales de `groq-01` (Parte 2, sección 9). **Qué no se comprobó:** la llamada real a Groq, la CI en GitHub, `gitleaks` ni `pre-commit`.

## **La idea general (para abrir y para cerrar)**

CodeGuard AI responde una pregunta: **«si una herramienta genera pruebas automáticamente, ¿cómo sabemos que valen algo?»**. Una demo con todo en verde no demuestra nada; hay que enseñar que las pruebas **fallan cuando el código tiene un defecto**.

```
specs/contracts.yaml  (6 funciones, 46 casos con el resultado esperado calculado a mano)
   │  codeguard generate
   ▼
48 propuestas de prueba = 46 desde plantillas Jinja2 + 2 semillas defectuosas a propósito
   │  codeguard validate  ── cadena de 6 reglas: la primera que falla da el motivo
   ▼
ledger.jsonl: TODAS las propuestas, con estado y motivo   (46 válidas · 2 rechazadas)
   │  codeguard run  ── solo las válidas, en copia temporal, con timeout
   ▼
junit.xml + cobertura de líneas y ramas, solo de reference/sciref      (46/46 · 100 % · 100 %)
   │  codeguard mutate  ── 13 mutantes del catálogo, cada uno en su propia copia
   ▼
mutants.json: KILLED / SURVIVED / EQUIVALENT / INVALID     (12 de 12 válidos detectados)

   codeguard scan  ── reglas CG001 y CG002 sobre samples/security     (4 de 4 inseguros, 0 en los seguros)
   │
   ▼
codeguard report ──► summary.json · results.json · report.html      (codeguard all hace todo y añade CSV y run_config.json)
```

> 💬 **Cómo explicarlo:** «La cobertura solo dice qué líneas se ejecutaron, no si alguien comprobó su resultado. Por eso medimos también la **mutación**: rompemos el código a propósito, de 13 formas distintas, y vemos si alguna prueba lo nota. Además, ninguna propuesta se borra en silencio: el registro guarda las aceptadas y las rechazadas con su motivo, y el porcentaje de validez cuenta las dos semillas rotas. Y el programa no necesita red ni claves: el modelo de lenguaje, Groq, es una extensión opcional que pasa por el mismo filtro.»

---

## **Parte 0: instalación y comprobación (una sola vez, y repasar 30 minutos antes de la demo)**

### **0.1 Qué necesita cada etapa**

| Herramienta | Versión | Para qué | Cómo se comprueba |
| --- | --- | --- | --- |
| Git | cualquiera | Clonar y actualizar el repositorio | `git --version` |
| uv | 0.13 probado | Crea el entorno virtual e instala las dependencias exactas de `uv.lock` | `uv --version` |
| Python | **3.12** (`>=3.12,<3.13`) | Todo el programa. **No hace falta instalarlo a mano:** si el del sistema es otro (aquí es 3.13), uv descarga el 3.12 solo | `uv run python --version` |
| Navegador | cualquiera | Abrir `report.html` y el reporte de cobertura | — |
| Excel | opcional | Abrir los `.csv` (separador `;`, ya vienen con la marca de codificación que Excel necesita) | — |
| `make` | opcional | Solo atajo de `uv run codeguard all`. **En Windows normalmente no existe: usa el comando de uv** | `make --version` |
| Clave de Groq (`.env`) | opcional | Solo para la extensión con LLM (`--source groq`) | ver 0.2, paso 5 |
| Internet | — | Solo para instalar las dependencias y, si se usa, llamar a Groq. El experimento base **no** lo necesita | — |

### **0.2 Instalación, en este orden**

**1. Clona el repositorio.**

```powershell
git clone https://github.com/adarboleda/codeguard-ai.git
cd codeguard-ai
```

Si ya lo tienes: `git status` (no debe haber archivos modificados), `git switch main` y `git pull`.

**2. Instala uv** si `uv --version` no se reconoce:

```powershell
winget install --id=astral-sh.uv -e
```

Cierra y abre otra terminal para que lo encuentre.

**3. Instala las dependencias exactamente como fija `uv.lock`.**

```powershell
uv sync --all-extras
```

- Crea la carpeta `.venv\` con Python 3.12, las 8 dependencias del núcleo (pytest, pytest-cov, coverage, pyyaml, pydantic, jinja2, typer, bandit) y las herramientas de desarrollo (ruff, mypy, pre-commit).
- `--all-extras` añade además `openai` y `python-dotenv`, que solo usa Groq. **Hazlo siempre:** sin ellos `mypy` falla («Cannot find implementation or library stub for module named dotenv») y, lo más traicionero, `--source groq` no lee el `.env`.
- Si solo vas a ejecutar el núcleo reproducible, `uv sync` basta.

**4. Comprueba que la CLI quedó instalada.**

```powershell
uv run codeguard --help
```

Debe listar 9 comandos: `list`, `generate`, `validate`, `run`, `mutate`, `scan`, `report`, `all` y `compare`.

**5. Solo si vas a usar Groq: crea el `.env`** (está en `.gitignore`: nunca se sube).

```powershell
Copy-Item .env.example .env
```

Y rellena las dos variables:

| Variable | Qué poner |
| --- | --- |
| `GROQ_API_KEY` | La clave de la consola de Groq (empieza por `gsk_`). Nunca en el código, en un commit ni en un log |
| `CODEGUARD_LLM_MODEL` | El modelo. Las corridas del informe usaron `openai/gpt-oss-120b` |

**6. Opcional, para contribuir: activa los ganchos de Git.**

```powershell
uv run pre-commit install
```

Antes de cada commit corre `ruff`, `mypy`, `gitleaks` (bloquea claves, incluidas las de Groq) y revisiones de formato.

### **0.3 Comprobación final: todo debe coincidir**

Estos comandos solo leen o escriben en `out\` (que git ignora). El orden va de más barato a más caro.

```powershell
uv --version
uv run codeguard list
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run codeguard all --run-id comprobacion --scan-target samples/security
```

| Comando | Qué debe salir | Si no sale |
| --- | --- | --- |
| `uv --version` | `uv 0.13.x` o superior | Paso 2 |
| `codeguard list` | `Contratos cargados: 6 funciones, 46 casos` y las 6 funciones con sus casos | Paso 3. Si dice «Error de especificación», el YAML o una firma no coincide con `sciref` |
| `ruff check .` | `All checks passed!` | — |
| `ruff format --check .` | `N files already formatted`, sin ninguna línea «would be reformatted» (N cambia al añadir archivos; el 29/11 fueron 152 sin contar las guías nuevas) | `uv run ruff format .` |
| `mypy` | `Success: no issues found in 124 source files` | Paso 3 con `--all-extras` |
| `codeguard all …` | La línea final: `Pipeline completo (run_id=comprobacion): 46/48 válidas \| 46 pruebas base OK \| cobertura 100.0 % líneas / 100.0 % ramas \| 12/12 mutantes válidos detectados (13 en el catálogo) \| 4 hallazgos estáticos \| run_config: out\comprobacion\run_config.json` | Plan B |

El pipeline completo tardó **127 s** en la comprobación del 29/11 (el respaldo anterior decía 49 s): `validate` 87 s, `mutate` 33 s, `run` 7 s. Depende del antivirus y del disco.

**Las pruebas del propio CodeGuard** (opcional, no hace falta antes de la demo):

```powershell
uv run pytest --cov=codeguard --cov-fail-under=80
```

Resultado del 29/11: `502 passed in 1213 s (20 min)` y `Total coverage: 98.29 %`. Tarda porque cada prueba de validación y de ejecución lanza un Python aparte. **En una máquina lenta o con carga pueden salir fallos que no son reales:** `timeout after 10 s` en `test_import_rule.py`, `test_validation_chain.py`, `test_validate_proposals.py` o `test_all_generated_proposals_pass_validation_chain`. En una primera pasada fallaron 9 pruebas: una por faltar `openai` y las demás que revisé, por ese `timeout after 10 s`. Al repetirlas con las extensiones instaladas fallaron 3 y, ejecutadas solas, pasaron; en una segunda pasada completa, **502 de 502**. Si te pasa: cierra programas pesados y repite solo ese archivo.

### **0.4 Ensayo general**

Haz una vez todo el recorrido de la Parte 2 con la corrida `demo`. Así:

- compruebas que las cifras de tu máquina coinciden con las de esta guía;
- dejas `out\demo\` listo para enseñarlo en la demo sin esperar 2 minutos;
- abres `report.html` y `coverage_html\index.html` y confirmas que se ven;
- ensayas el experimento del mutante que sobrevive (sección 6.3).

Un `--run-id` **no se puede reutilizar**: `generate` se niega si `out\<run_id>\proposals` ya tiene archivos. Usa un nombre nuevo o borra esa carpeta a mano.

---

## **Parte 1: levantar el día de la demo**

No hay ningún servidor. Con el entorno instalado, una sola línea reproduce todo:

```powershell
cd codeguard-ai
uv run codeguard all --run-id demo --scan-target samples/security
```

*(Con `make` instalado: `make all RUN_ID=demo`. Sin `--scan-target` escanea `samples/security` **y** `reference/sciref`: da los mismos 4 hallazgos, porque `sciref` está limpio.)*

Conviene tener abiertas, antes de empezar:

- **La terminal** en la carpeta del proyecto, con la fuente grande.
- **El editor** con `specs\contracts.yaml`, `reference\sciref\numeric.py` y `mutants\catalog.yaml`.
- **El navegador** con `out\demo\report.html` y `out\demo\coverage_html\index.html`.
- **El explorador de archivos** en `out\demo\`, para enseñar lo que se guarda: `proposals\`, `ledger.jsonl`, `junit.xml`, `coverage.json`, `mutants.json`, `findings.json`, `results.json`, `run_config.json` y los `.csv`.

> 💬 **Consejo:** lanza `codeguard all` **antes** de empezar la demo y enseña `out\demo\` ya generado. Si quieres mostrarlo en vivo, lánzalo y habla de la arquitectura mientras corre (≈ 2 minutos en Windows).

---

## **Parte 2: recorrido paso a paso (unos 15 minutos)**

| Sección | Minutos | Comando | ¿Imprescindible? |
| --- | --- | --- | --- |
| 1: el problema y la idea | 1,5 | — | Sí |
| 2: el contrato y el oráculo | 2 | `list` | Sí |
| 3: generar las pruebas | 2 | `generate` | Sí |
| 4: el filtro de validación | 3 | `validate` | Sí |
| 5: ejecución y cobertura | 2 | `run` | Sí |
| 6: mutación | 3 | `mutate` | Sí |
| 7: alertas estáticas | 1,5 | `scan` | Sí |
| 8: reportes y reproducibilidad | 1,5 | `report` / `all` | Sí |
| 9: extensión con Groq | 2 | `generate --source groq`, `compare` | Opcional (ver estado) |
| 10: límites y cierre | 1,5 | — | Sí |

Para ir etapa por etapa usa una corrida nueva (`guia` en los ejemplos). Cada comando imprime una línea de resumen y deja sus archivos en `out\guia\`.

### **1. El problema y la idea (1,5 minutos)**

> 💬 «Generar pruebas con una herramienta es fácil. Lo difícil es saber si sirven. CodeGuard AI lee contratos, genera pruebas, las filtra, las ejecuta y las pone a prueba contra código roto a propósito. Todo es reproducible y cada etapa deja un archivo en disco, así que se puede ejecutar, probar y defender por separado.»

Señala el paquete bajo estudio, `reference\sciref\`: 6 funciones en 3 módulos (`numeric`, `signals`, `validation`). **Nunca se modifica**: su SHA-256 se verifica antes y después de cada ejecución.

### **2. El contrato y el oráculo (2 minutos)**

```powershell
uv run codeguard list
```

Debe imprimir `Contratos cargados: 6 funciones, 46 casos` y, por función, sus casos con `kind` (normal, frontera, inválido), el valor esperado o la excepción y el cálculo a mano (`oracle`).

> 💬 «Cada valor esperado está calculado a mano por **otra persona** que no escribió la función, nunca ejecutando `sciref`. Así evitamos el **oráculo circular**: si el esperado saliera de la propia función, la prueba nunca podría fallar. El cargador valida con pydantic y comprueba que la firma del contrato coincida con la función real; si falta un campo o no coincide, falla con un mensaje claro antes de generar nada.»

### **3. Generar las pruebas (2 minutos)**

```powershell
uv run codeguard generate --run-id guia
```

Salida: `Propuestas generadas: 48 archivos (run_id=guia) en out\guia\proposals`.

Abre `out\guia\proposals\test_clamp_cl_01.py`:

```python
def test_clamp_cl_01() -> None:
    result = clamp(x=5, lo=0, hi=10)
    assert result == pytest.approx(5.0, rel=1e-9)
```

Y `test_weighted_mean_wm_05.py`, que espera una excepción:

```python
def test_weighted_mean_wm_05() -> None:
    with pytest.raises(ValueError):
        weighted_mean(values=[1, 2], weights=[1])
```

> 💬 «Hay cuatro plantillas Jinja2, y el generador elige una por caso: si espera una excepción, `pytest.raises`; si el resultado tiene decimales, `pytest.approx` con tolerancia 1e-9; si es un caso frontera, la de frontera; si no, la normal. Cada archivo lleva el identificador del caso de origen y su cálculo a mano en el docstring: se puede rastrear cada prueba hasta el contrato. Es determinista: dos ejecuciones dan los mismos archivos, byte a byte, y no necesita red.»

**Dato para el tribunal:** 48 = 46 casos del contrato + **2 semillas defectuosas** (`specs\seeds_defective.yaml`): una con sintaxis rota y otra con `assert True`. Entran a propósito para comprobar el filtro y para que el denominador sea honesto.

### **4. El filtro de validación (3 minutos)**

```powershell
uv run codeguard validate --run-id guia
```

Salida: `Validación completada: 46/48 válidas (95.8%), 2 rechazadas [motivos: SYNTAX_ERROR=1, TAUTOLOGICAL_ASSERTION=1] | ledger: out\guia\ledger.jsonl`.

Abre `out\guia\ledger.jsonl` y busca `"status": "rejected"`:

| Propuesta | Motivo | Detalle |
| --- | --- | --- |
| `SEED-SYNTAX-01` | `SYNTAX_ERROR` | `line 10: '(' was never closed` |
| `SEED-TAUTOLOGY-01` | `TAUTOLOGICAL_ASSERTION` | `` `assert True` does not depend on the code under test `` |

> 💬 «Una propuesta es solo un candidato. Pasa por una cadena de reglas y **la primera que falla fija el motivo del rechazo** (Chain of Responsibility). Primero sintaxis; después se importa en un subproceso aislado, con copia temporal y tiempo límite; luego se comprueba que llama a la función real con argumentos que encajan con su firma; después, que tiene una aserción que depende del resultado, no `assert True` ni `assert x == x`; y, solo para las que propone un modelo, que pasan sobre el código original. Ninguna se descarta en silencio: el registro guarda todas, con su fuente, estado, motivo y el SHA-256 del código.»

| Orden | Regla | Rechaza si… | Motivo |
| --- | --- | --- | --- |
| 1 | Error de generación | la llamada al modelo falló | `GENERATION_ERROR` |
| 2 | Sintaxis | no pasa `ast.parse` ni `compile` | `SYNTAX_ERROR` |
| 3 | Importación | falla al importarse en un subproceso aislado | `IMPORT_ERROR` |
| 4 | Correspondencia | no llama a la función objetivo, o con argumentos que no encajan | `TARGET_NOT_CALLED`, `INVALID_SIGNATURE` |
| 5 | Aserciones útiles | sin `assert`, tautológica, o que no verifica el resultado | `NO_ASSERTION`, `TAUTOLOGICAL_ASSERTION` |
| 6 | Valores esperados | (solo Groq) falla sobre el código original | `WRONG_EXPECTATION`, `COLLECTION_ERROR` |

> 💬 **Cómo leer el 95,8 %:** son 46 de 48, porque las dos semillas rotas cuentan en el denominador. Sin ellas, la validez es del 100 %. Damos las dos cifras: el 95,8 % mide que el filtro detecta lo que debe, no que el generador sea perfecto.

**Dato:** el propio registro está protegido. Si editas una línea y dejas un `rejected` sin motivo (o un `valid` con motivo), las etapas siguientes se niegan: `invalid ledger line: a rejected entry needs a reason and a valid entry must not have one`.

### **5. Ejecución y cobertura (2 minutos)**

```powershell
uv run codeguard run --run-id guia
```

Salida:

```
Ejecución: 46 pruebas | 46 aprobadas, 0 fallidas, 0 errores, 0 omitidas | 3.22 s | junit: ...\out\guia\junit.xml
Cobertura de sciref (solo el paquete bajo estudio):
  módulo                     líneas     ramas   líneas sin cubrir
  sciref/__init__.py        100.0 %   100.0 %
  sciref/numeric.py         100.0 %   100.0 %
  sciref/signals.py         100.0 %   100.0 %
  sciref/validation.py      100.0 %   100.0 %
  TOTAL                     100.0 %   100.0 %
  Meta: ≥ 90 % líneas y ≥ 85 % ramas → ✓ cumplida
```

Abre `out\guia\coverage_html\index.html` en el navegador (54 sentencias y 30 ramas cubiertas).

> 💬 «Solo se ejecutan las propuestas válidas, en una **copia temporal** y en un subproceso con **tiempo límite** de 60 segundos, configurable en `codeguard.toml`. Antes y después comprobamos el SHA-256 de `sciref`: si cambiara, el pipeline aborta. La cobertura se mide solo sobre `sciref`, no sobre CodeGuard, y las líneas y las ramas van por separado. Las metas del equipo eran 90 % y 85 %; sale 100 % y 100 %.»

### **6. Mutación (3 minutos)**

```powershell
uv run codeguard mutate --run-id guia
```

Salida: `Mutantes evaluados: 12/12 detectados (0 sobrevivientes, 1 equivalente(s) aparte, 0 inválido(s), 0 timeouts) | archivo: out\guia\mutants.json`.

**6.1 Qué es un mutante.** Abre `mutants\catalog.yaml` en M04:

```yaml
- id: M04
  function: clamp
  change: "Devuelve lo cuando x > hi"
  original: "return float(hi)"
  mutated: "return float(lo)"
  witness: {x: 15, lo: 0, hi: 10}
  expected: {original: 10.0, mutant: 0.0}
```

> 💬 «Un mutante es una copia de `sciref` con un defecto introducido a propósito. Aquí, `clamp(15, 0, 10)` debería dar 10 y el mutante da 0. Hay 13, de varias familias: cálculo numérico, condición lógica, validación, excepción, frontera e índice. Cada uno se aplica en su **propio directorio temporal** y se ejecuta la suite completa. Si alguna prueba falla, el mutante está **KILLED**; si todas pasan, **SURVIVED**. Esa tasa mide la calidad de las pruebas, no su cantidad.»

Abre `out\guia\mutants.json` y enseña `M04`: `"status": "KILLED"`, `"killed_by": ["tests/test_clamp_cl_03.py::test_clamp_cl_03"]`. Ese caso (x = 15 > hi = 10) es el que lo mata.

**6.2 El mutante equivalente.** `M03` cambia `x < lo` por `x <= lo` en `clamp`. Con x igual a `lo` ambas versiones devuelven `lo`: **ninguna entrada los distingue**. Aparece como `EQUIVALENT`, no se ejecuta y queda **fuera del denominador**: por eso son 12 de 12 y no 12 de 13.

> 💬 «Si un mutante no se puede detectar porque no cambia el comportamiento, contarlo como fallo sería injusto y contarlo como éxito sería maquillar. Se reporta aparte. Y un mutante que muere por un error de importación o un timeout se marca `INVALID`: nunca cuenta como detección.»

**6.3 Experimento en vivo: cobertura 100 % y un mutante que sobrevive.** Es la mejor respuesta a «¿por qué la cobertura no basta?». Parte de la corrida `demo`:

```powershell
Remove-Item -Recurse -Force out\debil -ErrorAction SilentlyContinue
Copy-Item -Recurse out\demo out\debil
```

Abre `out\debil\ledger.jsonl` en el editor. Busca la línea que contiene `tpl-clamp-cl_03` y cambia dos cosas en ella:

- `"status": "valid"` por `"status": "rejected"`
- `"reason": null` por `"reason": "TAUTOLOGICAL_ASSERTION"`

Guarda y ejecuta:

```powershell
uv run codeguard run --run-id debil
uv run codeguard mutate --run-id debil
```

Resultado verificado: **45 pruebas, 100 % de líneas y 100 % de ramas, y `11/12 detectados (1 sobrevivientes…)`**. El que sobrevive es **M04**, con el detalle «ninguna prueba falló con el mutante».

> 💬 «Le quitamos una sola prueba, la del caso x = 15 > hi. La cobertura sigue en 100 %: todas las líneas se siguen ejecutando. Pero ahora nadie comprueba que `clamp` devuelva `hi` cuando x lo supera, y el mutante pasa sin que nadie lo note. Eso es lo que la cobertura no ve y la mutación sí.» *(Es una edición manual solo para la demo; el registro original no se toca.)*

### **7. Alertas estáticas (1,5 minutos)**

```powershell
uv run codeguard scan --run-id guia
```

Salida: `Escaneo estático: 4 hallazgos | archivo: out\guia\findings.json`.

| Regla | Archivo | Línea |
| --- | --- | --- |
| `CG001` (HIGH) | `samples/security/insecure_eval.py` | 5 |
| `CG001` (HIGH) | `samples/security/insecure_exec.py` | 6 |
| `CG002` (HIGH) | `samples/security/insecure_os_system.py` | 7 |
| `CG002` (HIGH) | `samples/security/insecure_shell_true.py` | 7 |

Muestra el ejemplo inseguro y su pareja segura:

```python
subprocess.run("ls -l " + path, shell=True, check=True)  # CG002: se marca
subprocess.run(["ls", "-l", path], check=True)  # seguro: no se marca
```

> 💬 «`CG001` marca `eval` o `exec` cuyo argumento no es un literal de texto; `CG002`, `subprocess` con `shell=True` y `os.system`. Son reglas propias sobre el árbol sintáctico (`ast`), con archivo, línea, mensaje, recomendación y severidad. Detectan los **4 de 4 ejemplos inseguros y 0 de los 4 seguros**. Son indicios para revisión humana, no vulnerabilidades confirmadas: `shell=True` solo es peligroso si parte del comando viene de una entrada no confiable.»

**Límites (decirlos tú antes de que pregunten):** no siguen alias ni importaciones directas (`from os import system`, `import os as o`), que Bandit sí detecta; a cambio, Bandit marca `eval("1 + 1")` aunque sea un literal fijo (falso positivo) y nosotros no. Ver `docs\contraste-bandit.md`.

### **8. Reportes y reproducibilidad (1,5 minutos)**

```powershell
uv run codeguard report --run-id guia
```

Genera `summary.json`, `results.json` y `report.html`. Abre `report.html`: tiene **tres secciones separadas** — 1. Pruebas funcionales (propuestas, ejecución, cobertura), 2. Mutación, 3. Avisos estáticos. Es un solo archivo, sin conexión.

**Lo que solo produce `codeguard all`** (no cada etapa por separado):

| Archivo | Contenido |
| --- | --- |
| `run_config.json` | Semilla (42), versiones exactas (Python, pytest, pydantic…), timeouts y el SHA-256 de cada archivo de `sciref` |
| `mutants.csv`, `findings.csv`, `ledger.csv` | Lo mismo que los JSON, para Excel (separador `;`) |

> 💬 «Cualquier corrida se repite con un solo comando y deja su configuración registrada: versiones, semilla, tiempos y huellas del código. Las 51 dependencias están fijadas en `uv.lock`. La CI ejecuta el lint, los tipos y las pruebas en Ubuntu y Windows, y busca secretos con gitleaks.»

**Tiempos de la corrida del 29/11** (segundos): generate 0,4 · validate 87,2 · run 6,9 · mutate 32,6 · scan 0,01 · report 0,3 · **total 127,3**.

### **9. La extensión con Groq (2 minutos, opcional)**

> ✅ **Estado (30/11):** el modo `--replay` **está verificado** con las respuestas reales de la corrida `groq-01` (`out\groq-01\llm\`, 6 archivos, 7.517 tokens), sin clave ni red. Dio 42/42 válidas, cobertura 98,1 % / 96,7 % y 10/12 mutantes detectados (sobreviven M02 y M11), igual que el informe. La llamada **en vivo** a Groq no se repitió: necesita la clave en `.env` y gasta cuota (≈ 7.500 tokens por corrida, 6 llamadas). `out\` no se versiona: **guarda una copia de `out\groq-01\llm\` fuera del repositorio** y adjúntala al release `v1.0`; sin ella no hay replay.

```powershell
# Sin clave ni red, con las respuestas guardadas (verificado el 30/11):
uv run codeguard generate --source groq --replay groq-01 --run-id groq-01-replay
uv run codeguard validate --run-id groq-01-replay
uv run codeguard run --run-id groq-01-replay
uv run codeguard mutate --run-id groq-01-replay

# Comparar las dos fuentes (demo = corrida con plantillas):
uv run codeguard compare --templates demo --groq groq-01-replay

# En vivo (opcional; necesita .env y --all-extras, gasta cuota):
uv run codeguard generate --source groq --run-id groq-live
```

`compare` escribe `out\comparison\comparison.md` y `comparison.json` (comprobado: funciona también con dos corridas de plantillas).

> 💬 «Groq es una segunda fuente de propuestas (patrón Strategy): sus pruebas pasan por el mismo filtro, el mismo ejecutor y los mismos mutantes. El *prompt* es de caja negra: lleva la firma, el docstring y el contrato, **nunca el código ni los valores esperados**. El modelo no es el oráculo: si calcula mal un valor, la regla 6 lo rechaza con `WRONG_EXPECTATION` y sigue contando en el denominador. Está apagado por defecto: `codeguard all` usa plantillas.»

**Resultados del informe** (mismas 6 funciones y mismos 13 mutantes; corridas del 25 y 26/11 con `openai/gpt-oss-120b`, temperatura 0):

| Indicador | Plantillas | Groq (`groq-01`) |
| --- | --- | --- |
| Propuestas · válidas | 48 · 46 | 42 · 42 |
| Validez | 95,8 % | 100 % |
| Cobertura de líneas · ramas | 100 % · 100 % | 98,1 % · 96,7 % |
| Mutantes detectados | **12/12 (100 %)** | **10/12 (83,3 %)** |
| Sobreviven | — | M02 y M11 |

> 💬 «Con temperatura 0 el resultado **no es repetible**: solo 8 de 42 archivos coinciden entre dos corridas. Por eso se guardan las respuestas crudas, con modelo, *prompt*, fecha y tokens: `--replay` regenera exactamente las mismas pruebas sin red ni clave. Ojo con las conclusiones: un modelo, un *prompt* y dos corridas. Con 12 mutantes válidos, cada uno pesa 8,3 puntos: son dos mutantes, no una estadística general.»

### **10. Límites y cierre (1,5 minutos)**

**Límites (obligatorio decirlos):**

- Catálogo acotado: 13 mutantes elegidos a mano sobre 6 funciones pequeñas. M03 se declara equivalente en el catálogo; el programa no lo descubre solo.
- Las reglas `CG001` y `CG002` no siguen alias ni importaciones directas.
- La regla de aserciones analiza el código sin ejecutarlo y puede equivocarse: una vez rechazó una prueba correcta de Groq (1 de 42), y se corrigió con pruebas de regresión.
- La validez de las plantillas se apoya en un oráculo hecho a mano.
- Solo sirve para funciones con contrato: no cubre efectos secundarios, código de terceros ni una certificación OWASP.
- Un modelo, un *prompt* y dos corridas con Groq.

> 💬 «Se cumple lo que prometimos: el pipeline completo se reproduce con un comando, sin red ni credenciales; el filtro rechaza lo que debe y lo muestra con su motivo; las pruebas corren en copias temporales sin tocar `sciref`; y medimos la calidad de las pruebas con mutación, no solo con cobertura. Trabajo futuro: seguir alias de importación en `CG002`, ampliar el catálogo de mutantes y comparar más modelos con el mismo contrato.»

---

## **Plan B si algo falla**

### **Al instalar o al arrancar**

| Si pasa esto | Haz esto |
| --- | --- |
| `uv` no se reconoce | `winget install --id=astral-sh.uv -e` y abre otra terminal |
| El Python del sistema no es 3.12 | No pasa nada: `uv sync` descarga y usa el 3.12 (el proyecto exige `>=3.12,<3.13`) |
| `make` no se reconoce | Es normal en Windows: usa `uv run codeguard all --run-id <id>` |
| `uv run mypy`: «Cannot find implementation or library stub for module named dotenv» (u `openai`) | Falta `--all-extras`: `uv sync --all-extras` |
| `generate --source groq` dice «GROQ_API_KEY is not set: add it to .env, or use --replay <run_id>» | O no hay `.env` con la clave, o falta `python-dotenv` (`uv sync --all-extras`: sin él el `.env` se ignora). Sin clave, usa `--replay` |
| `git pull` dice «Your local changes would be overwritten» | `git status` y `git restore <archivo>` de lo que no tocaste a propósito |
| Un commit fue bloqueado por `gitleaks` | Hay algo con forma de clave en lo que subes. Quítalo; si una clave real llegó a subirse, se revoca en la consola de Groq y se crea otra |

### **Al ejecutar y durante la demo**

| Si pasa esto | Haz esto |
| --- | --- |
| `Error de generación: proposals directory already contains files … use a new --run-id` | Ese `run_id` ya se usó. Elige otro nombre o borra `out\<run_id>` a mano |
| `Error de validación: Proposals manifest not found … run 'codeguard generate' first` | Faltó una etapa. El orden es `generate`, `validate`, `run`, `mutate`, `scan`, `report` |
| `Error de generación: no recorded LLM answers in out\<corrida>\llm` | `--replay` no encuentra las respuestas guardadas: copia esa carpeta `llm` desde la máquina donde se hizo la corrida |
| `Error de especificación: …` | El YAML de contratos tiene un campo faltante o una firma que no coincide con `sciref`. El mensaje dice cuál |
| `Error de ejecución: …ledger.jsonl:N invalid ledger line …` | Editaste el registro y quedó incoherente (`rejected` sin motivo o `valid` con motivo). Ver sección 6.3 |
| El pipeline aborta con código 1 y habla del SHA-256 | Cambió algo en `reference\sciref`. Restáuralo: `git restore reference\sciref`. Nunca se debe modificar |
| `codeguard all` tarda ~2 minutos | Es normal en Windows. Enseña el `out\demo\` ya generado |
| Una prueba del propio CodeGuard falla con `timeout after 10 s` | Máquina lenta o con carga, no un error real: cierra programas pesados y repite solo ese archivo de pruebas |
| `--help` muestra letras raras en lugar de tildes | Cosmético: la consola no está en UTF-8. En PowerShell, `chcp 65001` antes del comando |
| El CSV se ve en una sola columna en Excel | Usa «Datos → Desde texto o CSV» y elige el separador `;` |
| La CI falla en GitHub | Reproduce lo mismo en local: `uv sync --locked --all-extras`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy` y `uv run pytest --cov=codeguard --cov-fail-under=80` |
| No hay internet en la demo | No afecta al núcleo: todo corre en local. Solo Groq en vivo la necesita; usa `--replay` |

---

## **Parte 3: limpiar al terminar**

No hay nada que apagar. Para empezar limpio la próxima vez:

- **Borrar las corridas.** La carpeta `out\` está ignorada por git y se puede borrar entera cuando quieras. Se vuelve a generar con un comando. **Guarda antes** las respuestas de Groq (`out\<corrida>\llm\`): no se pueden regenerar de forma idéntica.
- **Borrar el entorno.** La carpeta `.venv\` se recrea con `uv sync --all-extras`.
- **No subas** `.env`, claves ni `out\` (están en `.gitignore`).

---

## **Anexo: qué se hizo y por qué**

| PR | Qué se hizo | Por qué |
| --- | --- | --- |
| #36 | Repositorio, CI y manejo de secretos (`.env`, gitleaks) | Que cualquiera instale y verifique igual (`uv.lock`), y que ninguna clave llegue al repositorio |
| #38, #39 | Paquete de referencia `sciref` y modelos de dominio inmutables | Una base fija, con contrato, que nunca se modifica |
| #40, #41, #43 | Contratos con oráculo a mano, su revisión y el cargador con validación de firmas | Evitar el oráculo circular y fallar claro ante un contrato mal escrito |
| #42, #44, #45, #59 | Reglas del validador (sintaxis, importación, correspondencia, aserciones) y ledger | Filtrar las propuestas con motivo y no ocultar ninguna |
| #46, #47, #48 | Generación con plantillas Jinja2, semillas defectuosas e integración | Generación determinista y trazable por caso |
| #49, #50, #67 | Catálogo de 13 mutantes, aplicador en copias temporales y evaluador | Medir si las pruebas detectan defectos |
| #51, #66 | Reglas estáticas `CG001`/`CG002` y contraste con Bandit | Alertas propias y sus límites frente a una herramienta externa |
| #53, #56, #57, #61 | Ejecutor con timeout, verificación de SHA-256, cobertura de líneas y ramas, importación aislada | Ejecutar sin tocar `sciref` y sin colgarse |
| #54, #55 | CLI completa, `codeguard all`, `run_config.json`, métricas y tiempos | Un comando que reproduce todo |
| #60, #65, #69 | Reporte HTML, exportación a CSV, jerarquía y diseño adaptable del reporte | Entregar resultados legibles sin código |
| #58, #62 | Fuente con Groq y modo `--replay`; comparación plantillas frente a Groq | Extensión opcional, medida con las mismas métricas |
| #72 y siguientes | Integración del evaluador de mutantes, README, informe, matriz RF/PA, guion y ensayo de reproducción | Cerrar la entrega con evidencia verificable |

**Pendiente:** guardar una copia de `out\groq-01\llm\` y adjuntarla al release `v1.0` (CG-30); confirmar por escrito con el docente que el equipo de tres personas es válido; informe consolidado exportado a PDF (4 a 6 páginas); ensayo de reproducción en limpio con una persona distinta del autor del README (CG-29); CI en verde y `gitleaks detect` limpio sobre `v1.0` antes de la entrega del 1/12.

---

## **Glosario rápido (por si preguntan)**

| Término | En pocas palabras |
| --- | --- |
| **Contrato** | Descripción de lo que debe hacer una función, con una tabla de casos: entradas y resultado esperado |
| **Oráculo** | La fuente de verdad del resultado esperado. Aquí se calcula a mano, sin ejecutar el código |
| **Oráculo circular** | Calcular lo esperado con la propia función que se prueba: la prueba nunca fallaría. Se evita con el cálculo a mano |
| **Propuesta** | Un archivo de prueba candidato, antes de pasar el filtro |
| **Semilla defectuosa** | Propuesta rota a propósito (sintaxis, tautología) para comprobar que el filtro la rechaza |
| **Ledger** | El registro (`ledger.jsonl`) de todas las propuestas, aceptadas y rechazadas, con su motivo |
| **Validez** | Propuestas válidas ÷ propuestas totales, **incluyendo** las semillas defectuosas |
| **Chain of Responsibility** | Patrón: las reglas se aplican en orden y la primera que falla da el motivo |
| **Strategy** | Patrón: plantillas y Groq son dos implementaciones del mismo puerto, intercambiables |
| **Cobertura de líneas / de ramas** | Qué parte del código se ejecutó / qué caminos de cada `if` se recorrieron. No dice si alguien comprobó el resultado |
| **Mutante** | Copia del código con un defecto introducido a propósito |
| **KILLED / SURVIVED** | Alguna prueba falló con el mutante (bien) / todas pasaron (las pruebas no ven ese defecto) |
| **EQUIVALENT** | Mutante que no cambia el comportamiento; no se puede detectar y no cuenta en el denominador |
| **INVALID** | Mutante que «murió» por un error de importación o un timeout; nunca cuenta como detección |
| **Tasa de mutación** | Detectados ÷ (detectados + sobrevivientes). Los equivalentes e inválidos quedan fuera |
| **`CG001` / `CG002`** | Reglas propias: `eval`/`exec` no literal; `subprocess` con `shell=True` o `os.system` |
| **AST** | Árbol sintáctico del código: permite analizarlo sin ejecutarlo |
| **Bandit** | Herramienta externa de seguridad para Python, usada como contraste (B307 y B602) |
| **Groq / LLM** | Modelo de lenguaje que propone pruebas como segunda fuente; opcional y apagado por defecto |
| **Caja negra** | El *prompt* lleva firma, docstring y contrato, nunca el código ni los valores esperados |
| **`--replay`** | Regenera las pruebas de una corrida de Groq desde las respuestas guardadas, sin red ni clave |
| **SHA-256** | Huella de un archivo. Se compara antes y después para demostrar que `sciref` no cambió |
| **`uv.lock`** | Versiones exactas de todas las dependencias, para que la instalación sea idéntica en cualquier máquina |
| **`run_config.json`** | Registro de una corrida: semilla, versiones, tiempos límite y huellas |
