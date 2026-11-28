# Mutación, seguridad y límites

*Sección de Marcelo Acuña (CG-27). Cifras de la corrida `templates-01` (plantillas, sin red);
los comandos están en [resultados-reales.md](../presentacion/resultados-reales.md). Las cifras de Groq vienen de
[comparacion-plantillas-groq.md](comparacion-plantillas-groq.md).*

## 1. Evaluación de mutantes

El catálogo tiene 13 mutantes sobre las 6 funciones de `sciref`. Cada mutante se aplica en su propia copia
temporal (un solo sitio, verificado) y se ejecuta la suite validada. La línea base debe estar en verde antes de
mutar; si no lo está, no se evalúa ningún mutante. Un mutante que rompe la importación de `sciref` o agota el
tiempo se clasifica `INVALID` y nunca cuenta como detectado. Para cada mutante detectado, `mutants.json` guarda
las pruebas que fallaron (`killed_by`).

| Mutante | Función | Resultado (plantillas) |
| --- | --- | --- |
| M01 | `weighted_mean` | KILLED |
| M02 | `weighted_mean` | KILLED |
| M03 | `clamp` | EQUIVALENT (aparte, no cuenta) |
| M04 | `clamp` | KILLED |
| M05 | `clamp` | KILLED |
| M06 | `normalize_minmax` | KILLED |
| M07 | `normalize_minmax` | KILLED |
| M08 | `moving_average` | KILLED |
| M09 | `moving_average` | KILLED |
| M10 | `threshold_crossings` | KILLED |
| M11 | `threshold_crossings` | KILLED |
| M12 | `validate_range` | KILLED |
| M13 | `validate_range` | KILLED |

Puntuación de mutación: **12 de 12 válidos (100 %)**. M03 es equivalente: con `x == lo` ambos caminos devuelven
`lo`, así que ninguna prueba puede distinguirlo y no se cuenta en el denominador.

Con Groq, la misma suite deja sobrevivir **M02 y M11**. Las pruebas de Groq pasan el filtro y ejecutan bien,
pero no comprueban esos dos comportamientos. Lo muestra mejor la segunda corrida, `groq-02`: alcanza el 100 %
de líneas y de ramas y aun así M02 y M11 siguen sin detectarse. La cobertura de líneas y ramas no basta para
medir la calidad de las pruebas.

## 2. Seguridad: alertas estáticas

Las reglas CG001 (`eval`/`exec` con argumento no literal) y CG002 (`subprocess` con `shell=True` y
`os.system`) se evalúan sobre `samples/security`:

- Los 4 ejemplos inseguros generan una alerta cada uno, en la línea correcta.
- Los 4 ejemplos seguros no generan ninguna alerta.
- Sobre `src/` y `reference/` no hay alertas.

Contrastamos con Bandit 1.8.6 (ver [contraste-bandit.md](../contraste-bandit.md)). En los ejemplos inseguros
coincide en las 4 líneas. En los seguros, Bandit da 2 falsos positivos de severidad media (`eval("1 + 1")` y
`exec("VALUE = 42")`) y 3 alertas leves de ruido. En el código del proyecto, Bandit da 6 alertas (5 leves y 1 de
severidad media) que no son riesgos reales.

## 3. Límites

- **Falsos negativos de CG002.** No seguimos alias ni importaciones directas: `from subprocess import run` con
  `shell=True`, `from os import system` e `import os as o` no se detectan. Bandit sí los detecta. Por eso
  CG001 y CG002 son un complemento y no reemplazan a un análisis más completo.
- **Mutantes equivalentes.** Se marcan a mano en el catálogo (M03). Un mutante equivalente que no esté
  marcado se contaría como sobreviviente y bajaría la tasa sin que las pruebas tengan la culpa.
- **Alcance.** Las reglas miran solo llamadas por nombre simple y solo el código que se les pasa. No hay
  análisis de flujo de datos ni de dependencias.
- **Muestra.** Las cifras son de una corrida de 6 funciones y 13 mutantes. No generalizan a otros paquetes.

## 4. Cómo reproducir las cifras

```
codeguard all --run-id demo --scan-target samples/security
```

Los artefactos quedan en `out/demo/`: `mutants.csv`, `findings.csv` y `results.json`. La corrida no necesita red
ni clave de API, porque usa plantillas.
