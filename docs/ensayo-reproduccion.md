# Ensayo de reproducción en limpio (CG-29)

Objetivo: comprobar que alguien que no desarrolló el proyecto puede reproducir el experimento desde cero, solo con
el README, sin ayuda del equipo y sin el archivo `.env`.

**Responsable del ensayo:** un integrante distinto de quien escribió el README (CG-26).
**Responsable del protocolo y del registro:** Marcelo.

## Requisito previo

El README debe documentar los pasos de reproducción (CG-26). Mientras no lo haga, el ensayo no es válido:
el tester tendría que leer el `Makefile` o el código para continuar.

## Protocolo

Hacerlo en una máquina distinta de la del autor, con Python 3.12 y uv instalados, y sin copiar `.env` ni
`out/` de ninguna otra carpeta.

1. Clonar el repositorio desde GitHub en una carpeta nueva y vacía.
2. Confirmar que no existe `.env` (solo `.env.example`).
3. Seguir únicamente el README para instalar el entorno (`uv sync`).
4. Seguir únicamente el README para ejecutar la reproducción completa (`make all RUN_ID=ensayo-limpio`).
5. Confirmar que se generaron los artefactos de la sección "Evidencia" de la tabla de abajo.
6. Anotar cada paso en el que hubo que preguntar o consultar algo fuera del README.

## Criterios de aceptación

- [ ] La instalación termina sin errores siguiendo solo el README.
- [ ] La reproducción termina sin errores siguiendo solo el README.
- [ ] `out/ensayo-limpio/results.json` existe y muestra 46 pruebas pasadas, 100 % de líneas y ramas,
      12 de 12 mutantes detectados (M03 equivalente).
- [ ] `out/ensayo-limpio/mutants.csv`, `findings.csv` y `ledger.csv` existen.
- [ ] El tester no tuvo que pedir ayuda al equipo durante el ensayo (si la pidió, anotar en qué paso).

## Registro

| Campo | Valor |
| --- | --- |
| Fecha | |
| Tester | |
| Máquina y sistema operativo | |
| Versión de Python y de uv | |
| Commit de `main` usado | |
| Duración total | |
| Pasos donde se pidió ayuda o hubo que consultar fuera del README | |
| Resultado (aprobado / no aprobado) | |
| Observaciones | |

Cualquier paso que falle o exija conocimiento que no está en el README se corrige en el README y el ensayo se repite.
