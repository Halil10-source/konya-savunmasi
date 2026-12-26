// Haritanın gece/gündüz render'ından yerel ışık çıkarımı (karakterler ve kopan parçalar için ortak).
// Gece/gündüz oranı o noktaya düşen ışığın rengi ve şiddetidir; oranın değişim yönü ışığın geldiği yeri verir.
// Köşe (vertex) aşamasında çağrılır: örnek sayısı piksel başına değil köşe başınadır, mobilde ucuzdur.
#include "res://shaders/weather.gdshaderinc"
#include "res://shaders/fxlight.gdshaderinc"

void ml_acc(vec2 p, inout vec3 n, inout vec3 d) {
	vec2 uv = (p - map_rect.xy) / map_rect.zw;
	vec3 dc = textureLod(map_day, uv, 0.0).rgb;
	n += wx_night(textureLod(map_night, uv, 0.0).rgb, dc);
	d += dc;
}

// Dört köşeli küme ortalaması: tek taşın/çizginin rengi sonucu bozmasın
vec3 ml_ratio(vec2 p, float r, inout vec3 sum_n) {
	vec3 n = vec3(0.0); vec3 d = vec3(0.0);
	ml_acc(p + vec2(-r, -r * 0.6), n, d); ml_acc(p + vec2(r, -r * 0.5), n, d);
	ml_acc(p + vec2(-r * 0.7, r * 0.6), n, d); ml_acc(p + vec2(r * 0.8, r * 0.7), n, d);
	sum_n += n * 0.25;
	return n / max(d, vec3(0.08));
}

// foot: ayak noktası. tint: ortam ışığı (renk x şiddet), dir: kamera uzayında ışık yönü (x sağ, y yukarı, z izleyiciye),
// dk: yönlü ışığın payı, haze: siyah düzeyi için çevre rengi
void map_light(vec2 foot, float ce, float se, out vec3 tint, out vec3 dir, out float dk, out vec3 haze) {
	vec3 sn = vec3(0.0);
	vec3 c = ml_ratio(foot, 9.0, sn);
	vec3 rt = ml_ratio(foot + vec2(46.0, 0.0), 15.0, sn);
	vec3 lf = ml_ratio(foot - vec2(46.0, 0.0), 15.0, sn);
	vec3 dn = ml_ratio(foot + vec2(0.0, 30.0), 13.0, sn);
	vec3 up = ml_ratio(foot - vec2(0.0, 30.0), 13.0, sn);
	const vec3 LW = vec3(0.3, 0.59, 0.11);
	vec3 around = (rt + lf + dn + up) * 0.25;
	tint = mix(c, around, 0.45);
	// gündüzü karanlık köşede oran tek renge yığılır (mavi bere pembe görünürdü): renk en çok sıcak bir lamba kadar doygun
	float tl = max(dot(tint, LW), 0.001);
	float hx = max(tint.r, max(tint.g, tint.b)) / tl - 1.0;
	tint = mix(vec3(tl), tint, min(1.0, 0.26 / max(hx, 0.001)));
	haze = sn * 0.2;
	vec2 g = vec2(dot(rt - lf, LW), dot(dn - up, LW) * 1.5);
	float m = max(dot(tint, LW), 0.02);
	dk = clamp(length(g) / m * 0.9, 0.0, 1.0);
	vec2 gd = length(g) > 1e-4 ? normalize(g) : vec2(0.0);
	// yer düzlemindeki yön + yukarıdan gelen pay (lamba, ay)
	dir = normalize(vec3(gd.x, -gd.y * se, gd.y * ce) * (0.25 + 1.1 * dk) + vec3(-0.12, ce, se) * 0.75);
}

// patlama / namlu ışıklarının ayak noktasındaki toplamı ve geldiği yön
void fx_dir(vec2 p, float ce, float se, out vec3 col, out vec3 dir) {
	float w0 = fx_fall(fx_l0, p); float w1 = fx_fall(fx_l1, p); float w2 = fx_fall(fx_l2, p); float w3 = fx_fall(fx_l3, p);
	col = fx_col(fx_l0) * w0 + fx_col(fx_l1) * w1 + fx_col(fx_l2) * w2 + fx_col(fx_l3) * w3;
	vec2 d = (fx_l0.xy - p) * w0 + (fx_l1.xy - p) * w1 + (fx_l2.xy - p) * w2 + (fx_l3.xy - p) * w3;
	d = length(d) > 1e-3 ? normalize(d) : vec2(0.0);
	dir = normalize(vec3(d.x, -d.y * se + 0.25, d.y * ce + 0.3));
}
