shader_type spatial;
// Кожа лица по фото: внутри маски кожи (tools/heads/skin_mask.py) — фото, за её пределами (пряди, фон, рука на снимке) —
// ровный тон кожи. Текстура — без потерь, с повышением резкости (нерезкая маска) и чётким выбором мип-уровня.
// Кожа матовая (без бликов); микрорельеф пор — едва заметный. Форма губ исправляется в генераторе голов (heads2.py).
render_mode diffuse_burley, specular_schlick_ggx, sss_mode_skin;

#include "res://shaders/face_skin.gdshaderinc"
