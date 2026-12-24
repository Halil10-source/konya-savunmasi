// Ekran üstü: kenarlarda sis ve kararma (vinyet), gece yer sisi süzülür.
shader_type canvas_item;
uniform float night = 1.0;
uniform float strength = 1.0;
uniform float thick = 0.0;     // sisli gece: her yeri saran, süzülen yoğun sis
uniform float bank = 0.0;      // caddenin uzak ucuna çökmüş sis duvarı: içinden gelen son anda seçilir
#include "res://shaders/tile.gdshaderinc"

void fragment() {
	vec2 uv = UV;
	vec2 c = uv - vec2(0.5, 0.48);
	float vig = smoothstep(0.42, 0.92, length(c * vec2(1.0, 1.2)));
	float f = tl_fbm3(uv * vec2(4.0, 6.0) + vec2(TIME * 0.025, sin(TIME * 0.05) * 0.2));
	float edge = clamp(vig + smoothstep(0.8, 1.0, uv.y) * 0.35, 0.0, 1.0);
	vec3 col = mix(vec3(0.6, 0.62, 0.64), vec3(0.12, 0.14, 0.19), night);
	// kenarda yoğun, gece her yerde hafif yer sisi
	float a = (edge * (0.26 + 0.38 * f) + night * 0.06 * f) * strength;
	col *= 1.0 - vig * 0.3 * night;
	if (thick > 0.001) {
		float f2 = tl_fbm3(uv * vec2(2.2, 3.5) + vec2(TIME * 0.04, TIME * 0.011));
		float f3 = tl_fbm3(uv * vec2(7.0, 11.0) - vec2(TIME * 0.06, 0.0));
		a += thick * (0.3 + 0.38 * f2 + 0.12 * f3) * (0.75 + 0.25 * uv.y);
		col = mix(col, mix(vec3(0.62, 0.64, 0.66), vec3(0.17, 0.19, 0.23), night), clamp(thick, 0.0, 1.0) * (1.0 - vig * 0.5));
		if (bank > 0.001) {
			float w = smoothstep(0.50, 0.97, uv.x + (f2 - 0.5) * 0.34 + (f3 - 0.5) * 0.12 + (uv.y - 0.5) * 0.10);
			a += bank * w * (0.62 + 0.38 * f3) * (1.0 - a);
			col = mix(col, mix(vec3(0.66, 0.68, 0.70), vec3(0.225, 0.245, 0.285), night) * (0.82 + 0.36 * f3), w * bank);
		}
	}
	COLOR = vec4(col, clamp(a, 0.0, 0.85 + thick * 0.05));
}
