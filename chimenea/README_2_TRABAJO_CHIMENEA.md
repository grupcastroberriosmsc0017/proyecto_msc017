# Trabajo 2 — Chimenea solar (FEM) · MSC017

**Trabajo de dos personas, revisado en conjunto:**
- Elvis Berríos: placa de aluminio, sin PCM. Dos casos: T de entrada constante, y T de entrada según el paper.
- Carlos Castro: placa con PCM RT42, T de entrada según el paper (notebook `chimenea_solar FEM.ipynb`).

**Estado:** carpeta creada 2026-11-20 10:2x. Origen: `C:\Users\Elv3s\Downloads\chimenea_solar FEM.ipynb` (2,44 MB, 26 celdas: 13 markdown + 13 código, **ejecutado y con salidas**, 7 figuras embebidas + 1 mp4 referenciado). Copia íntegra e inalterada en `originales/`.

## Qué es
Cuaderno autocontenido que resuelve por **FEM acoplado monolítico** el colector solar de chimenea con material de cambio de fase del paper:
> Rivera, Castillo, Pacheco, Galarce (2026), *Improving performance estimation of a PCM-integrated solar chimney through reduced-order based data assimilation*, IJNMFHFF 36(7) 2745–2765 (DOI 10.1108/HFF-10-2025-0788) — secciones 2.1–2.3, ecs. (1)(2)(4)(7)(8), Tablas 1–2.

Geometría: canal de aire 0,30 m inclinado 45°, vidrio arriba, placa de aluminio con PCM RT42 (30 mm) debajo, dorso aislado. Régimen declarado ANTES de resolver: **Ra ≈ 4,94·10⁷ · Pr 0,707 · U_flot ≈ 0,44 m/s**.

## Setup numérico (leído del código)
| Item | Valor | Nota |
|---|---|---|
| Elementos | P2 (u) – P1 (p,T) mixed; presión media DG0 | Taylor–Hood, John [2] Cap. 3 |
| Sólidos | castigo de Darcy C_DARCY=1e⁵ + u=0 impuesto en placa; Carman–Kozeny (1−f)²/(f³+ε), ε=1e-4 | ec. (2) paper |
| PCM | rampa lineal 37–43 °C, esquinas suavizadas (log-exp, W=0,25 K), L=165 kJ/kg | fusión continua y diferenciable |
| Radiación | 2 placas grises εp=0,95/εv=0,85; vidrio con absorción ε(1−e^{−S·x}), S=20 1/m | ecs. (4) |
| Exterior | Nu=0,56·Ra^{1/4} sobre vidrio con T_sala(t) de la ec. (7) en **solución exacta ODE** | acoplamiento con sala unidireccional |
| Tiempo | Euler implícito + Newton monolítico (SNES) con **reintento adaptativo de paso** ("pasos repetidos") | Remarks 7.55-7.56 John; BDF2 7.64 disponible |
| BC reflujo | backflowNeumann portado de MAD (`CONTRAFLUJO=True`) | coherencia con validación cruzada VK |
| Corridas | prueba 300 s · **prueba_15min 900 s con dt=2 s → 23,3 min reales** · malla del paper desactivada (>$10 h$, declarado) | MALLA_DEL_PAPER=False |

## Resultados medidos en el cuaderno (prueba_15min)
T_placa 22→37,6 °C (asintótico), T_vidrio→29,6 °C, u_salida→0,243 m/s, fracción líquida **0,2 % a los 15 min** (comienza a fundir ≈ 12,5 min), pasos repetidos 0. Salidas: `series.png`, `campos_final.png`, `perfiles_salida.png`, `chimenea.mp4` (rutas en la máquina del profesor: `/mnt/c/Users/Admin/ProyectoCFD/chimenea/resultados_chimenea/`).

## Observaciones de revisión (Castro/Hermes, 2026-11-20)
1. **Disciplina de modelo correcta**: jerarquía física→forma fuerte→débil→discretización→validación explícita; el régimen (Ra) se declara antes de calcular. Bueno para defensa.
2. **Ra usa g completo en canal inclinado** (45°): la componente normal al canal es g·cosθ → Ra efectivo ≈ 3,5·10⁷ (÷√2). No cambia la conclusión de régimen (transicional), pero conviene declararlo o corregirlo.
3. **β aire = 1/300 vs T_ref = 295 K**: inconsistencia ~1,5 % en flotabilidad; menor, declarar o recalcular β=1/(273+T_AMB).
4. **c del PCM = 2890 (parafina genérica Incropera) vs RT42 del paper** — ya está declarado como desvío en el propio notebook ✓ (mejor aún: citar el datasheet RT42 si se usa el valor del paper).
5. **Fusión incipiente en la ventana**: con 30 mm de RT42 y L=165 kJ/kg, 900 s no llega al meseta de fusión; para ver el efecto PCM hay que simular 1–3 h (físicas) — la malla del paper (>10 h) y el "tiempo real del paper" (día solar) son dos campañas distintas; planificar.
6. **Euler dt=2 s en zona de mushy**: el frente 37→43 °C avanza ~0,1 K/paso; el suavizado W=0,25 K protege, pero una prueba de sensibilidad dt=2 vs 1 s en 300 s cerraría la pregunta de robustez temporal (barata).
7. **Falta convergencia de malla para ESTE problema** (la del VK no transfiere): al menos 2 niveles en la malla de prueba antes de reportar cifras titular.
8. **Portabilidad**: para correrlo en PC-IA hace falta (a) kernel `cfd` (el meta dice `python3` genérico), (b) `chimenea.mesh` (MAD/MEDIT) junto al cuaderno — la ruta es `Path.cwd()/chimenea.mesh` y NO viene en el .ipynb. Pedir el archivo al profesor o reconstruirlo.

## Pendientes
- ~~Conseguir `chimenea.mesh`~~ **existe y ya fue usado por el cuaderno** (29 928 vertices, 59 166 tri; bbox 0.9991x0.3298; y_placa medido 0.0302) — para correrlo aca hace falta igualmente el archivo junto al cuaderno.
- Ver con Diego: tabla de materiales de SU input FVM (aire/vidrio/Al del paper no existen — HUNCA) y confirmar el mapa de bandas/corte de interfaz (nuestra lectura: vidrio SI viene en la malla, placa como interfaz delgada; ver insumos/RECONCILIACION).
- Decidir alcance: ¿reproducción validada del paper (4-5 h físicas, cp(T) polinomio Tabla 1) o extensión propia corta? El 15-min actual no llega al plateau del PCM (f_liq 0.2%).
- Repetir prueba_15min en PC-IA con nuestras propias salidas y revision sellada.

## Archivos de esta carpeta
- `originales/chimenea_solar FEM.ipynb` — copia íntegra del cuaderno del profesor/equipo.
- `insumos/INPUTS_RIVERA2026_inventario.txt` — inventario completo de inputs con procedencia (pegado 20-11 14:00).
- `insumos/RECONCILIACION_INPUTS_vs_CUADERNO.md` — cuadre inventario vs código, con 8 discrepancias (D1–D8) y decisión propuesta en cada una.
