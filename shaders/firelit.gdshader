// Ateşin çevresine vuran ışık, hafif yollar:
//  baked  firelight.gdshader'ın bir kez hesaplanmış resmi (fx._bake_light); burada yalnız titremesi verilir
//  değilse yürüyen alev (yanan zombi, ceset): düz zeminde uzaklığa göre sönen ışık, haritanın kendi rengiyle
shader_type canvas_item;
render_mode blend_premul_alpha, unshaded;

global uniform sampler2D map_day;
global uniform vec4 map_rect;
global uniform float night_amount;

uniform bool baked = false;
uniform float power = 1.0;
varying vec2 cpos;

void vertex() {
	cpos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	vec3 c;
	if (baked) {
		c = texture(TEXTURE, UV).rgb;
	} else {
		vec2 e = UV * 2.0 - 1.0;
		float q = e.x * e.x * 3.8 + e.y * e.y * 4.6 + 0.12;
		vec2 a = abs(e);
		float att = 0.8 / (1.0 + 2.0 * q + q * q) * smoothstep(1.0, 0.55, a.x) * smoothstep(1.0, 0.55, a.y);
		vec3 alb = texture(map_day, (cpos - map_rect.xy) / map_rect.zw).rgb;
		alb = alb / (1.0 + 0.9 * max(alb.r, max(alb.g, alb.b)));
		c = (alb * 1.45 + 0.012) * vec3(1.0, 0.46, 0.14) * att;
	}
	c *= power * mix(0.35, 1.0, night_amount);
	COLOR = vec4(c, clamp(max(c.r, c.g) * 0.94, 0.0, 0.94));      // firelight.gdshader ile aynı: toplanmaz, örter
}
