# CodeGuard AI

[![CI](https://github.com/adarboleda/codeguard-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/adarboleda/codeguard-ai/actions/workflows/ci.yml)

**CodeGuard AI** es una herramienta CLI en Python para generación, validación y evaluación reproducible de suites de pruebas `pytest` a partir de contratos en YAML. Funciona **100 % en local sin credenciales ni red** mediante plantillas deterministas Jinja2, e incluye de forma opcional una fuente de propuestas con Groq (`--source groq`) y su modo de reproducción sin red (`--replay`).

---

## Tabla de contenidos

1. [Objetivo](#objetivo)
2. [Requisitos e instalación con `uv`](#requisitos-e-instalación-con-uv)
3. [Reproducción paso a paso con `make all`](#reproducción-paso-a-paso-con-make-all)
4. [Comandos de la CLI (`codeguard`)](#comandos-de-la-cli-codeguard)
5. [Formato de entradas (`contracts.yaml` y `catalog.yaml`)](#formato-de-entradas-contractsyaml-y-catalogyaml)
6. [Extensión opcional con Groq (`.env`) y modo `--replay`](#extensión-opcional-con-groq-env-y-modo---replay)
7. [Estructura del proyecto y configuración](#estructura-del-proyecto-y-configuración)
8. [Entorno de desarrollo y calidad](#entorno-de-desarrollo-y-calidad)
9. [Flujo de trabajo, equipo y licencia](#flujo-de-trabajo-equipo-y-licencia)

---

## Objetivo

CodeGuard AI implementa un pipeline auditable de punta a punta sobre un paquete de referencia (`reference/sciref/`):

1. **Generación determinista desde contratos**: lee contratos de funciones y casos calculados a mano (`specs/contracts.yaml`) más 2 semillas defectuosas intencionales (`specs/seeds_defective.yaml`), generando pruebas `pytest` trazables por `case_id` mediante plantillas Jinja2.
2. **Validación multicapa con denominador explícito**: filtra las propuestas mediante reglas encadenadas (`syntax` → `import` en subproceso aislado → `target` → `assertions`) y registra **todas** las propuestas (aceptadas y rechazadas) en `ledger.jsonl`.
3. **Ejecución aislada y endurecida**: ejecuta únicamente las propuestas válidas sobre copias temporales, con límite de tiempo configurable por proceso (`codeguard.toml`) y verificación de integridad SHA-256 de `reference/sciref/` antes y después de cada corrida (abortando si el hash cambia).
4. **Cobertura de líneas y ramas**: mide cobertura (`--cov=sciref --cov-branch`) exclusivamente sobre el código bajo estudio en la corrida base.
5. **Análisis de mutación curado**: evalúa un catálogo de 13 mutantes (`mutants/catalog.yaml`), excluyendo explícitamente el mutante equivalente (`M03`) e inválidos del denominador (`killed / (killed + survived)`).
6. **Análisis estático de seguridad**: detecta patrones inseguros (`CG001` para `eval`/`exec` y `CG002` para `subprocess(..., shell=True)` / `os.system`) con reglas AST propias.
7. **Reportes reproducibles**: consolida metadatos (`run_config.json`), resumen (`summary.json`), métricas con denominadores explícitos (`results.json`) y un reporte autocontenido en HTML (`report.html`) con tres secciones separadas (pruebas funcionales, mutación y avisos estáticos).

### Qué genera la herramienta y qué aporta una persona

| Lo escribe una persona (especificación) | Lo genera CodeGuard AI |
|---|---|
| Las 6 funciones de `reference/sciref/` y sus contratos | Los 46 archivos `test_*.py` de plantilla, uno por caso del contrato, sin copiar y pegar (`codeguard generate` los recrea byte a byte) |
| Los 46 casos de `specs/contracts.yaml`, con entradas y valores esperados calculados a mano | El registro de validación (`ledger.jsonl`) con el estado y el motivo de cada propuesta |
| Las 2 semillas defectuosas de `specs/seeds_defective.yaml` (rotas a propósito: 46 + 2 = 48 propuestas) | Resultados de `pytest`, cobertura de líneas y ramas, y la clasificación de los 13 mutantes |
| El catálogo de 13 mutantes (`mutants/catalog.yaml`) y los ejemplos de `samples/security/` | Las alertas `CG001` y `CG002`, los reportes JSON, CSV y HTML y `run_config.json` |

Con Groq (opcional), el modelo propone además pruebas a partir del contrato; pasan por el mismo filtro y los valores esperados que invente se rechazan, porque el oráculo sigue siendo el contrato.

### Alcance y límites de seguridad

- **CodeGuard AI no es una sandbox.** Ejecuta código (las pruebas propuestas) en subprocesos, con copia temporal, límite de tiempo y verificación SHA-256 de `reference/sciref/`, pero sin aislar la red, el sistema de archivos ni los privilegios. Úsalo solo con código propio o de origen autorizado; las pruebas generadas por un modelo requieren el mismo cuidado.
- Las alertas `CG001` y `CG002` son **indicios para revisión humana**, no pruebas de explotación ni una cobertura de OWASP Top 10.
- Solo sirve para funciones con un contrato escrito. No cubre efectos secundarios ni código de terceros.

---

## Requisitos e instalación con `uv`

- **Python:** `3.12` (`>=3.12,<3.13`)
- **Gestor de entornos:** [uv](https://docs.astral.sh/uv/getting-started/installation/)
- **Opcional:** `make` (GNU Make) para usar `make all` directamente; en Windows sin `make`, puedes ejecutar el comando equivalente `uv run codeguard all`.

### Pasos de instalación

1. **Clonar el repositorio:**

   ```bash
   git clone https://github.com/adarboleda/codeguard-ai.git
   cd codeguard-ai
   ```

2. **Instalar dependencias exactamente como fija `uv.lock`:**

   - Para ejecutar únicamente el núcleo reproducible (sin red ni llaves):

     ```bash
     uv sync
     ```

   - Para instalar también la extensión opcional de Groq (`llm`) y las herramientas de desarrollo (`ruff`, `mypy`, `pre-commit`):

     ```bash
     uv sync --all-extras
     ```

3. **Comprobar que la CLI quedó instalada:**

   ```bash
   uv run codeguard --help
   ```

---

## Reproducción paso a paso con `make all`

Todo el experimento base se reproduce en un solo comando, sin credenciales ni acceso a internet:

1. **Ejecutar el pipeline completo:**

   ```bash
   make all
   ```

   O especificando un identificador de corrida concreto:

   ```bash
   make all RUN_ID=demo-repro
   ```

   *(En Windows o sistemas sin `make`, ejecuta directamente `uv run codeguard all --run-id demo-repro`.)*

2. **Verificar el resumen en consola:**

   El comando encadena en orden `generate` → `validate` → `run` → `mutate` → `scan` → `report` y al terminar muestra una línea equivalente a:

   ```text
   Pipeline completo (run_id=demo-repro): 46/48 válidas | 46 pruebas base OK | cobertura 100.0 % líneas / 100.0 % ramas | 12/12 mutantes válidos detectados (13 en el catálogo) | 4 hallazgos estáticos | run_config: out/demo-repro/run_config.json
   ```

   > Si la suite base falla o si cambia el hash SHA-256 de `reference/sciref/` antes o durante la corrida, el pipeline aborta con código de salida `1`.

3. **Explorar los artefactos generados en `out/<run_id>/`:**

   | Artefacto | Descripción |
   |---|---|
   | `proposals/manifest.json` y `test_*.py` | 48 propuestas generadas (46 válidas desde plantilla + 2 semillas defectuosas) |
   | `ledger.jsonl` | Registro de validación completo (46 `valid`, 2 `rejected`: `SEED-SYNTAX-01` y `SEED-TAUTOLOGY-01`) |
   | `junit.xml` | Resultado JUnit XML de las 46 pruebas válidas ejecutadas en subproceso |
   | `coverage.json` y `coverage_html/index.html` | Cobertura de líneas y ramas medida solo sobre `sciref` |
   | `mutants.json` | Resultado de los 13 mutantes (`12 KILLED`, `1 EQUIVALENT`: `M03`) |
   | `findings.json` | 4 hallazgos estáticos (`CG001` y `CG002`) sobre `samples/security` y `reference/sciref` |
   | `run_config.json` | Versiones exactas, semilla (`42`), timeouts y hashes SHA-256 de `reference/sciref` |
   | `results.json` | Métricas de validez, cobertura, tasa de mutación con denominador explícito y tiempos por fase |
   | `summary.json` y `report.html` | Resumen consolidado y reporte HTML con secciones separadas de pruebas funcionales, mutación y avisos estáticos |

4. **Abrir el reporte visual:** abre `out/demo-repro/report.html` (y opcionalmente `out/demo-repro/coverage_html/index.html`) en cualquier navegador.

---

## Comandos de la CLI (`codeguard`)

Todos los comandos se invocan con `uv run codeguard <comando>` (o `codeguard <comando>` con `.venv` activado).

| Comando | Descripción | Ejemplo |
|---|---|---|
| `list` | Valida y lista los contratos y casos de `specs/contracts.yaml` | `uv run codeguard list` |
| `generate` | Genera las propuestas `pytest` en `out/<run_id>/proposals/` | `uv run codeguard generate --run-id demo` |
| `validate` | Ejecuta la cadena de validación y escribe `out/<run_id>/ledger.jsonl` | `uv run codeguard validate --run-id demo` |
| `run` | Ejecuta las propuestas válidas del ledger con `pytest` y cobertura en `sciref` | `uv run codeguard run --run-id demo` |
| `mutate` | Evalúa los 13 mutantes de `mutants/catalog.yaml` y guarda `mutants.json` | `uv run codeguard mutate --run-id demo` |
| `scan` | Corre reglas estáticas `CG001`/`CG002` y guarda `findings.json` | `uv run codeguard scan --run-id demo` |
| `report` | Genera `summary.json`, `results.json` y `report.html` en `out/<run_id>/` | `uv run codeguard report --run-id demo` |
| `all` | Ejecuta el pipeline completo (`generate` → `validate` → `run` → `mutate` → `scan` → `report`) | `uv run codeguard all --run-id demo` |
| `compare` | Compara dos corridas (`--templates` vs `--groq`) y genera `comparison.md` y `comparison.json` | `uv run codeguard compare --templates demo --groq groq-run` |

### Opciones útiles

- `--run-id <id>`: nombre de carpeta dentro de `out/`; por defecto usa la marca temporal UTC (`YYYYMMDDTHHMMSSZ`).
- `--no-seeds` (en `generate` y `all`): omite `specs/seeds_defective.yaml` del denominador generado.
- `--timeout <seg>` (en `validate`, `run`, `mutate`, `all`): sobrescribe el límite configurado en `codeguard.toml`.
- `--config <ruta>`: archivo TOML alternativo a `codeguard.toml`.
- `--seed <entero>` (en `all`): semilla registrada en `run_config.json` (por defecto `42`).

---

## Formato de entradas (`contracts.yaml` y `catalog.yaml`)

Los esquemas se validan estrictamente con Pydantic y verificación de firmas (`inspect.signature`) antes de generar o mutar.

### 1. Formato de `specs/contracts.yaml`

Define el paquete objetivo y los contratos de cada función con sus casos de prueba calculados a mano (oráculo independiente).

**Campos principales:**
- Raíz: `version` (entero `>= 1`), `package` (nombre del paquete, p. ej. `sciref`), metadatos opcionales (`responsable`, `revisor`, `fecha`, `fecha_revision`, `estado_revision`) y `functions` (lista no vacía).
- Por función: `name`, `module` (p. ej. `numeric` o `sciref.numeric`), `signature` (debe coincidir exactamente con la función real), `contract`, `notes` (opcional) y `cases` (lista no vacía).
- Por caso:
  - `id`: identificador único del caso (p. ej. `WM-01`). Se guarda en la prueba generada para trazabilidad.
  - `kind`: `normal`, `frontera` (`boundary`) o `invalido` (`invalid`).
  - `inputs`: diccionario parámetro → valor acorde con `signature`.
  - `expected` **o** `raises`: valor esperado **o** nombre de la excepción esperada (exactamente uno de los dos).
  - `oracle`: cálculo manual o justificación independiente.
  - Opcionales: `rel_tol` (tolerancia flotante `>= 0`), `witness_for` (lista de IDs de mutantes), `equivalent_to` (lista de mutantes equivalentes).

**Ejemplo (`specs/contracts.yaml`):**

```yaml
version: 1
package: sciref

functions:
  - name: weighted_mean
    module: numeric
    signature: "weighted_mean(values, weights)"
    contract: "Σ(w·v) / Σw"
    cases:
      - id: WM-01
        kind: normal
        inputs: {values: [1, 2, 3], weights: [1, 1, 1]}
        expected: 2.0
        oracle: "(1·1 + 2·1 + 3·1) / (1 + 1 + 1) = 6 / 3 = 2"

      - id: WM-05
        kind: invalido
        inputs: {values: [1, 2], weights: [-1, 2]}
        raises: ValueError
        oracle: "El contrato rechaza pesos negativos."
        witness_for: [M02]
```

*(Adicionalmente, `specs/seeds_defective.yaml` define las semillas defectuosas `SEED-SYNTAX-01` y `SEED-TAUTOLOGY-01` con `id`, `case_ids`, `target_module`, `target_function`, `file_name`, `expected_reason`, `description` y `code` para comprobar que el validador rechaza propuestas defectuosas y las mantiene en el denominador).*

### 2. Formato de `mutants/catalog.yaml`

Define los mutantes aplicados sobre copias temporales de `reference/sciref/`.

**Campos principales:**
- Raíz: `version`, `responsable`, `package`, `fecha` y `mutants` (lista de mutantes con `id` único).
- Por mutante:
  - `id`: identificador único (`M01`..`M13`).
  - `function`: función objetivo.
  - `original`: fragmento exacto que debe aparecer **una sola vez** en el paquete `sciref`.
  - `mutated`: fragmento de reemplazo aplicado en la copia temporal.
  - Opcionales documentales/clasificación: `family`, `change`, `witness`, `expected` (`{original, mutant}`), y `status` (`killable` o `equivalent`; los marcados como `equivalent` se excluyen del denominador válido de mutación).

**Ejemplo (`mutants/catalog.yaml`):**

```yaml
version: 1
responsable: Marcelo
package: sciref
fecha: 2026-11-22

mutants:
  - id: M01
    family: calculo_numerico
    function: weighted_mean
    change: "Divide entre len(values) en vez de Σw"
    original: "return float(weighted_sum / total_weight)"
    mutated: "return float(weighted_sum / len(values))"
    witness: {values: [1, 3], weights: [1, 3]}
    expected: {original: 2.5, mutant: 5.0}
    status: killable
```

---

## Extensión opcional con Groq (`.env`) y modo `--replay`

El núcleo de CodeGuard AI **no requiere LLM ni credenciales**. Si deseas probar la generación alternativa con la API compatible con OpenAI de Groq y reproducir los resultados sin conexión posteriormente:

### 1. Activar Groq con `.env` (modo en vivo)

1. Instala las dependencias opcionales de LLM (`openai` y `python-dotenv`):

   ```bash
   uv sync --all-extras
   ```

2. Crea tu archivo `.env` local a partir de la plantilla (`.env` está en `.gitignore` y nunca debe subirse al repositorio):

   ```bash
   cp .env.example .env
   ```

   *(En PowerShell: `Copy-Item .env.example .env`)*

3. Edita `.env` y completa tu clave y modelo de Groq:

   ```dotenv
   GROQ_API_KEY=gsk_tu_clave_aqui
   CODEGUARD_LLM_MODEL=llama-3.3-70b-versatile
   ```

4. Ejecuta la generación con Groq y continúa el pipeline con la misma cadena de validación, ejecución y mutación:

   ```bash
   uv run codeguard generate --source groq --run-id groq-live
   uv run codeguard validate --run-id groq-live
   uv run codeguard run --run-id groq-live
   uv run codeguard mutate --run-id groq-live
   uv run codeguard scan --run-id groq-live
   uv run codeguard report --run-id groq-live
   ```

   Cada respuesta cruda del modelo y sus parámetros (`temperature=0`, modelo, tokens, `base_url`) quedan grabados en `out/groq-live/llm/` (sin incluir nunca `GROQ_API_KEY`).

### 2. Reproducir sin red ni clave con `--replay`

Para regenerar exactamente las mismas pruebas a partir de las respuestas guardadas en `out/<run_origen>/llm/` **sin usar red ni `.env`**:

```bash
uv run codeguard generate --source groq --replay groq-live --run-id groq-replay
uv run codeguard validate --run-id groq-replay
uv run codeguard run --run-id groq-replay
uv run codeguard mutate --run-id groq-replay
uv run codeguard scan --run-id groq-replay
uv run codeguard report --run-id groq-replay
```

*(Si tienes una corrida grabada en otra carpeta bajo `out/`, pasa su `<run_id>` a `--replay`.)*

### 3. Comparar Plantillas vs. Groq

Una vez completadas ambas corridas (`demo-repro` con plantillas y `groq-replay` o `groq-live` con Groq), genera la tabla comparativa:

```bash
uv run codeguard compare --templates demo-repro --groq groq-replay
```

Esto crea `out/comparison/comparison.md` y `out/comparison/comparison.json` con las tasas de validez, cobertura y detección de mutantes lado a lado.

---

## Estructura del proyecto y configuración

```text
src/codeguard/
├── domain/         # Modelos inmutables, métricas, ledger y errores de dominio
├── ports/          # Puertos (Protocol) para specs, generación, validación, ejecución, LLM y reglas estáticas
├── application/    # Casos de uso (list, generate, validate, run, mutate/scan/report, metrics, compare)
├── adapters/       # YAML/Pydantic, Jinja2, Groq/replay, reglas AST, Pytest subprocess, HTML/JSON reports
├── cli/            # Interfaz Typer (`codeguard`)
└── templates/      # Plantillas Jinja2 de pruebas y de `report.html.j2`
reference/sciref/   # Paquete científico bajo estudio (inmutable; protegido por reference/sciref.sha256)
specs/              # `contracts.yaml` y `seeds_defective.yaml`
mutants/            # Catálogo de 13 mutantes (`catalog.yaml`)
samples/security/   # Ejemplos seguros e inseguros para probar CG001 y CG002
tests/              # Suite de pruebas unitarias y de integración del propio CodeGuard
docs/               # Plan del proyecto, informe técnico, protocolo de ensayo y presentación
```

Los parámetros operativos (timeouts de ejecución e importación, metas de cobertura 90 % / 85 % sobre `sciref`, y configuración de cliente LLM) viven centralizados en [`codeguard.toml`](codeguard.toml) y se copian a `run_config.json` en cada corrida.

---

## Entorno de desarrollo y calidad

Para verificar estilo, tipado estático, secretos y la suite completa de pruebas del propio CodeGuard:

```bash
uv run pre-commit install               # activa hooks en cada commit (ruff, mypy, gitleaks)
uv run pre-commit run --all-files       # revisa todo el repositorio y el historial con gitleaks
make lint                               # ruff check ., ruff format --check ., mypy
make test                               # uv run pytest
uv run pytest --cov=codeguard --cov-report=term-missing --cov-fail-under=80
```

En CI (GitHub Actions sobre Ubuntu y Windows), cada Pull Request ejecuta `ruff`, `mypy`, `pytest` con cobertura mínima de `80 %` sobre `src/codeguard` y `gitleaks`.

---

## Flujo de trabajo, equipo y licencia

- **GitHub Flow:** `main` protegida; una rama por historia (`feat/CG-XX-...`, `fix/...`, `docs/...`), PR con revisión y aprobación y squash merge.
- **Commits:** [Conventional Commits](https://www.conventionalcommits.org/), p. ej. `docs(readme): write complete README (CG-26)`.
- **Seguridad:** nunca subir `.env`, llaves ni `out/`. El archivo `.gitleaks.toml` bloquea claves genéricas y claves de Groq (`gsk_*`).
- **Documentación del proyecto:** [docs/plan-de-proyecto.md](docs/plan-de-proyecto.md) · [docs/ensayo-reproduccion.md](docs/ensayo-reproduccion.md).

**Equipo:** Abner Arboleda · Christian Bonifaz · Marcelo Acuña

**Licencia:** [MIT](LICENSE)
