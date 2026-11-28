# Chimenea solar — resultados con PCM RT42 (Carlos Castro)

Reproducción con FEM del colector de Rivera et al. (2026) con placa de aluminio
de 30 mm conteniendo PCM RT42 (fusión 37–43 °C, L = 165 kJ/kg). T de entrada
al aire según la ec. (7) del paper (sala acoplada). Notebook ejecutado con
salidas: `chimenea_solar.ipynb`.

## Corrida principal: 30 min físicos (`30min/`)

| t [min] | T placa [°C] | T vidrio | T PCM | T salida | u salida [m/s] | PCM fundido [%] |
|---|---|---|---|---|---|---|
| 5 | 32,2 | 24,5 | 23,5 | 23,3 | 0,147 | 0 |
| 15 | 37,7 | 29,7 | 26,1 | 25,1 | 0,243 | 0,25 |
| 30 | 40,5 | 35,1 | 28,9 | 27,2 | 0,321 | 2,69 |

Lectura: a 30 min el PCM sigue íntegramente bajo la banda de fusión (28,9 < 37 °C);
el 2,7 % fundido corresponde a la zona de contacto con la placa cuando esta cruza
37,7 °C hacia t = 15–20 min. El tiro crece 0,15 → 0,32 m/s sin meseta: el sistema
aún no se establece en 30 min. Costo: 20.752 s de cómputo (`terminado.txt`).

## Contenido

- `30min/` — figuras (campos, series, perfiles), mp4, CSV de resumen y diagnósticos
- `pruebas/` — corridas de validación a malla/tiempo menor (prueba, prueba_15min)
- `malla/` — malla del paper (`malla_profe.png`) vs propia (`malla_prueba.png`)

## Datos fuera del repo

Campos ParaView completos (`chimenea.h5` 47+31+5+5 MB, `cuadros.npz`, XDMF) no
suben por tamaño; quedan en la máquina de origen del estudio y se listan aquí.
