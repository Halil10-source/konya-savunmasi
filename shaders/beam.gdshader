// Projektörün havada görünen ışık hüzmesi: içinde süzülen toz ve yağmur. Kesintide söner, siste koyulaşır.
shader_type canvas_item;
render_mode blend_add;
global uniform float night_amount;
global uniform vec4 weather;
uniform vec3 tone = vec3(1.0, 0.9, 0.74);
uniform float power = 0.1;
uniform float fog = 0.0;       // sisli gece: ışık yere kadar görünür, içinden sis kümeleri geçer
uniform float root = 0.05;     // lamba camının yarı eni / hüzmenin ucundaki yarı en
uniform float hand = 0.0;      // 1: elde taşınan fener, kesintide de yanar

#include "res://shaders/tile.gdshaderinc"

void fragment() {
	// UV.x: lambadan uzaklık (0..1), UV.y: eksenden açıklık (uçtaki yarı ene göre); hüzme uzaklıkla düz orantılı genişler
	float e = abs(UV.y) / mix(root, 1.0, UV.x);
	float core = exp(-e * e * 3.2) * (1.0 - smoothstep(0.75, 1.0, e));
	float fall = pow(1.0 - UV.x, 1.5) / (0.62 + UV.x * 1.9);
	if (fog > 0.0) {
		core = mix(core, exp(-e * e * 2.1) * (1.0 - smoothstep(0.55, 1.0, e)), fog);
		float reach = (1.0 - smoothstep(0.50, 1.0, UV.x)) / (0.45 + 3.0 * UV.x);
		vec2 q = FRAGCOORD.xy * SCREEN_PIXEL_SIZE.y;
		float puff = tl_fbm4(q * vec2(4.7, 8.2) + vec2(TIME * 0.115, 0.0)) * 0.7 + tl_fbm3(q * vec2(13.0, 19.0) + vec2(TIME * 0.21, 0.0)) * 0.5;
		fall = mix(fall, reach * (0.25 + 1.5 * smoothstep(0.30, 0.85, puff)), fog);
	}
	fall *= mix(1.0, smoothstep(0.0, 0.10, UV.x), hand);      // el fenerinin camı çıplak beyaz çizgi olmasın
	float dust = 0.55 + 0.6 * tl_noise(vec2(UV.x * 7.0 - TIME * 0.05, UV.y * 5.0 + TIME * 0.12)) * tl_noise(vec2(UV.x * 17.0, UV.y * 13.0 - TIME * 0.2)) * 2.0;
	float a = core * fall * dust * power * night_amount * mix(1.0 - weather.z, 1.0, hand) * (1.0 + weather.x * 0.7);
	COLOR = vec4(tone * a, 1.0);
}
