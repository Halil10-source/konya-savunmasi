// Haritanın gündüz ve gece render'ları arasında geçiş.
shader_type canvas_item;
global uniform sampler2D map_night : filter_linear_mipmap;
global uniform sampler2D map_day : filter_linear_mipmap;
global uniform float night_amount;
global uniform vec4 map_rect;
#include "res://shaders/weather.gdshaderinc"
#include "res://shaders/fxlight.gdshaderinc"
// tools/snow_map.py: karın tutunma sırası (yukarı bakan, üstü açık yüzeyler; oyuklar ve duvar dipleri önce dolar)
uniform sampler2D snow_map : filter_linear, hint_default_black;
// tools/wet_map.py: R su birikme sırası, G suda görünen yüzey kaç yarım piksel yukarıda, B 0..0.5 yağmur alıyor mu, 0.5..1 suda gökyüzü mü var, A ıslak yatay zemin mi
uniform sampler2D wet_map : filter_linear, hint_default_black;

// yağmur damlalarının su yüzünde açtığı halkalar: g zemin düzlemindeki yer (birim), sonuç yüzeyin eğimi
float drops(vec2 g, float t, float seed) {
	vec2 c = floor(g); vec2 f = g - c;
	float h = wx_hash(c + seed); float ph = t * (0.9 + 0.5 * h) + h * 7.0; float cyc = floor(ph); ph -= cyc;
	vec2 o = 0.28 + 0.44 * vec2(wx_hash(c + cyc * 3.7 + seed), wx_hash(c.yx + cyc * 5.3 + 11.0 + seed));
	float d = length(f - o) - ph * 0.30;
	return sin(clamp(d * 40.0, -3.1416, 3.1416)) * (1.0 - ph) * (1.0 - ph);
}

// ıslak sokak: su çeken taş ve asfalt koyulaşır, düz zemin arkasındakini dağınık yansıtır; çukurlardaki su ayna gibidir
vec3 wet_street(vec3 c, vec2 uv, vec2 cpos, float t) {
	vec4 w = texture(wet_map, uv);
	float open = min(1.0, w.b * 2.0);
	c = mix(c, c * (vec3(0.50, 0.52, 0.56) + c * 0.55), open * weather.x);
	float fl = w.a;
	if (fl < 0.02) { return c; }
	vec2 texel = 1.0 / vec2(textureSize(wet_map, 0));
	float up = w.g * 255.0 * texel.y;
	float sky = max(0.0, w.b * 2.0 - 1.0);
	float th = 1.0 - 0.41 * weather.x;
	float pud = smoothstep(th, th + 0.055, w.r) * smoothstep(0.3, 0.8, fl);
	vec3 skyc = mix(vec3(0.44, 0.48, 0.54), vec3(0.082, 0.098, 0.132) * night_gain, night_amount) * (0.55 + 0.9 * tl_fbm3(vec2(cpos.x, cpos.y * 1.8) * 0.013 + t * 0.03)) + vec3(0.42, 0.47, 0.58) * weather.w;
	// dağınık yansıma: pütürlü zeminde görüntü aşağı doğru uzar
	vec2 q = uv - vec2(0.0, up);
	vec3 rough = (mix(textureLod(map_day, q, 4.0).rgb, textureLod(map_night, q, 4.0).rgb, night_amount) * 1.2 + mix(textureLod(map_day, q - vec2(0.0, 0.035), 5.0).rgb, textureLod(map_night, q - vec2(0.0, 0.035), 5.0).rgb, night_amount)) * 0.5;
	rough = mix(rough, skyc, sky);
	float grit = 0.65 + 0.7 * wx_hash(floor(uv * vec2(2592.0, 1396.0) * 0.5));
	c += rough * fl * weather.x * 0.27 * grit;
	if (pud > 0.01) {
		vec2 g = vec2(cpos.x, cpos.y / 0.574);
		float r = 0.75 * drops(g / 30.0, t, 0.0) + 0.6 * drops(g / 21.0 + 7.3, t * 1.15, 5.0);
		vec2 q2 = q + vec2(r * 0.0009, r * 0.0032);
		vec3 m = mix(textureLod(map_day, q2, 2.2).rgb, textureLod(map_night, q2, 2.2).rgb, night_amount);
		m = mix(m, skyc, sky);
		float lum = dot(c, vec3(0.3, 0.59, 0.11));
		vec3 water = c * 0.26 + m * 0.86 + (skyc * 0.5 + 0.10 * lum + 0.012) * max(r, 0.0) * 1.3;
		// suyun kıyısı: ince parlak çizgi
		float rim = smoothstep(0.02, 0.4, pud) * (1.0 - smoothstep(0.4, 0.95, pud));
		c = mix(c, water, pud * 0.94) + (m * 0.10 + 0.02 * lum) * rim;
	}
	return c;
}

void fragment() {
	vec4 d = texture(TEXTURE, UV);
	vec4 n = texture(map_night, UV);
	n.rgb = wx_night(n.rgb, d.rgb);
	// patlamalar sokağı gerçekten aydınlatır: gündüz rengi × ışık
	n.rgb += (d.rgb * 1.15 + 0.03) * fx_light_map(map_rect.xy + UV * map_rect.zw);
	COLOR = mix(d, n, night_amount);
	if (weather.x > 0.001) { COLOR.rgb = wet_street(COLOR.rgb, UV, map_rect.xy + UV * map_rect.zw, TIME); }
	if (weather.y > 0.001) {
		float f = texture(snow_map, UV).r;
		float th = 1.02 - weather.y;
		float w = max(0.21, fwidth(f) * 2.2);      // dik kenarda en az iki piksellik geçiş: basamak görünmez
		float s = smoothstep(th + 0.025 - w * 0.5, th + 0.025 + w * 0.5, f);
		if (s > 0.002) {
			// örtünün aldığı ışık: çevrenin gece/gündüz oranı; karın kendi rengi soğuk beyaz
			const vec3 LW = vec3(0.3, 0.59, 0.11);
			// (gündüz dokusu bu çizimde kademesiz okunur: ortalama elle alınır, çatlaklar örtüde parlamasın)
			vec2 q = TEXTURE_PIXEL_SIZE * 11.0;
			vec3 dl = (texture(TEXTURE, UV + q * vec2(1.0, 0.3)).rgb + texture(TEXTURE, UV + q * vec2(-0.9, 0.5)).rgb + texture(TEXTURE, UV + q * vec2(0.2, -1.0)).rgb
				+ texture(TEXTURE, UV + q * vec2(-0.5, -0.7)).rgb + texture(TEXTURE, UV + q * vec2(0.5, 1.1)).rgb) * 0.2;
			dl = max(dl, vec3(0.16));
			vec3 nl = wx_night(textureLod(map_night, UV, 4.0).rgb, dl);
			vec3 fl = fx_light_map(map_rect.xy + UV * map_rect.zw);
			// ışığın rengi: zeminin kendi rengi bölünüp atılır (sarı taşın, kan lekesinin rengi kara bulaşmasın)
			vec3 e = mix(nl / (dot(dl, LW) + 0.06), nl / (dl + 0.06), 0.8);
			e = mix(vec3(dot(e, LW)), e, 0.62);
			e = min(e, vec3(0.46) + e * 0.22) + fl;
			vec3 sn = vec3(0.80, 0.85, 0.94) * mix(vec3(0.82), e, night_amount) + vec3(0.010, 0.013, 0.020);
			// örtünün kendi kabartısı: kalınlaşan yere doğru aydınlık, kenarı ince ve kirli
			vec2 px = 1.6 / vec2(textureSize(snow_map, 0));
			float r = f - texture(snow_map, UV + vec2(px.x, -px.y) * 1.5).r;
			sn *= clamp(1.0 + r * 1.3, 0.80, 1.10) * (0.95 + 0.10 * wx_hash(floor(UV * vec2(2592.0, 1396.0) * 0.5)));
			vec3 slush = COLOR.rgb * 0.72 + sn * 0.18;
			COLOR.rgb = mix(COLOR.rgb, mix(slush, sn, smoothstep(0.35, 0.9, s)), s);
		}
	}
}
