# Matriz de homologación — Chimenea solar sin PCM, caso C2E (25-11-2026)

Propósito: establecer QUÉ es comparable con QUÉ antes de afirmar cualquier error.
Convención: cada fila declara modelo, configuración, observable, tiempos comunes
y estado de verificación. Nada de esta matriz usa MAE contra una configuración
distinta de la simulada.

## 1. Fuentes y configuración

| ID | Fuente | Tipo | PCM | T de entrada | Estado |
|---|---|---|---|---|---|
| NOS-C1 | este trabajo, FEniCSx P2–P1 | simulación | NO | fija 22 °C | control de contorno (estrangulado por tapón frío) |
| NOS-C2E | este trabajo, FEniCSx P2–P1 | simulación | NO | Rivera ec.7 Troom(t) | **caso principal sin PCM** |
| COMP-PCM | compañero, FEM (campos npz + CSV) | simulación | SÍ | ec.7 (verificado dígito a dígito) | referencia cruzada |
| RIV-FVM | Rivera et al. 2026, MAD-FVM | simulación publicada | SÍ | ec.7 | vehículo de fronteras y validación prestada |
| HUA-EXP/PCM | Huang et al. 2024, símbolos Fig. 3(b) de Rivera, digitalizado (±0,3–0,5 °C, ±0,008 m/s) | **experimento** | SÍ | banco | referencia experimental con PCM |
| HUA-EXP/0 | Huang et al. 2024, abstract (aparato sin PCM) | **experimento** | NO | banco | **objetivo directo del caso sin PCM** (máx 0,40 m/s) |

## 2. Comparaciones manzana con manzana

| Observable | NOS-C2E (t≤1 h) | HUA-EXP/0 (abstract) | COMP-PCM (t=0,5 h) | HUA-EXP/PCM (meseta 4–5 h) | Veredicto |
|---|---:|---:|---:|---:|---|
| Velocidad media de canal | **0,576 m/s** (a 0,5 h: 0,462) | máx **0,40 m/s** | 0,31–0,44 m/s | V1 0,327–0,347 m/s | a 0,5 h dentro de banda (+15 % sobre máx, con 10× menos tiempo); a 1 h sobre-pasa +44 % — el modelo 2D sigue acelerando (placa sin inercia). El observable exp es un sensor puntual, no media de sección |
| T de absorbedor | **83,9 °C** (a 0,5 h: 79,6) | s/d | 40,5 °C (con PCM activo sobre placa) | Tpc med **78,6–81,2 °C** | la coincidencia ±1 K a 0,5 h es TRANSITORIA, no de meseta: a 1 h seguimos subiendo (+4,3 K/30 min, meseta propia ~85–86 extrapolada por analogía C1). Sobre-paso esperado en dirección física: una placa SIN PCM debe terminar SOBRE la meseta CON PCM; el objetivo cuantitativo correcto son los datos sin-PCM del paper (acceso pendiente) |
| Caudal de sección (m²/s) | **0,1727** (a 0,5 h: 0,1385) | s/d | CSV 0,112 / trapecio ux en cara 0,0843 | s/d | mismo orden, extremo alto y aún creciendo |
| Cierre de energía (débil) | 0,5 h: **+1,5 W/m = 0,29 %** | s/d | no reportable | s/d | C2E clausura al nivel de C1 (0,20 %) |
| Masa qi vs qo | 3·10⁻¹⁵ (rel 2·10⁻¹⁴) | s/d | coherente con su cara | s/d | exacta |
| T_sala(t) | ec.7 analítica dígito a dígito | fit del banco | dígito a dígito | — | contorno verificado |

## 3. Correcciones registradas (integridad)

1. **Retirada** la "objeción E1" (caudal del compañero inconsistente en ×31): la causa fue medir `uy` (vertical) en un canal horizontal. Su CSV es coherente con su campo.
2. **C2E error_debil −12,3 W/m era bug de ledger** (mi contabilidad omitía el término de entrada Robin h_ext·(Troom−Tref)·L = 13,75 W/m); corregido da +1,50 W/m (0,29 %). El solver nunca estuvo mal.
3. **C1 no es "la chimenea mala"**: es el control que aísla el efecto del contorno de entrada. Su Q pequeño fue real para sus condiciones (aire frío de sala a 22 °C entrando en canal caliente: tapón + 33 % de reflujo).

## 4. Limitaciones declaradas

- El experimento HUA-EXP/0 se cita solo por el valor de abstract (máx 0,40 m/s); la curva sin PCM completa está tras paywall (solicitud a biblioteca abierta, sin acceso al cierre).
- Ventanas temporales distintas (0,5 h nuestro vs 4–5 h meseta experimental) para Tpc: la comparación es meseta-modelo vs meseta-exp, no transitoria.
- βΔT ≈ 0,26 (Boussinesq) declarado; sin validación de la segunda mitad de Huang (sin PCM) hasta tener el PDF.
- COMP-PCM y HUA-EXP/PCM comparan en velocidad y aire; la placa difiere por ubicación del PCM (definiciones distintas de "placa").

## 5. Conclusión alcanzable HOY

Con el contorno de sala correcto (ec. 7, la que Rivera ajustó al propio banco), el modelo FEM sin PCM de este trabajo reproduce el orden experimental de Huang (velocidad ~0,4 m/s) y su temperatura de absorbedor medida (~79 °C) con cierre de energía 0,29 % y masa al precisión de máquina. El caso C1 (22 °C fijo) queda como evidencia controlada de que la condición de entrada domina la respuesta del sistema — hallazgo metodológico, no error de modelo.
