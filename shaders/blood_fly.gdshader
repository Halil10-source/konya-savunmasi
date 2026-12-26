// Uçan kan damlaları, sis, et ve kemik kırıntıları (MultiMesh, tek çizim): yörünge köşe aşamasında zamandan hesaplanır,
// işlemcide kare başına iş yoktur.
// Örnek verisi — merkez: ayak izi (ekran), x ekseni: yer hızı (ekran px/s), y ekseni: (düşey hız, doğuş anı),
// COLOR: (başlangıç yüksekliği, boy, ömür, hücre), CUSTOM: (tür, tohum, saydamlık, zemin z)
shader_type canvas_item;
render_mode skip_vertex_transform;

global uniform sampler2D map_depth;
global uniform sampler2D map_ground;
global uniform sampler2D map_day;
global uniform sampler2D map_night;
global uniform vec4 map_rect;
global uniform vec4 iso_params;
global uniform float night_amount;
#include "res://shaders/maplight.gdshaderinc"

uniform sampler2D atlas : filter_linear_mipmap, repeat_disable;
uniform vec4 cells[40];
uniform float now = 0.0;

varying vec2 cpos;
varying vec2 uv0;
varying vec2 luv;
varying flat float mine;
varying flat vec3 lt;
varying flat float kind;
varying flat float alpha;
varying flat vec2 rot;
varying flat float asp;
varying flat float sd;

void vertex() {
	float t = now - MODEL_MATRIX[1].y;
	float life = COLOR.b;
	kind = INSTANCE_CUSTOM.x;       // 0 damla, 1 sis, 2 topak, 3 fışkırma ipi, 4 kemik
	vec2 v = MODEL_MATRIX[0].xy;
	float drag = kind == 1.0 ? 5.0 : 1.3;
	float g = kind == 1.0 ? 26.0 : 430.0;
	float s = (1.0 - exp(-drag * t)) / drag;
	float ce = iso_params.x; float se = iso_params.y;
	vec2 gp = MODEL_MATRIX[3].xy + v * s;
	float h = max(COLOR.r + MODEL_MATRIX[1].x * (kind == 1.0 ? s : t) - 0.5 * g * t * t, 0.0);
	float vh = MODEL_MATRIX[1].x - g * t;
	vec2 vel = v * exp(-drag * t) - vec2(0.0, vh * ce);
	float sp = length(vel);
	float sz = COLOR.g;
	vec2 ex; vec2 wh = vec2(sz);
	float seed = INSTANCE_CUSTOM.y;
	alpha = INSTANCE_CUSTOM.z;
	if (kind == 0.0 || kind == 3.0) {
		ex = sp > 1.0 ? vel / sp : vec2(1.0, 0.0);
		// damla yalnız hızlıyken uzar, yavaşlayınca toplanır; ip (kind 3) her zaman uzundur
		float fast = smoothstep(50.0, 330.0, sp);
		wh = kind == 0.0 ? vec2(sz * (0.62 + 1.55 * fast * (0.35 + seed)), sz * (0.74 - 0.36 * fast)) : vec2(sz * (0.7 + min(sp / 260.0, 1.4)), sz);
		alpha *= 1.0 - smoothstep(0.9, 1.0, t / life) * (kind == 3.0 ? 1.0 : 0.0);
	} else {
		float a = seed * 6.28 + (kind == 1.0 ? seed - 0.5 : (seed - 0.5) * 38.0) * t;
		ex = vec2(cos(a), sin(a));
		if (kind == 1.0) {
			wh *= 0.6 + 1.3 * (1.0 - exp(-4.0 * t));
			alpha *= smoothstep(0.0, 0.05, t) * pow(1.0 - clamp(t / life, 0.0, 1.0), 1.6);
		}
	}
	rot = ex;
	asp = clamp(wh.y / max(wh.x, 0.01), 0.1, 1.0);
	sd = seed;
	luv = UV * 2.0 - 1.0;
	vec2 q = VERTEX * wh;
	q = ex * q.x + vec2(-ex.y, ex.x) * q.y;
	if (t < 0.0 || t > life) { q = vec2(0.0); }
	vec4 c = cells[int(COLOR.a + 0.5)];
	uv0 = (c.xy + 0.5 + UV * (c.zw - 1.0)) / vec2(1024.0, 1280.0);
	mine = -(ce * gp.y / se + INSTANCE_CUSTOM.w / se) - h * se;
	lt = vec3(1.0);
	if (t >= 0.0 && t <= life && night_amount > 0.001) {
		vec3 sn = vec3(0.0);
		lt = mix(vec3(1.0), max(ml_ratio(gp, sn), vec3(0.36, 0.34, 0.35)), night_amount);
	}
	lt += fx_light(gp) * 1.3;
	VERTEX = gp - vec2(0.0, h * ce) + q;
	cpos = VERTEX;
}

void fragment() {
	vec4 t;
	if (kind == 0.0) {
		// damla: yuvarlak, hızlıyken arkaya doğru incelen damla (doku okuması yok)
		vec2 p = vec2(luv.x, luv.y / (1.0 - (1.0 - asp) * 0.55 * smoothstep(0.3, -1.0, luv.x)));
		// kan küre değildir: kenarı eğri büğrü, ucunda kopan ince kuyruk
		float an = atan(p.y, p.x);
		float wob = 0.24 * sin(an * 2.0 + sd * 40.0) + 0.17 * sin(an * 3.0 + sd * 91.0) + 0.10 * sin(an * 5.0 + sd * 153.0);
		float r2 = dot(p, p) * (1.30 + wob * 1.5);
		t = vec4(clamp(p * 0.5 + 0.5, 0.0, 1.0), 0.62 - 0.45 * r2, (1.0 - smoothstep(0.50, 1.0, r2)) * (0.80 + 0.2 * sd));
	} else if (kind == 3.0) {
		// fışkıran ip: kıvrılır, incelir, boğum boğum kopar
		float x = luv.x;
		float y = luv.y + (sin(x * 2.6 + sd * 6.0) * 0.34 + sin(x * 6.5 + sd * 17.0) * 0.12);
		float w = (0.20 + 0.10 * sin(x * 9.0 + sd * 31.0) + 0.09 * sin(x * 17.0 + sd * 11.0)) * (1.0 - x * x * 0.8) * (0.75 + 0.45 * x);
		float e = abs(y) / max(w, 0.012);
		t = vec4(0.5, clamp(0.5 + 0.5 * y / max(w, 0.05), 0.0, 1.0), 0.45 - 0.35 * e * e, (1.0 - smoothstep(0.25, 1.0, e)) * smoothstep(0.02, 0.16, w) * 0.88);      // ince yeri ışığı geçirir
	} else {
		t = texture(atlas, uv0);
	}
	float a = t.a * alpha;
	if (a < 0.02) { discard; }
	ivec2 sz = textureSize(map_depth, 0);
	vec4 d = texelFetch(map_depth, clamp(ivec2((cpos - map_rect.xy) / map_rect.zw * vec2(sz)), ivec2(0), sz - ivec2(1)), 0);
	float scene = (floor(d.r * 255.0 + 0.5) * 256.0 + floor(d.g * 255.0 + 0.5)) / 65535.0 * iso_params.w + iso_params.z;
	if (scene < mine - 12.0) { discard; }
	vec2 n = t.rg * 2.0 - 1.0;
	n = vec2(n.x * rot.x - n.y * rot.y, n.x * rot.y + n.y * rot.x);
	float nl = 0.62 + 0.6 * clamp(-n.y * 0.7 - n.x * 0.3 + 0.35, 0.0, 1.0);
	vec3 alb = mix(vec3(0.265, 0.020, 0.016), vec3(0.075, 0.005, 0.006), smoothstep(0.1, 0.8, t.b));
	if (kind == 1.0) { alb = vec3(0.20, 0.022, 0.02) * (0.6 + 0.6 * t.b); }
	else if (kind == 2.0) { alb = mix(vec3(0.30, 0.045, 0.035), vec3(0.10, 0.010, 0.010), smoothstep(0.1, 0.8, t.b)); }
	else if (kind == 4.0) { alb = vec3(0.62, 0.52, 0.42) * t.b; }
	if (kind == 3.0) { alb = vec3(0.33, 0.026, 0.020) * (1.25 - 0.6 * t.b); }
	vec3 col = alb * lt * nl;
	if (kind == 0.0 || kind == 3.0) { col = col * 1.3 + vec3(0.045, 0.002, 0.002) * min(lt.r, 1.0); }      // ışıksız yerde kara piksel gibi durmasın
	if (kind != 1.0) { col += lt * pow(clamp(-n.y * 0.7 + 0.35, 0.0, 1.0), 6.0) * (kind == 0.0 ? 0.16 : 0.28); }
	COLOR = vec4(col, a);
}
