# Ses kaynakları

- Silah atışları (`assets/sfx/rifle*`, `smg*`, `mg*`, `shotgun*`, `sniper*`): **The Free Firearm Sound Library**
  (Ben Jaszczak ve ark., 2014), CC0 1.0. Atış poligonu kayıtları; `tools/process_guns.py` ile kesilip işlendi.
- Mekanik ve kovan sesleri (`reload*`, `reload_done*`, `pump*`, `bolt*`, `dry*`, `casing*`, `shell*`):
  edison16a/standoff `zombie-survival/sfx` derlemesi (Freesound CC0 kayıtları), CC0 1.0.
- Diğer bütün sesler `tools/gen_sfx.py` ile oyunun kendisi için sentezlendi.
- Telsiz konuşmaları (`assets/voice`) yapay seslendirmedir: `tools/gen_voice.py`, Supertonic modeli (sherpa-onnx ile),
  telsiz süzgeci ve cızırtısı oyunun kendi işlemesi. Gerçek bir kişinin sesi değildir.
