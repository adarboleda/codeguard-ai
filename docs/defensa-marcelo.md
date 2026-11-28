# Defensa: parte de Marcelo (CG-29 y ensayo del domingo 29/11)

Según la sección 7 del plan, Marcelo presenta en la defensa unos 5 minutos sobre **mutación, alertas estáticas,
métricas y límites**, y el domingo 29/11 explica en 3 minutos un módulo que **no** escribió.

## 1. Bloque de 5 minutos

| Tiempo | Qué se muestra | Cifra o frase para decir |
| --- | --- | --- |
| 0:00 a 1:00 | Mutante **detectado**: `M04` de `clamp` (devuelve `lo` en vez de `hi` cuando x > hi; `clamp(15, 0, 10)` da 0 en vez de 10) | 12 de 12 válidos detectados. Lo mata `tests/test_clamp_cl_03.py::test_clamp_cl_03` (caso CL-03: x = 15 > hi = 10, el original da 10 y el mutante da 0). Verificado en la clona limpia del 28/11 |
| 1:00 a 2:00 | Mutante **no detectado**: `M02` de `weighted_mean` con Groq (omite validar pesos negativos) | Con Groq sobreviven M02 y M11; con plantillas, ninguno |
| 2:00 a 3:00 | Alertas estáticas: `findings.csv` con 4 de 4 ejemplos inseguros y 0 en los seguros | CG001 y CG002, con su línea y fragmento |
| 3:00 a 4:00 | Métricas: `results.json` con el denominador explícito | 12 de 12 válidos; M03 equivalente, fuera del denominador |
| 4:00 a 5:00 | Límites | Alias e importaciones directas (ver `docs/contraste-bandit.md`); Bandit con falsos positivos en literales |

**Antes de la defensa:** el mutante no detectado (`M02` con Groq) necesita la corrida `groq-01` en modo replay.
Esa corrida no está en el repo ni en este equipo. Hay que pedirle a Abner las respuestas guardadas en `out/groq-01/llm/`.

## 2. Módulo que Marcelo explica (3 minutos)

**Propuesta (confirmar con el equipo):** el filtro de validación de Abner (`adapters/validation/`, CG-09 a CG-11).
Puntos a cubrir: orden de las reglas, motivo de rechazo de cada una, y por qué la regla de aserciones acepta
`assert` sobre argumentos (corrección de #59).

## 3. Preguntas del tribunal que le tocan a Marcelo

| Pregunta | Respuesta corta |
| --- | --- |
| ¿Qué es un mutante equivalente? | Un cambio que no altera la salida; M03 cambia `<` por `<=` en `clamp`. Se reporta aparte y no cuenta. |
| ¿Por qué `shell=True` no siempre es una vulnerabilidad? | Solo si parte del comando viene de entrada no confiable; por eso las alertas son indicios para revisión humana. |
| ¿Por qué la cobertura sola no basta? | Groq tiene 98,1 % de líneas y 96,7 % de ramas, pero deja sobrevivir M02 y M11. |
| ¿Cómo se evitó el oráculo circular? | Los valores esperados están calculados a mano en `contracts.yaml`, revisados por otra persona, sin llamar a `sciref`. |
| ¿Qué no puede resolver CodeGuard? | Funciones sin contrato, efectos secundarios, código de terceros, cobertura OWASP. |

## 4. Lo que falta antes del domingo

- [ ] Respuestas guardadas de Groq para el modo replay (pedírselas a Abner).
- [ ] Ensayo de la demo en la máquina de la defensa (2/12), con `out/` de `v1.0` y capturas de respaldo.
- [ ] Confirmar con el equipo el módulo que Marcelo explica.
- [ ] Revisar los límites del bloque de 5 minutos después de la decisión sobre CG-18.
