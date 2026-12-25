// Siper parçaları: gündüz ve gece ayrı ışıkla çizilmiş iki atlas (projektör, ay ve ateş gerçek gölgesiyle).
// Harita engelleri için derinlik testi; patlama ve namlu ışığı, elektrik kesintisi, şimşek haritayla birlikte.
shader_type canvas_item;

global uniform sampler2D map_depth;
global uniform sampler2D map_ground;
global uniform sampler2D map_day : filter_linear_mipmap;
global uniform sampler2D map_night : filter_linear_mipmap;
global uniform vec4 map_rect;
global uniform vec4 iso_params;
global uniform float night_amount;
#include "res://shaders/weather.gdshaderinc"
#include "res://shaders/fxlight.gdshaderinc"

uniform sampler2D night_tex : filter_linear_mipmap;
uniform float bias = 30.0;
uniform float gain = 1.0;

varying vec2 cpos;
varying vec2 foot;
varying float vmod;

void vertex() {
	vmod = COLOR.a;
	cpos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	foot = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xy;
}

float dec(vec4 c) {
	return (floor(c.r * 255.0 + 0.5) * 256.0 + floor(c.g * 255.0 + 0.5)) / 65535.0;
}

float lum(vec3 c) { return dot(c, vec3(0.3, 0.59, 0.11)); }

void fragment() {
	vec4 col = COLOR;
	ivec2 sz = textureSize(map_depth, 0);
	ivec2 t = clamp(ivec2((cpos - map_rect.xy) / map_rect.zw * vec2(sz)), ivec2(0), sz - ivec2(1));
	float scene = dec(texelFetch(map_depth, t, 0)) * iso_params.w + iso_params.z;
	float h = max(0.0, (foot.y - cpos.y) / iso_params.x);
	float mine = cpos.y > foot.y + 1.0 ? dec(texelFetch(map_ground, t, 0)) * iso_params.w + iso_params.z
		: -(iso_params.x * foot.y / iso_params.y) - h * iso_params.y;
	if (scene < mine - bias) { discard; }
	if (night_amount > 0.001) {
		vec4 nt = texture(night_tex, UV);
		vec3 nc = nt.rgb;
		// hattın o yerindeki ışık: projektörün düştüğü yer parlak, uçlar loş
		vec2 fuv = (foot - map_rect.xy) / map_rect.zw;
		float f = lum(textureLod(map_night, fuv, 5.0).rgb) / max(lum(textureLod(map_day, fuv, 5.0).rgb), 0.04);
		nc *= clamp(0.62 + f * 0.75, 0.7, 1.25) * gain;
		nc /= 1.0 + max(0.0, lum(nc) - 0.36) * 1.3;      // projektör altındaki açık renk kapaklar parlamasın
		// ışıklı yoldan seken ışık: zombiye bakan gölgeli yüz simsiyah kalmasın, tahta ve sac seçilsin
		nc += col.rgb * vec3(0.30, 0.315, 0.35) * clamp(f * 1.6, 0.55, 1.1) * (1.0 - smoothstep(0.03, 0.20, lum(nc)));
		vec3 n = wx_night(nc, col.rgb) + col.rgb * fx_light(cpos);
		col = vec4(mix(col.rgb, n, night_amount), mix(col.a, nt.a * vmod, night_amount));
	}
	COLOR = col;
}
