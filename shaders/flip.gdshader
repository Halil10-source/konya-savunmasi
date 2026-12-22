// Simülasyondan gelen kareler (patlama, ateş, alev, duman): iki kare arasında yumuşak geçiş, önçarpılmış alfa.
shader_type canvas_item;
render_mode blend_premul_alpha, unshaded;

uniform vec2 grid = vec2(7.0, 6.0);
uniform float f0 = 0.0;
uniform float f1 = 0.0;
uniform float k = 0.0;
uniform float flip = 0.0;
uniform float fade = 1.0;       // tüm karenin sönmesi
uniform float body = 1.0;       // dumanın örtücülüğü (alfa); 0: yalnız ışık
uniform vec3 tint = vec3(1.0);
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
	vec4 c = mix(cell(TEXTURE, uv, f0, px), cell(TEXTURE, uv, f1, px), k);
	// kare kenarına değen duman keskin kesilmesin
	vec2 e = smoothstep(vec2(0.0), vec2(0.07), uv) * smoothstep(vec2(0.0), vec2(0.07), vec2(1.0) - uv);
	c *= e.x * e.y;
	// sıcak renk eğrisi: kızıldan turuncuya, çekirdekte sarı-beyaz (pembeye kaçmasın)
	float hot = clamp(c.r - c.b, 0.0, 1.0);
	c.g += hot * hot * 0.12;
	c.b *= 1.0 - 0.4 * hot;
	float crest = smoothstep(0.42, 0.95, c.r);
	c.rgb *= mix(1.0, 0.66 + 0.56 * crest, smoothstep(0.1, 0.4, hot));      // kıvrım araları kararır, tepeler parlar
	c.rg += vec2(0.1, 0.13) * crest * dense;
	c.a = max(c.a, smoothstep(0.08, 0.75, c.r) * dense);
	COLOR = vec4(c.rgb * tint * md.rgb, c.a * body) * fade * md.a;
}
