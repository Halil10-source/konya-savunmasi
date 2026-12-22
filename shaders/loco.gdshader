// Final sahnesi: raylarda kayan tren katmanı. Trenin kendi derinlik görüntüsü (loco_depth, kalkıştaki konumda) kayılan
// yol kadar ötelenip sahne derinliğiyle karşılaştırılır: öndeki konteyner, direk, sandık treni gerçek biçimiyle örter.
shader_type canvas_item;

global uniform sampler2D map_depth;
global uniform sampler2D map_ground;
global uniform vec4 map_rect;
global uniform vec4 iso_params;

uniform sampler2D loco_depth : filter_nearest;
uniform vec2 off = vec2(0.0);       // trenin ekranda kaydığı yol (px)
uniform float moved_m = 0.0;        // kayılan yol (m)
uniform float ddepth = 0.0;         // ray boyunca 1 m'nin derinlik farkı
uniform float bias = 10.0;

varying vec2 cpos;

void vertex() {
	cpos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

ivec2 texel(sampler2D tex, vec2 p) {
	ivec2 sz = textureSize(tex, 0);
	vec2 uv = (p - map_rect.xy) / map_rect.zw;
	return clamp(ivec2(uv * vec2(sz)), ivec2(0), sz - ivec2(1));
}

float dec(vec2 v) {
	return (floor(v.x * 255.0 + 0.5) * 256.0 + floor(v.y * 255.0 + 0.5)) / 65535.0;
}

void fragment() {
	vec4 col = COLOR;
	float scene = dec(texelFetch(map_depth, texel(map_depth, cpos), 0).rg) * iso_params.w + iso_params.z;
	vec2 ld = texelFetch(loco_depth, ivec2(UV * vec2(textureSize(loco_depth, 0))), 0).rg;
	float mine;
	if (ld.x > 0.99) {      // yere düşen gölge: zemin derinliği
		mine = dec(texelFetch(map_ground, texel(map_ground, cpos), 0).rg) * iso_params.w + iso_params.z;
	} else {
		mine = dec(ld) * iso_params.w + iso_params.z + moved_m * ddepth;
	}
	if (scene < mine - bias) {
		discard;
	}
	COLOR = col;
}
