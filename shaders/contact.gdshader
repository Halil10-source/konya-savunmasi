// Temas gölgesi (scripts/contact.gd): haritadaki torbanın, aracın ardında kalan kısmı görünmez.
shader_type canvas_item;

global uniform sampler2D map_depth;
global uniform sampler2D map_ground;
global uniform vec4 map_rect;
global uniform vec4 iso_params;       // cos e, sin e, dmin, drange

varying vec2 cpos;

void vertex() {
	cpos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

float at(sampler2D tex) {
	ivec2 sz = textureSize(tex, 0);
	vec4 t = texelFetch(tex, clamp(ivec2((cpos - map_rect.xy) / map_rect.zw * vec2(sz)), ivec2(0), sz - ivec2(1)), 0);
	return (floor(t.r * 255.0 + 0.5) * 256.0 + floor(t.g * 255.0 + 0.5)) / 65535.0 * iso_params.w + iso_params.z;
}

void fragment() {
	float a = COLOR.a;
	if (a < 0.004 || at(map_depth) < at(map_ground) - 12.0) { discard; }
	COLOR = vec4(0.008, 0.009, 0.014, a);
}
