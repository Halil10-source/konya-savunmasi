// Yağmacı araçları ve araçtan savrulan adamlar (tools/pack_raiders.py): karakterlerle aynı ışık (maplight), normal haritasıyla.
shader_type canvas_item;

global uniform sampler2D map_depth;
global uniform sampler2D map_ground;
global uniform vec4 map_rect;
global uniform vec4 iso_params;       // cos e, sin e, dmin, drange
global uniform float night_amount;
#include "res://shaders/maplight.gdshaderinc"

uniform sampler2D aux_tex : filter_linear, repeat_disable;     // RG normal
uniform float shear = 0.0;            // karenin yönü ile gerçek yön arasındaki fark: uzun eksen yerde döner
uniform float foot_z = 0.0;
uniform float bias = 14.0;
uniform float min_light = 0.52;
uniform vec4 flash : source_color = vec4(1.0, 1.0, 1.0, 0.0);
uniform float fade = 1.0;
uniform float char_k = 0.0;           // yanmış enkaz
uniform float lamps = 1.0;            // far: 1 yanık, 0 sönük

varying vec2 cpos;
varying vec2 foot;
varying flat vec3 v_tint;
varying flat vec3 v_dir;
varying flat float v_dk;
varying flat vec3 v_haze;
varying flat vec3 v_fx;
varying flat vec3 v_fxd;

void vertex() {
	VERTEX.y += VERTEX.x * shear;
	foot = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xy;
	cpos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	float ce = iso_params.x; float se = iso_params.y;
	v_tint = vec3(1.0); v_dir = normalize(vec3(-0.35, 0.6, 0.7)); v_dk = 0.35; v_haze = vec3(0.0); v_fx = vec3(0.0); v_fxd = vec3(0.0, 0.0, 1.0);
	if (night_amount > 0.001) {
		map_light(foot, ce, se, v_tint, v_dir, v_dk, v_haze);
		fx_dir(foot, ce, se, v_fx, v_fxd);
	}
}

float dec(vec4 t) {
	return (floor(t.r * 255.0 + 0.5) * 256.0 + floor(t.g * 255.0 + 0.5)) / 65535.0;
}

float map_at(sampler2D tex, vec2 p) {
	ivec2 sz = textureSize(tex, 0);
	return dec(texelFetch(tex, clamp(ivec2((p - map_rect.xy) / map_rect.zw * vec2(sz)), ivec2(0), sz - ivec2(1)), 0)) * iso_params.w + iso_params.z;
}

void fragment() {
	vec4 col = texture(TEXTURE, UV);
	if (col.a < 0.012) { discard; }
	float ce = iso_params.x; float se = iso_params.y;
	float mine;
	if (cpos.y > foot.y + 1.0) { mine = map_at(map_ground, cpos); }
	else { mine = -(ce * foot.y / se + foot_z / se) - max(0.0, (foot.y - cpos.y) / ce) * se; }
	float vis = 0.5 * step(mine - bias, map_at(map_depth, cpos + vec2(-0.9, -0.6))) + 0.5 * step(mine - bias, map_at(map_depth, cpos + vec2(0.9, 0.6)));
	if (vis < 0.2) { discard; }
	col.a *= vis;
	vec3 n;
	n.xy = texture(aux_tex, UV).rg * 2.0 - 1.0;
	n.z = sqrt(max(0.05, 1.0 - dot(n.xy, n.xy)));
	vec3 alb = col.rgb;
	float al = dot(alb, vec3(0.3, 0.59, 0.11));
	float glow = smoothstep(0.80, 0.93, al) * lamps;      // sayfada yalnız far camı bu kadar parlaktır
	alb = mix(vec3(al), alb, 1.15) * mix(1.0, 0.60, smoothstep(0.28, 0.8, al));
	if (char_k > 0.0) {
		float cn = tl_fbm4(UV / TEXTURE_PIXEL_SIZE * 0.05) * 0.7 + tl_fbm4(UV / TEXTURE_PIXEL_SIZE * 0.22 + 31.0) * 0.3;
		alb = mix(alb, vec3(0.045, 0.040, 0.037) + al * 0.22, char_k * smoothstep(0.30, 0.55, cn + char_k * 0.25));
	}
	alb += alb * flash.rgb * (flash.a * 2.4);
	vec3 lit = alb * (0.72 + 0.42 * max(dot(n, v_dir), 0.0));
	if (night_amount > 0.001) {
		float lv = dot(v_tint, vec3(0.3, 0.59, 0.11));
		vec3 t = v_tint * (max(lv, min_light) / max(lv, 0.02));
		t = mix(vec3(dot(t, vec3(0.3, 0.59, 0.11))), t, 0.8);
		float df = max(dot(n, v_dir), 0.0);
		float sp = pow(max(dot(n, normalize(v_dir + vec3(0.0, 0.0, 1.0))), 0.0), 26.0) * (0.10 + 0.40 * v_dk);
		vec3 moon = vec3(0.10, 0.135, 0.20) * max(n.y * 0.7 + n.z * 0.15, 0.0);
		vec3 nl = alb * (t * (mix(0.80, 0.52, v_dk) + mix(0.55, 1.50, v_dk) * df) + moon) + t * sp * 0.30;
		// sacın ve deponun gökyüzü yansıması: karanlıkta biçim çizgisi seçilir
		nl += (0.05 + alb * 0.5) * vec3(0.10, 0.135, 0.19) * smoothstep(0.55, 0.98, n.y);
		float kn = 1.0 - n.z;      // kenarda taşan ışık: sürücüler karanlık yoldan ayrılır
		nl += (0.07 + alb * 0.8) * vec3(0.16, 0.19, 0.25) * kn * kn * (0.4 + 0.6 * max(n.y, 0.0));
		nl += alb * v_fx * (0.35 + 1.6 * max(dot(n, v_fxd), 0.0));
		nl = mix(nl, nl * nl * 1.9 + nl * 0.3, 0.44) + v_haze * 0.03;
		float nm = max(nl.r, max(nl.g, nl.b));
		nl *= 1.0 / (1.0 + max(nm - 0.3, 0.0) * 1.35);
		lit = mix(alb, nl, night_amount);
	}
	if (weather.x > 0.001) {      // ıslak sac
		lit += vec3(0.10, 0.12, 0.15) * smoothstep(0.7, 1.0, n.y) * weather.x * 0.5;
	}
	lit = mix(lit, min(col.rgb * col.rgb * 1.6, vec3(1.0, 0.94, 0.80)), glow);
	lit *= 1.0 + (wx_hash(floor(cpos * 1.6)) - 0.5) * 0.07;
	COLOR = vec4(lit, col.a * fade);
}
