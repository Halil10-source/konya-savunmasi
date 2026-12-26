// Patlama ve namlu ışıkları: en güçlü dört ışık haritayı ve karakterleri gerçekten aydınlatır.
// xy = tuvaldeki yer, z = yarıçap (px), w = şiddet; eksi şiddet sürekli yanan ateştir: karakterleri aydınlatır,
// haritadaki ışığını kendi çevresinde firelight.gdshader çizer. Eksi yarıçap: işaret fişeğinin kızıl ışığı
global uniform vec4 fx_l0;
global uniform vec4 fx_l1;
global uniform vec4 fx_l2;
global uniform vec4 fx_l3;

// Kahramanın el feneri (elektrik kesintisi): zemine ve karakterlere gerçekten düşen koni ışık.
// torch_p: fenerin yeri (x ekranda sağa, y zemin düzleminde ekrana doğru, z yükseklik, w şiddet), torch_d: bakış yönü
global uniform vec4 torch_p;
global uniform vec4 torch_d;
const float TSE = 0.573576;      // kamera eğimi 35 derece
const float TCE = 0.819152;

// p: tuval noktası, h: o noktanın yerden yüksekliği
float fx_torch(vec2 p, float h) {
	if (torch_p.w < 0.002) { return 0.0; }
	vec3 v = vec3(p.x, (p.y + TCE * h) / TSE, h) - torch_p.xyz;
	float l = max(length(v), 1.0);
	float q = max(0.0, 1.0 - dot(v, torch_d.xyz) / l);      // açının karesinin yarısı
	float cone = exp(-q * 120.0) + 0.16 * exp(-q * 26.0) * (1.0 - smoothstep(0.04, 0.14, q));
	float d = l / 430.0;
	return 1.15 * (1.0 - exp(-torch_p.w * cone / (0.35 + 0.5 * d * d)));
}
const vec3 TORCH_COL = vec3(1.0, 0.93, 0.79);

float fx_fall(vec4 l, vec2 p) {
	vec2 d = (p - l.xy) * vec2(1.0, 1.4);
	float q = 1.0 - clamp(length(d) / max(abs(l.z), 1.0), 0.0, 1.0);
	return abs(l.w) * q * q;
}

vec3 fx_col(vec4 l) {
	return l.z < 0.0 ? vec3(1.0, 0.13, 0.08) : vec3(1.0, 0.6, 0.29);
}

vec3 fx_light(vec2 p) {
	return fx_col(fx_l0) * fx_fall(fx_l0, p) + fx_col(fx_l1) * fx_fall(fx_l1, p) + fx_col(fx_l2) * fx_fall(fx_l2, p) + fx_col(fx_l3) * fx_fall(fx_l3, p)
		+ TORCH_COL * fx_torch(p, 36.0);
}

// harita için: yalnız patlama ve namlu ışıkları
vec3 fx_light_map(vec2 p) {
	float s = fx_fall(fx_l0, p) * step(0.0, fx_l0.w) + fx_fall(fx_l1, p) * step(0.0, fx_l1.w) + fx_fall(fx_l2, p) * step(0.0, fx_l2.w) + fx_fall(fx_l3, p) * step(0.0, fx_l3.w);
	return vec3(1.0, 0.6, 0.29) * s + TORCH_COL * fx_torch(p, 0.0);
}
