// Dioramanın arkasındaki boşluk: koyu, yavaş kayan sis ve deniz pusu.
shader_type canvas_item;
uniform float night = 1.0;
uniform vec4 day_top : source_color = vec4(0.42, 0.47, 0.52, 1.0);
uniform vec4 day_bot : source_color = vec4(0.18, 0.2, 0.22, 1.0);
uniform vec4 night_top : source_color = vec4(0.03, 0.04, 0.06, 1.0);
uniform vec4 night_bot : source_color = vec4(0.01, 0.012, 0.02, 1.0);

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y);
}
float fbm(vec2 p) { float v = 0.0; float a = 0.5; for (int i = 0; i < 3; i++) { v += a * noise(p); p *= 2.03; a *= 0.5; } return v; }

void fragment() {
	vec2 uv = UV;
	vec3 top = mix(day_top.rgb, night_top.rgb, night);
	vec3 bot = mix(day_bot.rgb, night_bot.rgb, night);
	vec3 c = mix(top, bot, uv.y);
	float f = fbm(uv * vec2(3.0, 5.0) + vec2(TIME * 0.012, TIME * 0.004));
	float f2 = fbm(uv * vec2(6.0, 9.0) - vec2(TIME * 0.02, 0.0));
	vec3 fogc = mix(vec3(0.55, 0.58, 0.6), vec3(0.14, 0.17, 0.22), night);
	c = mix(c, fogc, (f * 0.55 + f2 * 0.25) * (0.35 + 0.4 * uv.y));
	COLOR = vec4(c, 1.0);
}
