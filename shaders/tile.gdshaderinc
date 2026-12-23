// Döşenir gürültü (tools/build_noise.py). R: 3 oktav, G: 4 oktav, B: piksel başına rastgele, A: tek oktav.
// p hücre birimindedir (R ve G 16 hücrede, A 8 hücrede döner). Ekranı kaplayan shader'lar gürültüyü hesaplamaz, okur.
global uniform sampler2D noise_tile : filter_linear_mipmap, repeat_enable;

float tl_fbm3(vec2 p) { return texture(noise_tile, p / 16.0).r * 0.875; }
float tl_fbm4(vec2 p) { return texture(noise_tile, p / 16.0).g * 0.9375; }
float tl_noise(vec2 p) { return texture(noise_tile, p / 8.0).a; }
float tl_hash(vec2 p) { return texelFetch(noise_tile, ivec2(p) & ivec2(511), 0).b; }
