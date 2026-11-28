# MANIFEST — datos pesados de la campaña VK16 (fuera del repositorio)

Los datos completos de simulación **no viajan en este repo por diseño** (1,8 GB
de VTU/XDMF exceden los límites de GitHub y no son necesarios para verificar
las cifras del informe: los notebooks usan los JSON de `datos_resumen/` y las
cifras son recalculables sin re-simular).

## Ubicación y congelación

| Ítem | Detalle |
|---|---|
| Campaña completa | 35 casos VK16 (`casos/01_Piloto_PIL … 35_…`): mallas, series temporales VTU/XDMF, sondas, figuras por caso |
| Máquina congelada | PC-IA (WSL, kernel FEniCSx dolfinx 0.11 / Python 3.12.13), congelada para revisión 20-11-2026 |
| Respaldo | `G:\discos\Proyectos\_Magister\2S_2026\MSC017 …\Respaldo_2026-11-26` (27 ítems) + bundle `cf26bb6f` |
| Integridad | `CHECKSUMS_SHA256.txt` — 666/667 archivos verificados el 27-11-2026 (la discrepancia 1/667 está documentada en la auditoría externa) |
| Auditoría | `revision-independiente/vk16-final-20261127/` (veredicto APTO CON CORRECCIONES, 27-11-2026) |

## Verificación

```bash
# en la raíz del paquete VK16_REV_F1 original
sha256sum -c CHECKSUMS_SHA256.txt
# Windows PowerShell
Get-ChildItem -Recurse | Get-FileHash -Algorithm SHA256
```
