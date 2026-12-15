// Haritanın gündüz ve gece render'ları arasında geçiş.
shader_type canvas_item;
global uniform sampler2D map_night;
global uniform float night_amount;

void fragment() {
	vec4 d = texture(TEXTURE, UV);
	vec4 n = texture(map_night, UV);
	// ay ışığı: gece render'ı oyunda okunur olsun diye kaldırılır (gölgeler mavi-gri, ışıklar korunur)
	vec3 lifted = n.rgb * 1.55 + vec3(0.075, 0.09, 0.13) * (1.0 - n.rgb);
	n.rgb = mix(n.rgb, lifted, 0.9);
	COLOR = mix(d, n, night_amount);
}
