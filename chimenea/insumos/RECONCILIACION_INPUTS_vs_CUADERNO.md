# Reconciliación: inventario de inputs (Rivera 2026) vs cuaderno chimenea_solar FEM.ipynb
Fecha: 2026-11-20 14:1x · fuente de la columna cuaderno: codigo y outputs leidos del .ipynb (originales/)

## 1) El mapa banda-materia del chimenea.mesh — RESUELTO operativamente por el cuaderno
El cuaderno NO usa el listado de bandas 0.006/0.030/0.100/0.164/0.030 como etiquetas: define regiones por coordenadas y lo reporta el propio cell4:
- PCM:      0 <= y < 0.030 (Y_PCM)
- placa:    capa fina en y = 0.0302 ("y_placa"; 684 elementos placa originales reemplazados por 342 triangulos de 0.19 mm, 172 nodos de interfaz unidos)
- aire:     0.0302 -> 0.3238  (= 0.2936 m;  el paper dice 0.30 — desvio -2.1% por la interfaz/placa)
- vidrio:   banda superior 0.006 dentro del bbox (agregar_vidrio solo para la malla de prueba, que no lo trae)
- bbox total 0.9991 x 0.3298 ≈ 0.030 + 0.2936 + 0.006 = 0.3296 ✓ coherente
CONCLUSION del misterio 0.330 vs 0.336: la malla facilitada ya incluye vidrio (6 mm) y modela la placa como interfaz delgada; los ~6 mm que faltan respecto del paper NO son vidrio ausente sino la placa+corte de interfaz. Pendiente de CONFIRMAR con Diego (una linea en su input FVM), pero el armado del cuaderno es internamente consistente y medido, no supuesto.

## 2) Discrepancias cuaderno vs paper/inventario — acciones
| # | Item | Cuaderno | Paper/inventario | Impacto | Decision |
|---|---|---|---|---|---|
| D1 | cp del PCM | constante 2890 + rampa lineal f(T) suavizada (W=0.25K) | polinomio 4° a trozos A-E (T1=32.5, T2=39°C) con metodo entalpia-porosidad C_M=1e5, eps=1e-4 | medio: la difusion del calor显 sensible en cp(T); la rampa es alternativa VALIDA pero distinto esquema numerico | ADOPTAR el polinomio del paper (es la formula que se reproduce) o declarar la rampa como nuestra variante con prueba comparativa 300 s |
| D2 | Ra del canal | g completa, H=0.30, dT=20 | Ra_{L,theta} con cos(theta) (ec. 8 lo demuestra) | bajo (clasificacion de regimen) | corregir: Ra con cosTHETA y H medido 0.2936 → ~3.3e7 |
| D3 | Propiedades aire/vidrio/Al | Incropera 300K (1.1614/1.846e-5/1007/0.0263; vidrio 2500/750/1.4; Al 2702/903/237) | NO estan en el paper (HUNCA declarado) | medio para reproduccion EXACTA del numero del paper | pedir el input de Diego; mientras tanto los valores del cuaderno ya estan DECLARADOS como supuesto nuestro ✓ (coherente con tu inventario) |
| D4 | beta aire | 1/300 = 3.33e-3 con T_ref=295.15K | (no fija) | 1.5% en flotabilidad | beta=1/(273.15+T_AMB) o nota |
| D5 | h_externo | Nu=0.56 Ra^{1/4} con cosTHETA ✓ | ec. (8) ✓ | — | OK, coincide |
| D6 | Darcy solidos | C_DARCY=1e5, EPS=1e-4 ✓ | Tabla/C_M=1e5, eps=1e-4 ✓ | — | OK (notacion distinta, mismo numero) |
| D7 | T_room | solucion exacta ODE ec.(7), I_R=188.5e3, C1=55 ✓ | identico ✓ | acoplamiento sala unidireccional (no retroalimenta) | OK para "aplicar NS"; declarar |
| D8 | inlet/outlet | CONTRAFLUJO backflowNeumann portado; P_in=P0-rho U_out^2/2; P_out=0 do-nothing con correccion continuidad | Tabla 2 ✓ | — | revisar codigo de BCs contra la tabla (pendiente 15 min) |

## 3) Lo que sigue abierto (no depende de nosotros)
- Radios de sensores y duracion exacta de carga del caso validado: figuras del paper (H3).
- Duracion fisica objetivo: 900 s no llega al plateau del PCM (0.2% liquido); el paper carga 4-5 h → campaign decision.

## 4) Numeros del cuaderno que tu inventario anticipaba
- Ra=4.94e7, Pr=0.707, U_flot=0.443 (cell2, con D2/D3 aplicados)
- 15 min: T_placa 37.6, u_sal 0.243, f_liq 0.2%, 0 pasos repetidos, 23.3 min calc.
- M3 del paper (3.8e-4 m) vs malla profe 29.928 vertices/59k tri: orden equivalente en el canal, refinamiento junto a paredes POR BANDAS de Diego (hiperbolico, como Tabla 3) ✓ plausible pero auditable con conteo por region.

## 5) ANALISIS DIRECTO DE chimenea.mesh (copiado a insumos/, 2,670,832 B — 20-11 14:2x)
MEDIT MeshVersionFormatted, 2D. Estructura: rejilla **tensorial 173x173** (29 928 nodos; 59 166 tri), x espac. hiperbolico desde 8.9e-4, idem en y.
- **TODOS los triangulos llevan ref=1 y todos los nodos ref=0: NO hay marcadores de material en el archivo.** El mapa banda↔material es necesariamente por coordenadas (como hace el cuaderno). Tu item abierto "mapeo abierto" queda EXPLICADO: no existe en el archivo.
- Banda superior fina (12 filas, dy 4-7e-4) entre 0.3238 y 0.3298: **el vidrio de 6 mm SÍ está en la malla** ✓ (mi lectura de la seccion 1 confirmada).
- PCM: 54 filas hasta 0.0300 (dy 6e-5 junto a fondo → hipérbole de pared). Aire: 0.0302→0.3238 = **0.2936 m** (paper 0.30, −2.1 %). Placa = interfaz (filas 0.0300/0.03019 = corte de 0.19 mm).
- **Dos capas anómalas de 684 triángulos gigantezcos cada una** (centroides en y≈0.0097 y 0.0203; areas 30x la franja → elementos que cruzan capas internas de la placa/encapsulado): area original suma 0.38946 vs bbox 0.32952. El cuaderno las DETECTA y repara (VERIFICADO 14:3x: area_final es recomputado con shoelace, no asignado; coincide DIGITO A DIGITO con el rectangulo -> cobertura exacta sin solapes ni huecos; la sospecha 'vigilar' queda LEVANTADA) ("elementos_placa_reemplazados: 684", reemplazo por franja de 342 tri, area_final = 0.329516 = bbox EXACTO ✓ autoconsistencia). El numero 684 coincide con UNA capa; la segunda capa anomalay quedó dentro del area residual — el cuaderno no reporta sobrecobertura restante: **vigilar** (si el area_final = bbox fue recalculado con shoelace, todo OK; si fue asignado=rectangulo, — sin evidencia de residuo; ver levantada arriba).
- Bandas del inventario 0.100/0.164: NO son materiales — son **subzonas de refinamiento** del canal del FVM de Diego. Pregunta para Diego reducida a: (1) tabla de propiedades aire/vidrio/Al de su input, (2) que las dos capas raras de 684+684 tri son la placa/encapsulado y deben quedar reemplazadas como hace el cuaderno.


## 6) HOJA DE INPUTS EFECTIVAMENTE USADOS POR EL CUADERNO (respuesta 'que utilizo', 20-11 14:4x)
**Del paper Rivera 2026 (fuente primaria):** geometria 3 capas L=1, canal 0.30 nominal, vidrio 6 mm S=20 tau=0.78 eps=0.85, placa eps=0.95, theta=45, G_sol=600, T_amb=22; RT42 Tabla 1: T_sol/T_liq 37/43, H_pc=165e3, rho 880/760, mu 0.0235, beta 5e-4, k 0.20; Darcy C_M=1e5 eps=1e-4; sala ec.(7) I_r=188.5e3 C1=55 (en solucion exacta); h_ext ec.(8) Nu=0.56 Ra^1/4; BCs Tabla 2 (P_in= P0 - rho U_out^2/2 con U_out por continuidad, T_in=T_sala, outlet do-nothing P0, dorso adiabatico, backflow); radiacion gris entre placas ec.(5)-(6).
**Supuestos PROPIOS del cuaderno (declarados en su texto):** c_PCM = 2890 J/kgK CONSTANTE (parafina Incropera) en lugar del polinomio cp(T) de Tabla 1 (D1); aire Incropera 300 K (1.1614/1.846e-5/1007/0.0263, beta=1/300); vidrio rho-c-k (2500/750/1.4); Aluminio (2702/903/237); Ra de regimen con dT=20 H=0.30 sin cos-theta (D2); W_ESQUINA=0.25 K de suavizado; malla de prueba autor 80x36 con placa de 2e-4.
**De la malla de Diego (medido, no elegido):** bbox 0.9991x0.3298; filas 173x173; canal efectivo 0.2936; y_placa=0.03019; banda vidrio 6 mm dentro del bbox; reparacion de 684 tri de placa; area_final = bbox exacto (shoelace).
**Configuracion numerica propia:** P2-P1 mixed + DG0 medios; Newton monolitico SNES; **Euler solo paso 1, BDF2 (1.5,-2,0.5) del paso 2** (correccion a mi nota previa que decia Euler+reintento); dt=2 s fijo; T=300/900 s; guardado 30 s; reintento con subdivision (max_nivel=5) ante no-convergencia.
