# Guion de la presentación y la demo (CG-28)

14 diapositivas, unos 13 minutos y medio (margen: 12 a 15). Presentan Christian, Abner y Marcelo.

> **Para ver las imágenes:** abre este archivo en la vista previa de Markdown (`Ctrl+Shift+V` en VS Code) o en GitHub.

## Cómo leer este guion

| Marca | Quién habla |
| --- | --- |
| 🔵 | **Christian** |
| 🟢 | **Abner** |
| 🟠 | **Marcelo** |

Cada diapositiva tiene la misma estructura:

- **Imagen** de lo que se ve en pantalla.
- **Señala:** adónde apuntar mientras hablas.
- **Dice:** el texto para decir. No hace falta memorizarlo palabra por palabra, pero sí las cifras.
- **Para entenderlo:** explicación para ti. **No se lee en voz alta.**
- **Si preguntan:** respuestas cortas a las preguntas probables.

Las imágenes se generaron a partir de `CG-28-diapositivas.pptx` con un renderizador propio, así que el tipo de letra
o los saltos de línea pueden variar un poco respecto a PowerPoint.

## Reparto

| Persona | Diapositivas | Su parte en la demo (9) | Tiempo total aproximado |
| --- | --- | --- | --- |
| 🔵 Christian | [1](#d1), [2](#d2), [3](#d3), [4](#d4), [13](#d13), [14](#d14) | La prueba generada y su contrato | 4:35 |
| 🟢 Abner | [5](#d5), [6](#d6), [10](#d10), [11](#d11), [13](#d13) | El reporte: 46 de 46 y cobertura | 4:30 |
| 🟠 Marcelo | [7](#d7), [8](#d8), [12](#d12), [13](#d13) | M04 detectado y alertas | 4:20 |

## Reloj

| Diapositiva | Quién | Dura | Empieza | Termina |
| --- | --- | --- | --- | --- |
| [1 · Portada](#d1) | 🔵 Christian | 0:20 | 0:00 | 0:20 |
| [2 · El problema](#d2) | 🔵 Christian | 1:00 | 0:20 | 1:20 |
| [3 · Contrato y oráculo](#d3) | 🔵 Christian | 0:45 | 1:20 | 2:05 |
| [4 · Arquitectura](#d4) | 🔵 Christian | 1:00 | 2:05 | 3:05 |
| [5 · Generación y filtro](#d5) | 🟢 Abner | 1:00 | 3:05 | 4:05 |
| [6 · Ejecución y cobertura](#d6) | 🟢 Abner | 1:00 | 4:05 | 5:05 |
| [7 · Mutación](#d7) | 🟠 Marcelo | 1:15 | 5:05 | 6:20 |
| [8 · Alertas estáticas](#d8) | 🟠 Marcelo | 0:45 | 6:20 | 7:05 |
| [9 · Demo](#d9) | 🔵🟢🟠 Los tres | 2:45 | 7:05 | 9:50 |
| [10 · Plantillas frente a Groq](#d10) | 🟢 Abner | 1:00 | 9:50 | 10:50 |
| [11 · Reproducibilidad](#d11) | 🟢 Abner | 0:20 | 10:50 | 11:10 |
| [12 · Límites](#d12) | 🟠 Marcelo | 1:00 | 11:10 | 12:10 |
| [13 · Quién hizo qué](#d13) | 🔵🟢🟠 Los tres | 0:45 | 12:10 | 12:55 |
| [14 · Cierre](#d14) | 🔵 Christian | 0:30 | 12:55 | 13:25 |

---

## Antes de la presentación

1. Repo en `main` y entorno listo:

   ```powershell
   uv sync --frozen --group dev
   ```

2. **Generar la corrida de la demo antes de empezar** (tarda entre 49 s y 127 s):

   ```powershell
   uv run codeguard all --run-id demo --scan-target samples/security
   ```

   - `codeguard` a secas solo funciona con el entorno activado (`.\.venv\Scripts\Activate.ps1`); `uv run` no lo necesita.
   - Cada `--run-id` se genera una sola vez. Si `out/demo/` ya existe, **ya tienes la corrida**: úsala. Si quieres
     rehacerla, usa otro nombre (`--run-id defensa`) y enseña esa carpeta.

3. Dejar abiertas estas pestañas, en este orden:

   | Orden | Qué abrir | Quién la usa |
   | --- | --- | --- |
   | 1 | `out/demo/proposals/test_clamp_cl_01.py` | 🔵 Christian |
   | 2 | `specs/contracts.yaml` en la línea 90 (`Ctrl+P`, `contracts.yaml:90`) | 🔵 Christian |
   | 3 | `out/demo/report.html` en el navegador | 🟢 Abner y 🟠 Marcelo |
   | 4 | `out/demo/mutants.json`, buscando `M04` | 🟠 Marcelo |
   | 5 | La carpeta `docs/informe/capturas/` (respaldo) | Quien lo necesite |

4. No hace falta `.env` en la máquina de la demo: la corrida con plantillas no usa Groq.
5. Revisar la fecha de la portada y del pie de las diapositivas (dicen 3/12/2026).

---

<a id="d1"></a>

## Diapositiva 1 · Portada

🔵 **Christian** · 0:20

![Diapositiva 1: portada de CodeGuard AI](capturas/diapositiva-01.png)

**Señala:** la fila de seis pasos (Generar → Alertas).

🔵 **Christian dice:**

> Buenos días. Somos Abner Arboleda, Marcelo Acuña y yo, Christian Bonifaz. Presentamos **CodeGuard AI**, una
> herramienta que genera pruebas para código Python y además **comprueba que esas pruebas sirvan**. Yo explico el
> problema y el diseño, Abner el filtro y la ejecución, Marcelo la mutación y las alertas, y después hacemos una demo
> entre los tres.

---

<a id="d2"></a>

## Diapositiva 2 · El problema

🔵 **Christian** · 1:00

![Diapositiva 2: que las pruebas pasen no demuestra que sirvan](capturas/diapositiva-02.png)

**Señala:** primero el título, después el código con `assert True`, al final la lista de cuatro etapas.

🔵 **Christian dice:**

> **Que las pruebas pasen no demuestra que sirvan.** Hoy un modelo escribe cientos de pruebas en segundos, pero si
> nadie las comprueba, una prueba que siempre pasa da una falsa seguridad.
>
> Miren este ejemplo. Llama a la función `clamp`, pero no mira el resultado: termina en `assert True`. Esta prueba
> pasa siempre, aunque `clamp` esté completamente rota. No protege nada. Nuestro filtro la rechaza con el motivo
> `TAUTOLOGICAL_ASSERTION`.
>
> Esto importa en software científico, donde un resultado numérico incorrecto puede pasar inadvertido. Por eso
> trabajamos en cuatro etapas: **generar** las pruebas, **filtrar** las que no sirven, **ejecutar** las que quedan en
> una copia temporal, y **medir** si de verdad detectan errores.

**Para entenderlo:**

- `assert` es la línea que comprueba algo. Si la condición es falsa, la prueba falla.
- *Tautológica* significa que es verdadera siempre, pase lo que pase en el código.
- `clamp(x, lo, hi)` recorta un número para que quede entre `lo` y `hi`.

**Si preguntan:**

| Pregunta | Respuesta |
| --- | --- |
| ¿Trabajan con el CERN? | No. El CERN y la HEP Software Foundation son inspiración técnica a partir de fuentes públicas, no una colaboración. |
| ¿Es una herramienta de IA? | La generación principal usa plantillas, sin IA. Un modelo (Groq) es una extensión opcional que pasa por el mismo filtro. |

---

<a id="d3"></a>

## Diapositiva 3 · Contrato y oráculo independiente

🔵 **Christian** · 0:45

![Diapositiva 3: seis funciones con contrato y oráculo calculado a mano](capturas/diapositiva-03.png)

**Señala:** los seis nombres de funciones y luego las dos frases de abajo.

🔵 **Christian dice:**

> Para probar la herramienta escribimos un paquete pequeño, `sciref`, con **seis funciones** numéricas: media
> ponderada, recorte, normalización, media móvil, cruces de umbral y validación de rangos.
>
> Cada una tiene un **contrato** en `specs/contracts.yaml`: **46 casos** que dicen, para cada entrada, qué debe salir.
> Son 15 normales, 18 de frontera y 13 inválidos.
>
> Lo importante es que esos valores esperados **se calcularon a mano, sin ejecutar el código**, y los revisó otra
> persona. Así el oráculo no sale ni del modelo ni del código que se prueba, y el experimento no es circular.

**Para entenderlo:**

- **Contrato:** la descripción de lo que una función debe hacer, escrita como casos concretos.
- **Oráculo:** lo que decide cuál es la respuesta correcta.
- **Oráculo circular:** sacar la respuesta esperada ejecutando el mismo código que quieres probar. Si tiene un error,
  la prueba lo daría por bueno.
- **Frontera:** el caso justo en el límite (por ejemplo `x == lo`). **Inválido:** una entrada que debe dar un error.

**Si preguntan:**

| Pregunta | Respuesta |
| --- | --- |
| ¿Quién escribió los valores esperados? | Marcelo escribió 44 casos; Abner los recalculó a mano y añadió 2. Quien escribió las funciones no escribió el oráculo. |
| ¿Por qué `threshold_crossings` no tiene caso inválido? | Su contrato no define excepciones. Las series de 0 o 1 elemento devuelven una lista vacía: son casos frontera. |

---

<a id="d4"></a>

## Diapositiva 4 · Arquitectura

🔵 **Christian** · 1:00

![Diapositiva 4: capas adapters, application, ports y domain](capturas/diapositiva-04.png)

**Señala:** las cuatro capas de arriba abajo, siguiendo la flecha, y después los tres puntos de la derecha.

🔵 **Christian dice:**

> La arquitectura es de **puertos y adaptadores**. Las dependencias apuntan hacia el dominio.
>
> Arriba están los **adaptadores y la línea de comandos**: todo lo que toca el exterior, como leer YAML, ejecutar
> `pytest` o llamar a Groq. Debajo, la capa de **aplicación**, con los casos de uso, que solo conocen **puertos**: los
> puertos son contratos que dicen qué se necesita, sin decir cómo se hace. Y en el centro, el **dominio**, con los
> modelos, que no depende de nada.
>
> Tres decisiones de diseño. Primera, **Strategy**: las plantillas y Groq entran por el mismo puerto y pasan por el
> mismo filtro. Segunda, una **cadena de reglas**: la primera que falla da el motivo del rechazo. Tercera, la
> **referencia es inmutable**: calculamos el SHA-256 de `sciref` antes y después para asegurar que nunca se modifica.

**Para entenderlo:**

- **Puerto:** una interfaz (`Protocol` de Python). **Adaptador:** una implementación concreta de esa interfaz.
- **Strategy:** poder cambiar una pieza por otra equivalente sin tocar el resto.
- **SHA-256:** una huella digital de un archivo. Si cambia un solo carácter, la huella cambia.

**Si preguntan:**

| Pregunta | Respuesta |
| --- | --- |
| ¿Dónde se ve la inversión de dependencias? | `GenerateTests`, `ValidateProposals` y `ValidationChain` dependen de puertos y se prueban con dobles. |
| ¿Hay deuda técnica? | Sí: `RunPipeline` y la línea de comandos importan adaptadores concretos porque arman las piezas. No se refactorizó tras el congelamiento. |

**Pasa la palabra:** «Abner les explica cómo se generan y se filtran las pruebas».

---

<a id="d5"></a>

## Diapositiva 5 · Generación y filtro

🟢 **Abner** · 1:00

![Diapositiva 5: 48 propuestas, 46 válidas y 2 rechazadas](capturas/diapositiva-05.png)

**Señala:** las tres cifras de izquierda a derecha, después los dos cuadros rojos y al final la frase del ledger.

🟢 **Abner dice:**

> A cada prueba generada la llamamos **propuesta**, porque todavía es solo un candidato. En la corrida hay
> **48 propuestas**: 46 salen de plantillas, una por cada caso del contrato, y 2 son **semillas defectuosas** que
> pusimos a propósito para comprobar que el filtro funciona.
>
> El filtro es una cadena de **seis reglas**: error de generación, sintaxis, importación, que la prueba llame de verdad
> a la función, que tenga aserciones útiles y, solo para las pruebas de un modelo, que el valor esperado sea correcto.
>
> Pasan **46 de 48, un 95,8 %**. Los dos rechazos son las semillas: una con la sintaxis rota y otra con `assert True`.
> Sin contar las semillas sería el 100 %. Y nada se descarta en silencio: el archivo `ledger.jsonl` guarda todas las
> propuestas con su motivo de rechazo.

**Para entenderlo:**

| Orden | Regla | Motivo de rechazo |
| --- | --- | --- |
| 1 | Error de generación | `GENERATION_ERROR` |
| 2 | Sintaxis: el archivo se puede compilar | `SYNTAX_ERROR` |
| 3 | Importación: se puede cargar sin fallar (en un subproceso, con límite de tiempo) | `IMPORT_ERROR` |
| 4 | Llama a la función real y con argumentos correctos | `TARGET_NOT_CALLED`, `INVALID_SIGNATURE` |
| 5 | Tiene un `assert` que depende del resultado | `NO_ASSERTION`, `TAUTOLOGICAL_ASSERTION` |
| 6 | El valor esperado pasa sobre el código original (solo Groq) | `WRONG_EXPECTATION`, `COLLECTION_ERROR` |

*Ledger* significa «libro de registro».

**Si preguntan:**

| Pregunta | Respuesta |
| --- | --- |
| ¿Por qué meter pruebas defectuosas? | Para demostrar que el filtro rechaza lo que debe. Por eso el 95,8 % mide al filtro, no que el generador sea perfecto. |
| ¿Por qué filtrar las plantillas si son correctas? | El filtro es el mismo para cualquier fuente; con un modelo protege de pruebas vacías o con valores inventados. |
| ¿El filtro se equivocó alguna vez? | Sí: rechazó 1 prueba correcta de 42 de `groq-01`. Se corrigió y se añadieron pruebas de regresión. |

---

<a id="d6"></a>

## Diapositiva 6 · Ejecución y cobertura

🟢 **Abner** · 1:00

![Diapositiva 6: 46 de 46 pruebas y 100 % de cobertura](capturas/diapositiva-06.png)

**Señala:** las tres cifras grandes, después la tabla por archivo y al final el texto sobre `sciref`.

🟢 **Abner dice:**

> Las pruebas válidas se ejecutan con `pytest` en una **copia temporal**, en un proceso aparte y con un límite de
> **60 segundos**. Pasan las **46 de 46**.
>
> Medimos la **cobertura solo del paquete que estudiamos**, `sciref`, no de nuestra herramienta: **100 % de las líneas**,
> que son 54 sentencias, y **100 % de las ramas**, que son 30. En la tabla se ve el detalle por archivo.
>
> Además, `sciref` nunca se escribe: comparamos su huella SHA-256 antes y después, y si cambiara, la corrida se
> detiene.
>
> Pero hay que tener cuidado: 100 % de cobertura **no demuestra que las pruebas sirvan**. Solo dice que el código se
> ejecutó. Para saber si detectan errores hacemos mutación, y eso lo explica Marcelo.

**Para entenderlo:**

- **Cobertura de líneas:** qué porcentaje de líneas se ejecutó al correr las pruebas.
- **Cobertura de ramas:** si en cada `if` se probaron los dos caminos.
- Una prueba con `assert True` también «cubre» líneas, y aun así no comprueba nada.

**Si preguntan:**

| Pregunta | Respuesta |
| --- | --- |
| ¿Y si una prueba se queda colgada? | Se corta a los 60 s. Un tiempo agotado nunca cuenta como detección de un mutante. |
| ¿Es seguro ejecutar pruebas generadas? | No es una *sandbox*: hay copia temporal, subproceso y límite de tiempo, pero no se aísla la red ni el sistema de archivos. Solo con código propio o autorizado. |

**Pasa la palabra:** «Marcelo explica cómo sabemos que las pruebas detectan errores».

---

<a id="d7"></a>

## Diapositiva 7 · Mutación

🟠 **Marcelo** · 1:15

![Diapositiva 7: 12 de 12 mutantes válidos detectados](capturas/diapositiva-07.png)

**Señala:** la columna de funciones con sus casillas, la casilla blanca de M03 y la cifra 12 / 12.

🟠 **Marcelo dice:**

> La **mutación** responde a la pregunta: si el código tuviera un error, ¿nuestras pruebas se darían cuenta?
>
> Para saberlo metemos errores a propósito. Cada uno es un **mutante**: un solo cambio pequeño en una función. Tenemos
> **13 mutantes**, al menos dos por función, de cuatro familias: condición lógica, frontera o índice, cálculo numérico
> y excepción o validación.
>
> Cada mutante se aplica en su propia copia y se ejecutan las pruebas. Si alguna falla, el mutante está **detectado**.
> Por ejemplo, en `M04` la función `clamp` devuelve el límite inferior cuando debería devolver el superior.
>
> Detectamos **12 de 12 mutantes válidos**. El que falta, `M03`, es **equivalente**: cambia `<` por `<=`, pero el
> resultado es idéntico con cualquier entrada, así que ninguna prueba podría detectarlo. Lo reportamos aparte y no lo
> contamos ni a favor ni en contra.

**Para entenderlo:**

- «Matar» o «detectar» un mutante = alguna prueba falla con el código cambiado. Es lo **bueno**.
- Un mutante que **sobrevive** = todas las pruebas siguen en verde. Muestra un punto ciego.
- `M03`: cuando `x == lo`, el código original sigue y devuelve `x`; el mutante devuelve `lo`. Como son iguales, la salida
  es la misma.
- **INVALID:** el cambio rompe la importación o se agota el tiempo. No cuenta como detectado.

**Si preguntan:**

| Pregunta | Respuesta |
| --- | --- |
| ¿Por qué no usaron una herramienta como `mutmut`? | Puede requerir WSL en Windows; hicimos un catálogo propio, con entrada testigo para cada mutante. |
| ¿Cómo saben que un mutante es equivalente? | Se razona a mano y se marca en `mutants/catalog.yaml`. No es automático. |

---

<a id="d8"></a>

## Diapositiva 8 · Alertas estáticas

🟠 **Marcelo** · 0:45

![Diapositiva 8: reglas CG001 y CG002 y contraste con Bandit](capturas/diapositiva-08.png)

**Señala:** las tres cifras, después las dos reglas y al final la frase de abajo.

🟠 **Marcelo dice:**

> También revisamos el código **sin ejecutarlo**, con dos reglas propias. **CG001** avisa cuando `eval` o `exec`
> reciben algo que no es un texto fijo, porque permitiría inyectar código. **CG002** avisa con `os.system` o con
> `subprocess` con `shell=True`, porque permitiría inyectar órdenes del sistema.
>
> Señalan **4 de 4** ejemplos inseguros en la línea correcta, y **ninguna alerta** en los 4 ejemplos seguros. Lo
> comparamos con **Bandit**, una herramienta conocida, que sí marca textos fijos que no tienen riesgo.
>
> Importante: estas alertas son **indicios para que una persona los revise**. No demuestran que exista una
> vulnerabilidad ni cubren el OWASP Top 10.

**Para entenderlo:** la explicación completa de CG001, CG002, Bandit, falsos positivos y falsos negativos está en el
[anexo](#anexo).

**Si preguntan:**

| Pregunta | Respuesta |
| --- | --- |
| ¿`shell=True` siempre es una vulnerabilidad? | No. Solo si parte del comando viene de una entrada no confiable. Por eso es un indicio. |
| ¿Entonces por qué no usar solo Bandit? | Bandit cubre más, pero da falsos positivos. Nuestras reglas son un complemento, no un reemplazo. |

---

<a id="d9"></a>

## Diapositiva 9 · Demo en vivo

🔵🟢🟠 **Los tres** · 2:45

![Diapositiva 9: un solo comando y cuatro pasos de la demo](capturas/diapositiva-09.png)

**Señala:** el comando. La diapositiva lo muestra como `codeguard all`; en la terminal se escribe con `uv run` delante.

La corrida ya está hecha. **No la lancéis en directo**: enseñad `out/demo/`.

### Paso 0 · 🔵 Christian (10 s), en la diapositiva

> Todo lo que hemos explicado se ejecuta con un solo comando, que genera, valida, ejecuta, muta, analiza y reporta.
> Lo lanzamos antes de empezar porque tarda entre uno y dos minutos, y ahora vemos lo que produjo.

### Paso 1 · 🔵 Christian (35 s), la prueba generada

**Abre:** `out/demo/proposals/test_clamp_cl_01.py` y después `specs/contracts.yaml` en la línea 90.

```python
def test_clamp_cl_01() -> None:
    result = clamp(x=5, lo=0, hi=10)
    assert result == pytest.approx(5.0, rel=1e-9)
```

> Esta prueba la generó la herramienta. En el comentario de arriba se ve de dónde sale: es el caso **CL-01**. Y aquí
> está ese caso en el contrato: como 5 está entre 0 y 10, el resultado debe ser 5. Usamos `pytest.approx` porque son
> números decimales.

### Paso 2 · 🟢 Abner (55 s), el reporte

**Abre:** `out/demo/report.html`, sección «1. Pruebas funcionales» (ledger, ejecución y cobertura).

> Este es el reporte de la corrida. En el **ledger** están las 48 propuestas, y las dos rechazadas aparecen con su
> motivo. En **ejecución**, las 46 válidas pasan. Y en **cobertura**, el 100 % de líneas y de ramas de `sciref`.

### Paso 3 · 🟠 Marcelo (40 s), M04 detectado

**Abre:** la sección «2. Mutación» del reporte, o `out/demo/mutants.json` buscando `M04`.

> Este es el mutante **M04**: hace que `clamp` devuelva el límite inferior cuando el número se pasa por arriba. Lo
> detecta la prueba `test_clamp_cl_03`: con x igual a 15 entre 0 y 10, el código original devuelve **10** y el mutante
> devuelve **0**. La prueba falla, así que el error queda al descubierto.

### Paso 4 · 🟠 Marcelo (25 s), las alertas

**Abre:** la sección «3. Avisos estáticos» del reporte.

> Y aquí están las cuatro alertas, cada una con su archivo, su línea, el fragmento de código y una recomendación.

**Si algo falla:** no intentéis arreglarlo delante del tribunal. Decid «tenemos la evidencia de una corrida anterior» y
abrid `docs/informe/capturas/`:

| Paso | Captura de respaldo |
| --- | --- |
| 1 | `prueba_generada.png` y `contrato_clamp.png` |
| 2 | `reporte_resumen.png`, `ledger_rechazos.png`, `ejecucion_cobertura.png` |
| 3 | `mutantes.png` o `reporte_mutacion.png` |
| 4 | `alertas.png` o `reporte_alertas.png` |

---

<a id="d10"></a>

## Diapositiva 10 · Plantillas frente a Groq

🟢 **Abner** · 1:00

![Diapositiva 10: tabla comparativa entre plantillas y Groq](capturas/diapositiva-10.png)

**Señala:** la fila «Mutantes detectados», después «Sobrevivientes» y al final la frase de la derecha.

🟢 **Abner dice:**

> Como extensión opcional, probamos qué pasa si las pruebas las escribe un modelo de lenguaje, a través de Groq. Mismo
> contrato, mismo filtro y los mismos mutantes; solo cambia quién escribe.
>
> Groq entregó **42 pruebas y las 42 válidas**, con **98,1 % de líneas** y 96,7 % de ramas. Parece muy bueno. Pero
> detectó **10 de 12 mutantes**: sobreviven **M02 y M11**. En una segunda corrida llegó al 100 % de cobertura y esos
> dos volvieron a sobrevivir.
>
> La conclusión es que **una cobertura alta no basta**. Ojo: son dos mutantes de un solo modelo, no una estadística
> general. Y se puede reproducir sin clave y sin red, porque guardamos las respuestas del modelo.

**Para entenderlo:**

- **M02:** quita la comprobación de pesos negativos en `weighted_mean`. El original da un error; el mutante devuelve 3.0.
- **M11:** hace que `threshold_crossings` empiece a contar en 0 y compare con el último elemento. Con `[5, 0]` y umbral 3,
  el original devuelve `[]` y el mutante `[0]`.
- **Replay:** volver a generar las pruebas a partir de las respuestas guardadas, sin llamar al modelo.

**Si preguntan:**

| Pregunta | Respuesta |
| --- | --- |
| ¿Qué modelo y cuánto costó? | `openai/gpt-oss-120b`, temperatura 0, 7.517 tokens en la corrida `groq-01`. |
| ¿Se puede demostrar la segunda corrida? | No: sus respuestas crudas no se conservaron. Lo demostrable es `groq-01` con `--replay`. |
| ¿Cómo protegieron la clave? | Solo está en `.env`, que git ignora; `gitleaks` revisa los commits y la CI nunca llama a Groq. |

---

<a id="d11"></a>

## Diapositiva 11 · Reproducibilidad

🟢 **Abner** · 0:20

![Diapositiva 11: semilla, uv.lock, CI y secretos](capturas/diapositiva-11.png)

**Señala:** los cuatro bloques en orden.

🟢 **Abner dice:**

> Para que cualquiera pueda repetirlo: **semilla 42** y versiones anotadas en `run_config.json`, dependencias fijadas en
> `uv.lock`, una integración continua en Ubuntu y Windows que exige al menos 80 % de cobertura, y ningún secreto en el
> repositorio.

**Para entenderlo:** ese 80 % es la cobertura de **nuestra herramienta** (`src/codeguard`, hoy 98,29 %), no la de
`sciref`.

**Pasa la palabra:** «Marcelo les cuenta lo que la herramienta no hace».

---

<a id="d12"></a>

## Diapositiva 12 · Límites

🟠 **Marcelo** · 1:00

![Diapositiva 12: cinco límites de la herramienta](capturas/diapositiva-12.png)

**Señala:** los tres primeros puntos. Los otros dos se mencionan rápido.

🟠 **Marcelo dice:**

> Queremos ser claros con los límites. Primero: **no es una sandbox**. Las pruebas corren en una copia temporal y con
> límite de tiempo, pero sin aislar la red ni los archivos. Solo se debe usar con código propio o autorizado.
>
> Segundo: **CG002 no sigue alias**. Si alguien escribe `from os import system`, nuestra regla no lo detecta. Bandit
> sí, aunque marca cosas que no son riesgo; por eso los comparamos y no sustituimos uno por otro.
>
> Tercero: **la muestra es pequeña**, seis funciones, trece mutantes y un solo modelo, y los equivalentes se marcan a
> mano.
>
> Además, Groq no repite sus respuestas ni con temperatura 0: solo 8 de 42 archivos coincidieron entre dos corridas. Y
> `threshold_crossings` no tiene caso inválido porque su contrato no define errores.

**Para entenderlo:**

- **Sandbox:** un entorno cerrado donde un programa no puede tocar nada fuera. Nosotros **no** lo tenemos.
- **Temperatura:** cuánta aleatoriedad usa el modelo. Con 0 debería variar poco, pero el proveedor no lo garantiza.

**Si preguntan:**

| Pregunta | Respuesta |
| --- | --- |
| ¿Qué no puede resolver CodeGuard? | Funciones sin contrato, efectos secundarios, código de terceros y cobertura de OWASP. |
| ¿Cómo harían la sandbox? | Es trabajo futuro; por ejemplo, ejecutar en un contenedor sin red y con el sistema de archivos de solo lectura. |

---

<a id="d13"></a>

## Diapositiva 13 · Quién hizo qué

🔵🟢🟠 **Los tres** · 0:45 (15 s cada uno)

![Diapositiva 13: contribución de cada integrante](capturas/diapositiva-13.png)

**Señala:** cada uno, su propia columna. Orden de la diapositiva: Abner, Christian, Marcelo.

🟢 **Abner dice:**

> Yo me encargué del repositorio y la calidad: el filtro de validación y el ledger, la ejecución con cobertura, la
> integración continua y la extensión con Groq.

🔵 **Christian dice:**

> Yo hice el núcleo y la generación: el paquete `sciref`, el generador con plantillas, la línea de comandos, el reporte
> HTML y el README.

🟠 **Marcelo dice:**

> Yo hice la mutación y la seguridad: el catálogo de 13 mutantes, las reglas CG001 y CG002, los valores esperados
> calculados a mano y el informe de detección y la presentación.

**Si preguntan:** «Separamos el trabajo a propósito: quien escribe las funciones no escribe el oráculo ni los mutantes.
Los tres podemos explicar el sistema completo».

---

<a id="d14"></a>

## Diapositiva 14 · Cierre

🔵 **Christian** · 0:30

![Diapositiva 14: cumplido, trabajo futuro y repositorio](capturas/diapositiva-14.png)

**Señala:** la columna «Cumplido», luego «Trabajo futuro» y al final el enlace del repositorio.

🔵 **Christian dice:**

> En resumen: tenemos un proceso **reproducible con un comando** que filtra las pruebas que no sirven, las ejecuta sin
> tocar el código original, comprueba con mutantes que detectan errores y avisa de patrones inseguros.
>
> Como trabajo futuro queda seguir los alias de importación en CG002, ampliar el catálogo de mutantes y comparar más
> modelos. El código, el informe y los resultados están en el repositorio. Muchas gracias; quedamos atentos a sus
> preguntas.

---

## Cifras que los tres deben saber de memoria

| Indicador | Valor |
| --- | --- |
| Propuestas (incluye 2 semillas defectuosas) | 48 |
| Válidas | 46 (95,8 %) |
| Pruebas pasadas | 46 de 46 |
| Cobertura de líneas y ramas de `sciref` | 100 % y 100 % |
| Mutantes detectados | 12 de 12 válidos (100 %); M03 equivalente |
| Alertas estáticas | 4 (CG001 ×2, CG002 ×2), las 4 de los ejemplos inseguros |
| Groq (`groq-01`) | 42 de 42 válidas; 98,1 % / 96,7 %; 10 de 12 mutantes |
| Tiempo total de la corrida | 49,3 s en la corrida de respaldo; 127 s en otra máquina con Windows (depende del equipo y del antivirus) |

La corrida de respaldo es `templates-01`.

---

<a id="anexo"></a>

## Anexo: las alertas estáticas explicadas (CG001, CG002 y Bandit)

Esta parte es para entender el tema. No se lee en la presentación.

### Qué es una regla estática

Una regla estática **lee el código sin ejecutarlo** y avisa si ve un patrón peligroso. CodeGuard convierte cada archivo
en su árbol sintáctico (módulo `ast` de Python) y recorre las llamadas a funciones. Cada aviso es un *hallazgo* con
archivo, línea, mensaje y recomendación (`findings.json`). Es un **indicio** para que una persona lo revise, no una
prueba de que haya una vulnerabilidad.

Las dos reglas están en `src/codeguard/adapters/static/rules.py` (CG001 en la línea 38, CG002 en la 74). «CG» viene de
*CodeGuard*; el número es solo el identificador de la regla.

### CG001: ejecutar código construido en tiempo de ejecución

`eval(texto)` evalúa una expresión de Python y `exec(texto)` ejecuta código de Python. Si el texto viene de un usuario,
ese usuario puede ejecutar lo que quiera en la máquina (inyección de código).

- **Alerta** cuando a `eval` o `exec` se le pasa algo que **no** es un texto fijo escrito en el código:

  ```python
  def calculate(user_expression: str) -> float:
      return eval(user_expression)      # samples/security/insecure_eval.py:5 → CG001
  ```

- **No alerta** cuando el argumento es un literal fijo, porque nadie de fuera puede cambiarlo:

  ```python
  def constant_value() -> int:
      return eval("1 + 1")              # samples/security/safe_eval_literal.py:5 → sin alerta
  ```

### CG002: ejecutar órdenes en el *shell*

El *shell* es el intérprete de órdenes del sistema (`cmd`, `bash`). Si se le pasa una cadena que incluye datos de un
usuario, ese usuario puede añadir órdenes propias, por ejemplo con `nombre; rm -rf /` (inyección de comandos).

- **Alerta** con `os.system(...)` (siempre usa el shell) y con `subprocess.run/call/Popen/check_call/check_output` cuando
  llevan `shell=True`:

  ```python
  os.system("tar -czf backup.tgz " + name)                 # insecure_os_system.py:7 → CG002
  subprocess.run("ls -l " + path, shell=True, check=True)  # insecure_shell_true.py:7 → CG002
  ```

- **No alerta** con la forma recomendada, una lista de argumentos sin shell (cada argumento va separado y no se
  interpreta como orden):

  ```python
  subprocess.run(["ls", "-l", path], check=True)           # safe_subprocess_list.py:7 → sin alerta
  ```

Resultado de la corrida: **4 hallazgos** (2 de CG001 y 2 de CG002), los 4 en los ejemplos inseguros, y **0** en los 4
ejemplos seguros.

### Qué significa «no siguen alias ni importaciones directas»

Las reglas buscan los nombres **tal cual están escritos** en la llamada: `eval`, `exec`, `os.system`, `subprocess.run`.
Si el código llama a la misma función con otro nombre, la regla no la reconoce.

| Cómo está escrito el código | ¿Lo ve CG002? | Por qué |
| --- | --- | --- |
| `import os` y luego `os.system(cmd)` | Sí | Aparece literalmente `os.system` |
| `import os as o` y luego `o.system(cmd)` | **No** | **Alias**: `os` se renombró a `o`, y la regla busca `os` |
| `from os import system` y luego `system(cmd)` | **No** | **Importación directa**: la llamada es `system(...)` a secas, sin `os.` delante |
| `from subprocess import run` y luego `run(cmd, shell=True)` | **No** | Igual: falta `subprocess.` delante |

Hace exactamente lo mismo, pero la regla no lo detecta. Eso es un **falso negativo**: hay un riesgo y la herramienta no
avisa. Para corregirlo, el escáner tendría que recordar qué nombre se asoció a cada importación. Es trabajo futuro y
está documentado en `docs/contraste-bandit.md` (sección 4).

### Qué es Bandit y qué es un falso positivo

**Bandit** es una herramienta de código abierto, muy usada, que hace análisis estático de seguridad en código Python
(del proyecto PyCQA). Tiene muchas más reglas que nosotros (B102, B307, B602, B605, etc.). La usamos **solo como punto
de comparación** para comprobar si nuestras dos reglas acertaban. Está como dependencia en `pyproject.toml`, pero ni el
CI ni los hooks la ejecutan.

- **Falso positivo:** la herramienta avisa de algo que **no** es un riesgo.
- **Falso negativo:** la herramienta **no** avisa de algo que **sí** es un riesgo.

Bandit da falsos positivos con los ejemplos seguros `eval("1 + 1")` y `exec("VALUE = 42")`: los marca porque ve la
palabra `eval` o `exec`, sin mirar que el argumento es un texto fijo que nadie puede manipular. Nuestra CG001 sí mira el
argumento y no los marca.

Comparación completa (`docs/contraste-bandit.md`):

| Dónde | Nuestras reglas | Bandit |
| --- | --- | --- |
| 4 ejemplos inseguros | 4 alertas, misma línea que Bandit | 4 alertas (más 1 aviso LOW por el `import subprocess`) |
| 4 ejemplos seguros | 0 alertas | 5 alertas: 2 falsos positivos MEDIUM (`eval`/`exec` con literal) y 3 avisos LOW de ruido |
| Código del propio proyecto (`src/` y `reference/`) | 0 alertas | 6 alertas de ruido (5 LOW, 1 MEDIUM) |
| Alias e importaciones directas | **No los detecta** (falso negativo) | Sí los detecta |

**Frase para la defensa:** «Nuestras reglas son más precisas en los casos que cubren, porque no marcan literales fijos,
pero cubren menos que Bandit, porque no siguen alias. Por eso son un complemento, no un reemplazo».
