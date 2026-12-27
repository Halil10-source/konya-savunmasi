// Sıkı paketli insan/zombi sayfaları (tools/pack_sheets.py): iki kare arasında akış haritasıyla ara kare üretir,
// haritadan türetilen ışıkla (yön + renk) normal haritasına göre gölgeler, kopan uzuvları keser, yaraları boyar.
// Aynı malzeme hem gövdeyi hem yere düşen gölgeyi çizer: gölge düğümünün y ölçeği x'ten %1 büyüktür.
shader_type canvas_item;

global uniform sampler2D map_depth;
global uniform sampler2D map_ground;
global uniform sampler2D map_day;
global uniform sampler2D map_night;
global uniform vec4 map_rect;
global uniform vec4 iso_params;       // cos e, sin e, dmin, drange
global uniform float night_amount;
#include "res://shaders/maplight.gdshaderinc"

uniform sampler2D aux_tex : filter_linear, repeat_disable;     // yarı çöz.: RG normal, B kolun arkasındaki gövdenin parlaklığı
uniform sampler2D code_tex : filter_nearest, repeat_disable;   // yarı çöz.: uzuv kodu (sıkıştırılmaz)
uniform sampler2D flow_tex : filter_linear, repeat_disable;    // çeyrek çöz.: RG akış
uniform vec4 ra;                      // A karesi: atlasta x, y, genişlik, yükseklik
uniform vec4 rb;
uniform vec4 oab;                     // A ve B karelerinin çapaya göre sol üstü
uniform float k = 0.0;                // A -> B geçişi
uniform float flow_on = 0.0;
uniform vec4 twa = vec4(0.0);         // nişan dönüşü: omuz x, y, silahın kare içindeki açısı, eklenecek açı (A ve B karesi)
uniform vec4 twb = vec4(0.0);
uniform float foot_z = 0.0;
uniform float bias = 12.0;
// penceredeki adam: x sol pervazın kenarı, y denizliğin oradaki ekran yüksekliği, z denizliğin eğimi, w tüfeğin torbaya
// dayandığı yer. Gövde ve bacak denizliğin ardında kalır, kollar üstüne uzanır, tüfek dışarı çıkar; w >= 1e8: kapalı
uniform vec4 sill = vec4(0.0, 0.0, 0.0, 1e9);
uniform vec2 over_l = vec2(0.0);      // duvar üstü parçası: duvarın yüksekliği (px), tüfek boyunca eğimi
uniform float min_light = 0.34;
uniform float rim = 0.0;              // kenar ışığı (kahraman): karanlıkta gövdenin sınırı seçilir
uniform vec4 flash : source_color = vec4(1.0, 1.0, 1.0, 0.0);      // isabet anı / üstündeki alev: gövdeyi boyamaz, kendi dokusunu bir an aydınlatır
uniform float dim = 1.0;      // yerde yatan ceset: toza kana bulanır, koyulaşır
uniform float sat = 1.22;             // renk doygunluğu: ölülerin giysisi solmuş, kir tutmuştur
uniform vec3 tone = vec3(1.0);        // bireysel renk farkı
uniform vec4 cloth = vec4(1.0, 1.0, 1.0, 0.0);   // kıyafet farkı: boya rengi (parlaklığı 1), boya payı; yüz, eller ve silah değişmez
uniform vec4 pants = vec4(1.0, 1.0, 1.0, 0.0);   // pantolon boyası (ekip): renk = kumaş parlaklığının çarpanı, pay; bot ve dizlik kendi renginde
// zombilerin giysisi: kumaş renginden tanınır (rgb birim yön, w tutma eşiği) ve boyanır (rgb çarpan, w en koyu parlaklık; 0: boya yok)
uniform vec4 dye_ku = vec4(0.577, 0.577, 0.577, 0.99);
uniform vec4 dye_kl = vec4(0.577, 0.577, 0.577, 0.99);
uniform vec4 dye_u = vec4(0.0);
uniform vec4 dye_l = vec4(0.0);
uniform vec4 shoe = vec4(0.0);           // ayakkabının tonu, bacakta başladığı konum (0: olduğu gibi)
uniform vec2 dye_z = vec2(0.62, 0.75);   // kolun, bacağın giysili kısmı
uniform vec4 cut = vec4(2.0);         // sol kol, sağ kol, sol bacak, sağ bacak: bu konumdan sonrası kopuk
uniform vec2 cut2 = vec2(2.0, -1.0);  // baş; gövdenin altı (ikiye bölünme)
uniform vec4 wnd = vec4(-1.0);        // iki yara: uzuv, konum
uniform float char_k = 0.0;           // yanık payı: bez ve deri leke leke kavrulur
uniform vec2 char_o = vec2(0.0);      // yanık lekelerinin bireysel yeri
uniform float fade = 1.0;             // sönme
uniform float prop_cut = 2.0;         // sökülebilen donanım (uzuv 6: anonsçunun hoparlörleri): bu konumdan sonrası yok
uniform float glow = 1.0;             // ışıyan yüzeyin gücü (uzuv 7: ocak ağzı, lamba teli)
uniform float air = 0.0;              // havada: yerdeki gölge küçülür (yükseklik px)

varying vec2 lp;
varying vec2 cpos;
varying vec2 foot;
varying flat vec3 v_tint;
varying flat vec3 v_dir;
varying flat float v_dk;
varying flat vec3 v_haze;
varying flat vec3 v_fx;
varying flat vec3 v_fxd;
varying flat float v_shadow;
varying flat float v_over;
varying flat float v_cut;
varying flat float v_wnd;

void vertex() {
	lp = VERTEX;
	foot = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xy;
	v_shadow = MODEL_MATRIX[1].y > MODEL_MATRIX[0].x * 1.005 ? 1.0 : 0.0;
	v_over = MODEL_MATRIX[1].y < MODEL_MATRIX[0].x * 0.995 ? 1.0 : 0.0;
	if (v_over > 0.5) { VERTEX.y /= 0.99; }
	v_cut = min(min(min(cut.x, cut.y), min(cut.z, cut.w)), min(cut2.x, prop_cut)) < 1.5 || cut2.y > 0.0 ? 1.0 : 0.0;
	v_wnd = max(wnd.x, wnd.z) > -0.5 ? 1.0 : 0.0;
	float ce = iso_params.x; float se = iso_params.y;
	v_tint = vec3(1.0); v_dir = normalize(vec3(-0.35, 0.6, 0.7)); v_dk = 0.35; v_haze = vec3(0.0); v_fx = vec3(0.0); v_fxd = vec3(0.0, 0.0, 1.0);
	if (night_amount > 0.001) {
		map_light(foot, ce, se, v_tint, v_dir, v_dk, v_haze);
		fx_dir(foot, ce, se, v_fx, v_fxd);
	}
	if (v_shadow > 0.5) {
		// ışıktan uzağa yatan gölge: yükseklik, yerdeki yöne taşınır (gündüz sabit güneş)
		float h = -VERTEX.y / ce;
		vec2 day = vec2(0.72, -0.30);
		vec2 away = -vec2(v_dir.x, -v_dir.y * 0.35 + v_dir.z * 0.2);
		vec2 nd = vec2(away.x * 0.95, away.y * 0.55 * se);
		// ışık tepeden ya da tam yandan gelince gölge ince bir çizgiye ezilmesin: gövdenin kalınlığı kadar yer kaplar
		nd.y = (nd.y < 0.0 ? -1.0 : 1.0) * max(abs(nd.y), 0.19);
		vec2 sd = mix(day, nd, step(0.5, night_amount));
		VERTEX = vec2(VERTEX.x * 0.92, 0.0) + sd * h;
	}
	cpos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

ivec2 texel(sampler2D tex, vec2 p) {
	ivec2 sz = textureSize(tex, 0);
	return clamp(ivec2((p - map_rect.xy) / map_rect.zw * vec2(sz)), ivec2(0), sz - ivec2(1));
}

float dec(vec4 t) {
	return (floor(t.r * 255.0 + 0.5) * 256.0 + floor(t.g * 255.0 + 0.5)) / 65535.0;
}

float inside(vec2 q, vec2 wh) {
	vec2 e = step(vec2(0.0), q) * step(q, wh);
	return e.x * e.y;
}

// Kopuk uzuv sınaması, tek yardımcı pikseli için: x görünür mü, y kan, z arkadaki gövde
vec3 cut_at(ivec2 q) {
	float code = floor(texelFetch(code_tex, q, 0).r * 255.0 + 0.5) - 1.0;
	if (code < 0.0) { return vec3(1.0, 0.0, 0.0); }
	float limb = floor(code / 36.0);
	float at = (code - limb * 36.0) / 35.0;
	float wn = wx_hash(vec2(q)) - 0.5;
	vec3 r = vec3(1.0, 0.0, 0.0);
	float cmax = limb < 0.5 ? cut2.x : (limb < 1.5 ? cut.x : (limb < 2.5 ? cut.y : (limb < 3.5 ? cut.z : (limb < 4.5 ? cut.w : (limb > 5.5 && limb < 6.5 ? prop_cut : 2.0)))));
	if (cmax < 1.5 && limb > 5.5) {      // donanım: kansız; ardında baş ya da gövde varsa kararmış hâli kalır
		if (at > cmax) {
			float bk = texelFetch(aux_tex, q, 0).b;
			r = vec3(bk > 0.05 ? 1.0 : 0.0, 0.0, -0.3 - 0.7 * bk);
		}
	} else if (cmax < 1.5) {
		float ed = at - cmax + wn * 0.05;
		if (ed <= 0.0) { r.y = smoothstep(-0.17, -0.02, ed); }
		else {
			float back = limb < 2.5 ? texelFetch(aux_tex, q, 0).b : 0.0;
			r = back > 0.05 ? vec3(1.0, 1.0, 0.55 + 0.45 * back) : vec3(0.0, 1.0, 0.0);     // kolun arkasındaki gövde: kana bulanmış
		}
	}
	if (cut2.y > 0.0 && limb > 2.5 && limb < 5.5) {
		if (limb < 4.5 || at < cut2.y + wn * 0.12) { r = vec3(0.0, 1.0, 0.0); }
		else { r.y = max(r.y, 1.0 - smoothstep(cut2.y, cut2.y + 0.22, at)); }
	}
	return r;
}

// Yaraya yakınlık (0..1), tek yardımcı pikseli için
float wound_at(ivec2 q) {
	float code = floor(texelFetch(code_tex, q, 0).r * 255.0 + 0.5) - 1.0;
	if (code < 0.0) { return 0.0; }
	float limb = floor(code / 36.0);
	float at = (code - limb * 36.0) / 35.0;
	float w1 = abs(limb - wnd.x) < 0.5 ? 1.0 - abs(at - wnd.y) / 0.24 : 0.0;
	float w2 = abs(limb - wnd.z) < 0.5 ? 1.0 - abs(at - wnd.w) / 0.24 : 0.0;
	return clamp(max(w1, w2), 0.0, 1.0);
}

// Kumaş boyasının payı, tek yardımcı pikseli için. x: asıl renk (gömlek kolu tam, yelek, başlık ve pantolon az; el, yüz ve
// bot boyanmaz), y: gövde, z: pantolon, w: ağırlık (boş piksel sayılmaz)
vec4 dye_at(ivec2 q) {
	float code = floor(texelFetch(code_tex, q, 0).r * 255.0 + 0.5) - 1.0;
	if (code < 0.0) { return vec4(0.0); }
	float limb = floor(code / 36.0);
	float at = (code - limb * 36.0) / 35.0;
	if (limb > 5.5) { return vec4(0.0, 0.0, 0.0, 1.0); }
	if (limb > 4.5) { return vec4(0.0, 1.0, 0.0, 1.0); }
	if (limb > 2.5) { return vec4(0.22 * (1.0 - 0.8 * smoothstep(0.66, 0.8, at)), 0.0, 1.0 - smoothstep(0.7, 0.8, at), 1.0); }
	return vec4(limb > 0.5 ? 1.0 - smoothstep(0.58, 0.66, at) : 0.45 * smoothstep(0.56, 0.64, at), 0.0, 0.0, 1.0);
}

float leg_at(ivec2 q) {
	float code = texelFetch(code_tex, q, 0).r * 255.0;
	return step(108.7, code) * step(code, 180.3);
}

// Denizliğin üstüne uzanan kolun payı (px), tek yardımcı pikseli için
float sill_at(ivec2 q, bool dis) {
	float code = floor(texelFetch(code_tex, q, 0).r * 255.0 + 0.5) - 1.0;
	float limb = code < 0.0 ? 0.0 : floor(code / 36.0);
	if (limb > 2.5 && limb < 4.5) { return 0.0; }
	return dis ? 40.0 : (limb > 0.5 && limb < 2.5 ? 9.0 : 0.0);
}

// Yumuşak lekeler: kanın kumaşa yürüdüğü girintili sınır
float blot(vec2 p) {
	vec2 i = floor(p); vec2 u = p - i;
	u = u * u * (3.0 - 2.0 * u);
	return mix(mix(wx_hash(i), wx_hash(i + vec2(1.0, 0.0)), u.x), mix(wx_hash(i + vec2(0.0, 1.0)), wx_hash(i + vec2(1.0, 1.0)), u.x), u.y);
}

float scene_at(ivec2 i, ivec2 mx) {
	return dec(texelFetch(map_depth, clamp(i, ivec2(0), mx), 0)) * iso_params.w + iso_params.z;
}

// Tüfek, kollar ve baş omuz ekseninde döner; bacak ve bel yerinde kalır
vec2 turn(vec2 p, vec4 tw) {
	vec2 d = p - tw.xy;
	float c = cos(tw.w); float s = sin(tw.w);
	vec2 r = vec2(c * d.x + s * d.y, c * d.y - s * d.x);
	vec2 ax = vec2(cos(tw.z), sin(tw.z));
	float fw = dot(r, ax);
	float dn = r.y - ax.y * fw;      // silah ekseninin ekranda ne kadar altında
	float w = smoothstep(-9.0, 14.0, fw) * (1.0 - smoothstep(20.0, 40.0, dn));
	c = cos(tw.w * w); s = sin(tw.w * w);
	return tw.xy + vec2(c * d.x + s * d.y, c * d.y - s * d.x);
}

void fragment() {
	vec2 qa = (twa.w != 0.0 ? turn(lp, twa) : lp) - oab.xy;
	vec2 qb = (twb.w != 0.0 ? turn(lp, twb) : lp) - oab.zw;
	vec2 mv = vec2(0.0);
	if (flow_on > 0.5) {
		vec2 lo = vec2(2.5); 
		mv = (texture(flow_tex, (clamp(qa, lo, ra.zw - lo) + ra.xy) * TEXTURE_PIXEL_SIZE).rg * 255.0 - 128.0) * 0.25;
		mv = (texture(flow_tex, (clamp(qa - mv * k, lo, ra.zw - lo) + ra.xy) * TEXTURE_PIXEL_SIZE).rg * 255.0 - 128.0) * 0.25;
	}
	qa -= mv * k;
	qb += mv * (1.0 - k);
	vec4 a = k < 0.995 ? texture(TEXTURE, (clamp(qa, vec2(0.5), ra.zw - 0.5) + ra.xy) * TEXTURE_PIXEL_SIZE) * inside(qa, ra.zw) : vec4(0.0);
	vec4 b = k > 0.005 ? texture(TEXTURE, (clamp(qb, vec2(0.5), rb.zw - 0.5) + rb.xy) * TEXTURE_PIXEL_SIZE) * inside(qb, rb.zw) : vec4(0.0);
	// akışlı geçişte iki kare aynı yüzeyi gösterir: saydamlık çift görüntü yapmasın diye baskın kare ağır basar
	float kk = flow_on > 0.5 ? smoothstep(0.25, 0.75, k) : k;
	vec4 col = vec4(a.rgb * a.a * (1.0 - kk) + b.rgb * b.a * kk, mix(a.a, b.a, kk));
	if (col.a < 0.012) { discard; }
	col.rgb /= col.a;

	bool useb = k > 0.5;
	vec2 qx = useb ? clamp(qb, vec2(1.0), rb.zw - 1.0) + rb.xy : clamp(qa, vec2(1.0), ra.zw - 1.0) + ra.xy;
	float code = floor(texelFetch(code_tex, ivec2(qx * 0.5), 0).r * 255.0 + 0.5) - 1.0;
	float limb = code < 0.0 ? 9.0 : floor(code / 36.0);
	float at = code < 0.0 ? 0.0 : (code - limb * 36.0) / 35.0;
	if (dye_u.w + dye_l.w > 0.0 && limb > 0.5 && limb < 5.5) {
		bool leg = limb > 2.5 && limb < 4.5;
		bool body = limb > 4.5;
		if (leg) {
			// kolla gövdenin ince sınırı bacak koduna denk düşebilir: komşuların çoğu bacak değilse gövdedir
			ivec2 q = ivec2(qx * 0.5);
			if (leg_at(q + ivec2(2, 1)) + leg_at(q + ivec2(-1, 2)) + leg_at(q + ivec2(-2, -1)) + leg_at(q + ivec2(1, -2)) < 1.5) { leg = false; body = true; }
		}
		vec4 dy = leg ? dye_l : dye_u;
		vec4 dk = leg ? dye_kl : dye_ku;
		float zl = leg ? dye_z.y : dye_z.x;
		float lm = dot(col.rgb, vec3(0.3, 0.59, 0.11));
		float m = smoothstep(dk.w, dk.w + (1.0 - dk.w) * 0.75, dot(col.rgb, dk.rgb) / max(length(col.rgb), 0.001));
		m *= smoothstep(dy.w, dy.w * 1.7, lm) * (body ? 1.0 : 1.0 - smoothstep(zl - 0.05, zl + 0.05, at));
		if (dy.w > 0.0) { col.rgb = mix(col.rgb, dy.rgb * lm, m); }
	}
	if (shoe.w > 0.0 && limb > 2.5 && limb < 4.5) {
		col.rgb = mix(col.rgb, shoe.rgb * dot(col.rgb, vec3(0.3, 0.59, 0.11)), smoothstep(shoe.w, shoe.w + 0.05, at));
	}
	float gore = 0.0;
	float wn = wx_hash(floor(qx * 0.5));
	if (v_cut > 0.5) {
		// dört komşu birlikte: kopuk kenar kare kare basamak yapmaz
		vec2 h = qx * 0.5 - 0.5;
		ivec2 i0 = ivec2(floor(h));
		vec2 f = h - floor(h);
		vec3 c = mix(mix(cut_at(i0), cut_at(i0 + ivec2(1, 0)), f.x), mix(cut_at(i0 + ivec2(0, 1)), cut_at(i0 + ivec2(1, 1)), f.x), f.y);
		if (c.x < 0.42 && code >= 0.0) { discard; }
		col.a *= smoothstep(0.42, 0.7, c.x);
		gore = c.y;
		if (c.z < 0.0) { col.rgb = mix(col.rgb, vec3(0.155, 0.128, 0.122) * (0.35 + 0.8 * -c.z) * (0.88 + 0.24 * wn), min(-c.z * 2.2, 1.0)); }
		else { col.rgb = mix(col.rgb, vec3(0.15, 0.013, 0.011) * (0.5 + c.z), min(c.z * 1.4, 0.9)); }
	}
	float wet = 0.5;
	if (v_wnd > 0.5 || v_cut > 0.5) {
		vec2 q = lp + vec2(311.0, 407.0) + limb * 23.0;
		wet = blot(q * 0.21) * 0.62 + blot(q * 0.57 + 91.0) * 0.38;
		if (v_wnd > 0.5 && limb < 6.0) {
			vec2 h = qx * 0.5 - 0.5;
			ivec2 i0 = ivec2(floor(h));
			vec2 u = h - floor(h);
			float w = mix(mix(wound_at(i0), wound_at(i0 + ivec2(1, 0)), u.x), mix(wound_at(i0 + ivec2(0, 1)), wound_at(i0 + ivec2(1, 1)), u.x), u.y);
			gore = max(gore, smoothstep(0.42, 0.74, w * 0.72 + wet * 0.62 - 0.14) * smoothstep(0.0, 0.2, w) * 0.92);
		}
	}

	// derinlik testi: harita engelleri (torba, araç, duvar) adamı örter
	float ce = iso_params.x;
	float se = iso_params.y;
	float mine;
	float grounded = 0.0;
	if (v_shadow > 0.5 || cpos.y > foot.y + 1.0) {
		mine = dec(texelFetch(map_ground, texel(map_ground, cpos), 0)) * iso_params.w + iso_params.z;
		grounded = 1.0;
	} else {
		mine = -(ce * foot.y / se + foot_z / se) - max(0.0, (foot.y - cpos.y) / ce) * se;
	}
	if (v_shadow > 0.5) {
		float scene = dec(texelFetch(map_depth, texel(map_depth, cpos), 0)) * iso_params.w + iso_params.z;
		if (scene < mine - bias || limb > 8.0 && col.a < 0.3) { discard; }
		float h = clamp(length(cpos - foot) / 70.0, 0.0, 1.0);
		COLOR = vec4(0.0, 0.0, 0.0, smoothstep(0.2, 0.8, col.a) * mix(0.42, 0.16 + 0.4 * v_dk, night_amount) * (1.0 - 0.75 * h) / (1.0 + air * 0.02) * fade);
	} else {
		float occ = 1.0;
		if (v_over > 0.5) {
			// torbanın üstüne dayanan kollar ve tüfek: duvarın üst yüzünden aşağısı torbaların ardında kalır
			float hv = foot.y - cpos.y - over_l.x + max(cpos.x - foot.x, 0.0) * over_l.y;
			if (hv < -1.4) { discard; }
			col.a *= smoothstep(-1.4, 1.0, hv);
		}
		if (sill.w < 1e8) {
			float sl = sill.y + (cpos.x - sill.x) * sill.z;
			// kolun ve tüfeğin sınırı dört komşudan yumuşatılır: dirsek kare kare kesilmez
			vec2 hs = qx * 0.5 - 0.5;
			ivec2 is = ivec2(floor(hs));
			vec2 fs = hs - floor(hs);
			bool dis = cpos.x > sill.w;
			sl += mix(mix(sill_at(is, dis), sill_at(is + ivec2(1, 0), dis), fs.x), mix(sill_at(is + ivec2(0, 1), dis), sill_at(is + ivec2(1, 1), dis), fs.x), fs.y);
			float vis = clamp(sl - cpos.y + 0.5, 0.0, 1.0) * clamp((cpos.x - sill.x) * 1.3, 0.0, 1.0);
			if (vis < 0.02) { discard; }
			col.a *= vis;
			occ = 0.66 + 0.34 * smoothstep(0.0, 8.0, sl - cpos.y);
		} else {
			// dört yayılmış nokta: torbanın, sandığın kenarı basamak basamak kesilmez; tel, kablo gibi bir piksellik
			// nesneler (tek nokta) adamın üstünde kesik çizgi bırakmaz
			ivec2 dz = textureSize(map_depth, 0);
			vec2 ts = vec2(dz) / map_rect.zw;
			vec2 dp = (cpos - map_rect.xy) * ts;
			vec2 o = max(ts * 0.95, vec2(0.95));
			ivec2 mx = dz - ivec2(1);
			float lim = mine - bias;
			vec4 sc = step(vec4(lim), vec4(scene_at(ivec2(dp + vec2(-o.x, -o.y)), mx), scene_at(ivec2(dp + vec2(o.x, -o.y * 0.6)), mx), scene_at(ivec2(dp + vec2(-o.x * 0.6, o.y)), mx), scene_at(ivec2(dp + o), mx)));
			float vis = dot(sc, vec4(0.25));
			if (vis < 0.2) { discard; }
			col.a *= smoothstep(0.1, 0.7, vis);
			// hemen altındaki piksel torbanın arkasındaysa: torbaya yaslanma karanlığı
			if (grounded < 0.5) {
				float s2 = dec(texelFetch(map_depth, texel(map_depth, cpos + vec2(0.0, 5.0)), 0)) * iso_params.w + iso_params.z;
				if (s2 < mine - bias) { occ = 0.6; }
			}
		}
		float body = code < 0.0 ? 0.0 : 1.0;
		vec3 n;
		n.xy = texture(aux_tex, qx * TEXTURE_PIXEL_SIZE).rg * 2.0 - 1.0;
		n.z = sqrt(max(0.05, 1.0 - dot(n.xy, n.xy)));
		vec3 alb = col.rgb * tone;
		if (cloth.w != 0.0 || pants.w > 0.0) {
			// boya payı dört komşudan yumuşatılır: kol ile yelek, bel ile pantolon arasında kare kare basamak kalmaz
			vec2 hd = qx * 0.5 - 0.5;
			ivec2 id = ivec2(floor(hd));
			vec2 fd = hd - floor(hd);
			vec4 dy = mix(mix(dye_at(id), dye_at(id + ivec2(1, 0)), fd.x), mix(dye_at(id + ivec2(0, 1)), dye_at(id + ivec2(1, 1)), fd.x), fd.y);
			dy /= max(dy.w, 0.001);
			// kızıl atkı ekibin ortak işareti, değişmez; gövdede mavi kalan gömlek omzu da boyanır
			float m = (dy.x + dy.y * mix(0.3, 1.0, smoothstep(1.0, 1.25, alb.b / max(alb.r, 0.02)))) * (1.0 - smoothstep(1.35, 1.75, alb.r / max(alb.g, 0.02)));
			// boya: kumaşın açık koyu dokusu kalır, yalnız rengi değişir (lekeli kumaşta karışık tonlar çıkmaz)
			alb = mix(alb, dot(alb, vec3(0.3, 0.59, 0.11)) * cloth.rgb, clamp(m, 0.0, 1.0) * cloth.w);
			// koyu kumaş: kıvrım gölgesi parlaklıktan gelir; turuncu lambada çıplak bacak gibi görünmesin
			float lm = dot(alb, vec3(0.3, 0.59, 0.11));
			alb = mix(alb, lm * pants.rgb, pants.w * dy.z * smoothstep(0.05, 0.12, lm));
		}
		alb = mix(alb, mix(vec3(0.062, 0.008, 0.007), vec3(0.155, 0.014, 0.011), smoothstep(0.3, 0.7, wet)) + alb * 0.13, clamp(gore, 0.0, 1.0));      // kuruyan yer koyu, ıslak yer kızıl
		float burnt = 0.0;
		if (char_k > 0.001) {
			// alev bir yerden yürür: kömürleşen lekeler büyür, sınırında kızarmış et ve kavruk bez, üstünde kül
			vec2 cq = vec2(lp.x, lp.y * 0.8) + char_o;
			float cn = tl_fbm4(cq * 0.07) * 0.75 + tl_fbm4(cq * 0.42 + 31.0) * 0.35;
			float th = 0.50 + (char_k - 0.58) * 0.5;
			burnt = 1.0 - smoothstep(th - 0.05, th + 0.05, cn);
			float brim = burnt * (1.0 - burnt) * 4.0;
			float cl = dot(alb, vec3(0.3, 0.59, 0.11));
			float ash = smoothstep(0.52, 0.78, tl_fbm4(cq * 0.75 + 7.0));
			vec3 coal = vec3(0.092, 0.079, 0.070) + alb * 0.30 + vec3(0.20, 0.19, 0.18) * ash * (0.45 + cl);
			vec3 scald = vec3(0.27, 0.095, 0.055) * (0.45 + 1.4 * cl);
			alb = mix(alb * mix(1.0, 0.70, char_k), coal, burnt);
			alb = mix(alb, scald, brim * 0.6);
		}
		// haritayla aynı renk düzeni: beyaz bezler kir pas içinde (parlak tonlar bastırılır), renkler biraz doygun
		float al = dot(alb, vec3(0.3, 0.59, 0.11));
		alb = mix(vec3(al), alb, sat) * mix(1.0, 0.60, smoothstep(0.28, 0.8, al));
		alb *= dim;
		alb += alb * flash.rgb * (flash.a * 2.4);
		if (weather.y > 0.001) {      // kar: başta, omuzda, sırtta tutunur
			float sk = smoothstep(0.50, 0.92, n.y) * smoothstep(0.30, 0.62, tl_fbm4(lp * 0.22)) * weather.y;
			alb = mix(alb, vec3(0.50, 0.54, 0.62), sk * 0.75 * (1.0 - burnt));
		}
		vec3 lit = alb;
		if (night_amount > 0.001) {
			float lv = dot(v_tint, vec3(0.3, 0.59, 0.11));
			vec3 t = v_tint * (max(lv, mix(min_light, min(min_light, 0.52), weather.z)) / max(lv, 0.02));
			t = mix(vec3(dot(t, vec3(0.3, 0.59, 0.11))), t, 0.8);
			float df = max(dot(n, v_dir), 0.0);
			float amb = mix(0.80, 0.52, v_dk);
			// alçak ışık (ateş varili, projektör) dik duran gövdeye yerden daha dik vurur: ışığa bakan yüz zeminden parlaktır
			float key = mix(0.55, 1.50, v_dk);
			float sp = pow(max(dot(n, normalize(v_dir + vec3(0.0, 0.0, 1.0))), 0.0), 18.0) * 0.25 * v_dk;
			// kömür ve kapkara kumaş mattır: ışıldağın ortasında parlayıp krem rengine dönmez
			float gl = mix(0.15, 1.0, smoothstep(0.04, 0.22, dot(alb, vec3(0.3, 0.59, 0.11))));
			// ay: yukarı bakan yüzeylerde soğuk, çok hafif
			vec3 moon = vec3(0.10, 0.135, 0.20) * max(n.y * 0.7 + n.z * 0.15, 0.0) * (1.0 + 2.6 * weather.z);
			vec3 nl = alb * (t * (amb + key * df) + moon) + t * sp * gl;
			nl *= mix(1.0, mix(0.45, 1.0, gl), v_dk);
			// ışığa sırtını dönen adamda ışık kenardan taşar: omuz, kol ve saç çizgisi ateşin rengiyle parlar
			float kn = 1.0 - n.z;
			nl += (alb * 0.9 + 0.07 * gl) * t * v_dk * 1.7 * kn * kn * max(dot(n.xy, normalize(v_dir.xy + vec2(0.0001))), 0.0);
			// elektrik kesintisi: baş ve omuzda ay ışığı çizgisi, karanlıkta biçim seçilsin
			nl += (0.35 + alb) * vec3(0.10, 0.135, 0.19) * weather.z * smoothstep(0.35, 0.95, n.y);
			nl += alb * v_fx * (0.35 + 1.6 * max(dot(n, v_fxd), 0.0));
			nl += (0.12 + alb) * vec3(1.0, 0.86, 0.66) * rim * smoothstep(0.45, 1.0, n.y * 0.8 + n.x * 0.35 + (1.0 - n.z) * 0.35);
			// haritanın karşıtlığı: koyular derin, ışık alan yüz belirgin
			nl = mix(nl, nl * nl * 1.9 + nl * 0.3, 0.44) + v_haze * 0.03;
			float nm = max(nl.r, max(nl.g, nl.b));
			nl *= 1.0 / (1.0 + max(nm - 0.3, 0.0) * 1.35);      // parlak bölgede yanmasın (yumuşak omuz)
			lit = mix(alb, nl, night_amount);
		} else {
			lit = alb * (0.72 + 0.42 * max(dot(n, v_dir), 0.0));
		}
		if (limb > 6.5 && limb < 8.0) {      // kor ve lamba kendi ışığıyla parlar
			vec3 hot = col.rgb * col.rgb * 1.5 + col.rgb * 0.35;
			lit = mix(alb * 0.25, min(hot * glow, vec3(1.0, 0.92, 0.75)), clamp(glow * 1.4, 0.0, 1.0));
		}
		lit *= mix(1.0, occ, 0.85);
		// harita render'ındaki ince tane
		lit *= 1.0 + (wx_hash(floor(cpos * 1.6)) - 0.5) * 0.07;
		// gölge pikselleri (kod yok, yarı saydam siyah) ışıktan etkilenmez
		COLOR = vec4(mix(col.rgb * 0.5, lit, body), col.a * fade);
	}
}
