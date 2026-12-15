// Ekran üstü: kenarlarda sis ve kararma (vinyet), gece yer sisi süzülür.
shader_type canvas_item;
uniform float night = 1.0;
uniform float strength = 1.0;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y);
}
float fbm(vec2 p) { float v = 0.0; float a = 0.5; for (int i = 0; i < 3; i++) { v += a * noise(p); p *= 2.07; a *= 0.5; } return v; }

void fragment() {
	vec2 uv = UV;
	vec2 c = uv - vec2(0.5, 0.48);
	float vig = smoothstep(0.35, 0.85, length(c * vec2(1.0, 1.25)));
	float f = fbm(uv * vec2(4.0, 6.0) + vec2(TIME * 0.025, sin(TIME * 0.05) * 0.2));
	float edge = clamp(vig * 1.2 + smoothstep(0.75, 1.0, uv.y) * 0.6, 0.0, 1.0);
	vec3 fogc = mix(vec3(0.6, 0.62, 0.64), vec3(0.12, 0.14, 0.19), night);
	float a = edge * (0.35 + 0.5 * f) * strength;
	// gece: hafif genel yer sisi
	a += night * 0.06 * f * strength;
	vec3 col = mix(fogc, vec3(0.0), vig * 0.3 * night);
	COLOR = vec4(col, clamp(a, 0.0, 0.85));
}
