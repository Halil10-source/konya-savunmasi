// Kopan parçalar (assets/gibs): normal haritasıyla ve haritanın ışığıyla aydınlanır, derinlik testinden geçer.
shader_type canvas_item;

global uniform sampler2D map_depth;
global uniform sampler2D map_ground;
global uniform sampler2D map_day;
global uniform sampler2D map_night;
global uniform vec4 map_rect;
global uniform vec4 iso_params;
global uniform float night_amount;
#include "res://shaders/maplight.gdshaderinc"

uniform sampler2D nrm_tex : filter_linear, repeat_disable;
instance uniform vec4 inst = vec4(0.0);       // yerden yükseklik (px), zemin z, tazelik, -
instance uniform vec4 dk = vec4(0.577, 0.577, 0.577, 0.99);   // sahibinin giysisi: kumaş rengi ve eşiği
instance uniform vec4 dy = vec4(0.0);         // boyası, en koyu parlaklık (0: boya yok)

varying vec2 cpos;
varying flat vec2 fp;
varying flat vec3 v_tint;
varying flat vec3 v_dir;
varying flat float v_dk;
varying flat vec3 v_fx;
varying flat vec3 v_fxd;

void vertex() {
	cpos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	float ce = iso_params.x; float se = iso_params.y;
	fp = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xy + vec2(0.0, inst.x * ce);
	v_tint = vec3(1.0); v_dir = normalize(vec3(-0.35, 0.6, 0.7)); v_dk = 0.35; v_fx = vec3(0.0); v_fxd = vec3(0.0, 0.0, 1.0);
	if (night_amount > 0.001) {
		vec3 hz;
		map_light(fp, ce, se, v_tint, v_dir, v_dk, hz);
		fx_dir(fp, ce, se, v_fx, v_fxd);
	}
}

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	if (c.a < 0.03) { discard; }
	if (dy.w > 0.0) {
		float lm = dot(c.rgb, vec3(0.3, 0.59, 0.11));
		c.rgb = mix(c.rgb, dy.rgb * lm, smoothstep(dk.w, dk.w + (1.0 - dk.w) * 0.75, dot(c.rgb, dk.rgb) / max(length(c.rgb), 0.001)) * smoothstep(dy.w, dy.w * 1.7, lm));
	}
	float ce = iso_params.x; float se = iso_params.y;
	ivec2 sz = textureSize(map_depth, 0);
	vec4 d = texelFetch(map_depth, clamp(ivec2((cpos - map_rect.xy) / map_rect.zw * vec2(sz)), ivec2(0), sz - ivec2(1)), 0);
	float scene = (floor(d.r * 255.0 + 0.5) * 256.0 + floor(d.g * 255.0 + 0.5)) / 65535.0 * iso_params.w + iso_params.z;
	float mine = -(ce * fp.y / se + inst.y / se) - (inst.x + 4.0) * se;
	if (scene < mine - 16.0) { discard; }
	vec3 n;
	n.xy = texture(nrm_tex, UV).rg * 2.0 - 1.0;
	n.z = sqrt(max(0.05, 1.0 - dot(n.xy, n.xy)));
	float amb = mix(0.78, 0.42, v_dk); float key = mix(0.55, 1.35, v_dk);
	float lv = dot(v_tint, vec3(0.3, 0.59, 0.11));
	vec3 t = v_tint * (max(lv, 0.24) / max(lv, 0.02));
	vec3 lit = c.rgb * (t * (amb + key * max(dot(n, v_dir), 0.0)) + vec3(0.10, 0.135, 0.20) * max(n.y * 0.7, 0.0));
	lit += t * pow(max(dot(n, normalize(v_dir + vec3(0.0, 0.0, 1.0))), 0.0), 22.0) * 0.4 * inst.z * step(c.g * 2.2, c.r);
	lit += c.rgb * v_fx * (0.35 + 1.6 * max(dot(n, v_fxd), 0.0));
	// projektör altında kemik ve gömlek bembeyaz patlamasın: yumuşak tavan
	float ml = max(lit.r, max(lit.g, lit.b));
	if (ml > 0.5) { lit *= (0.5 + 0.3 * (1.0 - exp(-(ml - 0.5) / 0.4))) / ml; }
	COLOR = vec4(mix(c.rgb, lit, night_amount), c.a * COLOR.a);
}
