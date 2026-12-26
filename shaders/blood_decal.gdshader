// Yerdeki kan lekeleri (MultiMesh, tek çizim): kalınlık alanına göre loblar hâlinde yayılır, haritanın ışığıyla
// aydınlanır, ıslakken parlar, zamanla koyulaşıp matlaşır.
// Örnek verisi — x ekseni: (boy px, açı), y ekseni: (doğuş anı, yayılma süresi), COLOR: ton + kuvvet, CUSTOM: (hücre, en oranı (eksi: aynalı), 0 püskürme / 0,25 leke / 1 sürtünme izi / 2 göl, ömür)
shader_type canvas_item;
render_mode skip_vertex_transform;

global uniform sampler2D map_depth;
global uniform sampler2D map_ground;
global uniform sampler2D map_day;
global uniform sampler2D map_night;
global uniform vec4 map_rect;
global uniform vec4 iso_params;
global uniform float night_amount;
#include "res://shaders/weather.gdshaderinc"
#include "res://shaders/fxlight.gdshaderinc"

uniform sampler2D atlas : filter_linear_mipmap, repeat_disable;
uniform vec4 cells[32];
uniform float now = 0.0;

varying vec2 cpos;
varying vec2 uv0;
varying flat vec2 rot;
varying flat float grow;
varying flat float age;
varying flat vec4 tint;
varying flat float rubbed;
varying flat float side;
varying flat float h0;
varying vec2 luv;
varying flat float seed;

ivec2 texel(sampler2D tex, vec2 p) {
	ivec2 sz = textureSize(tex, 0);
	return clamp(ivec2((p - map_rect.xy) / map_rect.zw * vec2(sz)), ivec2(0), sz - ivec2(1));
}

float dec(vec4 t) {
	return floor(t.r * 255.0 + 0.5) * 256.0 + floor(t.g * 255.0 + 0.5);
}

// zemin haritasındaki noktanın yerden yüksekliği
float high(vec2 p, float d) {
	return -(iso_params.x * p.y + iso_params.y * (d / 65535.0 * iso_params.w + iso_params.z));
}

void vertex() {
	vec2 a0 = MODEL_MATRIX[0].xy;
	vec2 a1 = MODEL_MATRIX[1].xy;
	vec2 org = MODEL_MATRIX[3].xy;
	age = now - a1.x;
	float life = INSTANCE_CUSTOM.w;
	tint = COLOR;
	rubbed = INSTANCE_CUSTOM.z;
	side = sign(INSTANCE_CUSTOM.y);
	// ömrün sonunda solar
	tint.a *= 1.0 - smoothstep(life * 0.82, life, age);
	float e = clamp(age / max(a1.y, 0.01), 0.0, 1.0);
	grow = 1.0 - pow(1.0 - e, 2.2);
	rot = vec2(cos(a0.y), sin(a0.y));
	vec2 v = VERTEX * vec2(1.0, INSTANCE_CUSTOM.y) * a0.x * (a1.y < 0.3 ? 0.55 + 0.45 * grow : 1.0);
	v = vec2(v.x * rot.x - v.y * rot.y, v.x * rot.y + v.y * rot.x);
	v.y *= iso_params.y;
	if (age < 0.0 || age > life) { v = vec2(0.0); }
	luv = UV - 0.5;
	seed = fract(a0.x * 0.371 + a0.y * 1.93 + a1.x * 7.13) * 71.0;
	vec4 c = cells[int(INSTANCE_CUSTOM.x + 0.5)];
	uv0 = (c.xy + 1.0 + UV * (c.zw - 2.0)) / vec2(1024.0, 1280.0);
	VERTEX = org + v;
	cpos = VERTEX;
	h0 = high(org, dec(texelFetch(map_ground, texel(map_ground, org), 0)));
}

void fragment() {
	vec4 t = texture(atlas, uv0);
	float thr = (1.0 - grow) * 0.92;
	bool lake = rubbed > 1.5;
	float a = t.a * smoothstep(thr, thr + 0.10, t.b + (lake ? 0.18 : 0.04)) * tint.a;
	if (a < 0.02) { discard; }
	if (rubbed > 0.1 && rubbed < 0.5) {
		// sıçrama her yöne eşit gitmez: kimi yönde uzun, kimi yönde hiç yok; gövdesi de düz bir yuvarlak değil, tırtıklı
		float lr = length(luv);
		float sect = tl_noise(luv / max(lr, 0.001) * 1.6 + seed);
		float reach = mix(0.13, 0.56, smoothstep(0.34, 0.66, sect));
		float rag = tl_fbm4(cpos * 0.23 + seed) - 0.47;
		a *= 1.0 - smoothstep(reach - 0.02, reach + 0.05, lr + rag * 0.20);
		a *= smoothstep(-0.10, 0.10, rag + 0.16 + (t.b - 0.35) * 0.55);
		if (a < 0.02) { discard; }
	}
	float sc = dec(texelFetch(map_depth, texel(map_depth, cpos), 0));
	float gr = dec(texelFetch(map_ground, texel(map_ground, cpos), 0));
	if (sc < gr - 12.0 / iso_params.w * 65535.0) { discard; }
	// leke düştüğü düzlükte kalır: merdivenin yanağına, istinat duvarına taşan ucu havada çizgi gibi durmaz
	a *= 1.0 - smoothstep(7.0, 13.0, abs(high(cpos, gr) - h0));
	if (a < 0.02) { discard; }
	float th = clamp(t.b, 0.0, 1.0);
	float dry = smoothstep(6.0, 70.0, age);
	vec2 n = t.rg * 2.0 - 1.0;
	n.y *= side;
	n = vec2(n.x * rot.x - n.y * rot.y, n.x * rot.y + n.y * rot.x);
	vec2 uv = (cpos - map_rect.xy) / map_rect.zw;
	vec3 dc = textureLod(map_day, uv, 1.0).rgb;
	vec3 g0 = textureLod(map_day, uv, 0.0).rgb;       // altındaki yolun kendi dokusu
	float rel = dot(g0 - textureLod(map_day, uv, 3.5).rgb, vec3(0.33));
	float deep = 0.0;
	if (lake) {       // göl: yolun çukuruna ve çatlağına önce dolar, kabarık yerin çevresinden dolanır; kıyısı keskindir
		float f = t.b + 0.05 + (tl_fbm4(cpos * 0.17) - 0.47) * 0.42 - clamp(rel * 2.2, -0.16, 0.12);
		a = t.a * tint.a * smoothstep(thr, thr + 0.035, f);
		if (a < 0.02) { discard; }
		deep = smoothstep(thr + 0.01, thr + 0.17, f);
		th = mix(0.22, 1.0, deep);
		n = n * (1.0 - deep) * 0.8 + (vec2(tl_noise(cpos * 0.21 + 3.0), tl_noise(cpos.yx * 0.19)) - 0.5) * 0.20;
	} else if (rubbed > 0.5) {       // sürtünen beden taşın başına kan bırakır, çatlağa ve oyuğa değmez
		a *= clamp(1.12 + rel * 8.0 - 0.2 * (1.0 - t.b), 0.0, 1.0);
		if (a < 0.02) { discard; }
	}
	vec3 lt = vec3(1.0);
	vec3 refl = vec3(0.45, 0.5, 0.55);
	if (night_amount > 0.001) {
		vec3 nc = wx_night(textureLod(map_night, uv, 1.0).rgb, dc);
		lt = mix(vec3(1.0), clamp(nc / max(dc, vec3(0.1)), vec3(0.0), vec3(2.2)), night_amount);
		// yansıma: eğime göre çevredeki ışıklı bir noktayı al (lamba, ateş), gökten soğuk pay
		vec2 off = vec2(n.x * 90.0, n.y * 50.0 - 34.0) / map_rect.zw;
		refl = mix(refl, wx_night(textureLod(map_night, uv + off, 2.0).rgb, dc) * 1.5 + vec3(0.03, 0.04, 0.06), night_amount);
	}
	lt += fx_light(cpos) * 1.4;
	refl += fx_light(cpos);
	// ince tabaka kırmızı, kalın tabaka neredeyse siyah; kuruyunca kahverengi
	vec3 alb = mix(vec3(0.225, 0.016, 0.013), vec3(0.075, 0.005, 0.006), smoothstep(0.1, 0.75, th));
	alb = mix(alb, vec3(0.105, 0.035, 0.022), dry * 0.7);
	// ince tabaka saydamdır: yolun pürüzü ve çatlağı altından kızarmış olarak görünür
	vec3 film = g0 * vec3(0.47, 0.055, 0.042) * mix(1.0, 0.8, dry) + vec3(0.012, 0.0, 0.0);
	alb = mix(film, alb * (1.0 + clamp(rel * 2.0, -0.4, 0.5)), smoothstep(0.08, 0.55, th));
	alb *= tint.rgb;
	float gl = pow(clamp(length(n) * 0.9 + 0.12, 0.0, 1.0), 2.0) * mix(0.95, 0.22, dry) * smoothstep(0.05, 0.3, th + 0.1);
	if (lake) { gl = mix(gl, mix(0.20, 0.05, dry) + 0.5 * pow(clamp(-n.y * 5.0, 0.0, 1.0), 3.0) * (1.0 - dry), deep); }
	vec3 col = alb * lt * (0.75 + 0.5 * clamp(-n.y * 0.8 + 0.4, 0.0, 1.0)) + refl * gl * 0.55;
	COLOR = vec4(col, a * mix(0.80, 0.97, smoothstep(0.0, 0.35, th)));
}
