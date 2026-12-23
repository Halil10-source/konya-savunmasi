// Ekran üstü yağış: üç derinlik katmanında eğik yağmur çizgileri ya da savrulan kar taneleri. Çizgiler ve taneler
// döşenir dokulardan okunur (tools/build_noise.py); her katman kendi hızında kayar.
shader_type canvas_item;
render_mode unshaded;
uniform float amount = 1.0;      // 0..1 yoğunluk
uniform float mode = 0.0;        // 0 yağmur, 1 kar
uniform float night = 1.0;
uniform float slant = 0.22;      // rüzgâr eğimi
uniform float flash = 0.0;       // şimşek: damlalar bir an parlar
uniform sampler2D rain_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D snow_tex : filter_linear_mipmap, repeat_enable;

varying highp vec2 px;           // 720p'ye göre piksel (çözünürlükten bağımsız boy)

void vertex() {
	px = VERTEX;
}

// sz: dokunun ekranda kapladığı alan (px), spd: hız (px/sn). Zaman doku boyunda sarılır: float taşmaz
vec4 rain_at(vec2 off, vec2 sz, float spd) {
	highp vec2 q = px + off;
	q.x += q.y * slant;
	return texture(rain_tex, vec2(q.x / sz.x, q.y / sz.y - fract(TIME * spd / sz.y)));
}

vec2 snow_at(vec2 off, float sz, float spd, float ph) {
	highp vec2 q = (px + off) / sz;
	highp float tt = fract(TIME * spd / sz);
	q.x += sin((q.y - tt) * 6.2831853 * 2.0 + ph) * 0.03 - fract(TIME * spd * slant / sz);
	return texture(snow_tex, vec2(q.x, q.y - tt)).rg;
}

void fragment() {
	float v;
	vec3 tint;
	if (mode < 0.5) {
		vec4 a = rain_at(vec2(0.0), vec2(176.0, 520.0), 760.0);
		vec4 b = rain_at(vec2(37.0, 210.0), vec2(300.0, 800.0), 1050.0);
		vec4 c = rain_at(vec2(71.0, 90.0), vec2(270.0, 640.0), 1450.0);
		float d = amount * 0.6;
		v = a.r * step(a.g, d) * 0.16 + b.r * step(b.g, d) * 0.22 + c.b * step(c.a, d) * 0.3;
		tint = mix(vec3(0.75, 0.8, 0.85), vec3(0.55, 0.6, 0.7), night);
	} else {
		vec2 a = snow_at(vec2(0.0), 176.0, 38.0, 0.0);
		vec2 b = snow_at(vec2(41.0), 288.0, 60.0, 2.0);
		vec2 c = snow_at(vec2(83.0), 480.0, 90.0, 4.0);
		float d = amount * 0.55;
		v = a.r * step(a.g, d) * 0.45 + b.r * step(b.g, d) * 0.6 + c.r * step(c.g, d) * 0.75;
		tint = mix(vec3(0.95, 0.96, 1.0), vec3(0.66, 0.7, 0.78), night);
	}
	tint = mix(tint, vec3(0.95, 0.97, 1.0), flash);
	COLOR = vec4(tint, clamp(v * (1.0 + 1.5 * flash), 0.0, 1.0));
}
