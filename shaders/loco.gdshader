// Final sahnesi: raylarda kayan tren katmanı. Tren, ön yüzünden geçen dikey düzlem kabul edilip
// her pikselin derinliği sahne derinliğiyle karşılaştırılır (öndeki kum torbası, fener treni örter);
// blok kenarını (diorama kesiti) geçen kısım kesilir.
shader_type canvas_item;

global uniform sampler2D map_depth;
global uniform sampler2D map_ground;
global uniform vec4 map_rect;
global uniform vec4 iso_params;

uniform vec2 off = vec2(0.0);       // trenin ekranda kaydığı yol (px)
uniform vec2 face0 = vec2(0.0);     // ön yüz çizgisinin yerel x=0 noktası (ekran)
uniform vec2 dx = vec2(38.0, 6.0);  // yerel x boyunca 1 m (ekran px)
uniform float moved_m = 0.0;        // kayılan yol (m)
uniform float cut_m = 14.0;         // blok kenarı (yerel x, m)
uniform float bias = 12.0;

varying vec2 cpos;

void vertex() {
	cpos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

ivec2 texel(sampler2D tex, vec2 p) {
	ivec2 sz = textureSize(tex, 0);
	vec2 uv = (p - map_rect.xy) / map_rect.zw;
	return clamp(ivec2(uv * vec2(sz)), ivec2(0), sz - ivec2(1));
}

float dec(float hi, float lo) {
	return (floor(hi * 255.0 + 0.5) * 256.0 + floor(lo * 255.0 + 0.5)) / 65535.0;
}

void fragment() {
	vec4 col = COLOR;
	float ce = iso_params.x;
	float se = iso_params.y;
	vec2 q = cpos - off;
	float t = (q.x - face0.x) / dx.x;          // pikselin yerel x'i (kalkıştaki konumda)
	if (t + moved_m > cut_m) {
		discard;
	}
	vec2 foot = face0 + off + t * dx;
	float scene = dec(texelFetch(map_depth, texel(map_depth, cpos), 0).r, texelFetch(map_depth, texel(map_depth, cpos), 0).g) * iso_params.w + iso_params.z;
	float mine;
	if (cpos.y > foot.y + 1.0) {
		vec4 g = texelFetch(map_ground, texel(map_ground, cpos), 0);
		mine = dec(g.r, g.g) * iso_params.w + iso_params.z;
	} else {
		float fd = -(ce * foot.y / se);
		float h = max(0.0, (foot.y - cpos.y) / ce);
		mine = fd - h * se;
	}
	if (scene < mine - bias) {
		discard;
	}
	COLOR = col;
}
