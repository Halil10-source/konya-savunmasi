# Ses kaynakları

- Silah atışları ve mekanizma sesleri (`assets/sfx/rifle*`, `smg*`, `mg*`, `shotgun*`, `sniper*`, `reload*`, `pump*`, `bolt*`, `dry*`):
  **The Free Firearm Sound Library** (Ben Jaszczak ve ark., 2014), CC0 1.0. Atış poligonu kayıtları; `tools/gen_guns_real.py`
  ile kesildi, gövde katmanıyla birleştirildi, düzeyleri eşitlendi.
- Kovan sesleri (`casing*`, `shell*`): edison16a/standoff `zombie-survival/sfx` derlemesi (Freesound CC0 kayıtları), CC0 1.0.
- Lokomotif, ray, patlama, zombi, kamp ve ortam sesleri: ElevenLabs ses efekti üretimi (ticari kullanım hakkı olan abonelikle);
  seçilen ham kayıtlar `tools/sfx_raw`, işleme `tools/gen_sfx_real.py`. Az sayıda eski ses `tools/gen_sfx*.py` ile sentezlendi.
- Konuşmalar (`assets/voice`): ElevenLabs'in lisanslı kitaplık sesleri; telsiz süzgeci oyunun kendi işlemesi. Kimsenin sesi izinsiz
  taklit edilmemiştir.
