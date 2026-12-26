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
#include "res://shaders/maplight.gdshaderinc"

uniform sampler2D night_tex : filter_linear_mipmap;
uniform sampler2D up_tex : filter_linear;      // kar maskesi: göğe açık, yukarı bakan yüz
uniform float has_up = 0.0;
uniform float bias = 30.0;
uniform float gain = 1.0;
uniform float loose = 0.0;      // kopup düşen parça: hattın değil, durduğu yerin ışığını alır

varying vec2 cpos;
varying vec2 foot;
varying float vmod;
varying flat vec3 v_lit;

void vertex() {
	vmod = COLOR.a;
	cpos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	foot = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xy;
	v_lit = vec3(1.0);
	if (loose > 0.5 && night_amount > 0.001) {
		vec3 dir; float dk; vec3 hz;
		map_light(foot, iso_params.x, iso_params.y, v_lit, dir, dk, hz);
	}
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
		// (az ve yumuşak: fazlası gölgeyi aydınlık yerle eşitliyor, torbalar düz kâğıt gibi kalıyordu)
		nc += col.rgb * vec3(0.150, 0.157, 0.175) * clamp(f * 1.6, 0.55, 1.1) * exp(-lum(nc) * 6.0);
		vec3 n = wx_night(nc, col.rgb);
		// kopan parça: gece çiziminin biçimi, bulunduğu yerin parlaklığı
		if (loose > 0.5) { n = mix(col.rgb, nt.rgb * lum(col.rgb) / max(lum(nt.rgb), 0.05), 0.35) * v_lit * 0.8; }
		n += col.rgb * fx_light(cpos);
		col = vec4(mix(col.rgb, n, night_amount), mix(col.a, nt.a * vmod, night_amount));
	}
	if (weather.y > 0.001 && col.a > 0.4) {      // kar: üst kenarlar, çuval sırtları
		vec2 px = TEXTURE_PIXEL_SIZE;
		vec3 base = texture(TEXTURE, UV).rgb;
		float edge = (1.0 - texture(TEXTURE, UV - vec2(0.0, px.y * 3.0)).a) * 0.75 + (1.0 - texture(TEXTURE, UV - vec2(0.0, px.y * 8.0)).a) * 0.45;
		float back = smoothstep(0.03, 0.15, lum(base) - lum(textureLod(TEXTURE, UV, 3.5).rgb));
		float s = smoothstep(0.95 - weather.y * 0.8, 1.15 - weather.y * 0.6, edge + back * 0.55 + 0.35 * tl_fbm4(cpos * 0.12));
		float puff = 1.0;
		if (has_up > 0.5) {
			float up = texture(up_tex, UV).r;
			float th = mix(0.72, 0.22, weather.y);      // gece ilerledikçe eğimli yüzlere de tutar
			s = smoothstep(th - 0.10, th + 0.14, up * (0.62 + 0.76 * tl_fbm4(cpos * 0.16)));
			puff = 0.74 + 0.24 * smoothstep(th, th + 0.45, up);      // kenara doğru incelip gölgelenir
			// kabarıklık: soldan gelen ışığa dönük yüz aydınlık, öte yüz gölgede; yüzeyi pütürlü
			float rise = up - texture(up_tex, UV - vec2(px.x * 5.0, px.y * 2.0)).r;
			puff *= clamp(1.0 + rise * 0.55 + (tl_fbm3(cpos * vec2(0.10, 0.16)) - 0.44) * 0.75, 0.62, 1.22) * (0.94 + 0.12 * tl_hash(floor(UV / px)));
		}
		float e = clamp(lum(col.rgb) / max(lum(base), 0.05), 0.12, 0.75);
		col.rgb = mix(col.rgb, vec3(0.80, 0.85, 0.94) * e * puff, s * 0.92);
	}
	COLOR = col;
}
