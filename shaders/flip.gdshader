// Simülasyondan gelen kareler (patlama, ateş, alev, duman): iki kare arasında yumuşak geçiş, önçarpılmış alfa.
shader_type canvas_item;
render_mode blend_premul_alpha, unshaded;

#include "res://shaders/weather.gdshaderinc"

uniform vec2 grid = vec2(7.0, 6.0);
uniform float f0 = 0.0;
uniform float f1 = 0.0;
uniform float k = 0.0;
uniform float flip = 0.0;
uniform float fade = 1.0;       // tüm karenin sönmesi
uniform float body = 1.0;       // dumanın örtücülüğü (alfa); 0: yalnız ışık
uniform vec3 tint = vec3(1.0);
uniform float detail = 0.0;     // ince doku: simülasyon karesinin yumuşak yüzeyini kıvrım kıvrım böler
uniform float seed = 0.0;
uniform sampler2D noise_tex : repeat_enable, filter_linear;
uniform float crowd = 1.0;      // üst üste binen patlamalarda duman payı düşer: arkadaki zombi görünür kalır
uniform float dense = 0.0;      // alevin arkasını örtmesi: parlak yer zemini göstermez

varying vec4 md;

void vertex() {
	md = COLOR;     // modulate: sönme ve renk
}

vec4 cell(sampler2D t, vec2 uv, float f, vec2 px) {
	vec2 c = vec2(mod(f, grid.x), floor(f / grid.x));
	return texture(t, (c + clamp(uv, px, vec2(1.0) - px)) / grid);
}

void fragment() {
	vec2 uv = fract(UV * grid * 0.99999);
	if (flip > 0.5) { uv.x = 1.0 - uv.x; }
	vec2 px = TEXTURE_PIXEL_SIZE * grid * 0.6;
	float age = f0 + k;
	float ridge = 0.5;
	if (detail > 0.0) {
		vec2 nu = uv + vec2(seed, seed * 1.7 + age * 0.004);
		vec3 n = texture(noise_tex, nu).rgb;
		uv += (n.xy - 0.5) * 0.048 * detail;
		ridge = 1.0 - abs(2.0 * texture(noise_tex, nu + (n.xy - 0.5) * 0.03).b - 1.0);
	}
	vec4 c = mix(cell(TEXTURE, uv, f0, px), cell(TEXTURE, uv, f1, px), k);
	// kare kenarına değen duman keskin kesilmesin
	vec2 e = smoothstep(vec2(0.0), vec2(0.07), uv) * smoothstep(vec2(0.0), vec2(0.07), vec2(1.0) - uv);
	c *= e.x * e.y;
	// patlama topu çabuk soğur: yarım saniyede alev kapanır, geriye kıvrımlarından köz sızan koyu, tozlu duman kalır
	float keep = 1.0;
	vec3 smk = vec3(0.0);
	if (detail > 0.0) {
		float raw = max(0.0, c.r - c.b);
		float cool = smoothstep(6.0, 21.0, age);
		float crack = ridge * ridge * ridge;
		keep = mix(1.0, smoothstep(0.28, 0.74, raw * (0.62 + 0.95 * crack)) * (1.0 - smoothstep(20.0, 33.0, age)), cool);
		float g = c.b * 0.92 + raw * 0.2;
		smk = vec3(1.0, 0.91, 0.81) * g * mix(0.62 + 0.5 * ridge, 0.8 + 0.2 * ridge, smoothstep(14.0, 32.0, age)) * mix(1.0, 0.86, cool) + vec3(0.5, 0.2, 0.06) * raw * raw * (1.0 - cool) * 0.6;
	}
	// sıcak renk eğrisi: kızıldan turuncuya, çekirdekte sarı-beyaz (pembeye kaçmasın)
	float hot = clamp(c.r - c.b, 0.0, 1.0);
	c.g += hot * hot * 0.12;
	c.b *= 1.0 - 0.4 * hot;
	c.b = min(c.b, c.g * 0.9);      // ateşin aydınlattığı duman pembe değil, sıcak gri
	c.g = max(c.g, mix(c.g, c.r * 0.72, 0.35 * (1.0 - smoothstep(0.15, 0.45, hot))));
	float crest = smoothstep(0.42, 0.95, c.r);
	c.rgb *= mix(1.0, 0.66 + 0.56 * crest, smoothstep(0.1, 0.4, hot));      // kıvrım araları kararır, tepeler parlar
	if (detail > 0.0) {
		c.rgb *= mix(1.0, 0.34 + 1.05 * ridge * sqrt(ridge), smoothstep(0.12, 0.5, hot) * detail);
		float white = max(0.0, 1.0 - age / 6.0) * smoothstep(0.35, 0.9, c.r);     // ilk karelerde akkor
		c.rgb = mix(c.rgb, vec3(1.0, 0.9, 0.62) * max(c.a, white), white);
	}
	c.b = max(c.b, smoothstep(0.72, 1.05, c.g) * 0.4 * step(0.001, detail));     // en sıcak yer limon sarısı değil, krem
	c.rg += vec2(0.1, 0.13) * crest * dense;
	c.rgb = mix(smk * mix(vec3(1.0), vec3(0.4, 0.46, 0.58), weather.z), c.rgb, keep);
	c.a = max(c.a, smoothstep(0.08, 0.75, c.r) * dense);
	// alev sönünce duman tül gibi açılır: sokak ve zombiler arkasından seçilir
	float thin = detail > 0.0 ? mix(1.0, 0.46 * crowd, smoothstep(8.0, 24.0, age)) : 1.0;
	COLOR = vec4(c.rgb * tint * md.rgb, c.a * body) * fade * thin * md.a;
}
