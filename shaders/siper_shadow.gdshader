// Siperin yere düşen gölgesi: R gündüz güneşi, G gece projektörü ve ay. Haritadaki engelin arkasında görünmez.
shader_type canvas_item;

global uniform float night_amount;

void fragment() {
	vec4 t = texture(TEXTURE, UV);
	COLOR = vec4(0.01, 0.012, 0.018, mix(t.r, t.g, night_amount) * 0.92 * COLOR.a);
}
