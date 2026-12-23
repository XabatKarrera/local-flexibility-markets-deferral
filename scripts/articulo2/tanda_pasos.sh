#!/usr/bin/env bash
# Artículo 2 · Energy · tanda «pasos» (§5.4–5.5, Tabla 4, Figs. 5b y 6), 22-12-2026.
# Zona 1 con --compra pasos: la cartera se amplía en pasos del 5 % del bloque y nunca paga más de R(t).
# Necesita results/articulo2/{reserva_van,necesidad_ac_trayectoria,curva_oferta_bateria}.csv y los casos centrales
# de tanda_va.sh y tanda_fig.sh (compra por bloques), con los que se comparan.
# Uso (raíz del repo, entorno bess-research):  bash scripts/articulo2/tanda_pasos.sh
set -u
mkdir -p logs
export PYTHONPATH="src:scripts/articulo2${PYTHONPATH:+:$PYTHONPATH}" OMP_NUM_THREADS=1
T() { nice -n 19 python -u scripts/articulo2/a2_trayectoria_v2.py --necesidad ac --n 2000 --dos-carteras \
      --ventana-adaptable --compra pasos "$@"; }
AGR=(--agrupar RES,VE --un-agregador)
echo "=== 1) trayectorias (cuatro procesos a la vez) $(date)"
T                                                > logs/pasos_ind.log 2>&1 &
T --theta 0.667 "${AGR[@]}"                      > logs/pasos_t23.log 2>&1 &
T --theta 1 "${AGR[@]}"                          > logs/pasos_t1.log 2>&1 &
T --theta 1 "${AGR[@]}" --contrato-anios 4       > logs/pasos_t1_c4.log 2>&1 &
wait
echo "=== 2) curvas y precio de la fiabilidad $(date)"
C=(tray2_2c_va_ac_pasos_n2000 tray2_2c_va_ac_th0.667_agrresve_uno_pasos_n2000 tray2_2c_va_ac_th1_agrresve_uno_pasos_n2000)
python scripts/articulo2/a2_curva_fiabilidad.py --casos "${C[@]}" tray2_2c_va_ac_th1_agrresve_uno_c4v0_pasos_n2000
python scripts/articulo2/a2_plazo_fallo_v2.py --casos "${C[@]}" --costes 0,3,10,23
echo "=== 3) comparación con aceptar la sobrecarga $(date)"
python scripts/articulo2/a2_no_hacer_nada.py
echo "=== 4) figuras $(date)"
python -c "import a2_figuras as F; F.fig5(); F.fig6()"
