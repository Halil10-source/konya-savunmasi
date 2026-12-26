// Tramvayın yan camı: yılların isi, yağmur akıntısı, içeriden bulaşmış kan; içeriden vuruldukça yıldız yıldız çatlar.
// Köşe rengi: r pencere sırası / 16, g çatlak miktarı. Düğüm, pencerenin önündeki yerde durur; cam oranın ışığını alır.
shader_type canvas_item;

global uniform vec4 map_rect;
global uniform vec4 iso_params;
#include "res://shaders/maplight.gdshaderinc"

uniform sampler2D noise_tex : repeat_enable, filter_linear;

varying flat vec2 v_id;
varying flat vec3 v_lit;

void vertex() {
	v_id = COLOR.rg;
	vec3 tint; vec3 dir; float dk; vec3 hz; vec3 fxc; vec3 fxd;
	vec2 foot = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xy;
	map_light(foot, iso_params.x, iso_params.y, tint, dir, dk, hz);
	fx_dir(foot, iso_params.x, iso_params.y, fxc, fxd);
	v_lit = tint + fxc * 0.8 + vec3(0.02, 0.026, 0.04);
}

float star(vec2 p, float id, float grow) {
	float r = length(p);
	float n = 13.0 + floor(wx_hash(vec2(id, 3.0)) * 5.0);
	float a = (atan(p.y, p.x) / 6.28318 + 0.5) * n + sin(r * 13.0 + id) * 0.05;
	float c = floor(a);
	float h = wx_hash(vec2(c, id));
	float d = abs(fract(a) - 0.5 - (h - 0.5) * 0.7 - (step(0.16, r) - 0.5) * (h - 0.4) * 0.35) / n * 6.28318 * r;
	float reach = grow * (0.28 + 0.75 * wx_hash(vec2(c + 7.0, id)));
	float px = fwidth(p.x) * 0.75;
	float ray = (1.0 - smoothstep(px * 0.3, px * 1.1, d)) * (1.0 - smoothstep(reach * 0.35, reach, r)) * (0.45 + 0.55 * h);
	float t = fract(a) - 0.5;
	float r1 = 0.085 + 0.03 * h + t * 0.03; float r2 = 0.19 + 0.05 * wx_hash(vec2(c + 3.0, id)) - t * 0.05;      // ışınlar arasındaki kırık kirişler
	float ring = max((1.0 - smoothstep(px * 0.3, px * 1.1, abs(r - r1))) * step(r1, reach) * step(0.25, h), (1.0 - smoothstep(px * 0.3, px * 1.1, abs(r - r2))) * step(r2, reach) * step(0.5, h) * 0.7);
	float hit = (1.0 - smoothstep(0.015, 0.06, r + (h - 0.5) * 0.02)) * step(0.02, grow);
	return max(max(ray, ring * 0.75), hit * 0.8);
}

void fragment() {
	float id = floor(v_id.x * 16.0 + 0.5);
	vec2 q = UV * vec2(0.055, 0.060) + vec2(id * 0.37, id * 0.19);
	float big = texture(noise_tex, q).r;
	float fine = texture(noise_tex, q * 4.3 + 0.3).r;
	float run = texture(noise_tex, vec2(UV.x * 0.21 + id * 0.41, UV.y * 0.02)).r;
	vec2 e = min(UV, 1.0 - UV);
	float edge = 1.0 - smoothstep(0.0, 0.22, min(e.x, e.y * 0.9) + (fine - 0.5) * 0.12);
	float low = smoothstep(0.45, 1.0, UV.y);
	float dirt = clamp(0.32 + (big - 0.42) * 1.7 + (run - 0.45) * 1.1 + (fine - 0.5) * 0.35 + edge * 0.42 + low * 0.20, 0.14, 0.90);
	vec3 c = vec3(0.275, 0.250, 0.200) * (0.55 + 0.9 * fine);
	// gökten vuran sönük yansıma
	float sky = smoothstep(0.30, 0.0, abs(UV.x * 0.8 + UV.y * 0.5 - 0.35 - wx_hash(vec2(id, 1.0)) * 0.5)) * (1.0 - low);
	c += vec3(0.10, 0.125, 0.16) * sky * 0.7;
	dirt = max(dirt, sky * 0.34);
	// içeriden sürülmüş kan: avuç izi gibi aşağı çekilmiş
	vec2 bp = UV - vec2(0.25 + 0.5 * wx_hash(vec2(id, 5.0)), 0.45);
	float bl = smoothstep(0.52, 0.70, texture(noise_tex, vec2(UV.x * 0.33 + id * 0.7, UV.y * 0.07 + 0.5)).r + 0.22 - length(bp * vec2(1.6, 0.9)) * 0.55) * step(0.30, wx_hash(vec2(id, 9.0)));
	c = mix(c, vec3(0.150, 0.020, 0.014) * (0.7 + 0.5 * fine), bl * 0.85);
	dirt = max(dirt, bl * 0.72);
	if (v_id.y > 0.01) {
		vec2 s = vec2(1.0, 1.1);
		float cr = star((UV - vec2(0.30 + 0.40 * wx_hash(vec2(id, 11.0)), 0.34 + 0.2 * wx_hash(vec2(id, 12.0)))) * s, id, v_id.y);
		if (v_id.y > 0.45) { cr = max(cr, star((UV - vec2(0.25 + 0.5 * wx_hash(vec2(id, 13.0)), 0.62)) * s, id + 20.0, (v_id.y - 0.45) * 1.5)); }
		c = mix(c, vec3(0.50, 0.55, 0.58), cr * 0.9);
		dirt = max(dirt, cr * 0.85);
	}
	vec2 aa = clamp(e / max(fwidth(UV), vec2(0.0001)) + 0.2, 0.0, 1.0);
	COLOR = vec4(c * v_lit, dirt * aa.x * aa.y);
}
