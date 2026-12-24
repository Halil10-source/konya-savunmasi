// Haritanın gündüz ve gece render'ları arasında geçiş.
shader_type canvas_item;
global uniform sampler2D map_night;
global uniform float night_amount;
global uniform vec4 map_rect;
#include "res://shaders/weather.gdshaderinc"
#include "res://shaders/fxlight.gdshaderinc"

void fragment() {
	vec4 d = texture(TEXTURE, UV);
	vec4 n = texture(map_night, UV);
	n.rgb = wx_night(n.rgb, d.rgb);
	// patlamalar sokağı gerçekten aydınlatır: gündüz rengi × ışık
	n.rgb += (d.rgb * 1.15 + 0.03) * fx_light_map(map_rect.xy + UV * map_rect.zw);
	COLOR = mix(d, n, night_amount);
	COLOR.rgb = wx_ground(COLOR.rgb, UV, TIME);
}
