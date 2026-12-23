"""Расчётная модель пробного запуска ДВС Komatsu SAA12V140E-3 (HD785-7).

Ядро — C (компилируется gcc при запуске, текст ниже), 12 цилиндров, шаг по углу 0,2° (прогрев 0,5°): однозонная термодинамика, Вошни, задержка по Вольферу,
сгорание по Уотсону (двойной Вибе), впуск/выпуск через клапаны, динамика коленвала, стартеры, рампа, 2 турбокомпрессора, масло, охлаждение, ЭБУ,
движение двигателя на опорах. Заранее записанных кривых нет: все показания — состояние модели.
Запуск: PYTHONPATH=<numpy> python3 tools/hd785_sim/engine_sim.py [папка результатов] [all|quick|rated|scenario]
Описание, источники и сверка с мануалом: docs/measure/engine_sim_run.md
"""
import ctypes
import json
import math
import os
import subprocess
import sys

import numpy as np

SM = "мануал SRU05"          # Shop Manual, PDF-страница — в примечании
E = "ОЦЕНКА"
# имя: (значение, единица, источник или ОЦЕНКА, примечание)
PARAMS = {
    # --- геометрия
    "BORE": (0.140, "м", "мануал стр. 72", "диаметр"), "STROKE": (0.165, "м", "мануал стр. 72", "ход"),
    "L_ROD": (0.474 - 0.0825 - 0.085 - 0.0005, "м", "hd785_piston.py", "L_DECK − R − H_COMP − 0,0005"),
    "CR": (16.5, "—", E, "степень сжатия; мануал не даёт, семейство 140E-3 — около 16,5"),
    "VDEG": (50.0, "°", "hd785_engine_geom.py", "развал"),
    "M_REC": (6.6, "кг", E, "поршень Al Ø140 ≈ 3,3 + палец 1,4 + кольца 0,2 + 1/3 шатуна 1,7"),
    "J_ROT": (10.0, "кг·м²", E, "вал с противовесами ≈ 3, маховик ≈ 5, демпфер 1,5, низ шатунов 0,3, шестерни; без гидротрансформатора"),
    # --- клапаны
    "D_VI": (0.053, "м", "head_valvetrain_A1010", "тарелка"), "D_VE": (0.053, "м", "head_valvetrain_A1010", "тарелка"),
    "ROCK": (1.6, "—", E, "отношение плеч коромысла"), "LIFT_CAM": (8.5, "мм", "hd785_camshaft.py", "подъём кулачка"),
    "CAM_W": (0.50, "рад", "hd785_camshaft.py", "r = 21 + 8,5·exp(−(d/0,5)²)"), "CAM_PK": (110.0, "°", "hd785_camshaft.py", "вершины ± от ВМТ газообмена"),
    "GAP_I": (0.35, "мм", "мануал стр. 432", "зазор"), "GAP_E": (0.57, "мм", "мануал стр. 432", "зазор"),
    "CD_V": (0.65, "—", E, "расход клапана, обычные 0,6…0,7"),
    "X_PORT": (0.06, "—", E, "подогрев заряда о канал: доля (T стенки − T впуска)"),
    # --- рабочее тело, теплообмен, сгорание
    "R": (287.0, "Дж/(кг·К)", "справочник", "воздух"), "K_BURN": (0.10, "—", E, "теплоёмкость продуктов: +10 % при стехиометрии"),
    "WOS": (1.35, "—", E, "непосредственный впрыск с завихрением и сажей 1,2…1,5; множитель формулы Вошни (3,26·B^−0,2·p^0,8·T^−0,55·w^0,8)"), "WOS_C2": (3.24e-3, "м/(с·К)", "Вошни", "вклад горения"),
    "A_HEAD": (1.35, "—", E, "площадь днища и головки к π/4·B² (камера в поршне)"),
    "A_BB": (0.35e-6, "м²", E, "зазор колец на цилиндр: прорыв около 0,5 % воздуха на номинале"),
    "HU": (42.8e6, "Дж/кг", "справочник", "низшая теплота дизтоплива"), "AFS": (14.6, "—", "справочник", "стехиометрия"),
    "BURN_DEG": (125.0, "°", "Watson 1980", "длительность закона сгорания"),
    "ETA_C": (0.985, "—", E, "полнота сгорания прогретого двигателя"), "EV_T0": (560.0, "К", E, "испарение: 0,35 топлива участвует при T0"), "EV_T1": (800.0, "К", E, "испарение полное при T1; холодный пуск — остальное белый дым"),
    # --- трение (среднее давление, кПа)
    "F_B": (28.0, "кПа", E, "граничная часть"), "F_P": (0.45, "кПа/бар", E, "от давления сгорания (Чен–Флинн 0,5)"),
    "F_H": (72.0, "кПа", E, "гидродинамическая при 1900 об/мин и масле 95 °C, ~√(μ·n)"), "F_ST": (1.6, "—", E, "добавка страгивания, спад на 50 об/мин"),
    # --- навесное
    "P_FAN": (16000.0, "Вт", "мануал стр. 72", "895 − 879 кВт при 1900 (полная − полезная), ~n³"), "P_WP": (5400.0, "Вт", E, "1300 л/мин × 150 кПа / 0,6, ~n³"),
    "P_ALT": (1200.0, "Вт", E, "генератор 90 А · 24 В, подзаряд около половины"), "T_HYD": (0.0, "Н·м", E, "насосы и гидротрансформатор: двигатель отдельно, без трансмиссии"),
    # --- стартеры
    "ST_P": (15000.0, "Вт", "мануал стр. 72", "2 × 7,5 кВт"), "ST_N0": (320.0, "об/мин", E, "холостой ход, приведён к валу: венец ≈ 144 / 11 z ≈ 13 × 320 = 4200 об/мин"),
    "ST_TAU": (0.06, "с", E, "нарастание момента"),
    # --- топливо
    "RHO_F": (835.0, "кг/м³", "справочник", "дизтопливо"), "P_RAIL_MAX": (118e6, "Па", "SEN00309 (fuel_supply_pump_HP0.md, И5)", "давление рампы на номинале"),
    "P_RAIL_IDLE": (32e6, "Па", E, "холостой ход, обычные 25…40 МПа"), "P_INJ_MIN": (22e6, "Па", E, "порог разрешения впрыска"),
    "A_NOZ": (0.304e-6, "м²", E, "8 отверстий Ø0,22"), "CD_NOZ": (0.80, "—", E, "расход распылителя"),
    "V_RAIL": (240e-6, "м³", E, "2 рейки и трубки"), "B_F": (1.4e9, "Па", "справочник", "модуль упругости топлива"),
    "RAIL0": (0.75, "—", E, "первый пуск: рейки после прокачки заполнены не полностью (мануал стр. 478–479: воздух выходит прокруткой и 5 мин холостых)"), "Q_HP": (4.2e-6, "м³/об", E, "2 насоса HP0 × 2 плунжера × 3 выступа; запас около 40 % к номиналу"), "Q_LEAK": (2.0e-6, "м³/с", E, "обратный поток форсунок при 118 МПа"),
    # --- ЭБУ
    "N_LOW": (650.0, "об/мин", "мануал стр. 432", "низкие холостые 650 ± 25; брошюра 2024 — 750"), "N_AISS": (945.0, "об/мин", "мануал стр. 432, брошюра", "повышенные холостые"),
    "T_AISS": (50.0, "°C", "брошюра 2024, AISS", "945 при ОЖ ≤ 50 °C"), "N_RUN": (500.0, "об/мин", "мануал стр. 836, 1142", "порог «двигатель работает»: стартер отпускают"),
    "Q_START": (105.0, "мг", E, "пусковая подача на цикл"), "Q_MAX": (330.0, "мг", E, "предел подачи"), "AFR_LIM": (17.5, "—", E, "ограничение по дыму"),
    "KP": (0.30, "мг/(об/мин)", E, "регулятор"), "KI": (0.33, "мг/(об/мин·с)", E, "регулятор"),
    "SOI0": (3.0, "°", E, "опережение при пуске"), "SOI1": (0.5, "°", E, "опережение при 1900 (Tier 2 — позднее)"),
    "INJ_SPR": (0.02, "—", E, "разброс форсунок по цилиндрам ± 2 % (постоянный)"), "INJ_ABS": (1.2, "мг", E, "то же, постоянная часть: заметна на холостых"),
    # --- наддув (2 × KTR110L)
    "D_C": (0.118, "м", "turbo_KTR110L: вход Ø88,6 / 0,75", "колесо компрессора"), "D_T": (0.108, "м", "turbo_KTR110L: выход Ø85,2 / 0,79", "колесо турбины"),
    "J_T": (8.0e-4, "кг·м²", E, "ротор: колесо турбины около 1,2 кг, компрессора 0,45"), "PSI0": (0.62, "—", E, "напор при нулевом расходе, Δh/U²"),
    "PHI0": (0.24, "—", E, "расход при нулевом напоре, V/(U·π/4·D²)"), "MU0": (0.80, "—", E, "коэффициент работы"), "MU1": (0.35, "—", E, "спад работы с расходом"),
    "A_TUR": (1.60e-3, "м²", E, "эффективное сечение турбины; корпус A/R 1,75"), "ETA_T": (0.74, "—", E, "КПД турбины в оптимуме u/C 0,65"), "ETA_M": (0.96, "—", E, "механический"),
    "K_BRG": (3.6e-5, "Н·м·с", E, "трение подшипников: около 2,5 кВт при 80 тыс. об/мин"),
    "V_IM": (0.12, "м³", E, "коллекторы, трубы и охладитель"), "V_EM": (0.012, "м³", E, "выпускной коллектор ряда"), "EPS_AC": (0.85, "—", E, "охладитель наддувочного воздуха"),
    "DP_AC": (6000.0, "Па", E, "сопротивление охладителя на номинале"), "DP_F": (3000.0, "Па", E, "воздухоочиститель"), "DP_EX": (6000.0, "Па", E, "глушитель"), "M_NOM": (1.4, "кг/с", E, "расход для этих потерь"),
    # --- масло
    "Q_OP": (2 * 2 * math.pi * 0.00375 ** 2 * 12 * 0.050 * 36 / 27, "м³/об", "hd785_oilpump.py", "2 пары z12 m3,75 b50, привод 36/27 (z 27)"), "ETA_OP": (0.90, "—", E, "объёмный КПД"),
    "V_GAL": (12e-3, "м³", E, "каналы, фильтры, охладитель пустые; несливаемый остаток по мануалу 134 − 129 = 5 л — нижняя граница"),
    "Q_PRE": (30e-3 / 60, "м³/с", E, "насос предпусковой смазки 24 В"), "P_PRE0": (0.30e6, "Па", E, "его предельный напор"),
    "P_PRE_OK": (0.05e6, "Па", E, "реле PRE16; мануал стр. 1142: при 100 кПа уже разомкнуто"), "T_PRE_HOLD": (2.0, "с", E, "выдержка после реле"),
    "K_LAM": (8.2e-3 / 1e6 * 0.0150, "м³·Па·с/(с·Па)", E, "зазоры подшипников: 490 л/мин на МПа при 15 мПа·с"), "K_JET": (2.0e-6, "м³/(с·√Па)", E, "охлаждение поршней, 12 форсунок"),
    "P_JET": (0.12e6, "Па", E, "открытие форсунок охлаждения"), "P_REG": (0.40e6, "Па", "мануал стр. 433", "редукционный клапан: верх нормы 0,44 с учётом наклона"), "K_REG": (5.0e-8, "м³/(с·Па)", E, "наклон клапана"),
    "TAU_OIL": (0.12, "с", E, "податливость каналов с воздухом"), "RHO_O": (870.0, "кг/м³", "справочник", "SAE 15W-40"),
    # --- охлаждение и тепло
    "Q_WP": (1300e-3 / 60 / 1900, "м³/об·мин", "мануал стр. 83", "1300 л/мин при 1900"), "T_TH0": (76.5, "°C", "thermostat_A1730.md", "начало открытия 76,5 ± 2"), "T_TH1": (90.0, "°C", "thermostat_A1730.md", "полное открытие"),
    "TAU_TH": (12.0, "с", E, "инерция наполнителя"), "V_CE": (0.105, "м³", E, "ОЖ в двигателе и перепуске из 283 л"), "V_CT": (0.283, "м³", "мануал стр. 77", "вся система"), "RC_C": (3.70e6, "Дж/(м³·К)", "справочник", "антифриз 50 %"),
    "C_W": (6000.0, "Дж/К", E, "горячий металл цилиндра: 12 кг"), "C_BLK": (1.05e6, "Дж/К", E, "металл около 2200 кг"), "V_OIL": (0.134, "м³", "мануал стр. 77", "масло"),
    "UA_WC": (170.0, "Вт/К", E, "стенка → ОЖ, один цилиндр, при 1900"), "UA_WO": (45.0, "Вт/К", E, "поршень → масло"), "UA_WB": (40.0, "Вт/К", E, "стенка → блок"),
    "UA_BC": (7000.0, "Вт/К", E, "блок → ОЖ"), "UA_BO": (1200.0, "Вт/К", E, "блок → масло"), "UA_OC": (6500.0, "Вт/К", E, "маслоохладитель при 1900"), "UA_AMB": (110.0, "Вт/К", E, "наружная поверхность"),
    "UA_RAD": (13000.0, "Вт/К", E, "радиатор при 1900, ~n^0,7"), "X_PRT": (0.08, "—", E, "выпускной канал → ОЖ"), "C_MAN": (2.6e4, "Дж/К", E, "коллектор и корпус турбины ряда"), "HA_MAN": (45.0, "Вт/К", E, "газ → коллектор при 0,7 кг/с"), "UA_MAN": (9.0, "Вт/К", E, "коллектор → воздух"),
    "T_AMB": (20.0, "°C", "мануал стр. 432", "воздух 20 °C"), "P_AMB": (101325.0, "Па", "—", "уровень моря"),
    # --- движение на опорах
    "M_ENG": (3600.0, "кг", E, "масса двигателя"), "I_X": (820.0, "кг·м²", E, "m·(1,2² + 1,3²)/12 при полном габарите, с запасом на навесное"), "I_YZ": (1350.0, "кг·м²", E, "m·(1,75² + 1,2²)/12"),
    "Y_CG": (0.22, "м", E, "центр масс над осью коленвала"), "X_CG": (0.02, "м", E, "центр масс вдоль"),
    "K_MY": (2.9e6, "Н/м", E, "подушка по вертикали: собственная частота 9 Гц, осадка 3 мм"), "K_MZ": (1.7e6, "Н/м", E, "поперёк, сдвиг бочки 0,6"), "ZETA": (0.09, "—", E, "резина: доля критического"),
    "XF_M": (-0.76, "м", "hd785_frontsupport.py", "передние подушки"), "ZF_M": (0.577, "м", "hd785_frontsupport.py", ""), "YF_M": (-0.383, "м", "hd785_frontsupport.py", ""),
    "XR_M": (0.712, "м", "hd785_frontsupport.py", "задние"), "ZR_M": (0.485, "м", "hd785_frontsupport.py", ""), "YR_M": (0.063, "м", "hd785_frontsupport.py", ""),
    "U_ROT": (0.020, "кг·м", E, "остаточный дисбаланс вала: G16, 300 кг"), "DM_REC": (0.015, "кг", E, "разброс масс поршневых групп (постоянный)"),
    "PITCH": (0.199, "м", "hd785_engine_geom.py", "шаг цилиндров"), "STAG": (0.043, "м", "hd785_engine_geom.py", "смещение рядов"),
}
V = {k: v[0] for k, v in PARAMS.items()}
ORDER = ((-1, 0), (1, 0), (-1, 4), (1, 4), (-1, 2), (1, 2), (-1, 5), (1, 5), (-1, 1), (1, 1), (-1, 3), (1, 3))      # как hd785_camshaft.ORDER
CYL = [(s, i) for s in (-1, 1) for i in range(6)]                       # R1…R6, L1…L6
FIRE = [s * V["VDEG"] / 2 + 120.0 * (ORDER.index((s, i)) // 2) for s, i in CYL]
NAMES = [("R%d" if s < 0 else "L%d") % (i + 1) for s, i in CYL]
SPR = [0.6, -0.8, 0.1, -0.3, 1.0, -0.5, -1.0, 0.4, 0.8, -0.1, -0.6, 0.4]   # постоянный рисунок допусков (сумма 0), масштаб INJ_SPR и DM_REC
OUT = ["theta_deg", "rpm", "p_oil", "T_oil", "T_cool", "p_rail", "p_im", "nt0", "nt1", "T_exh", "T_exh_out", "fuel_mg", "starter_Nm", "thermostat", "Q_oil", "Q_cool", "Q_rad", "m_fuel", "m_air",
       "torque", "torque_gas", "T_fric", "T_ext", "roll", "dy", "dz", "pitch", "yaw", "fill", "T_blk", "T_rad", "p_em", "T_im", "white", "phi", "p_pump", "n_set", "mode", "m_bb", "soi",
       "E_fuel", "W_ind", "Q_wall", "H_ex", "H_in", "H_bb", "W_fric", "Q_port", "E_unb", "W_ext", "p0", "Q_noise"] + ["Tw%d" % i for i in range(12)] + ["pmax%d" % i for i in range(12)] + ["id%d" % i for i in range(12)]
NO = len(OUT)

C_SRC = r'''
#define NC 12
#define NT 7200
#define PI 3.14159265358979323846
#define DR (PI/180.0)
typedef double D;
static D tV[NT+2],tX1[NT+2],tX2[NT+2],tAw[NT+2],tAi[NT+2],tAe[NT+2],tPm[NT+2];
#define NU 4000
static D tu[901],Ti[NU+2]; static D umin,du;
static D Ap,Rk,Vc,Vd,Vivc,phIVC,phEVO;
static struct { D th,w,t; D m[NC],U[NC],T[NC],p[NC],mb[NC]; D mi[NC],qc[NC],ig[NC],tsoi[NC],xb[NC],bq[NC],be[NC],K1[NC],K3[NC],K4[NC],beta[NC],phs[NC],idm[NC],pr[NC],Tr[NC],h[NC],mair[NC];
 int st[NC]; D pmx[NC],pmxl[NC]; D mim,Uim,pim,Tim; D mem[2],Uem[2],fem[2],pem[2],Tem[2]; D wt[2],mc[2],Tman[2]; D prail,rf; D poil,fill,Toil,Tc,Tr2,Tblk,Tw[NC]; D stT; D nset,Iq,q,nf; int mode; D sync;
 D dy,dz,rx,ry,rz,vdy,vdz,vrx,vry,vrz; D Ef,Wi,Qw,Hex,Hin,Hbb,Wf,Qp,Eu,We; D mf_lp,ma_lp,mb_lp,Tex_lp,Teo_lp,wh_lp,Qoil,ppump,Tq,Tg,Tf,Text,Qrad,soi,phi_lp,whc; D qinst; D ast; } S;
static D cm_adv, *cap=0; static int capon=0; static D dthmax=0.2; static long lastdeg=-1;
static D clampd(D x,D a,D b){return x<a?a:(x>b?b:x);}
static D cpair(D T){ if(T<300)T=300; if(T<=1000) return 287.0*(3.653-1.337e-3*T+3.294e-6*T*T-1.913e-9*T*T*T+0.2763e-12*T*T*T*T); return 1140.3+150.0*(1-exp(-(T-1000)/700)); }
static D uT(D T){ D x=(T-100)/4.0; if(x<0)x=0; if(x>899)x=899; int i=(int)x; return tu[i]+(tu[i+1]-tu[i])*(x-i); }
static D Tu(D u){ D x=(u-umin)/du; if(x<0)x=0; if(x>NU-1)x=NU-1; int i=(int)x; return Ti[i]+(Ti[i+1]-Ti[i])*(x-i); }
static D visc(D Tc){ D T=Tc+273.15; D a=VA-VB*log10(T); D nu=pow(10,pow(10,a))-0.7; return nu*1e-6*RHO_O; }       /* Вальтер, SAE 15W-40 */
static inline D flow(D A,D pu,D Tu_,D pd){ if(A<=0||pu<=pd) return 0; D r=pd/pu,g; if(r<0.53) g=1; else if(r<0.985){ D x=(r-0.53)/0.47; g=sqrt(1-x*x);} else g=0.24965*(1-r)/0.015; return A*pu*0.676*g/sqrt(R*Tu_); }
#define LK(tab) (tab[ii]+(tab[ii+1]-tab[ii])*ff)
void init(D T0){
  memset(&S,0,sizeof S); Ap=PI/4*BORE*BORE; Rk=STROKE/2; Vd=Ap*STROKE; Vc=Vd/(CR-1);
  tu[0]=0; for(int i=1;i<=900;i++){ D T=100+4.0*(i-0.5); tu[i]=tu[i-1]+4.0*(cpair(T)-R);} D u0; { D x=(298.15-100)/4.0; int i=(int)x; u0=tu[i]+(tu[i+1]-tu[i])*(x-i);} for(int i=0;i<=900;i++) tu[i]-=u0;
  umin=tu[0]; du=(tu[900]-tu[0])/NU; { int k=0; for(int i=0;i<=NU;i++){ D u=umin+du*i; while(k<899&&tu[k+1]<u)k++; Ti[i]=100+4.0*(k+(u-tu[k])/(tu[k+1]-tu[k])); } Ti[NU+1]=Ti[NU]; }
  phIVC=0; phEVO=720;
  for(int i=0;i<=NT;i++){ D ph=i*0.1,a=ph*DR,s=sin(a),c=cos(a),q=sqrt(L_ROD*L_ROD-Rk*Rk*s*s); D x=Rk+L_ROD-Rk*c-q; tV[i]=Vc+Ap*x; tX1[i]=Rk*s+Rk*Rk*s*c/q; D q3=q*q*q; tX2[i]=Rk*c+Rk*Rk*(c*c-s*s)/q+Rk*Rk*Rk*Rk*s*s*c*c/q3; tAw[i]=A_HEAD*2*Ap/1.35*1.0+PI*BORE*x;
    for(int e=0;e<2;e++){ D pk=e?360-CAM_PK:360+CAM_PK; D d=(ph-pk)/2*DR; D l=ROCK*LIFT_CAM*exp(-(d/CAM_W)*(d/CAM_W))-(e?GAP_E:GAP_I); if(l<0)l=0; D dv=e?D_VE:D_VI; D a1=PI*dv*l*1e-3,a2=0.70*PI/4*dv*dv; D A=CD_V*2*(a1<a2?a1:a2); if(e) tAe[i]=A; else tAi[i]=A; if(!e&&l>0) phIVC=ph; if(e&&l>0&&ph<phEVO) phEVO=ph; } }
  { int ii=(int)(phIVC*10); Vivc=tV[ii]; for(int i=0;i<=NT;i++) tPm[i]=pow(Vivc/tV[i],1.33); }
  tV[NT+1]=tV[NT];tX1[NT+1]=tX1[NT];
  S.Tim=T0; S.pim=P_AMB; S.mim=S.pim*V_IM/(R*S.Tim); S.Uim=S.mim*uT(S.Tim);
  for(int b=0;b<2;b++){S.Tem[b]=T0;S.pem[b]=P_AMB;S.mem[b]=P_AMB*V_EM/(R*T0);S.Uem[b]=S.mem[b]*uT(T0);S.Tman[b]=T0-273.15;}
  for(int c=0;c<NC;c++){ D ph=fmod(S.th-fire[c]+1440,720); int ii=(int)(ph*10); S.p[c]=P_AMB;S.T[c]=T0;S.m[c]=P_AMB*tV[ii]/(R*T0);S.U[c]=S.m[c]*uT(T0);S.Tw[c]=T0-273.15;S.pr[c]=P_AMB;S.Tr[c]=T0;S.mair[c]=S.m[c]; }
  S.Toil=S.Tc=S.Tr2=S.Tblk=T0-273.15; S.poil=0; S.prail=1e5; S.rf=RAIL0; S.Tex_lp=S.Teo_lp=T0; }
/* задать горячее состояние: cmd = rpm, pim, nturbo, Toil, Tcool, Tw, prail, fill */
void preset(D*c){ S.w=c[0]*PI/30; S.pim=c[1]; S.Tim=310; S.mim=S.pim*V_IM/(R*S.Tim); S.Uim=S.mim*uT(S.Tim); for(int b=0;b<2;b++){S.wt[b]=c[2]*PI/30; S.mc[b]=0.0; S.Tman[b]=c[5];} S.Toil=c[3]; S.Tc=c[4]; S.Tr2=c[4]-15; S.Tblk=c[4]+3; for(int i=0;i<NC;i++)S.Tw[i]=c[5]; S.prail=c[6]; S.rf=1; S.fill=c[7]; S.nset=c[0]; S.nf=c[0]; S.mode=c[0]>300?2:0; S.sync=1e4; S.th=0; S.Iq=c[0]>300?60:0; S.poil=c[0]>0?2e5:0; if(c[7]>0.5&&c[4]>77) S.th=0; }
void setdth(D d){dthmax=d;} void setcap(D*p){cap=p;capon=p!=0;lastdeg=-1;}
static D *G(void){return (D*)&S;}
static D thlift=0;
void setth(D x){thlift=x;} D getth(void){return thlift;}
/* cmd: 0 prelube, 1 starter, 2 ecu, 3 target rpm (0 = холостые/AISS), 4 момент нагрузки, 5 вентилятор: 0 нет, 1 от двигателя, 2 обдув со стороны (стенд), 6 топливо разрешено, 7 темп задания об/мин/с, 8 тепло заморожено */
int run(int nms,int every,D*cmd,D*out,int no){
 int nr=0; D mu,muw; 
 for(int k=0;k<nms;k++){
  D n=S.w*30/PI; D dtm=1e-3;
  mu=visc(S.Toil); D Twm=0; for(int c=0;c<NC;c++)Twm+=S.Tw[c]/NC; muw=visc(0.5*S.Toil+0.5*clampd(Twm,-20,130));
  /* ---- ЭБУ ---- */
  D al=dtm/0.04; S.nf+=(n-S.nf)*al; D tgt; int ecu=cmd[2]>0.5;
  if(!ecu){S.mode=0;S.q=0;S.Iq=0;}
  else { if(S.mode==0)S.mode=1; if(S.mode==1&&n>N_RUN){S.mode=2;S.nset=n;S.Iq=S.q*0.45;} if(S.mode==2&&n<250&&cmd[1]>0.5){S.mode=1;} }
  { static int hi=1; if(S.Tc<=T_AISS)hi=1; else if(S.Tc>T_AISS+0.0)hi=0; tgt=cmd[3]>0?cmd[3]:(hi?N_AISS:N_LOW); }
  if(S.mode==2){ D r=cmd[7]*dtm; if(S.nset<tgt)S.nset=fmin(tgt,S.nset+r); else S.nset=fmax(tgt,S.nset-r); }
  D air=0.90*S.pim*Vd/(R*S.Tim)*1e6; D qlim=fmin(Q_MAX,air/AFR_LIM);
  if(S.mode==1){ S.q=fmin(Q_START,qlim); }
  else if(S.mode==2){ D e=S.nset-S.nf; D q=KP*e+S.Iq; if((q<qlim||e<0)&&(q>0||e>0)) S.Iq+=KI*e*dtm; S.Iq=clampd(S.Iq,-10,qlim); S.q=clampd(q,0,qlim); if(S.q<4)S.q=0; }
  int inj_ok=S.mode>0&&cmd[6]>0.5&&S.prail>P_INJ_MIN&&S.sync>720; if(n>40)S.sync+=n*6*dtm; else if(S.mode<2)S.sync=0;
  D soi=SOI0+(SOI1-SOI0)*clampd((n-300)/1600,0,1.3); S.soi=soi;
  /* рампа */
  D pset=P_RAIL_IDLE+(P_RAIL_MAX-P_RAIL_IDLE)*clampd(0.45*(n-650)/1250+0.55*(S.q-25)/255,0,1); D Qcap=Q_HP*n/60; D Qwant=S.mode>0?(S.q*1e-6*n/10/RHO_F+Q_LEAK*S.prail/P_RAIL_MAX+(pset-S.prail)*V_RAIL/B_F/0.05):0; D Qhp=clampd(Qwant,0,Qcap); if(S.rf<1){ Qhp=S.mode>0?Qcap:0; S.rf+=Qhp*dtm/V_RAIL; S.prail=1e5; } else S.prail=fmax(1e5,S.prail+(Qhp-Q_LEAK*S.prail/P_RAIL_MAX)*dtm*B_F/V_RAIL); 
  /* масло */
  { D Qg=Q_OP*ETA_OP*n/60, lo=0,hi2=1.2e6,p=0; int pre=cmd[0]>0.5; D Qs;
    if(S.fill<1){ Qs=Qg+(pre?Q_PRE*(1-0.02e6/P_PRE0):0); S.fill+=Qs*dtm/V_GAL; if(S.fill>1)S.fill=1; p=0.012e6*clampd((Qs/Q_PRE),0,1)*(0.3+0.7*S.fill); S.Qoil=Qs; }
    else { for(int i=0;i<26;i++){ p=0.5*(lo+hi2); D qo=K_LAM*p/mu*(1+0.25*n/1900)/1.25; if(p>P_JET)qo+=K_JET*sqrt(p-P_JET); if(p>P_REG)qo+=K_REG*(p-P_REG); D qi=Qg+(pre?Q_PRE*fmax(0,1-p/P_PRE0):0); if(qi>qo)lo=p; else hi2=p; } S.Qoil=K_LAM*p/mu*(1+0.25*n/1900)/1.25+(p>P_JET?K_JET*sqrt(p-P_JET):0)+(p>P_REG?K_REG*(p-P_REG):0); }
    S.poil+=(p-S.poil)*dtm/TAU_OIL; S.ppump=fmin(1.0e6,S.poil+Qg*(1.2e7*mu/0.015*0.35+Qg*2.2e9*0.6)); }
  D Tpump=Q_OP*S.ppump/(2*PI)/0.85;
  D w=S.w>1?S.w:1; D nr3=n/1900; D Twp=P_WP/198.97*nr3*nr3, Tfan=(cmd[5]>0.5&&cmd[5]<1.5)?P_FAN/198.97*nr3*nr3:0; D Thp=Qhp*S.prail/w/0.85+4.0*clampd(n/100,0,1); D Talt=n>450?P_ALT/w:0; D pmean=0; for(int c=0;c<NC;c++)pmean+=S.pmxl[c]/NC;
  D dry=(S.fill<1)?1.5:1.0; D fmep=F_B*dry*(1+F_ST*exp(-n/50))+F_P*pmean*1e-5+F_H*sqrt(muw/visc(95.0)*nr3+1e-12);
  D Tfr0=fmep*1e3*Vd*12/(4*PI);
  S.stT+=((cmd[1]>0.5?1.0:0.0)-S.stT)*dtm/ST_TAU;
  /* ---- мелкие шаги ---- */
  int ns=(int)ceil(S.w*180/PI*1e-3/dthmax); if(ns<5)ns=5; D dt=1e-3/ns; D QwS=0,QpS=0,mfS=0,QbS=0; D qw[NC]={0}; D Qmn[2]={0,0};
  D w0s=ST_N0*PI/30,T0s=4*ST_P/w0s; D cm=2*STROKE*n/60; if(cm<0.4)cm=0.4; 
  for(int j=0;j<ns;j++){
   D dth=S.w*dt/DR; D Tgas=0,Jr=0,Jp=0,Fy=0,Fz=0,Mz=0,My=0; D dmim=0,dUim=0,dmem[2]={0,0},dUem[2]={0,0},dfem[2]={0,0}; long deg=(long)floor(S.th+dth); int docap=capon&&deg!=lastdeg; int dg=(int)(((deg%720)+720)%720);
   for(int c=0;c<NC;c++){
    int b=c/6; D ph=S.th-fire[c]; ph-=720*floor(ph/720); D x=ph*10; int ii=(int)x; if(ii>=NT)ii=NT-1; D ff=x-ii; D V0=LK(tV),x1=LK(tX1),x2=LK(tX2),Ai=LK(tAi),Ae=LK(tAe);
    D ph2=ph+dth; D y=ph2>=720?ph2-720:ph2; D xx=y*10; int i2=(int)xx; if(i2>=NT)i2=NT-1; D V1=tV[i2]+(tV[i2+1]-tV[i2])*(xx-i2); D dV=V1-V0;
    D p=S.p[c],T=S.T[c]; D phb=clampd(S.mb[c]*AFS/fmax(S.m[c]-S.mb[c],1e-9),0,1.5);
    D mr=M_REC+DM_REC*spr[c]; Jr+=mr*x1*x1; Jp+=mr*x1*x2; D a_=mr*(x2*S.w*S.w+x1*S.ast); Fy+=a_*cosb; Fz+=a_*(b?sinb:-sinb); Mz+=a_*cosb*(xcyl[c]-X_CG); My+=-a_*(b?sinb:-sinb)*(xcyl[c]-X_CG);
    D dm=0,dU=0,mdi=0,mde=0; 
    if(Ai>0){ if(S.pim>p){ mdi=flow(Ai,S.pim,S.Tim,p); D Tin=S.Tim+X_PORT*(S.Tw[c]+273.15-S.Tim); D h=uT(S.Tim)+R*S.Tim; D hq=1010*(Tin-S.Tim); dm+=mdi*dt; dU+=mdi*dt*(h+hq); qw[c]-=mdi*dt*hq; S.Qw-=mdi*dt*hq; dmim-=mdi*dt; dUim-=mdi*dt*h; S.Hin+=mdi*dt*h; }
              else { D q=flow(Ai,p,T,S.pim); mdi=-q; D h=(uT(T))*(1+K_BURN*phb)+R*T; dm-=q*dt; dU-=q*dt*h; S.mb[c]-=q*dt*S.mb[c]/S.m[c]; dmim+=q*dt; dUim+=q*dt*h; S.Hin-=q*dt*h; } }
    if(Ae>0){ if(p>S.pem[b]){ mde=flow(Ae,p,T,S.pem[b]); D h=uT(T)*(1+K_BURN*phb)+R*T; D q=mde*dt; if(q>0.5*S.m[c])q=0.5*S.m[c]; dm-=q; dU-=q*h; D fb=q*S.mb[c]/S.m[c]; S.mb[c]-=fb; D qp=X_PRT*q*1080*(T-S.Tc-273.15); QpS+=qp; dmem[b]+=q; dUem[b]+=q*h-qp; dfem[b]+=fb; S.Hex+=q*h; }
              else { D q=flow(Ae,S.pem[b],S.Tem[b],p); mde=-q; D phe=clampd(S.fem[b]*AFS/fmax(S.mem[b]-S.fem[b],1e-9),0,1.5); D h=uT(S.Tem[b])*(1+K_BURN*phe)+R*S.Tem[b]; dm+=q*dt; dU+=q*dt*h; D fb=q*dt*S.fem[b]/S.mem[b]; S.mb[c]+=fb; dfem[b]-=fb; dmem[b]-=q*dt; dUem[b]-=q*dt*h; S.Hex-=q*dt*h; } }
    if(p>P_AMB){ D q=flow(A_BB,p,T,P_AMB)*dt; D h=uT(T)*(1+K_BURN*phb)+R*T; dm-=q; dU-=q*h; S.mb[c]-=q*S.mb[c]/S.m[c]; S.Hbb+=q*h; S.mb_lp+=q/0.3; }
    /* закрытие впуска */
    if(ph<phIVC&&ph+dth>=phIVC){ S.pr[c]=p;S.Tr[c]=T;S.mair[c]=S.m[c]-S.mb[c]*(1+AFS); S.pmxl[c]=S.pmx[c]; S.pmx[c]=0; }
    if(p>S.pmx[c])S.pmx[c]=p;
    /* теплообмен */
    if(((j+c)&3)==0||S.h[c]==0){ D ww; if(ph>phEVO-1&&ph<phIVC) ww=6.18*cm; else { ww=2.28*cm; if(S.st[c]>=2&&ph<phEVO){ D pm=S.pr[c]*LK(tPm); ww+=WOS_C2*Vd*S.Tr[c]/(S.pr[c]*Vivc)*fmax(0,p-pm);} } S.h[c]=WOS*3.26*pow(BORE,-0.2)*exp(0.8*log(p*1e-3*ww)-0.55*log(T)); }
    D qh=S.h[c]*LK(tAw)*(T-S.Tw[c]-273.15)*dt; dU-=qh; qw[c]+=qh; S.Qw+=qh;
    /* впрыск и сгорание */
    D phs=ph>360?ph-720:ph; D inj=0,qbr=0;
    if(phs<-soi&&phs+dth>=-soi){ S.st[c]=0; if(inj_ok&&S.q>0){ S.st[c]=1; S.mi[c]=0; S.qc[c]=1e-6*fmax(0,S.q*(1+INJ_SPR*spr[c])+INJ_ABS*spr[c]); S.ig[c]=0; S.tsoi[c]=0; S.xb[c]=0; S.bq[c]=0; D ev=0.35+0.65*(T-EV_T0)/(EV_T1-EV_T0); S.be[c]=clampd(ev,0.10,1.0)*ETA_C; } }
    if(S.st[c]>0){ S.tsoi[c]+=dt;
      if(S.mi[c]<S.qc[c]&&S.prail>p){ D open=clampd(S.tsoi[c]/0.00025,0,1); inj=CD_NOZ*A_NOZ*open*sqrt(2*RHO_F*(S.prail-p)); D d=inj*dt; if(S.mi[c]+d>S.qc[c])d=S.qc[c]-S.mi[c]; S.mi[c]+=d; S.prail-=d/RHO_F*B_F/V_RAIL; S.Ef+=d*HU; mfS+=d; }
      if(S.st[c]==1){ if(phs>phEVO){ S.st[c]=3; S.idm[c]=-1; } else { D tau=0.44e-3*pow(p/101325,-1.19)*exp(4650/T); S.ig[c]+=dt/tau; if(S.ig[c]>=1){ S.st[c]=2; D id=S.tsoi[c]*1e3; S.idm[c]=id; S.phs[c]=phs; D f=clampd(S.qc[c]*S.be[c]*AFS/fmax(S.mair[c],1e-6),0.03,1.4); S.beta[c]=clampd(1-0.926*pow(f,0.37)/pow(id,0.26),0,0.95); S.K1[c]=2+1.25e-8*pow(id*n,2.4); S.K3[c]=14.2/pow(f,0.644); S.K4[c]=0.79*pow(S.K3[c],0.25); S.phi_lp+=(f-S.phi_lp)*0.1; } } }
      else if(S.st[c]==2){ D ta=(phs+dth-S.phs[c])/BURN_DEG; if(ta<1&&ta>0&&phs<phEVO){ D fp=1-pow(1-pow(ta,S.K1[c]),5000.0); D fd=1-exp(-S.K3[c]*pow(ta,S.K4[c])); D xb=S.beta[c]*fp+(1-S.beta[c])*fd; D want=xb*S.qc[c]*S.be[c]; D lim=fmin(S.mi[c],0.97*S.mair[c]/AFS); if(want>lim)want=lim; D d=want-S.bq[c]; if(d>0){ S.bq[c]+=d; S.mb[c]+=d; dm+=d; dU+=d*HU; qbr=d*HU/dt; QbS+=d*HU; } } else if(phs>=phEVO||ta>=1) S.st[c]=3; }
      if(S.st[c]==3){ D un=S.mi[c]-S.bq[c]; S.Eu+=un*HU; S.whc+=un; S.st[c]=0; } }
    S.m[c]+=dm; D pe=p*(1-0.675*dV/V0); D W=pe*dV; S.Wi+=(pe-P_AMB)*dV; Tgas+=dth>0.01?(pe-P_AMB)*dV/(dth*DR):(p-P_AMB)*Ap*x1; S.U[c]+=dU-W; if(S.mb[c]<0)S.mb[c]=0; phb=clampd(S.mb[c]*AFS/fmax(S.m[c]-S.mb[c],1e-9),0,1.5);
    S.T[c]=Tu(S.U[c]/S.m[c]/(1+K_BURN*phb)); S.p[c]=S.m[c]*R*S.T[c]/V1;
    if(docap){ D*q=cap+dg*NC*6+c*6; q[0]=S.p[c]*1e-5;q[1]=S.T[c];q[2]=qbr;q[3]=inj*1e3;q[4]=mdi;q[5]=mde; }
   }
   if(docap)lastdeg=deg;
   /* коллекторы и турбокомпрессоры */
   D mtot=0;
   for(int b=0;b<2;b++){ D U=S.wt[b]*D_C/2,A2=PI/4*D_C*D_C; D p1=P_AMB-DP_F*pow(fabs(S.mc[b])*2/M_NOM,2); D Ta=T_AMB+273.15; D rho=p1/(R*Ta); D v=S.mc[b]/rho/A2; D k2=PSI0/(PHI0*PHI0); D dh=PSI0*U*U-k2*v*fabs(v); D pc=p1*pow(fmax(1+dh/(1005*Ta),0.2),3.5); D pdn=S.pim+DP_AC*pow(S.mc[b]*2/M_NOM,2); S.mc[b]+=0.004*(pc-pdn)*dt; if(S.mc[b]<0)S.mc[b]=0;
     D fr=U>1?v/(U*PHI0):2; D muc=MU0*(1-MU1*fr); if(muc<0.05)muc=0.05; D Pc=S.mc[b]*muc*U*U; D T2=Ta+muc*U*U/1005; D Tac=Ta+(1-EPS_AC)*(T2-Ta); D h=uT(Tac)+R*Tac; dmim+=S.mc[b]*dt; dUim+=S.mc[b]*dt*h; mtot+=S.mc[b];
     D pbk=P_AMB+DP_EX*pow(mtot*0+S.mc[b]*2/M_NOM,2); D mt=flow(A_TUR,S.pem[b],S.Tem[b],pbk); D phe=clampd(S.fem[b]*AFS/fmax(S.mem[b]-S.fem[b],1e-9),0,1.5); D Pt=0,Teo=S.Tem[b];
     if(mt>0){ D cp=(cpair(S.Tem[b])-R)*(1+K_BURN*phe)+R; D g=cp/(cp-R); D di=cp*S.Tem[b]*(1-pow(pbk/S.pem[b],(g-1)/g)); D C0=sqrt(2*di+1e-6); D uc=S.wt[b]*D_T/2/C0; D et=ETA_T*(1-pow((uc-0.65)/0.65,2)); if(et<0)et=0; if(uc<0.65&&et<0.12)et=0.12; Pt=mt*di*et; Teo=S.Tem[b]-di*et/cp; D he=uT(S.Tem[b])*(1+K_BURN*phe)+R*S.Tem[b]; dmem[b]-=mt*dt; dUem[b]-=mt*dt*he; dfem[b]-=mt*dt*S.fem[b]/S.mem[b]; }
     D qm=HA_MAN*pow(mt/0.7+0.01,0.8)*(S.Tem[b]-S.Tman[b]-273.15)*dt; dUem[b]-=qm; Qmn[b]+=qm;
     D wt=fmax(S.wt[b],30); S.wt[b]+=dt/J_T*(Pt*ETA_M/fmax(wt,300)-Pc/wt-K_BRG*S.wt[b]*sqrt(clampd(mu/0.0155,1,20))); if(S.wt[b]<0)S.wt[b]=0;
     S.mem[b]+=dmem[b]; S.Uem[b]+=dUem[b]; S.fem[b]+=dfem[b]; if(S.fem[b]<0)S.fem[b]=0; phe=clampd(S.fem[b]*AFS/fmax(S.mem[b]-S.fem[b],1e-9),0,1.5); S.Tem[b]=Tu(S.Uem[b]/S.mem[b]/(1+K_BURN*phe)); S.pem[b]=S.mem[b]*R*S.Tem[b]/V_EM;
     S.Tex_lp+=(S.Tem[b]-S.Tex_lp)*dt/0.8; S.Teo_lp+=(Teo-S.Teo_lp)*dt/0.8; }
   S.mim+=dmim; S.Uim+=dUim; S.Tim=Tu(S.Uim/S.mim); S.pim=S.mim*R*S.Tim/V_IM; S.ma_lp+=(mtot-S.ma_lp)*dt/0.1;
   /* коленвал */
   D Tst=(S.w<w0s)?S.stT*T0s*(1-S.w/w0s):0; if(Tst>0.72*T0s)Tst=0.72*T0s; D Text=cmd[4]+Tfan+T_HYD*clampd(n/100,0,1); D Taux=Tpump+Twp+Thp+Talt; D Tres=Tfr0+Taux; D acc;
   D Tdrv=Tgas+Tst-Jp*S.w*S.w; if(S.w<0.05&&fabs(Tdrv)<Tres){ acc=0; S.w=0; Tres=Tdrv; Text=0; } else acc=(Tdrv-Tres-Text)/(J_ROT+Jr);
   if(Tdrv<0&&S.w<=0){ acc=0; } D wn=S.w+acc*dt; if(wn<0)wn=0; acc=(wn-S.w)/dt; S.th+=0.5*(S.w+wn)*dt/DR; S.We+=Text*S.w*dt; S.Wf+=(Tfr0+Taux)*S.w*dt; S.w=wn; S.ast=acc;
   S.Tq=J_ROT*acc+Text; S.Tg=Tgas; S.Tf=Tfr0+Taux; S.Text=Text; if(Tst<=0)Tst=0; S.qinst=Tst;
   /* движение на опорах: силы на блок */
   D ang=S.th*DR; Fy+=U_ROT*S.w*S.w*cos(ang); Fz+=U_ROT*S.w*S.w*sin(ang); D Mx=-S.Tq-Y_CG*Fz; D FY=Fy,FZ=Fz,MX=Mx,MY=My,MZ=Mz;
   for(int q=0;q<4;q++){ D rx=(q<2?XF_M:XR_M)-X_CG, ry=(q<2?YF_M:YR_M)-Y_CG, rz=((q&1)?1:-1)*(q<2?ZF_M:ZR_M); D uy=S.dy+S.rz*rx-S.rx*rz, uz=S.dz+S.rx*ry-S.ry*rx, ux=S.ry*rz-S.rz*ry; D vy=S.vdy+S.vrz*rx-S.vrx*rz, vz=S.vdz+S.vrx*ry-S.vry*rx, vx=S.vry*rz-S.vrz*ry; D fy=-K_MY*uy-CMY*vy, fz=-K_MZ*uz-CMZ*vz, fx=-K_MZ*ux-CMZ*vx; FY+=fy;FZ+=fz; MX+=ry*fz-rz*fy; MY+=rz*fx-rx*fz; MZ+=rx*fy-ry*fx; }
   S.vdy+=FY/M_ENG*dt; S.vdz+=FZ/M_ENG*dt; S.vrx+=MX/I_X*dt; S.vry+=MY/I_YZ*dt; S.vrz+=MZ/I_YZ*dt; S.dy+=S.vdy*dt; S.dz+=S.vdz*dt; S.rx+=S.vrx*dt; S.ry+=S.vry*dt; S.rz+=S.vrz*dt;
   S.t+=dt; }
  /* ---- тепло, 1 мс ---- */
  S.mf_lp+=(mfS/dtm-S.mf_lp)*dtm/0.15; S.mb_lp-=S.mb_lp*dtm/0.3; S.wh_lp+=(S.whc/dtm-S.wh_lp)*dtm/0.3; S.whc=0; S.Qp+=QpS;
  if(cmd[8]<0.5){ D fl=pow(n/1900+1e-6,0.6); D of=clampd(S.poil/3.5e5,0.05,1.2); D Qc=QpS/dtm,Qo=0,Qb=0; for(int c=0;c<NC;c++){ D dc=UA_WC*(0.25+0.75*fl)*(S.Tw[c]-S.Tc),dO=UA_WO*of*(S.Tw[c]-S.Toil),db=UA_WB*(S.Tw[c]-S.Tblk); S.Tw[c]+=(qw[c]/dtm-dc-dO-db)*dtm/C_W; Qc+=dc;Qo+=dO;Qb+=db; }
   D Pfr=S.Tf*S.w; Qo+=0.62*Tfr0*S.w; Qb+=0.38*Tfr0*S.w; Qo+=Tpump*S.w*0.9; Qc+=Twp*S.w; (void)Pfr;
   D q1=UA_BC*(0.15+0.85*fl)*(S.Tblk-S.Tc),q2=UA_BO*(0.15+0.85*fl)*(S.Tblk-S.Toil),q3=UA_OC*clampd(S.Qoil/4e-3,0,1.1)*fl*(S.Toil-S.Tc); S.Tblk+=(Qb-q1-q2-UA_AMB*(S.Tblk-T_AMB))*dtm/C_BLK; S.Toil+=(Qo+q2-q3-25*(S.Toil-T_AMB))*dtm/(V_OIL*RHO_O*2050);
   D x=clampd((S.Tc-T_TH0)/(T_TH1-T_TH0),0,1); thlift+=(x-thlift)*dtm/TAU_TH; if(thlift<1e-9)thlift=0; D Qw_=Q_WP*n; S.Qrad=Qw_*thlift; D qr=S.Qrad*RC_C*(S.Tc-S.Tr2); S.Tc+=(Qc+q1+q3-qr)*dtm/(V_CE*RC_C); S.Tr2+=(qr-UA_RAD*(cmd[5]>0.5?0.1+0.9*pow(n/1900+1e-6,0.7):0.1)*(S.Tr2-T_AMB))*dtm/((V_CT-V_CE)*RC_C);
   for(int b=0;b<2;b++)S.Tman[b]+=(Qmn[b]/dtm-UA_MAN*(S.Tman[b]-T_AMB))*dtm/C_MAN; }
  if((k+1)%every==0){ D*o=out+nr*no; nr++; int q=0; D n1=S.w*30/PI;
   o[q++]=S.th;o[q++]=n1;o[q++]=S.poil*1e-6;o[q++]=S.Toil;o[q++]=S.Tc;o[q++]=S.prail*1e-6;o[q++]=S.pim*1e-3;o[q++]=S.wt[0]*30/PI;o[q++]=S.wt[1]*30/PI;o[q++]=S.Tex_lp-273.15;o[q++]=S.Teo_lp-273.15;o[q++]=inj_ok?S.q:0;o[q++]=S.qinst;o[q++]=thlift;o[q++]=S.Qoil*6e4;o[q++]=Q_WP*n1*6e4;o[q++]=S.Qrad*6e4;o[q++]=S.mf_lp;o[q++]=S.ma_lp;
   o[q++]=S.Tq;o[q++]=S.Tg;o[q++]=S.Tf;o[q++]=S.Text;o[q++]=S.rx;o[q++]=S.dy*1e3;o[q++]=S.dz*1e3;o[q++]=S.rz;o[q++]=S.ry;o[q++]=S.fill;o[q++]=S.Tblk;o[q++]=S.Tr2;o[q++]=0.5e-3*(S.pem[0]+S.pem[1]);o[q++]=S.Tim-273.15;o[q++]=S.wh_lp;o[q++]=S.phi_lp;o[q++]=S.ppump*1e-6;o[q++]=S.nset;o[q++]=S.mode;o[q++]=S.mb_lp;o[q++]=S.soi;
   o[q++]=S.Ef;o[q++]=S.Wi;o[q++]=S.Qw;o[q++]=S.Hex;o[q++]=S.Hin;o[q++]=S.Hbb;o[q++]=S.Wf;o[q++]=S.Qp;o[q++]=S.Eu;o[q++]=S.We;o[q++]=S.p[0]*1e-5;o[q++]=0; for(int c=0;c<NC;c++)o[q++]=S.Tw[c]; for(int c=0;c<NC;c++)o[q++]=S.pmxl[c]*1e-5; for(int c=0;c<NC;c++)o[q++]=S.idm[c]; }
 }
 return nr; }
'''


def build(wd):
    """Сборка ядра: параметры → #define, C → .so."""
    a = lambda n, t: "static const double %s[12]={%s};\n" % (n, ",".join("%.9g" % v for v in t))
    vv = dict(V)
    # вязкость по Вальтеру: SAE 15W-40, 105 мм²/с при 40 °C и 14,5 при 100 °C (справочник)
    f = lambda nu: math.log10(math.log10(nu + 0.7)); l1, l2 = math.log10(313.15), math.log10(373.15)
    vv["VB"] = (f(105.0) - f(14.5)) / (l2 - l1); vv["VA"] = f(105.0) + vv["VB"] * l1
    c1 = 2 * V["ZETA"] * math.sqrt(V["K_MY"] * V["M_ENG"] / 4); vv["CMY"] = c1; vv["CMZ"] = 2 * V["ZETA"] * math.sqrt(V["K_MZ"] * V["M_ENG"] / 4)
    al = math.radians(V["VDEG"] / 2); vv["cosb"], vv["sinb"] = math.cos(al), math.sin(al)
    h = "".join("#define %s (%.12g)\n" % kv for kv in vv.items())
    h += a("fire", FIRE) + a("spr", SPR) + a("xcyl", [(i - 2.5) * V["PITCH"] - s * V["STAG"] / 2 for s, i in CYL])
    c, so = os.path.join(wd, "kernel.c"), os.path.join(wd, "kernel_%d_%d.so" % (os.getpid(), build.n)); build.n += 1
    with open(c, "w") as fh:
        fh.write("#include <math.h>\n#include <string.h>\n" + h + C_SRC)
    subprocess.check_call(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", so, c, "-lm"])
    K = ctypes.CDLL(so); os.remove(so)
    dp = ctypes.POINTER(ctypes.c_double)
    K.init.argtypes = [ctypes.c_double]; K.setdth.argtypes = [ctypes.c_double]; K.setth.argtypes = [ctypes.c_double]
    K.run.argtypes = [ctypes.c_int, ctypes.c_int, dp, dp, ctypes.c_int]; K.preset.argtypes = [dp]; K.setcap.argtypes = [dp]
    return K


build.n = 0


class Sim:
    """Двигатель и органы управления; run() ведёт расчёт и копит записи."""

    def __init__(self, wd, T0=None):
        self.K = build(wd); self.K.init((V["T_AMB"] if T0 is None else T0) + 273.15); self.K.setth(0.0); self.K.setdth(0.2)
        self.c = dict(prelube=0, starter=0, ecu=0, target=0.0, load=0.0, fan=1, fuel=1, rate=450.0, freeze=0)
        self.t = 0.0; self.rec, self.tt, self.meta, self.phase = [], [], [], 0

    def preset(self, rpm, pim, nt, toil, tc, tw, prail, fill=1.0, th=0.0):
        self.K.preset((ctypes.c_double * 8)(rpm, pim, nt, toil, tc, tw, prail, fill)); self.K.setth(th)

    def run(self, ms, every=1, keep=True, **kw):
        self.c.update(kw); c = self.c
        cmd = (ctypes.c_double * 9)(c["prelube"], c["starter"], c["ecu"], c["target"], c["load"], c["fan"], c["fuel"], c["rate"], c["freeze"])
        n = ms // every; o = np.empty((n, NO)); self.K.run(ms, every, cmd, o.ctypes.data_as(ctypes.POINTER(ctypes.c_double)), NO)
        if keep:
            self.rec.append(o); self.tt.append(self.t + (np.arange(n) + 1) * every * 1e-3); self.meta.append(np.tile([c["prelube"], c["starter"], self.phase], (n, 1)))
        self.t += ms * 1e-3; self.last = o[-1]
        return o

    def g(self, name):
        return self.last[OUT.index(name)]

    def cycle(self):
        """Записать один установившийся цикл 0…720° через 1°."""
        a = np.zeros((720, 12, 6)); self.K.setcap(a.ctypes.data_as(ctypes.POINTER(ctypes.c_double)))
        rpm = max(self.g("rpm"), 60); o = self.run(int(math.ceil(2.2 * 120000.0 / rpm))); self.K.setcap(None)
        assert (a[:, 0, 0] > 0).all(), "двигатель остановился: %.0f об/мин, AFR-предел, наддув %.0f" % (self.g("rpm"), self.g("p_im"))
        return dict(p_bar=a[..., 0], T_K=a[..., 1], burn=a[..., 2], inj=a[..., 3], mdot_in=a[..., 4], mdot_ex=a[..., 5]), o


def col(o, name):
    return o[:, OUT.index(name)]


def rated(wd, rpm=1900.0, P=895e3, tq=None, sec=40, rep=False, out=None, dth=0.2):
    """Установившийся режим под нагрузкой (полная мощность SAE J1995 — вентилятор не на валу двигателя, радиатор обдувается)."""
    s = Sim(wd); w = rpm * math.pi / 30; tq = tq or P / w
    s.preset(rpm, 2.6e5, 70000, 92, 84, 190, 1.0e8, th=0.6); s.K.setdth(dth); s.run(3000, 100, ecu=1, target=rpm, load=tq * 0.5, fan=2)
    for f in np.linspace(0.55, 1.0, 10):
        s.run(2000, 100, load=tq * f)
    s.run(int(sec * 1000), 100, load=tq)
    cyc, _ = s.cycle(); o = s.run(4000, 1)
    d = lambda n: (o[-1, OUT.index(n)] - o[0, OUT.index(n)]) / (len(o) - 1) * 1e3
    m = lambda n: float(col(o, n).mean())
    r = dict(rpm=m("rpm"), P_kW=m("rpm") * math.pi / 30 * tq / 1e3, torque=tq, boost=m("p_im") - V["P_AMB"] / 1e3, p_em=m("p_em"), nt=m("nt0"), p_oil=m("p_oil"), T_oil=m("T_oil"), T_cool=m("T_cool"), T_exh=m("T_exh"), T_exh_out=m("T_exh_out"),
             fuel_mg=m("fuel_mg"), air=m("m_air"), pmax=float(cyc["p_bar"].max()), bb=m("m_bb"), T_im=m("T_im"), th=m("thermostat"), p_rail=m("p_rail"), Pfuel=d("E_fuel") / 1e3, Wi=d("W_ind") / 1e3, Qw=d("Q_wall") / 1e3, Hex=d("H_ex") / 1e3, Hin=d("H_in") / 1e3, Hbb=d("H_bb") / 1e3, Wf=d("W_fric") / 1e3, Eu=d("E_unb") / 1e3, Tw=float(np.mean(s.last[OUT.index("Tw0"):OUT.index("Tw0") + 12])))
    r["bsfc"] = r["Pfuel"] * 1e3 / V["HU"] * 3.6e6 / r["P_kW"]; r["AFR"] = r["air"] / (r["Pfuel"] * 1e3 / V["HU"]); r["close"] = (r["Pfuel"] + r["Hin"] - r["Wi"] - r["Qw"] - r["Hex"] - r["Hbb"] - r["Eu"]) / r["Pfuel"]
    if rep:
        print("  ".join("%s=%.4g" % kv for kv in r.items()))
    if out:
        save_cycle(out, cyc, r["rpm"])
    return r


def save(path, **k):
    np.savez_compressed(path + ".tmp.npz", **k); os.replace(path + ".tmp.npz", path)


def save_cycle(path, cyc, rpm):
    save(path, angle=np.arange(720), fire=np.array(FIRE), names=np.array(NAMES), rpm=rpm, **{k: v.astype(np.float32) for k, v in cyc.items()})


def compression(wd):
    """Проверка компрессии: топливо выключено, масло 50 °C, прокрутка стартерами."""
    s = Sim(wd, 50.0); s.preset(0, V["P_AMB"], 0, 50, 50, 50, 1e5); s.run(3500, 1, starter=1, ecu=0, fuel=0); o = s.rec[-1][-2000:]
    i = OUT.index("pmax0"); return dict(rpm=float(col(o, "rpm").mean()), rpm_min=float(col(o, "rpm").min()), rpm_max=float(col(o, "rpm").max()), p_MPa=float(o[-1, i:i + 12].mean() / 10 - 0.1))


def hot_idle(wd, target=0.0, sec=25, out=None, tc=82.0, toil=85.0):
    s = Sim(wd); s.preset(target or 650, 1.02e5, 12000, toil, tc, 95, 4e7); s.run(int(sec * 1000), 100, ecu=1, target=target, fan=1, freeze=1); o = s.run(4000)
    return dict(rpm=float(col(o, "rpm").mean()), sd=float(col(o, "rpm").std()), p_oil=float(col(o, "p_oil").mean()), boost=float(col(o, "p_im").mean() - V["P_AMB"] / 1e3), nt=float(col(o, "nt0").mean()), fuel_mg=float(col(o, "fuel_mg").mean()), T_exh=float(col(o, "T_exh").mean()), kgh=float(col(o, "m_fuel").mean() * 3600), pmax=float(o[-1, OUT.index("pmax0"):OUT.index("pmax0") + 12].mean()), roll=float(np.ptp(col(o, "roll"))))


def idle_limit(wd, hours=2.0):
    """До какой температуры ОЖ двигатель греется на 650 без нагрузки (после AISS)."""
    s = Sim(wd); s.preset(650, 1.02e5, 7000, 55, 51, 60, 3.2e7); s.K.setdth(0.5); o = s.run(int(hours * 3.6e6), 10000, ecu=1, target=650.0); c = col(o, "T_cool"); i = int(np.argmax(c >= V["T_TH0"])) if c.max() >= V["T_TH0"] else -1
    return dict(T_cool_end=float(c[-1]), T_oil_end=float(col(o, "T_oil")[-1]), min_to_thermostat=i / 6.0 if i > 0 else -1.0, rate_K_per_h=float((c[-1] - c[-61]) * 6))


def scenario(wd):
    """Этапы 1–5: заправка (t < 0, только объёмы), предпусковая смазка, пуск, прогрев, разгон."""
    s = Sim(wd); ev = []; E_ = lambda name, t=None, **k: (ev.append(dict(t=round(s.t if t is None else t, 3), event=name, **{a: (round(b, 3) if isinstance(b, float) else b) for a, b in k.items()})), print("%9.3f  %s  %s" % (ev[-1]["t"], name, k)))[0]
    # --- 1: заправка, насосы раздачи (ОЦЕНКА подачи), л/мин
    fill = dict(oil=(134.0, 40.0), cool=(283.0, 60.0), fuel=(1308.0, 200.0)); Tf = {k: a / b * 60 for k, (a, b) in fill.items()}; T1 = max(Tf.values()) + 5
    tf = np.arange(-T1, 0.0, 1.0); lev = {k: np.minimum((tf + T1) / Tf[k], 1.0) * fill[k][0] for k in fill}
    for k, nm in (("oil", "масло 134 л залито"), ("cool", "ОЖ 283 л залита"), ("fuel", "топливо 1308 л залито")):
        E_(nm, t=-T1 + Tf[k])
    # --- 2: включение, предпусковая смазка
    s.phase = 2; E_("пусковой включатель ВКЛ."); s.run(1000); s.c["prelube"] = 1; E_("насос предпусковой смазки включён")
    f = p = None
    while p is None and s.t < 90:
        s.run(10)
        if f is None and s.g("fill") >= 1: f = s.t; E_("каналы, фильтры и охладитель заполнены", p_oil=float(s.g("p_oil")))
        if s.g("p_oil") * 1e6 >= V["P_PRE_OK"]: p = s.t; E_("реле давления предпусковой смазки разомкнулось", p_oil=float(s.g("p_oil")))
    s.run(int(V["T_PRE_HOLD"] * 1000)); E_("предпусковая смазка закончена, пуск разрешён", p_oil=float(s.g("p_oil"))); s.run(500)
    # --- 3: пуск
    s.phase = 3; s.c.update(prelube=0, starter=1, ecu=1); t0 = s.t; E_("стартеры включены"); done = set(); n_ign = 0; inj = False; idp = np.zeros(12); ii = OUT.index("id0"); st_off = None; t945 = pk = None; poil = None; crank = []
    while s.t < t0 + 45:
        o = s.run(1); n = s.g("rpm"); idv = s.last[ii:ii + 12]
        if st_off is None and not n_ign: crank.append(n)
        if not inj and s.g("fuel_mg") > 0: inj = True; E_("рампа выше порога, впрыск разрешён", p_rail=float(s.g("p_rail")), rpm=float(n), turn=float(s.g("theta_deg")))
        for c in np.nonzero(idv != idp)[0]:
            if idv[c] > 0 and len(done) < 12 and c not in done:
                done.add(int(c)); n_ign += 1
                E_("первая вспышка" if n_ign == 1 else "вспышка №%d" % n_ign, cyl=NAMES[c], rpm=float(n), delay_ms=float(idv[c]), turn=float(s.g("theta_deg")))
            elif idv[c] < 0 and s.t < t0 + 5: E_("пропуск вспышки", cyl=NAMES[c], rpm=float(n))
        idp = idv.copy()
        if st_off is None and n >= V["N_RUN"]: st_off = s.t; s.c["starter"] = 0; E_("500 об/мин: стартеры отпущены, двигатель работает сам", after=st_off - t0)
        if poil is None and s.t > t0 + 2: poil = s.t; E_("прокрутка, масло от шестерённого насоса", rpm=float(n), p_oil=float(s.g("p_oil")), oil_lpm=float(s.g("Q_oil")))
        if t945 is None and st_off and n >= V["N_AISS"] - 50: t945 = s.t; E_("повышенные холостые (AISS), вход в 945 ± 50", after=s.t - t0)
        if st_off is None and s.t > t0 + 20: E_("НЕ ЗАПУСТИЛСЯ за 20 с"); break
    a3 = np.vstack(s.rec); E_("конец этапа пуска", rpm=float(s.g("rpm")), p_oil=float(s.g("p_oil")), rpm_max=float(col(a3, "rpm").max()), crank_max=float(max(crank)))
    # --- 4: прогрев; весь расчёт поцикловый, крупнее только запись и шаг
    s.phase = 4; s.K.setdth(0.5); win = []; aiss = th = o80 = None
    def slow(ms):
        s.K.setdth(0.2); a = s.t; o = s.run(ms); win.append((round(a, 3), round(s.t, 3))); s.K.setdth(0.5); return a, o

    def when(a, o, name, lim):
        k = int(np.argmax(col(o, name) > lim)); assert col(o, name)[k] > lim, name; return a + (k + 1) * 1e-3, {n: float(col(o, n)[k]) for n in ("rpm", "T_cool", "T_oil", "p_oil")}
    while s.t < 9000:
        s.run(100, 100)
        if aiss is None and s.g("T_cool") > V["T_AISS"] - 0.04: aiss, v = when(*slow(12000), "T_cool", V["T_AISS"]); E_("ОЖ 50 °C: AISS снимает повышенные холостые, 945 → 650", t=aiss, **v)
        if th is None and s.g("T_cool") > V["T_TH0"] - 0.01: th, v = when(*slow(12000), "thermostat", 0.0); E_("термостат начал открываться", t=th, **v)
        if o80 is None and s.g("T_oil") >= 80: o80 = s.t; E_("масло 80 °C (рабочий диапазон 80–110)", T_cool=float(s.g("T_cool")), thermostat=float(s.g("thermostat")))
        if th and o80 and s.t > max(th, o80) + 120: break
    E_("двигатель прогрет", T_cool=float(s.g("T_cool")), T_oil=float(s.g("T_oil")), thermostat=float(s.g("thermostat"))); slow(10000)
    E_("низкие холостые прогретого двигателя", rpm=float(s.g("rpm")), p_oil=float(s.g("p_oil")))
    # --- 5: разгон
    s.phase = 5; s.K.setdth(0.2); cyc, _ = s.cycle(); save_cycle(wd + "/cycle_idle.npz", cyc, s.g("rpm")); s.run(2000); t5 = s.t; E_("педаль до упора: разгон 650 → 2250"); s.c.update(target=2250.0, rate=450.0); hi = None
    while s.t < t5 + 16:
        s.run(1)
        if hi is None and s.g("rpm") >= 2200: hi = s.t; E_("высокие холостые, вход в 2250 ± 50", after=hi - t5, boost=float(s.g("p_im")) - V["P_AMB"] / 1e3)
    E_("выдержка 2250", rpm=float(s.g("rpm")), p_oil=float(s.g("p_oil")), boost=float(s.g("p_im")) - V["P_AMB"] / 1e3, n_turbo=float(s.g("nt0")), T_exh=float(s.g("T_exh")))
    cyc, _ = s.cycle(); save_cycle(wd + "/cycle_hi.npz", cyc, s.g("rpm")); E_("педаль отпущена"); s.c.update(target=0.0, rate=450.0); t6 = s.t; lo = None
    while s.t < t6 + 14:
        s.run(1)
        if lo is None and abs(s.g("rpm") - 650) <= 25: lo = s.t; E_("снова 650 ± 25", after=lo - t6)
    E_("конец сценария", rpm=float(s.g("rpm")), p_oil=float(s.g("p_oil")))
    # --- запись
    A = np.vstack(s.rec); t = np.concatenate(s.tt); M = np.vstack(s.meta); q = lambda n: col(A, n); n1 = len(tf); z = lambda x, v0=0.0: np.concatenate([np.full(n1, v0), x])
    st = (M[:, 1] > 0.5) & (q("starter_Nm") > 1); rho = V["RHO_F"]
    d = dict(t=np.concatenate([tf, t]), phase=np.concatenate([np.ones(n1), M[:, 2]]).astype(np.int8), theta_deg=z(q("theta_deg")), rpm=z(q("rpm")), p_oil_MPa=z(q("p_oil")), T_oil=z(q("T_oil"), 20.0), T_cool=z(q("T_cool"), 20.0), T_block=z(q("T_blk"), 20.0), T_rad=z(q("T_rad"), 20.0),
             p_rail_MPa=z(q("p_rail"), 0.1), boost_kPa=z(q("p_im") - V["P_AMB"] / 1e3), p_exh_kPa=z(q("p_em") - V["P_AMB"] / 1e3), T_im=z(q("T_im"), 20.0), n_turbo_rpm=np.vstack([np.zeros((n1, 2)), np.c_[q("nt0"), q("nt1")]]), T_exh=z(q("T_exh"), 20.0), T_exh_out=z(q("T_exh_out"), 20.0), fuel_mg=z(q("fuel_mg")),
             starter=z(M[:, 1]).astype(np.int8), starter_Nm=z(q("starter_Nm") * st), prelube=z(M[:, 0]).astype(np.int8), thermostat=z(q("thermostat")), oil_lpm=z(q("Q_oil")), oil_kgs=z(q("Q_oil") * V["RHO_O"] / 6e4), cool_lpm=z(q("Q_cool")), cool_rad_lpm=z(q("Q_rad")), cool_kgs=z(q("Q_cool") * 1060 / 6e4),
             fuel_kgs=z(q("m_fuel")), fuel_lpm=z(q("m_fuel") / rho * 6e4), air_kgs=z(q("m_air")), air_lpm=z(q("m_air") / 1.204 * 6e4), torque_Nm=z(q("torque")), torque_gas_Nm=z(q("torque_gas")), torque_fric_Nm=z(q("T_fric")), torque_ext_Nm=z(q("T_ext")), roll=z(q("roll")), pitch=z(q("pitch")), yaw=z(q("yaw")), dy_mm=z(q("dy")), dz_mm=z(q("dz")),
             oil_fill=z(q("fill")), smoke_white_kgs=z(q("white")), phi=z(q("phi")), blowby_kgs=z(q("m_bb")), n_set=z(q("n_set")), T_cyl=np.vstack([np.full((n1, 12), 20.0), A[:, OUT.index("Tw0"):OUT.index("Tw0") + 12]]), pmax_bar=np.vstack([np.zeros((n1, 12)), A[:, OUT.index("pmax0"):OUT.index("pmax0") + 12]]),
             fill_oil_L=np.concatenate([lev["oil"], np.full(len(t), 134.0)]), fill_cool_L=np.concatenate([lev["cool"], np.full(len(t), 283.0)]), fill_fuel_L=np.concatenate([lev["fuel"], 1308.0 - q("E_fuel") / V["HU"] / rho * 1e3]), sump_oil_L=np.concatenate([lev["oil"], 134.0 - q("fill") * V["V_GAL"] * 1e3]))
    d = {k: (v if k in ("t", "theta_deg", "phase", "starter", "prelube") else v.astype(np.float32)) for k, v in d.items()}
    save(wd + "/run.npz", names=np.array(NAMES), fire=np.array(FIRE), cg_m=np.array([V["X_CG"], V["Y_CG"], 0.0]), windows_1ms=np.array(win), **d)
    json.dump(dict(t0="t = 0 — пусковой включатель ВКЛ.; t < 0 — заправка", phases={"1": "заправка", "2": "предпусковая смазка", "3": "пуск", "4": "прогрев", "5": "разгон"}, windows_1ms=win, events=ev), open(wd + "/events.json", "w"), ensure_ascii=False, indent=1)
    en = {n: float(A[-1, OUT.index(n)]) / 1e6 for n in OUT[OUT.index("E_fuel"):OUT.index("W_ext") + 1]}; en["W_start"] = float((q("starter_Nm") * st * q("rpm") * math.pi / 30 * np.gradient(t)).sum() / 1e6); en["crank"] = (en["W_ind"] + en["W_start"] - en["W_fric"] - en["W_ext"]) / en["W_ind"]; en["close"] = (en["E_fuel"] + en["H_in"] - en["W_ind"] - en["Q_wall"] - en["H_ex"] - en["H_bb"] - en["E_unb"]) / en["E_fuel"]
    print("энергия за сценарий, МДж:", {k: round(v, 3) for k, v in en.items()}); return d, ev, en


if __name__ == "__main__":
    wd = sys.argv[1] if len(sys.argv) > 1 else "/tmp/engine_sim"; what = sys.argv[2] if len(sys.argv) > 2 else "all"; os.makedirs(wd, exist_ok=True); res = {}
    if what in ("quick", "all"):
        res["compression"] = compression(wd); res["rated"] = rated(wd, out=wd + "/cycle_rated.npz"); res["rated_eq"] = rated(wd, sec=300, dth=0.5); res["rated_01"] = rated(wd, dth=0.1); res["tmax"] = rated(wd, 1350, tq=5076.0, sec=25); res["idle"] = hot_idle(wd); res["high"] = hot_idle(wd, 2250.0); res["idle650"] = idle_limit(wd)
        for k, r in res.items():
            print(k, {a: float("%.4g" % b) for a, b in r.items()})
    if what in ("scenario", "all"):
        res["energy"] = scenario(wd)[2]
    json.dump(res, open(wd + "/check_%s.json" % what, "w"), ensure_ascii=False, indent=1)
