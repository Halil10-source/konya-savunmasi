// Haritanın arkasındaki boşluk (harita ekranı kaplamadığında görünür): koyu, yavaş kayan sis.
shader_type canvas_item;
uniform float night = 1.0;
uniform vec4 day_top : source_color = vec4(0.42, 0.47, 0.52, 1.0);
uniform vec4 day_bot : source_color = vec4(0.18, 0.2, 0.22, 1.0);
uniform vec4 night_top : source_color = vec4(0.03, 0.04, 0.06, 1.0);
uniform vec4 night_bot : source_color = vec4(0.01, 0.012, 0.02, 1.0);
#include "res://shaders/tile.gdshaderinc"

void fragment() {
	vec2 uv = UV;
	vec3 c = mix(mix(day_top.rgb, night_top.rgb, night), mix(day_bot.rgb, night_bot.rgb, night), uv.y);
	float f = tl_fbm3(uv * vec2(3.0, 5.0) + vec2(TIME * 0.012, TIME * 0.004));
	float f2 = tl_fbm3(uv * vec2(6.0, 9.0) - vec2(TIME * 0.02, 0.0));
	vec3 fogc = mix(vec3(0.55, 0.58, 0.6), vec3(0.14, 0.17, 0.22), night);
	COLOR = vec4(mix(c, fogc, (f * 0.55 + f2 * 0.25) * (0.35 + 0.4 * uv.y)), 1.0);
}
