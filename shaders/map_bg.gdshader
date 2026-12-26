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

vec3 seen(vec2 q, float lod) { return mix(textureLod(map_day, q, lod).rgb, textureLod(map_night, q, lod).rgb, night_amount); }
vec3 seen_far(vec2 q) { return (seen(q, 4.0) * 1.2 + seen(q - vec2(0.0, 0.035), 5.0)) * 0.5; }

// ıslak sokak: su çeken taş ve asfalt koyulaşır, düz zemin arkasındakini dağınık yansıtır; çukurlardaki su ayna gibidir
vec3 wet_street(vec3 c, vec2 uv, vec2 cpos, float t) {
	vec4 w = texture(wet_map, uv);
	float open = min(1.0, w.b * 2.0);
	c = mix(c, c * (vec3(0.50, 0.52, 0.56) + c * 0.55), open * weather.x);
	float fl = w.a;
	if (fl < 0.02) { return c; }
	vec2 texel = 1.0 / vec2(textureSize(wet_map, 0));
	// iki ayrı şeyin (ör. araba ile arkasındaki duvar) sınırında ara değer uydurulmaz: ikisi de okunur, aralarında yumuşak geçilir
	vec2 up = w.gg; float e2 = 0.0;
	if (fwidth(w.g) > 0.006) {
		ivec2 sz = textureSize(wet_map, 0); ivec2 b0 = ivec2(floor(uv * vec2(sz) - 0.5)); ivec2 mx = sz - 1;
		vec4 n = vec4(texelFetch(wet_map, clamp(b0, ivec2(0), mx), 0).g, texelFetch(wet_map, clamp(b0 + ivec2(1, 0), ivec2(0), mx), 0).g,
			texelFetch(wet_map, clamp(b0 + ivec2(0, 1), ivec2(0), mx), 0).g, texelFetch(wet_map, clamp(b0 + ivec2(1, 1), ivec2(0), mx), 0).g);
		vec2 lh = vec2(min(min(n.x, n.y), min(n.z, n.w)), max(max(n.x, n.y), max(n.z, n.w)));
		if (lh.y - lh.x > 0.035) { up = lh; e2 = smoothstep(0.15, 0.85, (w.g - lh.x) / (lh.y - lh.x)); }
	}
	up *= 255.0 * texel.y;
	float sky = max(0.0, w.b * 2.0 - 1.0);
	float th = 1.0 - 0.41 * weather.x;
	float pud = smoothstep(th, th + 0.045, w.r) * smoothstep(0.3, 0.8, fl);
	float deep = smoothstep(th, th + 0.19, w.r);                    // kıyıda sığ, ortada derin
	// rüzgârın su yüzünde gezdirdiği ince kırışıklar
	vec2 wv = pud > 0.01 ? vec2(tl_fbm3(cpos * vec2(0.075, 0.19) + vec2(t * 0.42, t * 0.31)), tl_fbm3(cpos * vec2(0.083, 0.21) + vec2(19.0 - t * 0.35, t * 0.38))) - 0.5 : vec2(0.0);
	// yağmur bulutları: aralarından ay ışığı sızan parçalı gökyüzü
	float cl = tl_fbm3(vec2(cpos.x * 0.010, cpos.y * 0.024) + wv * vec2(0.10, 0.34) + vec2(t * 0.021, t * 0.006));
	cl = smoothstep(0.36, 0.72, cl);
	vec3 skyc = mix(mix(vec3(0.27, 0.30, 0.35), vec3(0.62, 0.66, 0.71), cl), mix(vec3(0.034, 0.043, 0.064), vec3(0.205, 0.238, 0.300), cl) * night_gain, night_amount) + vec3(0.42, 0.47, 0.58) * weather.w;
	// dağınık yansıma: pütürlü zeminde görüntü aşağı doğru uzar
	vec2 q = uv - vec2(0.0, up.x);
	vec3 rough = seen_far(q);
	if (e2 > 0.0) { rough = mix(rough, seen_far(uv - vec2(0.0, up.y)), e2); }
	rough = mix(rough * 0.55 / (1.0 + dot(rough, vec3(0.3, 0.59, 0.11)) * 1.5), skyc, sky);      // tepeden bakışta eşya zayıf yansır; kırmızı vagon yolu boyamasın
	float grit = 0.65 + 0.7 * wx_hash(floor(uv * vec2(2592.0, 1396.0) * 0.5));
	c += rough * fl * weather.x * 0.27 * grit;
	c *= 1.0 - 0.34 * smoothstep(th - 0.10, th + 0.01, w.r) * fl * weather.x;      // birikintinin çevresi: suya doymuş koyu zemin
	if (pud > 0.01) {
		vec2 g = vec2(cpos.x, cpos.y / 0.574);
		float r = 0.75 * drops(g / 30.0, t, 0.0) + 0.6 * drops(g / 21.0 + 7.3, t * 1.15, 5.0);
		vec2 q2 = vec2(r * 0.0009 + wv.x * 0.0035, r * 0.0032 + wv.y * 0.013);
		vec3 m = seen(q + q2, 2.2);
		if (e2 > 0.0) { m = mix(m, seen(uv - vec2(0.0, up.y) + q2, 2.2), e2); }
		// yukarıdan bakılan su aynanın yarısı kadar bile yansıtmaz: aydınlık duvar suda soluk bir gölge kalır, beyaz bir şeride dönmez
		m = mix(m * vec3(0.44, 0.47, 0.52) / (1.0 + dot(m, vec3(0.3, 0.59, 0.11)) * 1.6), skyc, sky);
		float lum = dot(c, vec3(0.3, 0.59, 0.11));
		vec3 water = c * mix(0.62, 0.13, deep) * vec3(0.92, 0.96, 1.0) + m * mix(0.52, 0.92, deep) + (skyc * 0.5 + 0.10 * lum + 0.012) * max(r, 0.0) * 1.3;
		// ışık vuran yerde kırışıkların sırtı parlar
		water += (lum * 0.55 + skyc * 0.35) * pow(clamp(wv.y * 2.6 + r * 0.5, 0.0, 1.0), 3.0) * 1.6;
		// suyun kıyısı: ince parlak çizgi
		float rim = smoothstep(0.02, 0.4, pud) * (1.0 - smoothstep(0.4, 0.95, pud));
		c = mix(c, water, pud * 0.97) + m * 0.07 * rim * deep;
	}
	return c;
}

void fragment() {
	// (kademe yarım basamak keskine çekilir: telefonda harita bulanıklaşmaz)
	vec4 d = texture(TEXTURE, UV, -0.7);
	vec4 n = texture(map_night, UV, -0.7);
	n.rgb = wx_night(n.rgb, d.rgb);
	// patlamalar sokağı gerçekten aydınlatır: gündüz rengi × ışık
	n.rgb += (d.rgb * 1.15 + 0.03) * fx_light_map(map_rect.xy + UV * map_rect.zw);
	COLOR = mix(d, n, night_amount);
	if (weather.x > 0.001) { COLOR.rgb = wet_street(COLOR.rgb, UV, map_rect.xy + UV * map_rect.zw, TIME); }
	if (weather.y > 0.001) {
		vec2 sm = vec2(texture(snow_map, vec2(UV.x, min(UV.y, 0.999) * 0.5)).r, texture(snow_map, vec2(UV.x, max(UV.y, 0.001) * 0.5 + 0.5)).r);      // üst yarı sıra, alt yarı kabartı
		float f = sm.r;
		const vec3 LW = vec3(0.3, 0.59, 0.11);
		float th = 1.02 - weather.y;
		if (f > th - 0.28) {
			vec3 dl = textureLod(map_day, UV, 4.0).rgb;      // çevrenin ortalaması: çatlaklar, kalaslar örtünün ışığına geçmesin
			// örtünün kenarı: kar taş aralarında, çatlakta kalır, taşın sırtı önce açılır; tane tane seyrelir
			float gr = wx_hash(floor(UV * vec2(2592.0, 1396.0)));
			f += clamp(dot(dl - d.rgb, LW) * 0.55, -0.07, 0.12) * smoothstep(0.02, 0.10, f) + (gr - 0.5) * 0.04;
			float w = max(0.26, fwidth(sm.r) * 2.2);      // dik kenarda en az iki piksellik geçiş: basamak görünmez
			float s = smoothstep(th + 0.025 - w * 0.5, th + 0.025 + w * 0.5, f);
			// örtünün aldığı ışık: çevrenin gece/gündüz oranı; karın kendi rengi soğuk beyaz
			dl = max(dl, vec3(0.16));
			vec3 nl = wx_night(textureLod(map_night, UV, 4.0).rgb, dl);
			vec3 fl = fx_light_map(map_rect.xy + UV * map_rect.zw);
			// ışığın rengi: zeminin kendi rengi bölünüp atılır (sarı taşın, kan lekesinin rengi kara bulaşmasın)
			vec3 e = mix(nl / (dot(dl, LW) + 0.06), nl / (dl + 0.06), 0.8);
			float el = dot(e, LW);
			e = mix(vec3(el), e, 0.60);
			e = e * min(1.0, (0.46 + el * 0.22) / max(el, 0.01)) + fl;      // parlaklık birlikte kısılır: ılık lambanın altındaki kar ılık kalır
			// kabartı: altındaki taşların tümseği, rüzgâr sırtları; kalın örtüde belirgin
			float rl = (sm.g - 0.502) * 2.0;
			vec3 sn = vec3(0.80, 0.85, 0.94) * mix(vec3(0.82), e, night_amount) + vec3(0.010, 0.013, 0.020);
			sn *= clamp(1.0 + rl * 0.62, 0.55, 1.22) * (0.94 + 0.10 * gr);
			sn = mix(sn, sn * vec3(0.90, 0.95, 1.05), clamp(-rl * 1.6, 0.0, 0.8));      // gölgede kalan yüz göğün mavisini alır
			vec3 slush = COLOR.rgb * 0.84 + sn * 0.20;
			COLOR.rgb = mix(COLOR.rgb, mix(slush, sn, smoothstep(0.35, 0.9, s)), s);
		}
	}
}
