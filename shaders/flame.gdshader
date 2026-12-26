// Ateş kareleri (tools/build_fire.py): dokuda renk değil ışık ölçüsü vardır, rengi film eğrisi verir.
// R kök(alev ışıması / 8), G kök(ateşin dumana vurduğu ışık / 8), B kök(göğün dumana vurduğu ışık), A örtme.
// Az ışık koyu kızıl, orta ışık turuncu, çok ışık sarı-beyaz olur. Alev haritadaki nesnelerin arkasında kalır.
shader_type canvas_item;
render_mode blend_premul_alpha, unshaded;

global uniform sampler2D map_depth;
global uniform vec4 map_rect;
global uniform vec4 iso_params;
global uniform float night_amount;
#include "res://shaders/weather.gdshaderinc"

uniform vec2 grid = vec2(7.0, 6.0);
uniform float f0 = 0.0;
uniform float f1 = 0.0;
uniform float k = 0.0;
uniform float flip = 0.0;
uniform float fade = 1.0;       // tümüyle sönme (duman dahil)
uniform float fuel = 1.0;       // yakıt azaldıkça alev incelir, delinir, diller kısalır
uniform float expo = 1.0;       // pozlama
uniform float body = 1.0;       // dumanın örtücülüğü
uniform float seed = 0.0;
uniform float sway = 1.0;       // döngü tekrarını bozan esinti (kare yüksekliğine göre)
uniform vec4 base = vec4(0.0, 0.0, 0.0, 0.0);   // x: ocağın derinliği, y: tuvaldeki dikey yeri, w: 1 ise derinlik sınaması
uniform float cut = 0.0;        // alevin dibi bu kadar piksel içinde belirir (camdan dışarı vuran diller)
uniform float jet = 0.0;         // 1: alev makinesinin huzmesi (soldaki namludan sağa akar, dikey alev biçimi uygulanmaz)
uniform float spread = 0.0;     // yere yayılan alevin dibi genişler (damla gibi sarkmaz)
uniform sampler2D noise_tex : repeat_enable, filter_linear;

varying vec4 md;
varying vec2 cpos;

void vertex() {
	md = COLOR;
	cpos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

float depth_at(ivec2 i, ivec2 sz) {
	vec2 t = texelFetch(map_depth, clamp(i, ivec2(0), sz - ivec2(1)), 0).rg;
	return (floor(t.r * 255.0 + 0.5) * 256.0 + floor(t.g * 255.0 + 0.5)) / 65535.0 * iso_params.w + iso_params.z;
}

vec2 cell(vec2 uv, float f, vec2 px) {
	vec2 c = vec2(mod(f, grid.x), floor(f / grid.x));
	return (c + clamp(uv, px, vec2(1.0) - px)) / grid;
}

void fragment() {
	vec2 uv = fract(UV * grid * 0.99999);
	vec2 q0 = uv;
	if (flip > 0.5) { uv.x = 1.0 - uv.x; }
	vec2 px = TEXTURE_PIXEL_SIZE * grid * 0.6;
	// ateşle birlikte yükselen ince kıvrımlar ve ağır esinti
	float up = 1.0 - uv.y;
	float tt = TIME + seed * 37.0;
	vec3 n1 = texture(noise_tex, vec2(uv.x * 0.9 + seed, uv.y * 0.7 + tt * 0.55)).rgb - 0.5;
	vec3 n2 = texture(noise_tex, vec2(uv.x * 2.6 - seed, uv.y * 1.9 + tt * 1.25)).rgb;
	uv.x += (n1.x * 0.055 + sin(tt * 1.7) * 0.012 + sin(tt * 2.9 + 1.0) * 0.008) * up * sway;
	uv += (n2.xy - 0.5) * vec2(0.014, 0.020);
	if (spread > 0.0) {
		float fh = max(0.0, base.y - cpos.y);
		uv.x = 0.5 + (uv.x - 0.5) / (1.0 + spread * exp(-fh / 9.0));
	}
	vec4 c = mix(texture(TEXTURE, cell(uv, f0, px)), texture(TEXTURE, cell(uv, f1, px)), k);
	vec2 e = smoothstep(vec2(0.0), vec2(0.09), uv) * smoothstep(vec2(0.0), vec2(0.05), vec2(1.0) - uv);
	// karenin kendi kenarı hiçbir zaman düz çizgi gibi görünmez: esinti alevi kaydırsa da sınır yerinde kalır; duman
	// benzetim kutusunun duvarında kesilmez, ortadan uzaklaştıkça öbek öbek dağılır
	vec2 e0 = smoothstep(vec2(0.0), vec2(0.07, 0.05), q0) * smoothstep(vec2(0.0), vec2(0.07, 0.02), vec2(1.0) - q0);
	float qx = abs(q0.x - 0.5) * 2.0;
	float ql = length(vec2(max(qx - 0.12, 0.0) / 0.72, max(0.50 - q0.y, 0.0) / 0.46));
	float puffs = 1.0 - smoothstep(0.35, 0.95, ql + n1.y * 0.95 + (n2.x - 0.5) * 0.36);
	float hi = smoothstep(0.22, 0.75, 1.0 - q0.y);      // alev yükseldikçe daralır
	float tongue = 1.0 - smoothstep(0.80 - 0.42 * hi, 1.0 - 0.16 * hi, qx + n1.z * 0.40 + (n2.y - 0.5) * 0.16);
	if (jet > 0.5) {
		// kutunun yalnız üstü, altı ve uzak ucu erir; namlu tarafı ince ve keskin başlar
		float far = 1.0 - smoothstep(0.70, 0.98, q0.x + n1.z * 0.22 + (n2.x - 0.5) * 0.10);
		c *= smoothstep(0.012, 0.022, q0.x) * far * smoothstep(0.0, 0.16, q0.y + n1.x * 0.10) * smoothstep(0.0, 0.08, 1.0 - q0.y);
	} else {
		c *= e.x * e.y * e0.x * e0.y;
		c *= vec4(tongue, sqrt(puffs), sqrt(puffs), puffs);
	}
	bool none = c.a + c.r + c.b < 0.012;        // boş yer: gerisi hesaplanmaz
	if (base.w > 0.5 && !none) {
		// ocağın dik düzlemi; ayak çizgisinin altında yerde öne yayılan alev
		float ce = iso_params.x; float se = iso_params.y;
		float h = (base.y - cpos.y) / ce;
		float fd = h > 0.0 ? base.x - h * se : base.x + h * ce * ce / se * 1.0;
		// dört komşu derinliğin karışımı: önündeki nesnenin kenarı basamaklı görünmez
		ivec2 sz = textureSize(map_depth, 0);
		vec2 tp = (cpos - map_rect.xy) / map_rect.zw * vec2(sz) - 0.5;
		ivec2 ti = ivec2(floor(tp));
		vec2 tf = smoothstep(0.0, 1.0, fract(tp));
		vec4 vis = smoothstep(vec4(-14.0), vec4(2.0), vec4(depth_at(ti, sz), depth_at(ti + ivec2(1, 0), sz), depth_at(ti + ivec2(0, 1), sz), depth_at(ti + ivec2(1, 1), sz)) - fd);
		c *= mix(mix(vis.x, vis.y, tf.x), mix(vis.z, vis.w, tf.x), tf.y);
	}
	if (cut > 0.0) {
		// dip düz bir çizgi değildir: dalgalanır, dilin iki ucunda yukarı kalkar
		float wv = texture(noise_tex, vec2(cpos.x * 0.011 + seed, seed * 3.1 + tt * 0.05)).g - 0.5;
		float ed = abs(uv.x - 0.5) * 2.0;
		c *= smoothstep(0.0, cut * 1.5, base.y - cpos.y + (n2.z - 0.5) * cut * 0.9 + wv * cut * 2.4 - ed * ed * ed * cut * 1.1);
	}
	if (none) {
		COLOR = vec4(0.0);
	} else {
	float L = c.r * c.r * 8.0;
	float g = c.g * c.g * 8.0;
	float sky = c.b * c.b;
	L *= 0.62 + 0.76 * n2.z;
	L = max(0.0, L * mix(0.35, 1.0, fuel) - (1.0 - fuel) * (0.25 + 2.2 * n1.z + 1.4 * up)) * smoothstep(0.0, 0.12, fuel);
	if (jet > 0.5) { L *= 1.15 + 1.1 * L + 0.9 * (1.0 - smoothstep(0.02, 0.40, q0.x)); }      // basınçlı yakıt: özü sarı beyaz, kıyıları turuncu
	else { L *= 0.90 + (0.35 + 1.25 * L) * (1.0 - smoothstep(0.06, 0.62, up + n1.z * 0.25)); }      // yakıtın buharlaştığı göbek en sıcak yer: sarı-beyaz; diller yükseldikçe turuncudan kızıla döner
	L *= expo * fade;
	float bd = body * (spread > 0.0 ? smoothstep(0.12, 0.62, up) : 1.0);      // yere yayılan ateşte is tepede toplanır, öndeki dil arkadakini kirletmez
	float sb = min(1.0, bd * 1.3);      // seyrelen duman ışığı da o kadar az geri verir (yoksa alevin içi gri-yeşil olur)
	vec3 lin = L * vec3(1.0, 0.27, 0.022) + g * vec3(0.050, 0.0165, 0.0040) * fade * fuel * sb + sky * sb * vec3(0.020, 0.021, 0.024) * fade * mix(5.0, 1.0, night_amount) * mix(1.0, 9.0, clamp(weather.w, 0.0, 1.0));
	vec3 col = pow(1.0 - exp(-lin), vec3(0.4545));
	// ışık doğrusal toplanır, ekran sRGB karıştırır: parlak alev altındaki zemini oransal kısar
	float lum = pow(1.0 - exp(-L), 0.4545);
	float hide = 1.0 - (sqrt(lum * lum + 0.09) - lum) / 0.3;
	hide = mix(lum, hide, 0.35);          // üst üste binen alevlerin kenarında koyu çizgi kalmaz
	float a = max(c.a * bd * fade, hide);
	COLOR = vec4(col * md.rgb, a) * md.a;
	}
}
