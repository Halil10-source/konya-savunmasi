// Yol savaşının treni: gündüz çizimi, ay ışığı ve lambalarının kendi üstüne vuran ışığı.
shader_type canvas_item;
global uniform float night_amount;
#include "res://shaders/weather.gdshaderinc"
#include "res://shaders/fxlight.gdshaderinc"
uniform sampler2D lamps : filter_linear_mipmap, hint_default_black;
uniform vec4 box;                     // lamba çiziminin tuvaldeki yeri (tekerler de ondan okur)
uniform vec3 moon = vec3(0.22, 0.27, 0.40);
uniform vec3 day_tint = vec3(1.0);
uniform float lamp_k = 1.0;
varying vec2 p;

void vertex() { p = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy; }

void fragment() {
	vec4 t = texture(TEXTURE, UV, -0.5);
	vec3 d = t.rgb * mix(1.0, 0.72, weather.x);
	vec3 l = texture(lamps, (p - box.xy) / box.zw).rgb * lamp_k;
	vec3 nc = wx_night(d * moon + l, d);
	nc += (d * 1.15 + 0.02) * fx_light_map(p);
	COLOR = vec4(mix(d * day_tint, nc, night_amount), t.a);
}
