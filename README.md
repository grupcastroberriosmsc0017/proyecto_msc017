# Proyecto MSC017 — Mecánica de Fluidos Computacional (2S2026)

**Autores:** Elvis Berríos y Carlos Castro
**Curso:** MSC017-1, Magíster en Simulación Computacional, PUCV
**Profesor:** Felipe Galarce
**Fecha:** noviembre 2026 · versión del informe: Rev. B

Repositorio de evidencia computacional del trabajo semestral: los tres
estudios comparten formulación (FEM de Navier–Stokes incompresible en
FEniCSx/MAD) y metodología de verificación.

## Contenido

| Carpeta | Qué contiene |
|---|---|
| `von_karman/` | Estela de von Kármán detrás de cilindro 2D (benchmark DFG 2D-2) — estudio a cargo de Elvis Berríos. Notebooks ejecutados con salidas, scripts de posproceso, figuras vectoriales, JSON resumen y `CHECKSUMS_SHA256.txt` (666/667 verificadas, 27-11-2026). |
| `cavidad/` | Cavidad cuadrada (lid-driven cavity, Re hasta 3000) — estudio a cargo de Carlos Castro. |
| `chimenea/` | Parte 2: reproducción de la chimenea solar (Rivera et al. 2026) con FEM. Elvis Berríos: placa de **aluminio** (sin cambio de fase) en dos variantes de borde — temperatura constante en la entrada y temperatura de entrada según el paper. Carlos Castro: placa con **PCM RT42** y temperatura de entrada según el paper. |
| `informe/` | Informe final (DOCX/PDF) una vez cerrada la revisión. |
| `referencias/` | Enlaces y citación de los artículos base. |

## Cómo ejecutar

Entorno: `dolfinx 0.11.0` · `UFL 2026.1.0` · Python 3.12.13 (conda-forge, GCC 14.3.0), kernel FEniCSx.

```bash
conda create -n fenicsx -c conda-forge fenics-dolfinx=0.11
jupyter lab  # abrir von_karman/notebooks/00_TABLA_DE_CALCULOS_v8_ENTREGA.ipynb
```

## Datos pesados (fuera del repo por diseño)

La campaña completa (1,8 GB: VTU/XDMF de 35 casos, mallas, series temporales,
auditorías) está **congelada y verificada por hash** en la máquina PC-IA y en
el respaldo G: — ver `von_karman/MANIFEST_DATOS.md`. Los notebooks del repo
usan los JSON resumen y son autocontenidos; las cifras del informe son
recalculables desde ellos sin re-simular.

## Integridad

`von_karman/CHECKSUMS_SHA256.txt`: verificar con
`sha256sum -c CHECKSUMS_SHA256.txt` (o `Get-FileHash -Algorithm SHA256`).
