// Ateşin çevresine vurduğu gerçek ışık: haritanın derinliğinden her noktanın yeri ve yüzünün yönü bulunur,
// gündüz rengi ateşin uzaklığına ve açısına göre aydınlanır. Yalnız ateşin çevresindeki küçük bir alanda çizilir.
shader_type canvas_item;
render_mode blend_premul_alpha, unshaded;

global uniform sampler2D map_depth;
global uniform sampler2D map_day;
global uniform vec4 map_rect;
global uniform vec4 iso_params;

uniform vec3 src = vec3(0.0);   // ışığın yeri: tuval x, yerde izleyiciye doğru v, yükseklik
uniform float reach = 90.0;     // yarı şiddet uzaklığı (px)
uniform float power = 1.0;
uniform vec3 tint = vec3(1.0, 0.46, 0.14);   // ateş; işaret fişeğinde kızıl

varying vec2 cpos;

void vertex() {
	cpos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

vec3 spot(ivec2 i, ivec2 sz) {
	i = clamp(i, ivec2(0), sz - ivec2(1));
	vec2 t = texelFetch(map_depth, i, 0).rg;
	float d = (floor(t.r * 255.0 + 0.5) * 256.0 + floor(t.g * 255.0 + 0.5)) / 65535.0 * iso_params.w + iso_params.z;
	vec2 p = map_rect.xy + (vec2(i) + 0.5) / vec2(sz) * map_rect.zw;
	return vec3(p.x, p.y * iso_params.y - d * iso_params.x, -(p.y * iso_params.x + d * iso_params.y));
}

void fragment() {
	ivec2 sz = textureSize(map_depth, 0);
	vec2 uv = (cpos - map_rect.xy) / map_rect.zw;
	ivec2 i = ivec2(uv * vec2(sz));
	vec3 o = spot(i, sz);
	vec3 dx = spot(i + ivec2(1, 0), sz) - o;
	vec3 dy = spot(i + ivec2(0, 1), sz) - o;
	vec3 n = normalize(cross(dy, dx) * vec3(1.0, 1.0, 1.0) + vec3(0.0, 0.0, 1e-4));
	n *= sign(n.y * iso_params.x + n.z * iso_params.y + 1e-5);        // yüz kameraya bakar
	vec3 l = src - o;
	float d2 = dot(l, l);
	float lam = clamp(dot(n, l) / sqrt(d2 + 40.0), 0.0, 1.0) * 0.85 + 0.15;
	float q = d2 / (reach * reach);
	float att = lam / (1.0 + 2.0 * q + q * q);
	vec2 e = abs(UV * 2.0 - 1.0);
	att *= smoothstep(1.0, 0.55, e.x) * smoothstep(1.0, 0.55, e.y);
	vec3 alb = texture(map_day, uv).rgb;
	alb = alb / (1.0 + 0.9 * max(alb.r, max(alb.g, alb.b)));      // açık renkli yüzler patlamasın
	vec3 c = (alb * 1.45 + 0.012) * tint * power * att;
	c = c / (1.0 + 0.55 * c.r);
	// ışıklar toplanmaz, birbirini örter: üst üste binen üç ateş kırmızıyı doyurup yeri sarı-yeşile çevirmez
	COLOR = vec4(c, clamp(max(c.r, c.g) * 0.94, 0.0, 0.94));
}
