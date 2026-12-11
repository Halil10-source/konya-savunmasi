// Haritanın gündüz ve gece render'ları arasında geçiş.
shader_type canvas_item;
global uniform sampler2D map_night;
global uniform float night_amount;

void fragment() {
	vec4 d = texture(TEXTURE, UV);
	vec4 n = texture(map_night, UV);
	COLOR = mix(d, n, night_amount);
}
