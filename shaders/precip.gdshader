// Ekran üstü yağış: üç derinlik katmanında eğik yağmur çizgileri ya da savrulan kar taneleri.
shader_type canvas_item;
uniform float amount = 1.0;      // 0..1 yoğunluk
uniform float mode = 0.0;        // 0 yağmur, 1 kar
uniform float night = 1.0;
uniform float slant = 0.22;      // rüzgâr eğimi
uniform float flash = 0.0;       // şimşek: damlalar bir an parlar

// sinüssüz hash (mobil GPU'larda büyük açılarda sin() hassasiyeti bozulur, desen kırılır)
float h1(vec2 p) {
	highp vec2 q = mod(p, 1024.0);
	highp vec3 p3 = fract(vec3(q.xyx) * 0.1031);
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}

// px: ekran pikseli; W,H hücre boyu (px), len çizgi boyu (px), wid kalınlık (px), spd hız (px/sn)
float rain_layer(vec2 px, float W, float H, float len, float wid, float spd, float seed) {
	highp vec2 q = px;
	q.x += q.y * slant;
	q.y -= mod(TIME * spd, H * 512.0);   // zaman sarılır: büyük sayılarda float taşması yok
	highp vec2 id = floor(q / vec2(W, H));
	highp vec2 f = q - id * vec2(W, H);
	float h = h1(id + seed);
	if (h > amount * 0.6) { return 0.0; }
	float x0 = W * (0.15 + 0.7 * h1(id + seed + 3.1));
	float y0 = (H - len) * h1(id + seed + 7.7);
	float dy = f.y - y0;
	if (dy < 0.0 || dy > len) { return 0.0; }
	float dx = abs(f.x - x0 + dy * 0.0);
	return clamp(dy / len, 0.0, 1.0) * smoothstep(wid, 0.0, dx);
}

float snow_layer(vec2 px, float W, float r, float spd, float seed) {
	highp vec2 q = px;
	float tt = mod(TIME, 600.0);
	q.y -= mod(tt * spd, W * 512.0);
	q.x += sin(q.y * 0.012 + tt * 0.8 + seed) * W * 0.3 - mod(tt * spd * slant, W * 512.0);
	highp vec2 id = floor(q / W);
	highp vec2 f = q - id * W;
	float h = h1(id + seed);
	if (h > amount * 0.55) { return 0.0; }
	vec2 c = W * vec2(0.2 + 0.6 * h1(id + seed + 1.3), 0.2 + 0.6 * h1(id + seed + 5.9));
	return smoothstep(r, r * 0.3, length(f - c));
}

void fragment() {
	highp vec2 p;
	p = FRAGCOORD.xy * (720.0 * SCREEN_PIXEL_SIZE.y);   // 720p'ye göre piksel (çözünürlükten bağımsız boy)
	float v = 0.0;
	vec3 tint;
	if (mode < 0.5) {
		v += rain_layer(p, 11.0, 70.0, 22.0, 0.8, 760.0, 1.0) * 0.16;
		v += rain_layer(p + 37.0, 19.0, 105.0, 40.0, 1.0, 1050.0, 7.0) * 0.22;
		v += rain_layer(p + 71.0, 34.0, 160.0, 70.0, 1.4, 1450.0, 13.0) * 0.3;
		tint = mix(vec3(0.75, 0.8, 0.85), vec3(0.55, 0.6, 0.7), night);
	} else {
		v += snow_layer(p, 22.0, 1.3, 38.0, 2.0) * 0.45;
		v += snow_layer(p + 41.0, 36.0, 2.0, 60.0, 9.0) * 0.6;
		v += snow_layer(p + 83.0, 60.0, 3.0, 90.0, 17.0) * 0.75;
		tint = mix(vec3(0.95, 0.96, 1.0), vec3(0.66, 0.7, 0.78), night);
	}
	tint = mix(tint, vec3(0.95, 0.97, 1.0), flash);
	COLOR = vec4(tint, clamp(v * (1.0 + 1.5 * flash), 0.0, 1.0));
}
