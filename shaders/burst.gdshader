// Bomba patlaması: simülasyondan gelen toz-toprak kareleri. Alev yalnız ilk iki üç karede, dumanın içinde bir parlamadır.
// Toz dağılırken önce kenarları erir; sokak ve zombiler arkasından seçilir.
shader_type canvas_item;
render_mode blend_premul_alpha, unshaded;

global uniform sampler2D map_day;
global uniform sampler2D map_night;
global uniform vec4 map_rect;
global uniform vec4 iso_params;
global uniform float night_amount;
#include "res://shaders/maplight.gdshaderinc"

uniform vec2 grid = vec2(6.0, 6.0);
uniform float f0 = 0.0;
uniform float f1 = 0.0;
uniform float k = 0.0;
uniform float flip = 0.0;
uniform float fade = 1.0;
uniform float crowd = 1.0;
uniform float seed = 0.0;
uniform sampler2D noise_tex : repeat_enable, filter_linear;

varying vec4 md;
varying flat vec3 lamp;             // patladığı yerin ışığı: lamba altında sıcak ve açık, karanlık köşede koyu

void vertex() {
	md = COLOR;
	lamp = vec3(1.15);
	if (night_amount > 0.001) {
		vec3 tint; vec3 dir; float dk; vec3 haze;
		map_light((MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xy, iso_params.x, iso_params.y, tint, dir, dk, haze);
		float l = dot(tint, vec3(0.3, 0.59, 0.11));
		lamp = mix(vec3(l), tint, 0.6) / max(l, 0.02) * clamp(0.46 + 0.9 * l, 0.46, 1.4);
	}
}

vec2 cell(vec2 uv, float f, vec2 px) {
	vec2 c = vec2(mod(f, grid.x), floor(f / grid.x));
	return (c + clamp(uv, px, vec2(1.0) - px)) / grid;
}

void fragment() {
	vec2 uv = fract(UV * grid * 0.99999);
	vec2 q0 = uv;
	if (flip > 0.5) { uv.x = 1.0 - uv.x; }
	vec2 px = TEXTURE_PIXEL_SIZE * grid * 0.6;
	float age = f0 + k;
	vec3 n = texture(noise_tex, uv * 1.3 + vec2(seed, seed * 1.7 - age * 0.003)).rgb;
	float grow = smoothstep(1.0, 14.0, age);
	uv += (n.xy - 0.5) * 0.035 * grow;
	vec4 c = mix(texture(TEXTURE, cell(uv, f0, px)), texture(TEXTURE, cell(uv, f1, px)), k);
	vec2 e = smoothstep(vec2(0.0), vec2(0.06), uv) * smoothstep(vec2(0.0), vec2(0.06), vec2(1.0) - uv) * smoothstep(vec2(0.0), vec2(0.03), q0) * smoothstep(vec2(0.0), vec2(0.03), vec2(1.0) - q0);
	c *= e.x * e.y;
	float a = c.a;
	vec3 col = c.rgb / max(a, 0.02);                       // önçarpımı aç: renk ve örtücülük ayrı işlenir
	float hot = clamp((c.r - c.b) * 1.6 - 0.35, 0.0, 1.0) * (1.0 - smoothstep(2.0, 6.0, age));
	// tozun kendi rengi: kurşuni toprak; güneşli değil, gece lambası altında
	float g = dot(col, vec3(0.36, 0.44, 0.2));
	vec3 dust = mix(vec3(g), col, 0.75) * vec3(1.0, 0.93, 0.84) * lamp;
	dust *= 0.86 + 0.34 * (n.z - 0.5) * 2.0 * grow;
	dust *= mix(vec3(1.0), vec3(0.42, 0.5, 0.66), weather.z);
	dust = mix(dust, dust * 1.5 + 0.12, clamp(weather.w, 0.0, 1.0));
	// kenardan erime
	float wear = 1.0 - fade;
	a *= smoothstep(wear * 0.75 - 0.16, wear * 0.75 + 0.2, a * (0.55 + 0.9 * n.y));
	a *= mix(0.96, 0.72 * crowd, smoothstep(6.0, 22.0, age)) * smoothstep(0.0, 0.35, fade);
	vec3 fire = vec3(1.0, 0.66, 0.3) * hot * hot + vec3(1.0, 0.92, 0.75) * hot * hot * hot * (1.0 - smoothstep(0.0, 2.5, age));
	COLOR = vec4(dust * a * (1.0 - hot * 0.6) + fire * step(0.002, c.a), a) * md.a;
}
