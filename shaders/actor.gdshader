// Haritadaki karakterler, barikatlar ve yer işaretleri için derinlik testi ve gece ışığı.
// Harita Blender'da render edildiği için ağaç, duvar, bina gibi engeller ayrı obje değil; bunun yerine
// render'ın derinlik görüntüsü (map_depth) ile her pikselin derinliği karşılaştırılır.
shader_type canvas_item;

global uniform sampler2D map_depth;   // RG = sahne derinliği (16 bit: R yüksek, G düşük bayt)
global uniform sampler2D map_ground;  // RG = sadece zemin derinliği (ağaç, araç, bina yok)
global uniform sampler2D map_day : filter_linear_mipmap;
global uniform sampler2D map_night : filter_linear_mipmap;
global uniform sampler2D map_lit : filter_linear, repeat_disable;   // karakter ışığı (maplight.gdshaderinc)
global uniform vec4 map_rect;         // görüntünün tuvaldeki sol üstü ve boyu
global uniform vec4 iso_params;       // cos e, sin e, dmin, drange
global uniform float night_amount;
#include "res://shaders/weather.gdshaderinc"
#include "res://shaders/fxlight.gdshaderinc"

uniform float foot_z = 0.0;           // ayağın bastığı zemin yüksekliği (px)
uniform float deck = 0.0;             // 1: kule/teras döşemesinde: ayak çizgisinin altı da foot_z düzlemindedir
uniform float decal = 0.0;            // 1: yere çizilen işaret (kan, ceset)
uniform vec4 xray_color : source_color = vec4(1.0, 0.86, 0.45, 0.5);
uniform float xray = 1.0;             // engel arkasında silüet göster
uniform float bias = 12.0;
uniform float shadow = 0.0;           // 1: güneş gölgesi (siyah, yarı saydam, zemin gibi test)
uniform float shadow_alpha = 0.42;
uniform float min_light = 0.4;        // gecede en az aydınlanma
uniform vec3 lamp = vec3(0.0);        // zemin ışık haritasında olmayan yerin kendi lambası (kule döşemesi); elektrik kesilince söner
uniform float rim = 0.0;              // gece ay ışığı kenar parlaklığı (görünürlük)
uniform vec4 flash : source_color = vec4(1.0, 1.0, 1.0, 0.0);   // isabet parlaması / yanma rengi

uniform vec4 cell = vec4(0.0);        // döner silah: atlastaki kendi karesi (x, y, en, boy); 0: düz çizim
uniform vec4 turn = vec4(0.0);        // namlu dönüşü: eksen x, y (çapaya göre doku pikseli), karedeki açı, eklenecek açı

varying vec2 cpos;
varying vec2 foot;
varying vec2 lp;

void vertex() {
	lp = VERTEX;
	cpos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	foot = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xy;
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
	vec4 col = COLOR;   // Godot 4: COLOR zaten doku rengi × modulate
	if (cell.z > 0.0) {
		// sayfadaki yön ile gerçek yön arasındaki fark: kalkanın önündeki namlu eksende döner, mürettebat yerinde kalır
		vec2 dv = lp - turn.xy;
		float c = cos(turn.w); float s = sin(turn.w);
		vec2 r = vec2(c * dv.x + s * dv.y, c * dv.y - s * dv.x);
		vec2 ax = vec2(cos(turn.z), sin(turn.z));
		float fw = dot(r, ax);
		float w = smoothstep(3.0, 24.0, fw) * (1.0 - smoothstep(16.0, 34.0, r.y - ax.y * fw));
		c = cos(turn.w * w); s = sin(turn.w * w);
		vec2 q = UV / TEXTURE_PIXEL_SIZE + vec2(c * dv.x + s * dv.y, c * dv.y - s * dv.x) - dv;
		vec2 e = step(cell.xy, q) * step(q, cell.xy + cell.zw);
		col = texture(TEXTURE, q * TEXTURE_PIXEL_SIZE) * e.x * e.y;
	}
	float ce = iso_params.x;
	float se = iso_params.y;
	vec4 d = texelFetch(map_depth, texel(map_depth, cpos), 0);
	float scene = dec(d.r, d.g) * iso_params.w + iso_params.z;
	float mine;
	// ayak çizgisinin altındaki pikseller (yere düşen gölge) zemin gibi test edilir
	if (deck > 0.5 && cpos.y > foot.y) {
		mine = -(ce * cpos.y / se + foot_z / se);
	} else if (decal > 0.5 || shadow > 0.5 || cpos.y > foot.y + 1.0) {
		vec4 g = texelFetch(map_ground, texel(map_ground, cpos), 0);
		mine = dec(g.r, g.g) * iso_params.w + iso_params.z;
	} else {
		float fd = -(ce * foot.y / se + foot_z / se);
		float h = max(0.0, (foot.y - cpos.y) / ce);
		mine = fd - h * se;
	}
	bool hidden = scene < mine - bias;
	if (shadow > 0.5) {
		if (hidden) { discard; }
		COLOR = vec4(0.0, 0.0, 0.0, col.a * shadow_alpha * (1.0 - night_amount * 0.8));
	} else {
	col.rgb = mix(col.rgb, flash.rgb, flash.a);
	if (night_amount > 0.001) {
		vec2 fuv = (foot - map_rect.xy) / map_rect.zw;
		if (decal > 0.5) {
			fuv = (cpos - map_rect.xy) / map_rect.zw;
		}
		vec3 dc = vec3(0.4);
		vec3 nc;
		if (decal > 0.5) {
			dc = textureLod(map_day, fuv, 3.5).rgb;
			nc = textureLod(map_night, fuv, 3.5).rgb;
		} else {
			nc = textureLod(map_lit, fuv, 0.0).rgb;
			nc *= nc * 1.6 * dc;
		}
		nc = wx_night(nc, dc);
		float ld = dot(dc, vec3(0.3, 0.59, 0.11));
		float ln = dot(nc, vec3(0.3, 0.59, 0.11));
		float f0 = ln / max(ld, 0.04) * 1.25;
		// elektrik kesintisinde en az aydınlanma da düşer; ışığın rengi gerçek ışığa göre seçilir (karanlıkta soğuk)
		float f = clamp(f0, mix(min_light, min(min_light, 0.46), weather.z), 1.35);
		vec3 tint = mix(vec3(0.62, 0.72, 1.0), vec3(1.0, 0.82, 0.62), clamp(min(f, max(f0, 0.4)) * 1.4 - 0.15, 0.0, 1.0));
		vec3 alb = col.rgb;
		if (decal > 0.5) {      // yerdeki iz yolun aldığı ışığı aynen alır: rengi ve koyuluğu çevresinden ayrılmaz
			tint = clamp(nc / max(dc, vec3(0.10)), vec3(0.03), vec3(1.7)); f = 1.0;
			// kopan taş ve toz yolun kendi malzemesidir: çukurun kenarı da kaldırımın, asfaltın renginde olur
			col.rgb = mix(col.rgb, dot(col.rgb, vec3(0.3, 0.59, 0.11)) * dc / max(ld, 0.04), 0.75);
		}
		vec3 lit = max(tint * f, lamp * (1.0 - weather.z));
		col.rgb *= mix(vec3(1.0), lit, night_amount);
		col.rgb += alb * fx_light(decal > 0.5 ? cpos : foot) * night_amount;
		if (rim > 0.0 && decal < 0.5) {
			vec2 px = TEXTURE_PIXEL_SIZE * 2.5;
			float up = texture(TEXTURE, UV - vec2(0.0, px.y)).a;
			float lf = texture(TEXTURE, UV - vec2(px.x, 0.0)).a;
			float rt = texture(TEXTURE, UV + vec2(px.x, 0.0)).a;
			float edge = clamp((1.0 - up) * 0.8 + (1.0 - min(lf, rt)) * 0.6, 0.0, 1.0) * col.a;
			col.rgb += vec3(0.5, 0.62, 0.85) * edge * rim * night_amount * (1.0 - clamp(f - 0.6, 0.0, 1.0));
		}
	}
	if (hidden) {
		if (xray > 0.5 && decal < 0.5 && col.a > 0.9) {
			col = vec4(xray_color.rgb, xray_color.a * col.a);
		} else {
			discard;
		}
	}
	COLOR = col;
	}
}
