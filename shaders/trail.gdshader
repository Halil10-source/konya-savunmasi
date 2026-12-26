shader_type canvas_item;
// Uçan bombanın duman izi: kenarı dağılan, damarlı duman. UV.x 0 en eski, 1 merminin ucu; UV.y izin eni.
uniform sampler2D noise_tex : repeat_enable, filter_linear;
varying vec2 wp;
varying vec4 vc;      // çizginin kendi rengi: COLOR parçada gürültü dokusuyla çarpılmış gelir (iz gökkuşağı gibi noktalanıyordu)

void vertex() {
	vc = COLOR;
	wp = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	float v = abs(UV.y * 2.0 - 1.0);
	float old = 1.0 - UV.x;
	float big = texture(noise_tex, wp * 0.0085 + vec2(TIME * 0.012, 0.0)).r - 0.5;
	float fine = texture(noise_tex, wp * 0.031 - vec2(0.0, TIME * 0.02)).r - 0.5;
	// taze duman dolgun ve düz kenarlı; eskidikçe topak topak kopar
	float rough = mix(0.7, 2.6, old);
	float body = 1.0 - smoothstep(0.12, 0.98, v + (big * 1.5 + fine * 0.9) * rough * 0.5);
	float vein = clamp(0.78 + big * 0.9 + fine * 1.1, 0.25, 1.25);
	// üst yanı gökten az ışık alır, altı koyu
	float lit = mix(1.12, 0.78, UV.y);
	COLOR = vec4(vc.rgb * 0.62 * lit * mix(0.85, 1.1, vein), vc.a * body * vein);
}
