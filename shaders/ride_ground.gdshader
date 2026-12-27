// Yol savaşının akan arazisi: 64 metrelik dikişsiz şerit trenin altından sağa kayar. Lambalar trene bağlıdır, yerinde durur:
// taşlar ışığın içinden geçer. Kabartı, lamba ışığının geldiği yöne göre taşı, rayı ve tümseği gölgeler.
shader_type canvas_item;
global uniform float night_amount;
global uniform vec4 map_rect;
uniform sampler2D lamp : filter_linear, repeat_disable;      // map_lit'in kesirli ve yumuşak hâli: 8 bitlik haritanın eğimi basamaklıdır, ışığın solduğu yerde zemin kare kare görünür
#include "res://shaders/weather.gdshaderinc"
#include "res://shaders/fxlight.gdshaderinc"
uniform sampler2D strip : filter_linear_mipmap, repeat_enable;
uniform sampler2D relief : filter_linear_mipmap, repeat_enable, hint_default_black;
uniform sampler2D water : filter_linear, repeat_enable, hint_default_black;
uniform float off = 0.0;              // kat edilen yol (tuval birimi, 0..len)
uniform float len = 2560.0;
uniform float smear = 3.0;            // bir karelik pozlamada kayan yol: hareket bulanıklığı
uniform vec3 moon = vec3(0.22, 0.27, 0.40);
uniform vec3 day_tint = vec3(1.0);    // günün ışığı (kurşuni şafak, kızıl akşam)
uniform float dark_far = 0.0;         // uzak uç: tren geride bıraktığı karanlığa bakar
varying vec2 p;

void vertex() { p = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy; }

vec3 lit(vec2 q) { return max(textureLod(lamp, (q - map_rect.xy) / map_rect.zw, 0.0).rgb - moon, vec3(0.0)); }      // haritada ay da vardır

void fragment() {
	vec2 uv = vec2((p.x - off) / len, UV.y);
	float b = smear / len / 3.0;
	vec3 d = (texture(strip, uv, -0.4).rgb * 1.4 + texture(strip, uv - vec2(b, 0.0), -0.4).rgb + texture(strip, uv + vec2(b, 0.0), -0.4).rgb) / 3.4;
	vec2 n = texture(relief, uv).rg * 2.0 - 1.004;
	float w = texture(water, uv).r;
	float rough = clamp(1.0 - dot(n, n) * 1.4, 0.0, 1.0);
	if (weather.x > 0.001) {      // ıslak zemin: koyulaşır, düz yeri göğü soluk yansıtır
		float fl = pow(rough, 6.0) * weather.x * (1.0 - w);
		d = mix(d, d * (vec3(0.52, 0.54, 0.58) + d * 0.5), weather.x);
		float pud = smoothstep(0.55, 0.75, tl_fbm3(vec2(p.x - off, p.y * 1.75) * 0.016)) * fl;
		d += mix(vec3(0.15, 0.165, 0.18), vec3(0.018, 0.024, 0.040), night_amount) * (fl * 0.5 + pud * 1.4);
	}
	vec3 day = d * day_tint * (1.0 + 0.55 * dot(n, vec2(-0.62, -0.45)) * (1.0 - w));      // alçak güneş sol arkadan sıyırır
	if (w > 0.02) {      // deniz: kırışıklar yürür, sırtları göğü yakalar
		vec2 g = vec2(p.x - off, p.y * 1.75);
		float r = tl_fbm3(g * vec2(0.030, 0.085) + vec2(TIME * 0.22, TIME * 0.34)) + 0.6 * tl_fbm3(g * vec2(0.071, 0.190) - vec2(TIME * 0.31, -TIME * 0.42));
		float gl = pow(clamp(r - 0.42, 0.0, 1.0), 2.0) * w;
		day += vec3(0.50, 0.54, 0.58) * gl;
		d += vec3(0.35, 0.40, 0.48) * gl;
	}
	// gece: ay ve trenin lambaları
	vec3 la = lit(p);
	vec2 gr = vec2(dot(lit(p + vec2(24.0, 0.0)) - lit(p - vec2(24.0, 0.0)), vec3(0.33)), dot(lit(p + vec2(0.0, 16.0)) - lit(p - vec2(0.0, 16.0)), vec3(0.5)));
	float gm = length(gr);
	gr /= max(gm, 0.05);
	float sh = clamp(1.0 + 1.4 * dot(n, gr), 0.15, 2.0);
	float ms = 1.0 + 0.8 * dot(n, vec2(0.35, -0.7));
	vec3 nc = wx_night(d * (moon * ms + la * sh), d);
	nc += (d * 1.15 + 0.02) * fx_light_map(p);
	vec3 c = mix(day, nc, night_amount);
	c *= 1.0 - dark_far * smoothstep(300.0, 760.0, p.x) * night_amount;
	COLOR = vec4(c, 1.0);
}
