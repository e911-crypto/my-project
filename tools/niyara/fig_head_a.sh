#!/bin/bash
# fig_head.sh <голова.blend (имя в reom/)> <имя фигуры> : форма тела Freya → телосложение → пропорции → ноги вместе → плечи → пупок → руки → бельё (образец 3) → тон шеи/тела → кадры
S=/tmp/claude-0/s/704453742176/scratchpad; cd $S; export PYTHONPATH=bpy_site:mp_site; H=$1; N=$2
MORPHS_='{"Chest_Breast Size": 0.30, "Waist_GluteSize": 0.65, "Body_ReomFat": 0.34, "Chest_Nipple_Protrusion": 0.5, "Legs_ThighSize": 0.25, "Legs_CalvesSize": 0.30, "Arms_BicepSize": 0.25, "Arms_TricepSize": 0.30, "Arms_ForearmGirth": 0.25}'
SRCNPZ=$S/reom/src_freya.npz GK=1.0 python3 work/body_from.py -- $S/reom/$H.blend $S/reom/${N}_f.blend 2>&1 | grep "перенос формы\|rror\|Trace" -A3
MORPHS="$MORPHS_" python3 work/body_morph.py -- $S/reom/${N}_f.blend $S/reom/${N}m.blend 2>&1 | grep "rror\|Trace" -A3
HIPJ=0.545 ANKLE=0.064 KNEE=0.282 python3 work/canon4.py -- $S/reom/${N}m.blend $S/reom/${N}k.blend 2>&1 | grep "ЗАМЕРЫ\|rror\|Trace" -A4
python3 work/legs_together.py -- $S/reom/${N}k.blend $S/reom/${N}l.blend 2>&1 | grep "rror\|Trace" -A3
python3 work/shoulders_relax.py -- $S/reom/${N}l.blend $S/reom/${N}s.blend 32 10 2>&1 | grep "плечи\|rror\|Trace" -A3
python3 work/navel.py -- $S/reom/${N}s.blend $S/reom/${N}n.blend 2>&1 | grep "пупок:\|rror\|Trace" -A3
echo FIGA_DONE
