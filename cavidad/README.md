# Cavidad cuadrada (Problema 1)

Estudio lid-driven cavity, Re hasta 3000, FEniCSx. Informe completo:
`Informe Cavidad EB CC.pdf`. Notebook ejecutado con salidas:
`cavidad_vfinal.ipynb` (autocontenido, 23 celdas).

## Videos animados de la entrega

| Archivo | Contenido | Pie de figura para defensa |
|---|---|---|
| `Cavidad_1.mp4` | Trazadores sobre campo estacionario | *Cavidad cuadrada, Re = 3000: partículas trazadas sobre el campo estacionario de velocidad \|u\| (normalizado, barra viridis 0–1) para las tres reologías — Newtoniano, Carreau, Cross — a tiempos de trazado crecientes (0,36–5,96).* |
| `Cavidad_2.mp4` | Evolución transitoria del campo | *Cavidad cuadrada, Re = 3000: desarrollo transitorio de \|u\| (paleta jet) para Newtoniano, Carreau y Cross, instantes t = 2,5–37,5. Escala cualitativa; los valores cuantitativos se leen de los CSV de `reologia/`.* |

Nota de forma: la barra de color de `Cavidad_2.mp4` no lleva cifras; se declara
explícitamente figura cualitativa (los datos duros están en
`reologia/comparacion.csv`).

## Contenido adicional

- `particulas/`, `simulacion/`: animaciones originales del estudio (mp4) y
  estados ParaView (`codigos/cavidad_video.pvsm`)
- `codigos/`: scripts de animación y posproceso (ajuste de video, flechas,
  reologías en ParaView)
- `john/`, `espacial/`, `temporal/`, `geometria/`, `reologia/`: figuras y CSV
  de validación contra John (Re=1, Re=3200) y órdenes de convergencia
