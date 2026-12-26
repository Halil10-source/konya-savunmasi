// Ekran üstü: kenarlarda sis ve kararma (vinyet), gece yer sisi süzülür.
shader_type canvas_item;
uniform float night = 1.0;
uniform float strength = 1.0;
uniform float thick = 0.0;     // sisli gece: her yeri saran, süzülen yoğun sis
uniform float asp = 2.2;       // ekranın en/boy oranı
uniform float terr = 0.18;     // yükseltilmiş terasın kenarı (UV.x): sis denizi onun altında kalır
uniform vec4 lamp[4];          // sisi aydınlatan ışıklar: UV.xy, yarıçap (ekran boyu), güç
uniform vec3 lamp_c[4] : source_color;
uniform float bank = 0.0;      // caddenin uzak ucuna çökmüş sis duvarı: içinden gelen son anda seçilir
#include "res://shaders/tile.gdshaderinc"

void fragment() {
	vec2 uv = UV;
	vec2 c = uv - vec2(0.5, 0.48);
	float vig = smoothstep(0.42, 0.92, length(c * vec2(1.0, 1.2)));
	float f = tl_fbm3(uv * vec2(4.0, 6.0) + vec2(TIME * 0.025, sin(TIME * 0.05) * 0.2));
	float edge = clamp(vig + smoothstep(0.8, 1.0, uv.y) * 0.35, 0.0, 1.0);
	vec3 col = mix(vec3(0.6, 0.62, 0.64), vec3(0.12, 0.14, 0.19), night);
	// kenarda yoğun, gece her yerde hafif yer sisi
	float a = (edge * (0.26 + 0.38 * f) + night * 0.06 * f) * strength;
	col *= 1.0 - vig * 0.3 * night;
	if (thick > 0.001) {
		// yere çöken sis: kıvrılıp birbirine giren kümeler caddeden bu yana sürüklenir, aralarında seyrelir
		vec2 q = vec2(uv.x * asp, uv.y);
		vec2 w2 = vec2(tl_noise(q * 2.3 + TIME * 0.021), tl_noise(q.yx * 2.1 + 5.7 - TIME * 0.017)) - 0.5;
		float f2 = tl_fbm4(q * vec2(2.0, 3.3) + w2 * 1.5 + vec2(TIME * 0.060, TIME * 0.007));
		float f3 = tl_fbm4(q * vec2(4.7, 8.2) + w2 * 2.4 + vec2(TIME * 0.115, -TIME * 0.012));
		float f4 = tl_fbm3(q * vec2(14.0, 23.0) + w2 * 3.0 + vec2(TIME * 0.21, TIME * 0.03));
		float d = smoothstep(0.33, 0.60, f2 * 0.60 + f3 * 0.40);
		d = clamp(d * (0.78 + 0.50 * f4), 0.0, 1.0);
		float far = smoothstep(0.38, 1.0, uv.x + (0.5 - uv.y) * 0.18);
		float low = mix(0.42, 1.0, smoothstep(terr - 0.03, terr + 0.10, uv.x));
		float fa = thick * (0.17 + 0.60 * d + 0.24 * far) * low;
		vec3 fc = mix(vec3(0.60, 0.62, 0.64), mix(vec3(0.115, 0.135, 0.170), vec3(0.235, 0.260, 0.300), clamp(d * 0.75 + f4 * 0.35, 0.0, 1.0)), night);
		for (int i = 0; i < 4; i++) {      // lamba çevresindeki sis ışığı tutar
			vec2 r = (q - vec2(lamp[i].x * asp, lamp[i].y)) / max(lamp[i].z, 0.001);
			fc += lamp_c[i] * lamp[i].w * exp(-dot(r, r)) * (0.35 + 0.85 * d) * night;
		}
		col = mix(col, fc, clamp(fa / max(a + fa * (1.0 - a), 0.001), 0.0, 1.0));
		a = a + fa * (1.0 - a);
		if (bank > 0.001) {
			float w = smoothstep(0.50, 0.97, uv.x + (f2 - 0.5) * 0.34 + (f4 - 0.5) * 0.12 + (uv.y - 0.5) * 0.10);
			a += bank * w * (0.62 + 0.38 * d) * (1.0 - a);
			col = mix(col, mix(vec3(0.66, 0.68, 0.70), vec3(0.225, 0.245, 0.285), night) * (0.80 + 0.40 * d), w * bank);
		}
	}
	COLOR = vec4(col, clamp(a, 0.0, 0.85 + thick * 0.05));
}
