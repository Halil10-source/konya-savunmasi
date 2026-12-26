// Havada savrulan taş, toprak, ahşap kıymığı: sabit mavi gece rengi değil, geçtiği yerin ışığını alır (maplight).
// Işık köşe aşamasında bir kez okunur; tane küçüktür, piksel başına hesap yoktur.
shader_type canvas_item;

global uniform vec4 map_rect;
global uniform vec4 iso_params;
global uniform float night_amount;
#include "res://shaders/maplight.gdshaderinc"

varying flat vec3 v_lit;

void vertex() {
	v_lit = vec3(1.0);
	if (night_amount > 0.001) {
		vec3 sn = vec3(0.0);
		vec2 p = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xy;
		vec3 l = ml_ratio(p, sn);
		vec3 fxc; vec3 fxd;
		fx_dir(p, iso_params.x, iso_params.y, fxc, fxd);
		// tepedeki tane yerdekinden az karanlıkta kalmaz: en az loş bir gece ışığı
		v_lit = mix(vec3(1.0), max(l * 1.05, vec3(0.15, 0.155, 0.17)) + fxc * 0.8, night_amount);
	}
}

void fragment() {
	vec4 c = COLOR;      // Godot 4: doku rengi × tanenin rengi
	COLOR = vec4(c.rgb * v_lit, c.a);
}
