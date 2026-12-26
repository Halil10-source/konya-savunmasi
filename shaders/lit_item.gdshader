// Yola saçılan eşya (kamyonun yükü): sabit bir gece rengi değil, durduğu yerin ışığını alır (maplight).
// inst: x yerden yükseklik (px), y kömürleşme, z değme gölgesinin boyu (hücre payı).
shader_type canvas_item;

global uniform vec4 map_rect;
global uniform vec4 iso_params;
global uniform float night_amount;
#include "res://shaders/maplight.gdshaderinc"

uniform vec2 cells = vec2(8.0, 9.0);
instance uniform vec4 inst = vec4(0.0);

varying flat vec3 v_lit;
varying flat vec3 v_dir;

void vertex() {
	float ce = iso_params.x; float se = iso_params.y;
	vec2 fp = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xy + vec2(0.0, inst.x);
	v_lit = vec3(1.0); v_dir = vec3(0.0);
	if (night_amount > 0.001) {
		vec3 tint; vec3 dir; float dk; vec3 hz; vec3 fxc; vec3 fxd;
		map_light(fp, ce, se, tint, dir, dk, hz);
		fx_dir(fp, ce, se, fxc, fxd);
		v_lit = tint * 0.95 + fxc * 0.9 + vec3(0.020, 0.026, 0.040);
		v_dir = dir * dk;
	}
}

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	vec2 q = fract(UV * cells) - 0.5;
	float g = dot(c.rgb, vec3(0.3, 0.59, 0.11));
	// alacakaranlıkta göz rengi seçemez: ışık azaldıkça renk solar
	float ll = clamp(dot(v_lit, vec3(0.3, 0.59, 0.11)), 0.0, 1.0);
	vec3 a = mix(mix(vec3(g), c.rgb, 0.42 + 0.45 * ll), c.rgb, 1.0 - night_amount);
	a *= mix(1.0, 0.28, inst.y);
	vec3 n = a * v_lit * (1.0 + 1.1 * dot(q, vec2(v_dir.x, -v_dir.y)));
	c.rgb = mix(a, n, night_amount);
	// yere değen eşyanın altındaki karanlık
	float sh = 0.0;
	if (inst.z > 0.0) { sh = 0.62 * smoothstep(1.15, 0.45, length((q - vec2(0.0, inst.z * 0.22)) * vec2(1.0, 1.5)) / inst.z) * clamp(1.0 - inst.x / 40.0, 0.0, 1.0); }
	float al = c.a + sh * (1.0 - c.a);
	COLOR = vec4(c.rgb * c.a / max(al, 0.001), al);
}
