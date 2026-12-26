// Patlama ve namlu ışıkları: en güçlü dört ışık haritayı ve karakterleri gerçekten aydınlatır.
// xy = tuvaldeki yer, z = yarıçap (px), w = şiddet; eksi şiddet sürekli yanan ateştir: karakterleri aydınlatır,
// haritadaki ışığını kendi çevresinde firelight.gdshader çizer. Eksi yarıçap: işaret fişeğinin kızıl ışığı
global uniform vec4 fx_l0;
global uniform vec4 fx_l1;
global uniform vec4 fx_l2;
global uniform vec4 fx_l3;

float fx_fall(vec4 l, vec2 p) {
	vec2 d = (p - l.xy) * vec2(1.0, 1.4);
	float q = 1.0 - clamp(length(d) / max(abs(l.z), 1.0), 0.0, 1.0);
	return abs(l.w) * q * q;
}

vec3 fx_col(vec4 l) {
	return l.z < 0.0 ? vec3(1.0, 0.13, 0.08) : vec3(1.0, 0.6, 0.29);
}

vec3 fx_light(vec2 p) {
	return fx_col(fx_l0) * fx_fall(fx_l0, p) + fx_col(fx_l1) * fx_fall(fx_l1, p) + fx_col(fx_l2) * fx_fall(fx_l2, p) + fx_col(fx_l3) * fx_fall(fx_l3, p);
}

// harita için: yalnız patlama ve namlu ışıkları
vec3 fx_light_map(vec2 p) {
	float s = fx_fall(fx_l0, p) * step(0.0, fx_l0.w) + fx_fall(fx_l1, p) * step(0.0, fx_l1.w) + fx_fall(fx_l2, p) * step(0.0, fx_l2.w) + fx_fall(fx_l3, p) * step(0.0, fx_l3.w);
	return vec3(1.0, 0.6, 0.29) * s;
}
