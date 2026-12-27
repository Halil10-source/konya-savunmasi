// Hikâye karesi: durağan resmin önünde yaşayan hava (toz, kar, yağmur, kıvılcım), ışık seviyesi, yazı için alttan koyulaşma.
shader_type canvas_item;

uniform int fx = 0;            // 0 yok, 1 toz, 2 kar, 3 yağmur, 4 kıvılcım
uniform float lit = 1.0;       // resmin ışığı
uniform float flick = 0.0;     // elektrik titremesi
uniform float asp = 2.0;
uniform float side = 0.0;      // bölüm adı varken sol taraf koyulaşır

float h1(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }

float flakes(vec2 uv, float n, vec2 v, float r, float dens) {
	vec2 q = uv * n + v * TIME;
	vec2 c = floor(q);
	vec2 f = fract(q) - 0.5;
	float a = h1(c);
	vec2 o = (vec2(h1(c + 7.1), h1(c + 3.7)) - 0.5) * 0.7;
	o.x += 0.12 * sin(TIME * (0.6 + a) + a * 40.0);
	return smoothstep(r, r * 0.25, length(f - o)) * step(1.0 - dens, a) * (0.4 + 0.6 * h1(c + 1.3));
}

float drops(vec2 uv, float n, float sp, float dens) {
	vec2 q = vec2((uv.x + uv.y * 0.12) * n, uv.y * n * 0.09 - TIME * sp);
	vec2 c = floor(q);
	vec2 f = fract(q);
	float a = h1(c);
	return smoothstep(0.09, 0.0, abs(f.x - 0.2 - 0.6 * h1(c + 5.0))) * smoothstep(0.0, 0.5, f.y) * smoothstep(1.0, 0.75, f.y) * step(1.0 - dens, a);
}

void fragment() {
	vec4 t = texture(TEXTURE, UV);
	vec3 col = t.rgb;
	float fl = 1.0 - flick * step(0.62, h1(vec2(floor(TIME * 11.0), 3.0))) * 0.55;
	col *= lit * fl;
	vec2 uv = vec2(UV.x * asp, UV.y);
	if (fx == 1) {
		float d = flakes(uv, 9.0, vec2(0.10, 0.05), 0.035, 0.45) + 0.6 * flakes(uv + 3.7, 17.0, vec2(-0.07, 0.09), 0.05, 0.4);
		col += vec3(0.9, 0.78, 0.6) * d * 0.16 * (0.25 + dot(col, vec3(0.6)));
	} else if (fx == 2) {
		float d = flakes(uv, 7.0, vec2(-0.5, -0.55), 0.06, 0.6) + 0.75 * flakes(uv + 1.3, 14.0, vec2(-0.8, -0.95), 0.07, 0.6) + 0.5 * flakes(uv + 5.1, 27.0, vec2(-1.2, -1.5), 0.09, 0.55);
		col = mix(col, vec3(0.9, 0.93, 1.0), clamp(d, 0.0, 1.0) * 0.55);
	} else if (fx == 3) {
		float d = drops(uv, 34.0, 2.6, 0.45) + 0.6 * drops(uv + 2.0, 60.0, 3.4, 0.4);
		col += vec3(0.62, 0.72, 0.85) * d * 0.13;
	} else if (fx == 4) {
		float d = flakes(uv, 10.0, vec2(0.12, 0.5), 0.03, 0.3) + flakes(uv + 2.2, 19.0, vec2(-0.1, 0.8), 0.04, 0.22);
		col += vec3(1.0, 0.45, 0.12) * d * 0.9;
	}
	// kenar ve alt karartma
	vec2 s = SCREEN_UV - 0.5;
	col *= 1.0 - 0.55 * smoothstep(0.28, 0.85, length(s * vec2(1.05, 1.15)));
	col *= 1.0 - 0.72 * smoothstep(0.56, 0.98, SCREEN_UV.y);
	col *= 1.0 - side * 0.66 * smoothstep(0.52, 0.06, SCREEN_UV.x) * smoothstep(0.02, 0.35, SCREEN_UV.y) * smoothstep(1.0, 0.7, SCREEN_UV.y);
	col += (h1(UV * vec2(911.0, 733.0) + fract(TIME) * 7.0) - 0.5) * 0.022;      // film greni
	COLOR = vec4(max(col, vec3(0.0)), 1.0);
}
