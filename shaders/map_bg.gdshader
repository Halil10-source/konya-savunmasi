// Haritanın gündüz ve gece render'ları arasında geçiş.
shader_type canvas_item;
global uniform sampler2D map_night;
global uniform float night_amount;
#include "res://shaders/weather.gdshaderinc"

void fragment() {
	vec4 d = texture(TEXTURE, UV);
	vec4 n = texture(map_night, UV);
	// ay ışığı: gece render'ı oyunda okunur olsun diye kaldırılır (gölgeler mavi-gri, ışıklar korunur)
	vec3 lifted = n.rgb * 1.55 + vec3(0.075, 0.09, 0.13) * (1.0 - n.rgb);
	n.rgb = mix(n.rgb, lifted, 0.9);
	n.rgb = wx_night(n.rgb, d.rgb);
	COLOR = mix(d, n, night_amount);
	COLOR.rgb = wx_ground(COLOR.rgb, UV, TIME);
}
