// Projektörün havada görünen ışık hüzmesi: içinde süzülen toz ve yağmur. Kesintide söner, siste koyulaşır.
shader_type canvas_item;
render_mode blend_add;
global uniform float night_amount;
global uniform vec4 weather;
uniform vec3 tone = vec3(1.0, 0.9, 0.74);
uniform float power = 0.1;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y);
}

void fragment() {
	// UV.x: lambadan uzaklık (0..1), UV.y: hüzmenin eni (-1..1), UV köşelerde eşit bölünsün diye renk kanalında genişlik taşınır
	float e = abs(UV.y / max(COLOR.r, 0.001));
	float core = exp(-e * e * 3.2) * (1.0 - smoothstep(0.75, 1.0, e));
	float fall = pow(1.0 - UV.x, 1.4) / (0.35 + UV.x * 2.2);
	float dust = 0.55 + 0.6 * noise(vec2(UV.x * 7.0 - TIME * 0.05, UV.y * 5.0 + TIME * 0.12)) * noise(vec2(UV.x * 17.0, UV.y * 13.0 - TIME * 0.2)) * 2.0;
	float a = core * fall * dust * power * night_amount * (1.0 - weather.z) * (1.0 + weather.x * 0.7);
	COLOR = vec4(tone * a, 1.0);
}
