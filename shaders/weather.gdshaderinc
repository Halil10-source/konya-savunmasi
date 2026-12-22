// Hava durumu: harita ve karakter shader'larının ortak parçası.
// weather.x ıslaklık (yağmur), .y kar örtüsü, .z elektrik kesintisi (fener ışıkları söner), .w şimşek parlaması
global uniform vec4 weather;
global uniform float night_gain;      // oyuncunun gece parlaklığı ayarı

float wx_hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float wx_noise(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(wx_hash(i), wx_hash(i + vec2(1, 0)), u.x), mix(wx_hash(i + vec2(0, 1)), wx_hash(i + vec2(1, 1)), u.x), u.y);
}
float wx_fbm(vec2 p) { float v = 0.0; float a = 0.5; for (int i = 0; i < 4; i++) { v += a * wx_noise(p); p *= 2.13; a *= 0.5; } return v; }

// gece görüntüsü: kesintide sokak lambalarının ışık havuzları kaybolur (ay ışığı ve yangınlar kalır gibi),
// şimşekte sahne bir an gündüz gibi soğuk beyaz aydınlanır
vec3 wx_night(vec3 nc, vec3 dc) {
	// kesinti: dolunayın soluk mavisi; ateşe yakın yerlerin sıcak ışığı kısılmış olarak kalır
	vec3 mc = mix(vec3(dot(dc, vec3(0.3, 0.59, 0.11))), dc, 0.55);
	vec3 moon = vec3(0.012, 0.017, 0.03) + mc * (0.5 + 0.9 * mc) * vec3(0.4, 0.5, 0.7);
	float warm = clamp((nc.r - nc.b * 1.5 - 0.12) * 2.2, 0.0, 0.4);
	nc = mix(nc, mix(moon, nc, warm), weather.z * 0.94);
	nc = mix(nc, dc * vec3(0.8, 0.86, 1.05), clamp(weather.w, 0.0, 1.0));
	// koyular daha çok açılır, lambaların parlağı yanmaz
	return nc * mix(night_gain * night_gain, 1.0, clamp(dot(nc, vec3(0.45)), 0.0, 1.0));
}

// zemin: ıslak asfalt koyulaşır ve parlar, çukurlarda su birikintisi ışığı yansıtır ve damlalarla titrer;
// kar: düzensiz örtü, açıkta kalan yerlerde çamur
vec3 wx_ground(vec3 c, vec2 uv, float t) {
	if (weather.x > 0.001) {
		float lum = dot(c, vec3(0.3, 0.59, 0.11));
		vec3 wet = c * vec3(0.8, 0.82, 0.87) + c * c * 0.4;
		c = mix(c, wet, weather.x);
		float pud = smoothstep(0.56, 0.7, wx_fbm(uv * vec2(46.0, 70.0)));
		float rip = 0.5 + 0.5 * sin(wx_hash(floor(uv * 900.0)) * 6.28 + t * 9.0);
		vec3 refl = vec3(0.05, 0.06, 0.08) + c * 0.9 + vec3(lum * lum) * 0.8;
		c = mix(c, refl * (0.85 + 0.15 * rip), pud * weather.x * 0.55);
	}
	if (weather.y > 0.001) {
		float lum = dot(c, vec3(0.3, 0.59, 0.11));
		float cover = smoothstep(0.22, 0.78, wx_fbm(uv * vec2(70.0, 105.0)) + weather.y * 0.2);
		vec3 snow = vec3(0.8, 0.84, 0.92) * clamp(lum * 2.4 + 0.08, 0.0, 1.0);
		c = mix(c, snow, weather.y * (0.3 + 0.5 * cover));
	}
	return c;
}
