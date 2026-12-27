"""Gece karakterlerinin giysi, saç, yara ve teçhizat kurulumu (sheets.py ile; build_humans.py ad alanında).

Eski Char giysileri gövdenin birebir kabuğuydu (ikinci deri gibi duruyordu). Burada kumaş: taytlı yardımcı kabuktan
kesilir, bölünür, anatomisi yumuşatılır, bölgesine göre bollaştırılır, diz/dirsek/paçada katlanır; yırtıklar ve etek
uçları düzensizdir. Zombilere açık kaburga, kopuk çene, sarkan bağırsak, geniş kan izleri; ekibe toz, is, sargı.
"""


GIB = args.gibs      # kopan bacakta ayakkabı çizimde koyudur (canlısını human.gdshader boyar)


def _nz(p, s, seed=0.0):
    return noise.noise(Vector((p[0] * s[0] + seed, p[1] * s[1] + seed * 0.37, p[2] * s[2] - seed)))


def cloth2(name, tex, tint, size=0.35, dirt=0.5, blood=0.0, wear=0.35, rough_mul=1.0, sheen=0.15, stripes=None, plaid=None, soot=0.0, dots=None, grime=0.0, burn=0.0):
    """Kumaş: doku deseni + solma + kir + is + kan (m_blood). stripes: [(z0, z1, renk)] yatay bant (reflektör vb.)."""
    m, nb, b = new_mat(name)
    r = nb.rest()
    d = os.path.join(TEX, tex)
    bw = nb.node("ShaderNodeRGBToBW"); nb.link(nb.img(os.path.join(d, "diff.jpg"), r, scale=1.0 / size), bw.inputs[0])
    lum = nb.math("MULTIPLY_ADD", bw.outputs[0], 1.5, 0.35)
    comb = nb.node("ShaderNodeCombineColor")
    for i in range(3):
        nb.link(lum, comb.inputs[i])
    base = tint
    if plaid:
        sx = nb.node("ShaderNodeSeparateXYZ"); nb.link(r, sx.inputs[0])
        w1 = nb.math("GREATER_THAN", nb.math("SINE", nb.math("MULTIPLY", sx.outputs[2], 75.0)), 0.2)
        ang = nb.math("ADD", sx.outputs[0], nb.math("MULTIPLY", sx.outputs[1], 0.6))
        w2 = nb.math("GREATER_THAN", nb.math("SINE", nb.math("MULTIPLY", ang, 75.0)), 0.2)
        base = nb.mix(nb.math("MULTIPLY", nb.math("ADD", w1, w2), 0.4), tint, plaid)
    if dots:                    # basma kumaş: çiçek kümeleri ve yaprakları
        for sc_, th, cc in ((17.0, 0.30, dots[1]), (24.0, 0.27, dots[0])):
            v = nb.node("ShaderNodeTexVoronoi"); nb.link(r, v.inputs["Vector"]); v.inputs["Scale"].default_value = sc_
            base = nb.mix(nb.math("LESS_THAN", nb.math("ADD", v.outputs["Distance"], nb.math("MULTIPLY", nb.noise(r, 90.0, 2.0), 0.16)), th + 0.06), base, cc)
    if stripes:
        sx = nb.node("ShaderNodeSeparateXYZ"); nb.link(r, sx.inputs[0])
        for z0, z1, cc in stripes:
            k = nb.math("MULTIPLY", nb.math("GREATER_THAN", sx.outputs[2], z0), nb.math("LESS_THAN", sx.outputs[2], z1))
            base = nb.mix(k, base, cc)
    col = nb.mix(1.0, base, comb.outputs[0], "MULTIPLY")
    # solma: omuz ve dizde açık, geniş lekeler
    wm = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(r, 5.0, 4.0, 0.6), 0.48, clamp=True), wear * 3.0, clamp=True)
    col = nb.mix(wm, col, nb.mix(0.55, col, (0.62, 0.58, 0.5)))
    # kir: aşağıda yoğun, kıvrımlarda koyu
    dn = nb.noise(r, 11.0, 6.0, 0.65)
    dm = nb.math("MULTIPLY", nb.math("ADD", nb.math("MULTIPLY", nb.attr("m_low"), 0.5), nb.math("MULTIPLY", nb.math("SUBTRACT", dn, 0.47, clamp=True), 3.0)), dirt, clamp=True)
    col = nb.mix(dm, col, (0.15, 0.115, 0.08))
    fm = nb.math("MULTIPLY", nb.attr("m_fold"), 0.55)
    col = nb.mix(fm, col, (0.035, 0.03, 0.025))
    if soot > 0:
        sm = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(r, 7.0, 6.0, 0.7), 0.5, clamp=True), soot * 5.0, clamp=True)
        col = nb.mix(sm, col, (0.025, 0.022, 0.02))
    if grime > 0:
        # aylarca üstünden çıkmamış giysi: kenarı belli yağ ve sızıntı lekeleri, aşağı akmış kir, sürtünmüş açık yerler
        g1 = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(r, 4.6, 6.0, 0.64, 0.9), 0.51, clamp=True), 12.0, None, True)
        g1 = nb.math("MULTIPLY", g1, nb.math("MULTIPLY_ADD", nb.noise(r, 23.0, 4.0, 0.65), 0.9, 0.35, True))
        col = nb.mix(nb.math("MULTIPLY", g1, 0.62 * grime), col, (0.040, 0.031, 0.024))
        gv = nb.node("ShaderNodeVectorMath", operation="MULTIPLY"); nb.link(r, gv.inputs[0]); gv.inputs[1].default_value = (1.0, 1.0, 0.12)
        g2 = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(gv.outputs[0], 19.0, 4.0, 0.6, 0.2), 0.54, clamp=True), 8.0, None, True)
        col = nb.mix(nb.math("MULTIPLY", g2, 0.42 * grime), col, (0.052, 0.040, 0.030))
        g3 = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(r, 27.0, 5.0, 0.72, 0.5), 0.60, clamp=True), 11.0, None, True)
        col = nb.mix(nb.math("MULTIPLY", g3, 0.35 * grime), col, nb.mix(0.5, col, (0.40, 0.37, 0.32)))
    if burn > 0:
        # ateşten geçmiş kumaş: iri kömür lekeleri, kenarında kavruk kahve, üstünde kül serpintisi
        bn = nb.noise(r, 5.2, 6.0, 0.68, 0.9)
        b1 = nb.math("MULTIPLY", nb.math("SUBTRACT", bn, 0.52 - 0.20 * burn, clamp=True), 9.0, None, True)
        b2 = nb.math("MULTIPLY", nb.math("SUBTRACT", bn, 0.58 - 0.20 * burn, clamp=True), 11.0, None, True)
        col = nb.mix(nb.math("MULTIPLY", b1, 0.85), col, (0.058, 0.034, 0.021))
        col = nb.mix(nb.math("MULTIPLY", b2, 0.95), col, nb.mix(nb.noise(r, 40.0, 4.0, 0.7), (0.022, 0.019, 0.018), (0.007, 0.006, 0.006)))
        k_ = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(r, 24.0, 6.0, 0.74, 0.4), 0.56, clamp=True), 9.0, None, True)
        col = nb.mix(nb.math("MULTIPLY", k_, 0.42), col, (0.20, 0.185, 0.17))
    rough = 0.85
    if blood > 0:
        col, rough = blood2(nb, col, 0.85, blood)
    nb.link(col, b.inputs["Base Color"])
    if isinstance(rough, float):
        b.inputs["Roughness"].default_value = rough * rough_mul
    else:
        nb.link(rough, b.inputs["Roughness"])
    b.inputs["Sheen Weight"].default_value = sheen
    return m


def blood2(nb, col, rough, amount, skin=False):
    """m_blood maskesini gürültüyle parçala: kurumuş kahverengi kenar, koyu ıslak çekirdek, aşağı süzülen ince yollar, sıçrama taneleri.
    Hiçbir yerde düz tek renk kalmaz: kalınlık gürültüsü alttaki yüzeyi yer yer gösterir."""
    r = nb.rest()
    n1 = nb.noise(r, 26.0, 6.0, 0.72, 0.4)
    vm = nb.node("ShaderNodeVectorMath", operation="MULTIPLY"); nb.link(r, vm.inputs[0]); vm.inputs[1].default_value = (1.0, 1.0, 0.16)
    run = nb.noise(vm.outputs[0], 34.0, 3.0, 0.55, 0.3)      # dikey süzülme
    fine = nb.noise(r, 85.0, 3.0, 0.6)
    brk = nb.math("MULTIPLY_ADD", n1, 1.35, nb.math("MULTIPLY_ADD", run, 1.25, nb.math("MULTIPLY_ADD", fine, 0.5, -1.92)))
    k = nb.math("ADD", nb.math("MULTIPLY", nb.attr("m_blood"), 1.4 * amount), brk)
    edge = nb.math("MULTIPLY", k, 2.6, None, True)
    core = nb.math("MULTIPLY", nb.math("SUBTRACT", k, 0.34), 1.9, None, True)
    thick = nb.math("MULTIPLY_ADD", nb.math("SUBTRACT", run, 0.36, clamp=True), 2.6, nb.math("MULTIPLY", nb.math("SUBTRACT", n1, 0.42, clamp=True), 2.4), True)
    dry = nb.mix(fine, (0.062, 0.021, 0.014), (0.034, 0.012, 0.009))
    wet = nb.mix(thick, (0.105, 0.012, 0.008), (0.026, 0.003, 0.003))
    col = nb.mix(nb.math("MULTIPLY", edge, 0.74), col, dry)
    col = nb.mix(nb.math("MULTIPLY", core, nb.math("MULTIPLY_ADD", thick, 0.35, 0.62)), col, wet)
    rg = nb.math("SUBTRACT", rough, nb.math("MULTIPLY", core, 0.38))
    return col, rg


def crust(nb, r, h):
    """Kömürleşmiş beden: derin çatlaklı kara kabuk; çatlakta ve kabuğun soyulduğu yerde pişmiş kızıl et, üst yüzlerde gri kül."""
    # çatlak çizgileri düz durmasın: konum gürültüyle bükülür
    nd = nb.node("ShaderNodeTexNoise", i_Scale=9.0, i_Detail=3.0); nb.link(r, nd.inputs["Vector"])
    sw = nb.node("ShaderNodeVectorMath", operation="SCALE"); nb.link(nd.outputs["Color"], sw.inputs[0]); sw.inputs["Scale"].default_value = 0.10
    wv = nb.node("ShaderNodeVectorMath", operation="ADD"); nb.link(r, wv.inputs[0]); nb.link(sw.outputs[0], wv.inputs[1])

    def crack(sc, w):
        v = nb.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); nb.link(wv.outputs[0], v.inputs["Vector"]); v.inputs["Scale"].default_value = sc
        return nb.math("SUBTRACT", 1.0, nb.math("MULTIPLY", v.outputs["Distance"], 1.0 / w, None, True))
    big = nb.noise(r, 4.2, 5.0, 0.62, 0.8)
    # çatlağın genişliği yer yer değişir: kimi yerde kıl, kimi yerde iki parmak
    gen = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(r, 6.5, 3.0, 0.6), 0.455, clamp=True), 6.0, None, True)
    ck = nb.math("MULTIPLY", crack(9.5, 0.13), gen, None, True)
    ck2 = nb.math("MULTIPLY", crack(21.0, 0.16), 0.55, None, True)
    soy = nb.math("MULTIPLY", nb.math("SUBTRACT", big, 0.63, clamp=True), 16.0, None, True)      # kabuğun tabaka hâlinde kalktığı yer
    et = nb.math("MAXIMUM", nb.math("MULTIPLY", ck, 1.25, None, True), soy, None, True)
    lif = nb.noise(r, 48.0, 4.0, 0.7, 1.0)
    ince = nb.noise(r, 34.0, 5.0, 0.7)
    col = nb.mix(ince, (0.030, 0.026, 0.024), (0.008, 0.007, 0.007))
    col = nb.mix(nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(r, 13.0, 5.0, 0.66, 0.6), 0.50, clamp=True), 5.0, None, True), col, (0.060, 0.036, 0.026))      # kavruk kahve
    col = nb.mix(ck2, col, (0.004, 0.003, 0.003))
    # kabuğun kalkık kenarı: kavrulmuş sarımsı yağ
    ken = nb.math("MULTIPLY", nb.math("MULTIPLY", nb.math("SUBTRACT", big, 0.595, clamp=True), 22.0, None, True), nb.math("SUBTRACT", 1.0, soy))
    col = nb.mix(nb.math("MULTIPLY", ken, 0.55), col, (0.15, 0.085, 0.045))
    col = nb.mix(et, col, nb.mix(nb.math("MULTIPLY", nb.math("SUBTRACT", lif, 0.36, clamp=True), 3.2, None, True), (0.022, 0.006, 0.005), (0.150, 0.026, 0.017)))
    # kül: yukarı bakan yüzlerde, tane tane
    up = nb.node("ShaderNodeSeparateXYZ"); nb.link(nb.node("ShaderNodeNewGeometry").outputs["Normal"], up.inputs[0])
    kul = nb.math("MULTIPLY", nb.math("MULTIPLY_ADD", up.outputs[2], 0.75, 0.30, True), nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(r, 16.0, 6.0, 0.72, 0.5), 0.49, clamp=True), 8.0, None, True))
    col = nb.mix(nb.math("MULTIPLY", nb.math("MULTIPLY", kul, 0.62), nb.math("SUBTRACT", 1.0, et)), col, (0.21, 0.195, 0.18))
    h = nb.math("SUBTRACT", nb.math("MULTIPLY_ADD", ince, 2.2, h), nb.math("MULTIPLY_ADD", et, 5.0, nb.math("MULTIPLY", ck2, 2.0)))
    return col, h, nb.math("SUBTRACT", 1.0, et)


def skin2(name, tone, zombie=0.0, rot=0.0, burnt=False, blood=1.0):
    m, nb, b = new_mat(name)
    r = nb.rest()
    if zombie > 0:
        tone = tuple(c * k for c, k in zip(tone, (0.70, 0.66, 0.62)))
    mot = nb.noise(r, 38.0, 5.0, 0.6)
    col = nb.mix(nb.math("MULTIPLY", mot, 0.5), tone, tuple(c * 0.62 for c in tone))
    red = nb.noise(r, 6.0, 2.0)
    col = nb.mix(nb.math("MULTIPLY", red, 0.2), col, (tone[0] * 1.05, tone[1] * 0.68, tone[2] * 0.62))
    eye = nb.attr("m_eye")
    h = nb.math("MULTIPLY", nb.noise(r, 90.0, 3.0), 0.5)
    rough = 0.5

    def patch(sc, th, gain, det=5.0, rg=0.65, dist=0.6):
        """Gürültüden yumuşak kenarlı leke maskesi (th: eşik, gain: kenar sertliği)."""
        return nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(r, sc, det, rg, dist), th, clamp=True), gain, None, True)
    if zombie > 0:
        # Oyunda bir piksel gövdede 1-2 santimdir: daha ince desen kaybolur, deri kil gibi düz görünür. Bütün lekeler buna göre iri.
        # geniş renk kayması: sarımsı mum, gri yeşil, mor gri bölgeler
        col = nb.mix(nb.math("MULTIPLY", patch(2.6, 0.45, 9.0, 4.0, 0.55, 0.6), 0.75), col, (tone[0] * 0.62, tone[1] * 0.72, tone[2] * 0.55))
        # ölü lekesi: kan aşağıya çöker (alt bacak, el, bel), morumsu kahve
        lv = nb.math("MULTIPLY_ADD", nb.attr("m_low"), 0.55, nb.math("MULTIPLY", patch(4.2, 0.49, 13.0, 6.0, 0.62, 0.9), 0.85), True)
        col = nb.mix(nb.math("MULTIPLY", lv, 0.80 * min(1.0, zombie)), col, nb.mix(nb.noise(r, 19.0, 3.0), (0.085, 0.040, 0.055), (0.165, 0.085, 0.092)))
        # çürük: yeşil siyah, kenarı morluk halkası
        rk = nb.noise(r, 7.0, 6.0, 0.66, 0.7)
        ring = nb.math("MULTIPLY", nb.math("SUBTRACT", rk, 0.56 - 0.07 * rot, clamp=True), 11.0, None, True)
        cen = nb.math("MULTIPLY", nb.math("SUBTRACT", rk, 0.62 - 0.07 * rot, clamp=True), 12.0, None, True)
        col = nb.mix(nb.math("MULTIPLY", ring, 0.62), col, (0.15, 0.10, 0.07))
        col = nb.mix(nb.math("MULTIPLY", cen, 0.78), col, (0.05, 0.05, 0.028))
        # damar ağı: ince, koyu mor; gövdede kesintili
        v = nb.noise(r, 6.5, 4.0, 0.60, 1.6)
        vm = nb.math("SUBTRACT", 1.0, nb.math("MULTIPLY", nb.math("ABSOLUTE", nb.math("SUBTRACT", v, 0.5)), 26.0, None, True))
        vm = nb.math("MULTIPLY", vm, patch(3.0, 0.40, 7.0, 2.0, 0.5, 0.2))
        col = nb.mix(nb.math("MULTIPLY", vm, 0.72 * zombie), col, (0.060, 0.034, 0.062))
        # aşağı akmış kir ve kurumuş sızıntı izleri
        sv = nb.node("ShaderNodeVectorMath", operation="MULTIPLY"); nb.link(r, sv.inputs[0]); sv.inputs[1].default_value = (1.0, 1.0, 0.11)
        sz = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(sv.outputs[0], 21.0, 3.0, 0.55, 0.2), 0.55, clamp=True), 9.0, None, True)
        col = nb.mix(nb.math("MULTIPLY", sz, 0.55), col, (0.060, 0.036, 0.026))
        # sıyrık ve kabuk: küçük kızıl kahve noktalar
        ab = nb.math("MAXIMUM", patch(30.0, 0.60, 14.0, 4.0, 0.7, 0.2), patch(9.5, 0.61, 16.0, 6.0, 0.72, 1.2))
        col = nb.mix(nb.math("MULTIPLY", ab, 0.75), col, (0.115, 0.032, 0.022))
        h = nb.math("ADD", h, nb.math("SUBTRACT", nb.math("MULTIPLY", rk, 1.4), nb.math("MULTIPLY", ab, 0.9)))
        col = nb.mix(nb.math("MULTIPLY", eye, 0.95), col, (0.025, 0.008, 0.01))
        # dökülmüş saçtan kalanlar: yağlı, seyrek tutamlar; aralarında kirli kafa derisi
        hv = nb.node("ShaderNodeVectorMath", operation="MULTIPLY"); nb.link(r, hv.inputs[0]); hv.inputs[1].default_value = (1.0, 0.30, 0.45)
        tel = nb.noise(hv.outputs[0], 95.0, 3.0, 0.6, 0.3)
        tut = nb.math("MULTIPLY", nb.math("MULTIPLY_ADD", nb.noise(r, 16.0, 4.0, 0.62, 0.6), 1.9, nb.math("MULTIPLY_ADD", tel, 1.1, -1.42)), 4.0, None, True)
        col = nb.mix(nb.math("MULTIPLY", nb.attr("m_scalp"), nb.math("MULTIPLY", tut, 0.86)), col, (0.030, 0.024, 0.019))
        dirt = 0.95
    else:
        col = nb.mix(nb.math("MULTIPLY", eye, 0.45), col, tuple(c * 0.45 for c in tone))
        dirt = 0.75
    dn = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(r, 14.0, 6.0, 0.7), 0.46 if zombie > 0 else 0.44, clamp=True), 4.0 * dirt, None, True)
    if zombie > 0:
        dn = nb.math("MULTIPLY_ADD", nb.attr("m_low"), 0.35, dn, True)
    col = nb.mix(nb.math("MULTIPLY", dn, 0.72), col, (0.085, 0.065, 0.05) if zombie <= 0 else (0.062, 0.047, 0.035))
    if zombie > 0:
        # kas ve kemik biçimi: çukurlar koyu, sırtlar hafif açık
        pt = nb.node("ShaderNodeNewGeometry").outputs["Pointiness"]
        cav = nb.math("MULTIPLY", nb.math("SUBTRACT", 0.5, pt, clamp=True), 15.0, None, True)
        col = nb.mix(nb.math("MULTIPLY", cav, 0.78), col, (0.03, 0.018, 0.016))
        rdg = nb.math("MULTIPLY", nb.math("SUBTRACT", pt, 0.515, clamp=True), 11.0, None, True)
        if not burnt:
            col = nb.mix(nb.math("MULTIPLY", rdg, 0.42), col, tuple(min(0.8, c * 1.5 + 0.05) for c in tone))
    if burnt:
        col, h, kabuk = crust(nb, r, h)
    if zombie > 0 or blood > 0:
        col, rough = blood2(nb, col, 0.5, blood * (0.45 if burnt else 1.0))
        if burnt:
            rough = nb.math("MULTIPLY_ADD", kabuk, 0.36, 0.42)
        # yara içi: yırtık et lifleri, ortası kara, kenarında soluk yağ
        # sınır iri dişlerle yırtılır: yara daire değil, halka gibi durmaz
        jag = nb.math("MULTIPLY_ADD", nb.noise(r, 13.0, 5.0, 0.68, 1.0), 2.7, nb.math("MULTIPLY_ADD", nb.noise(r, 40.0, 4.0, 0.7, 0.5), 0.6, -1.65))
        cr = nb.math("ADD", nb.attr("m_core"), nb.math("MULTIPLY", jag, nb.math("MULTIPLY", nb.attr("m_core"), 2.2, None, True)))
        rim = nb.math("MULTIPLY", nb.math("SUBTRACT", cr, 0.30, clamp=True), 6.0, None, True)
        core = nb.math("MULTIPLY", nb.math("SUBTRACT", cr, 0.42, clamp=True), 5.0, None, True)
        deep = nb.math("MULTIPLY", nb.math("SUBTRACT", cr, 0.72, clamp=True), 4.0, None, True)
        lif = nb.noise(r, 70.0, 4.0, 0.7, 1.0)
        rim = nb.math("MULTIPLY", rim, nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(r, 24.0, 3.0), 0.42, clamp=True), 7.0, None, True))
        col = nb.mix(nb.math("MULTIPLY", rim, 0.5), col, (0.21, 0.13, 0.075))
        col = nb.mix(core, col, nb.mix(lif, (0.03, 0.003, 0.003), (0.17, 0.028, 0.02)))
        col = nb.mix(nb.math("MULTIPLY", deep, 0.85), col, (0.012, 0.002, 0.002))
        col = nb.mix(nb.math("MULTIPLY", nb.math("MULTIPLY", deep, nb.attr("m_scalp")), 0.9, None, True), col, nb.mix(lif, (0.36, 0.27, 0.17), (0.15, 0.06, 0.04)))
        h = nb.math("SUBTRACT", nb.math("ADD", h, nb.math("MULTIPLY", rim, 1.5)), nb.math("MULTIPLY", core, nb.math("MULTIPLY_ADD", lif, 2.0, 3.0)))
    nb.link(col, b.inputs["Base Color"])
    if isinstance(rough, float):
        b.inputs["Roughness"].default_value = rough
    else:
        nb.link(rough, b.inputs["Roughness"])
    bump = nb.node("ShaderNodeBump", i_Strength=0.35 if zombie <= 0 else 0.5, i_Distance=0.004)
    nb.link(h, bump.inputs["Height"]); nb.link(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def hair2(name, color, grey=0.0, matted=False):
    m, nb, b = new_mat(name)
    r = nb.rest()
    w = nb.noise(r, 60.0, 4.0, 0.6, 2.0)
    col = nb.mix(w, tuple(c * 0.45 for c in color), tuple(min(1.0, c * 2.1) for c in color))
    if grey:
        col = nb.mix(nb.math("MULTIPLY", nb.noise(r, 40.0), grey), col, (0.42, 0.4, 0.37))
    if matted:       # aylardır yıkanmamış, kir ve kanla keçeleşmiş saç: koyu tutamlar, aralarda yağlı açık teller
        sv = nb.node("ShaderNodeVectorMath", operation="MULTIPLY"); nb.link(r, sv.inputs[0]); sv.inputs[1].default_value = (1.0, 1.0, 0.30)
        k1 = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(sv.outputs[0], 42.0, 3.0, 0.6, 0.6), 0.45, clamp=True), 7.0, None, True)
        col = nb.mix(nb.math("MULTIPLY", k1, 0.72), col, (0.030, 0.024, 0.019))
        k2 = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(r, 13.0, 4.0, 0.62, 0.8), 0.50, clamp=True), 7.0, None, True)
        col = nb.mix(nb.math("MULTIPLY", k2, 0.62), col, (0.060, 0.036, 0.026))
    col, rough = blood2(nb, col, 0.55, 0.7)
    nb.link(col, b.inputs["Base Color"]); nb.link(rough, b.inputs["Roughness"])
    bump = nb.node("ShaderNodeBump", i_Strength=0.7, i_Distance=0.008)
    nb.link(w, bump.inputs["Height"]); nb.link(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def flesh_mat(name="flesh", col=(0.20, 0.017, 0.014), rough=0.25):
    """Çiğ et: lifli, ıslak; koyu pıhtı ve sarımsı yağ benekleri."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m, nb, b = new_mat(name)
    tc = nb.node("ShaderNodeTexCoord"); v = tc.outputs["Object"]
    n1 = nb.noise(v, 45.0, 6.0, 0.7, 1.0)
    c = nb.mix(n1, tuple(x * 0.35 for x in col), tuple(min(1, x * 1.7) for x in col))
    f = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(v, 70.0, 3.0), 0.62, clamp=True), 5.0, None, True)
    c = nb.mix(nb.math("MULTIPLY", f, 0.6), c, (0.5, 0.33, 0.16))
    # kurumuş, kararmış pıhtı: taze kırmızı yalnız aralarda kalır
    k = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(v, 26.0, 5.0, 0.68, 0.7), 0.40, clamp=True), 6.0, None, True)
    c = nb.mix(nb.math("MULTIPLY", k, 0.0 if name.startswith("flesh_g") else 0.80), c, (0.030, 0.0065, 0.0055))      # (kopan uzuvların kendi koyuluğu var)
    nb.link(c, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough
    bump = nb.node("ShaderNodeBump", i_Strength=0.8, i_Distance=0.01)
    nb.link(n1, bump.inputs["Height"]); nb.link(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def bone_mat(name="bone", bloody=0.5, tone=(0.78, 0.7, 0.54)):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m, nb, b = new_mat(name)
    tc = nb.node("ShaderNodeTexCoord"); v = tc.outputs["Object"]
    k = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(v, 30.0, 6.0, 0.7), 0.62 - 0.3 * bloody, clamp=True), 5.0, None, True)
    c = nb.mix(k, tone, (0.12, 0.012, 0.008))
    nb.link(c, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.4
    return m


def gut_mat(name="gut"):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m, nb, b = new_mat(name)
    tc = nb.node("ShaderNodeTexCoord"); v = tc.outputs["Object"]
    n1 = nb.noise(v, 22.0, 5.0, 0.6, 0.6)
    c = nb.mix(n1, (0.115, 0.016, 0.014), (0.36, 0.165, 0.125))
    k = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(v, 30.0, 4.0, 0.66, 0.5), 0.48, clamp=True), 7.0, None, True)
    c = nb.mix(nb.math("MULTIPLY", k, 0.7), c, (0.040, 0.012, 0.012))      # havasız kalıp morarmış, toz yapışmış
    nb.link(c, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.24
    return m


def tube_mesh(name, pts, rad_, mat, segs=8, closed_ends=True, wob=0.0, seed=0):
    """Nokta dizisi boyunca boru (kaburga, bağırsak, kemik). rad_: sayı ya da liste."""
    rs = random.Random(seed)
    bm = bmesh.new(); rings = []
    n = len(pts)
    up = Vector((0.13, 0.27, 0.95)).normalized()
    for i, p in enumerate(pts):
        a = pts[max(0, i - 1)]; b_ = pts[min(n - 1, i + 1)]
        t = (Vector(b_) - Vector(a)).normalized()
        x = t.cross(up); x = x.normalized() if x.length > 1e-4 else Vector((1, 0, 0))
        y = t.cross(x)
        r_ = rad_[i] if isinstance(rad_, (list, tuple)) else rad_
        ring = []
        for j in range(segs):
            aa = 2 * math.pi * j / segs
            rr = r_ * (1 + rs.uniform(-wob, wob))
            ring.append(bm.verts.new(Vector(p) + x * math.cos(aa) * rr + y * math.sin(aa) * rr))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for j in range(segs):
            bm.faces.new((r0[j], r0[(j + 1) % segs], r1[(j + 1) % segs], r1[j]))
    if closed_ends:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    return ob


def blob(name, r, scl, mat, seed=0, rough=0.25, sub=3):
    """Gürültüyle bozulmuş küre (et parçası, kopuk uç)."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    for v in bm.verts:
        k = 1 + rough * (noise.noise(v.co * 1.7 + Vector((seed, 0, 0))) + 0.5 * noise.noise(v.co * 4.3 + Vector((0, seed, 0))))
        v.co = Vector((v.co.x * scl[0], v.co.y * scl[1], v.co.z * scl[2])) * r * k
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    return ob


class Char2(Char):
    """Geliştirilmiş giysi/yara kurulumu; iskelet, silah ve tanımlar Char ile aynı."""

    def _wounds(self):
        Char._wounds(self)
        s = self.s
        if s.get("zombie") and not s.get("hair") and not any(s.get(k) for k in ("hood", "helmet", "hat", "cap", "hardhat")):
            # başı açık ölü: kafa derisi yırtılmış, altından kemik görünür
            J = self.h.joints; em = (J["joint-l-eye"] + J["joint-r-eye"]) / 2
            sd = 1 if int(s.get("seed", 3)) % 2 else -1
            # tek yuvarlak değil, tepeden enseye uzanan eğri bir yırtık
            for dx, dy, dz, r_ in ((0.040, 0.022, 0.094, 0.015), (0.028, 0.052, 0.103, 0.022), (0.041, 0.086, 0.092, 0.017), (0.056, 0.110, 0.068, 0.012)):
                self.wounds.append((em + Vector((dx * sd, dy, dz)), r_))

    # -- maskeler (numpy): kan, yara çekirdeği, alt kir, göz çukuru, saçlı deri, kıvrım
    def _masks(self, ob, cloth=False, fold=None):
        me = ob.data; J = self.h.joints; s = self.s
        n = len(me.vertices)
        P = np.empty(n * 3, np.float32); me.attributes["rest"].data.foreach_get("vector", P); P = P.reshape(n, 3)
        ze = s.get("zombie", 0.0)

        def gauss(q, r):
            d = np.linalg.norm(P - np.array(q, np.float32), axis=1)
            return np.exp(-(d / r) ** 2)
        er = 0.031 if ze else 0.02          # ölünün göz çukuru çökük ve karanlıktır; üstten bakışta da seçilir
        eye = np.maximum(gauss(J["joint-l-eye"], er), gauss(J["joint-r-eye"], er))
        em = (J["joint-l-eye"] + J["joint-r-eye"]) / 2
        # saçlı deri: alında yüksek, ensede alçak saç çizgisinin üstü
        hz = em.z + 0.058 - 0.62 * np.clip(P[:, 1] - em.y + 0.01, 0.0, 0.2) + 0.010 * np.sin(P[:, 0] * 90.0)
        scalp = np.clip((P[:, 2] - hz) / 0.016, 0, 1) * (np.abs(P[:, 0] - em.x) < 0.13) * (P[:, 2] > em.z - 0.075) if ze else np.zeros(n, np.float32)
        blood = np.zeros(n, np.float32); core = np.zeros(n, np.float32)
        rs = random.Random(s.get("seed", 3) * 7 + 1)
        if ze:
            mo = J["joint-mouth"]
            dx = np.abs(P[:, 0] - mo.x - 0.012 * np.sin(P[:, 2] * 40)); dn = mo.z + 0.012 - P[:, 2]
            fr = (P[:, 1] < J["joint-neck"].y + 0.03)
            mb = s.get("mouthblood", 1.0)
            drip = np.clip(1.15 - dx / (0.028 + np.clip(dn, 0, 1) * 0.3), 0, 1) * (dn > 0) * np.clip(1.25 - dn / (0.38 * mb + 0.05), 0, 1) * fr
            blood = np.maximum(blood, drip * min(1.0, mb))
            for sd in ("l", "r"):
                hd = self.h.arm.data.bones["hand_" + sd].head_local
                d = np.linalg.norm(P - np.array(hd), axis=1)
                blood = np.maximum(blood, np.clip(1.0 - (d - 0.1) / 0.16, 0, 0.72 if sd == "r" else 0.5) * (np.abs(P[:, 0]) > 0.18))
            for (q, rr) in self.wounds:
                g_ = gauss(q, rr * 1.7)
                # yaradan aşağı süzülen kan
                dz = q[2] - P[:, 2]
                lat = np.hypot(P[:, 0] - q[0], P[:, 1] - q[1])
                st = np.clip(1 - lat / (rr * 1.1), 0, 1) * (dz > 0) * np.clip(1 - dz / (0.3 + rr * 3), 0, 1)
                blood = np.maximum(blood, np.maximum(g_ * 1.1, st * 0.95)); core = np.maximum(core, gauss(q, rr * 0.7))
        for _ in range(s.get("splats", 0 if ze else 3)):
            q = (rs.uniform(-0.22, 0.22), rs.uniform(-0.18, 0.18), rs.uniform(0.35, 1.5)); r_ = rs.uniform(0.07, 0.17) * (1 if ze else 0.6)
            blood = np.maximum(blood, gauss(q, r_) * rs.uniform(0.7, 1.0) * (1 if ze else 0.55))
        low = np.clip((0.6 - P[:, 2]) / 0.55, 0, 1)
        for nm, v in (("m_eye", eye), ("m_scalp", scalp), ("m_blood", blood), ("m_core", core), ("m_low", low), ("m_fold", fold if fold is not None else np.zeros(n, np.float32))):
            a = me.attributes.get(nm) or me.attributes.new(nm, "FLOAT", "POINT")
            a.data.foreach_set("value", np.asarray(v, np.float32))

    def shell(self, gname, filt, mat, loose=0.02, smooth=10, fold=0.012, thick=0.006, tear=0.0, hem=0.0, src="helper-tights", sub=1, tuft=0.0, shape=None,
              holes=(), pin=0.0):
        """Bol kumaş kabuğu. loose: sayı ya da f(Vector)->m; fold: katlanma genliği; holes: [(nokta, yarıçap)] kesik."""
        h = self.h; J = h.joints
        ob = h.make_mesh(gname, [src] if isinstance(src, str) else list(src), mats=[mat], face_filter=filt)
        me = ob.data
        bm = bmesh.new(); bm.from_mesh(me)
        if sub:
            bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=sub, use_grid_fill=True)
        rs = random.Random(self.s.get("seed", 5) + len(gname))
        sd = rs.uniform(0, 50)
        if holes:
            kill = [f for f in bm.faces if any((f.calc_center_median() - q).length < r_ * (1 + 0.35 * _nz(f.calc_center_median(), (14, 14, 14), sd)) for q, r_ in holes) and self._arm_d(f.calc_center_median()) > 0.095]
            bmesh.ops.delete(bm, geom=kill, context="FACES")
        if tear > 0:
            vals = {f: _nz(f.calc_center_median(), (6, 6, 5), sd) + 0.45 * _nz(f.calc_center_median(), (21, 21, 17), sd * 2) for f in bm.faces}
            th = sorted(vals.values())[int(len(vals) * (1.0 - tear * 0.3)) - 1]
            bmesh.ops.delete(bm, geom=[f for f, v in vals.items() if v > th], context="FACES")
        for _ in range(int(round(hem * 5))):
            bnd = [f for f in bm.faces if any(e.is_boundary for e in f.edges)]
            bmesh.ops.delete(bm, geom=[f for f in bnd if rs.random() < 0.3 + 0.5 * max(0.0, _nz(f.calc_center_median(), (15, 15, 15), sd))], context="FACES")
        loosev = [v for v in bm.verts if not v.link_faces]
        bmesh.ops.delete(bm, geom=loosev, context="VERTS")
        bm.verts.ensure_lookup_table(); bm.normal_update()
        n = len(bm.verts)
        if n == 0:
            bm.to_mesh(me); bm.free(); return ob
        co = np.array([v.co for v in bm.verts], np.float32)
        ed = np.array([(e.verts[0].index, e.verts[1].index) for e in bm.edges], np.int32) if True else None
        bm.verts.index_update()
        ed = np.array([(e.verts[0].index, e.verts[1].index) for e in bm.edges], np.int32)
        bd = np.array([v.is_boundary for v in bm.verts])
        deg = np.bincount(ed.ravel(), minlength=n).astype(np.float32)[:, None]
        for _ in range(smooth):
            acc = np.zeros_like(co)
            np.add.at(acc, ed[:, 0], co[ed[:, 1]]); np.add.at(acc, ed[:, 1], co[ed[:, 0]])
            nw = co + (acc / np.maximum(deg, 1) - co) * 0.5
            co = np.where(bd[:, None], co * 0.85 + nw * 0.15, nw)
        for v, c in zip(bm.verts, co):
            v.co = c
        bm.normal_update()
        nrm = np.array([v.normal for v in bm.verts], np.float32)
        # katlanma: eklemlerde ve paçada yoğun, enine sırtlar
        R_ = self.h.arm.data.bones
        jn = [(R_["calf_l"].head_local, 0.16, 1.0), (R_["calf_r"].head_local, 0.16, 1.0), (R_["lowerarm_l"].head_local, 0.12, 1.0), (R_["lowerarm_r"].head_local, 0.12, 1.0),
              (R_["foot_l"].head_local + Vector((0, 0, 0.06)), 0.13, 1.1), (R_["foot_r"].head_local + Vector((0, 0, 0.06)), 0.13, 1.1),
              (R_["pelvis"].head_local, 0.2, 0.7), (R_["spine_01"].head_local, 0.18, 0.7), (R_["hand_l"].head_local, 0.1, 0.7), (R_["hand_r"].head_local, 0.1, 0.7)]
        fold_v = np.zeros(n, np.float32); disp = np.zeros(n, np.float32)
        for i in range(n):
            p = Vector(co[i])
            am = 0.35 + max([w * math.exp(-((p - q).length / r_) ** 2) for q, r_, w in jn])
            # eğik, kesintili kırışıklar: gürültüyle bükülmüş sırtlar (yatay halka görünmesin)
            wx = _nz(p, (4, 4, 4), sd + 3) * 0.16
            q_ = (p.x + wx, p.y - wx, p.z * 0.8 + p.x * 0.55 * (1 if p.x > 0 else -1) + p.y * 0.5 + wx)
            a = _nz(q_, (6, 6, 15), sd); b_ = _nz(q_, (13, 13, 24), sd + 7)
            rg = (1 - abs(a) * 3.4) * 0.65 + (1 - abs(b_) * 3.2) * 0.35
            rg *= 0.55 + 0.9 * max(0.0, _nz(p, (7, 7, 7), sd + 11) + 0.25)
            rg = max(-1.0, min(1.0, rg))
            L = loose(p) if callable(loose) else loose
            tf = 0.0
            if tuft:
                tf = tuft * max(0.0, 1 - 2.6 * abs(_nz(p, (26, 26, 11), sd))) + tuft * 0.6 * _nz(p, (11, 11, 8), sd)
            disp[i] = L + fold * am * rg + tf
            fold_v[i] = max(0.0, -rg * am - 0.05)
        co2 = co + nrm * disp[:, None]
        if shape is not None:
            co2 = shape(co2, nrm)
        rl = bm.verts.layers.float_vector.get("rest")
        for v, c in zip(bm.verts, co2):
            v.co = c; v[rl] = c
        bm.to_mesh(me); bm.free()
        for p in me.polygons:
            p.use_smooth = True
        self._masks(ob, True, np.clip(fold_v * 1.3, 0, 1))
        if thick:
            so = ob.modifiers.new("th", "SOLIDIFY"); so.thickness = thick; so.offset = -1.0; so.use_even_offset = False
            ob.modifiers.move(len(ob.modifiers) - 1, 0)
        self.objs.append(ob)
        return ob

    def _mat(self, key, spec, **kw):
        """spec: (doku, renk[, seçenekler])"""
        opt = dict(kw); 
        if len(spec) > 2:
            opt.update(spec[2])
        if self.s.get("zombie"):
            opt.setdefault("grime", 1.0)
        if self.s.get("burnt"):
            opt.setdefault("burn", 0.75)
        return cloth2(self.name + "_" + key, spec[0], spec[1], **opt)

    def _arm_d(self, p):
        """Dinlenme pozunda kol eksenine uzaklık: gövde deliği kolu yemesin."""
        R_ = self.h.arm.data.bones; d = 9.0
        for sd in ("l", "r"):
            a, b = R_["upperarm_" + sd].head_local, R_["hand_" + sd].head_local
            a = a.lerp(b, 0.12); v = b - a; t = max(0.0, min(1.0, (p - a).dot(v) / v.length_squared)); d = min(d, (p - a - v * t).length)
        return d

    def _hide_body(self, regions):
        """Giysinin altında kalan deriyi biraz içeri çek (delikten dışarı taşmasın), botun içini sil."""
        me = self.body.data
        bm = bmesh.new(); bm.from_mesh(me)
        il = bm.verts.layers.int.get("mh_index")
        kill = []
        for f in bm.faces:
            ids = [v[il] for v in f.verts]
            for filt, mode in regions:
                if mode == "del" and filt(ids):
                    kill.append(f); break
        shrink = set()
        for f in bm.faces:
            ids = [v[il] for v in f.verts]
            for filt, mode in regions:
                if mode == "in" and filt(ids):
                    shrink.update(f.verts); break
        bm.normal_update()
        nm = {v: v.normal.copy() for v in shrink}
        for v in shrink:
            v.co -= nm[v] * 0.007
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        bm.to_mesh(me); bm.free()

    def _clothes(self):
        s = self.s; h = self.h; J = h.joints; R_ = h.arm.data.bones
        ze = s.get("zombie", 0.0); tear = s.get("tear", 0.0); bl = s.get("cloth_blood", 0.0) if ze else s.get("cloth_blood", 0.55)
        soot = s.get("soot", 0.12 if ze else 0.25) * (1.0 if ze else 1.6)
        dirt = 0.95
        sleeve = s.get("sleeve", "long")
        neckz = self.neck - 0.02
        elbow = R_["lowerarm_l"].head_local; wrist = R_["hand_l"].head_local; ank = R_["foot_l"].head_local.z
        self.skin2 = skin2(self.name + "_skin2", s.get("skin", (0.6, 0.42, 0.32)), ze, s.get("rot", 0.35), s.get("burnt", False), s.get("blood", 0.35 if ze else 0.0) + (0.5 if ze else 0.12))
        self.body.data.materials.clear(); self.body.data.materials.append(self.skin2)
        self._masks(self.body)
        regions = []
        holes = []
        for g in s.get("gore", ()):
            if g == "ribs":
                sx = 1 if s.get("seed", 1) % 2 else -1
                self.rib_c = Vector((sx * 0.115, J["joint-neck"].y - 0.045, self.neck - 0.3)); self.rib_sx = sx
                holes.append((self.rib_c, 0.12))
            if g == "belly":
                holes.append((Vector((0.03, J["joint-pelvis"].y - 0.13, self.waist + 0.06)), 0.1))

        def arm_t(p, a, b_):
            return max(0.0, min(1.0, (a.z - p.z) / max(1e-3, a.z - b_.z)))
        coat = s.get("coat")
        if s.get("shirt"):
            mat = self._mat("shirt", s["shirt"], size=s.get("shirt_size", 0.3), dirt=dirt * 0.8, blood=bl, soot=soot)
            zcut = {"long": wrist.z + 0.03, "roll": elbow.z - 0.06, "short": elbow.z + 0.1, "none": 9}[sleeve]

            def pred(c, bs):
                if c.z > neckz + 0.015:
                    return False
                return not (bool(bs & (UA | LA)) and c.z < zcut)
            bones = TORSO | {"neck_01", "pelvis"} | (UA if sleeve != "none" else set()) | (LA if sleeve in ("long", "roll") else set())
            zlow = self.waist - (0.02 if s.get("tuck") else 0.13)
            jacket = bool(coat) or s.get("jacket")
            L0 = 0.03 if jacket else 0.017

            def loose(p):
                if abs(p.x) > abs(elbow.x) * 0.8 and p.z < neckz - 0.08:
                    return L0 * (0.95 + 0.5 * (1.0 if p.z < elbow.z else 0.3))
                hang = max(0.0, (self.waist + 0.16 - p.z)) * (0.12 if not s.get("tuck") else 0.02)
                return L0 + min(0.03, hang)
            f_ = self.face_in(bones, zlow, 9, pred, need=0.4)
            self.shell("shirt", f_, mat, loose, smooth=9, fold=0.016 if jacket else 0.013, tear=tear, hem=s.get("hem", 0.25) + tear, holes=holes)
            regions.append((self.face_in(bones, zlow + 0.05, neckz - 0.03, lambda c, bs: not (bool(bs & (UA | LA)) and c.z < zcut + 0.03), need=0.9), "in"))
            if sleeve == "roll":
                self.shell("rolls", self.face_in(LA, elbow.z - 0.095, elbow.z - 0.045, need=0.5), mat, 0.03, smooth=4, fold=0.012, thick=0.012)
        if coat or s.get("skirt"):
            sk = s.get("skirt") or s["shirt"]
            mat2 = mat if (coat and not s.get("skirt")) else self._mat("skirt", sk, dirt=dirt, blood=bl, soot=soot)
            zend = s.get("skirt_z", self.knee + 0.05)
            yf = J["joint-pelvis"].y

            def opn(c, bs):
                return s.get("skirt") is not None or not (c.y < yf - 0.02 and abs(c.x) < 0.035 + 0.1 * max(0.0, self.waist - c.z))
            self.shell("skirt", self.face_in({"pelvis", "spine_01"} | THIGH | CALF, zend, self.waist + 0.03, opn, need=-1), mat2, s.get("skirt_loose", 0.012),
                       smooth=6, fold=0.03, tear=tear, hem=s.get("hem", 0.4) + tear, src="helper-skirt")
        if s.get("pants"):
            mat = self._mat("pants", s["pants"], size=s.get("pants_size", 0.3), dirt=dirt * 1.3, blood=bl * 0.85, soot=soot)
            tuck = s.get("boots") and s.get("boot_top", 0.3) > 0.24
            zmin = (self.knee - 0.02) if s.get("shorts") else (ank + (0.16 if tuck else 0.015))

            def loosep(p):
                k = max(0.0, min(1.0, (self.waist - p.z) / 0.35))
                return 0.012 + 0.017 * k + (0.012 * max(0.0, (self.knee - p.z) / 0.4) if not tuck else -0.006 * max(0.0, (ank + 0.3 - p.z) / 0.15))
            fl = self.face_in({"pelvis", "spine_01"} | THIGH | CALF, zmin, self.waist + 0.05, need=0.4)
            self.shell("pants", fl, mat, loosep, smooth=8, fold=0.017, tear=tear * 0.75, hem=s.get("hem", 0.2) + tear)
            regions.append((self.face_in({"pelvis", "spine_01"} | THIGH | CALF, zmin + 0.04, self.waist + 0.0, need=0.9), "in"))
            if s.get("kneepads"):
                km = plain_mat(self.name + "_kpad", s["kneepads"], 0.6, nz=0.5)
                for sd in ("l", "r"):
                    kj = R_["calf_" + sd].head_local
                    self.shell("kp_" + sd, self.face_in(THIGH | CALF, kj.z - 0.07, kj.z + 0.07, lambda c, bs, k=kj: abs(c.x - k.x) < 0.09 and c.y < k.y + 0.02, need=0.4),
                               km, 0.045, smooth=3, fold=0.0, thick=0.012)
        if s.get("belt"):
            bm_ = plain_mat(self.name + "_belt", (0.05, 0.035, 0.022), 0.5)
            self.shell("belt", self.face_in({"pelvis", "spine_01"}, self.waist - 0.015, self.waist + 0.035, need=0.3), bm_, 0.034, smooth=3, fold=0.0, thick=0.008)
        if s.get("boots"):
            col = s["boots"]; bt = max(0.1, s.get("boot_top", 0.3) if s.get("boot_top", 0.3) < 0.24 else ank + 0.21)
            mat = cloth2(self.name + "_boot", "brown_leather", tuple(c * (0.62 if s.get("zombie") and max(col) > 0.3 else 1.0) for c in col), 0.2, dirt=(0.1 if GIB else 0.95) if s.get("zombie") else 0.42, wear=0.3, sheen=0.0, rough_mul=0.75, soot=0.5 if s.get("zombie") else 0.25,
                         grime=(0.08 if GIB else 1.0) if s.get("zombie") else 0.0, burn=1.0 if s.get("burnt") else 0.0, blood=0.5 if s.get("zombie") else 0.0, stripes=[(-1.0, 0.026, (0.02, 0.018, 0.016))])
            fb = self.face_in(FOOT | CALF, -1, bt, need=0.3)

            def shoe(co, nrm):
                """Ayakkabı kalıbı: kalın taban, yuvarlak burun."""
                z = co[:, 2]
                k = np.clip((0.1 - z) / 0.1, 0, 1)[:, None]
                c = co + nrm * np.array([1, 1, 0.3]) * k * 0.008
                c[:, 2] = np.where(c[:, 2] < 0.028, 0.0, c[:, 2])
                return c
            self._boot_ob = self.shell("boots", fb, mat, lambda p: 0.02 + (0.004 if p.z > ank + 0.05 else 0.0), smooth=150, fold=0.004, thick=0.008, src="body", shape=shoe, sub=0)
            # yumuşatma botun ağzını aşağı çeker: deri, botun GERÇEK ağzının biraz altından başlasın (yoksa bilek boş kalır, ayak kopuk yürür)
            zb = min(max((v.co.z for v in self._boot_ob.data.vertices if v.co.x * sx > 0), default=bt) for sx in (1, -1))
            self._shoes(mat)
            print("BOT", self.name, "ayak bileği %.3f istenen %.3f gerçek %.3f" % (ank, bt, zb), flush=True)
            regions.append((self.face_in(FOOT | CALF, -1, min(bt - 0.02, zb - 0.025), need=0.5), "del"))
        if s.get("gloves"):
            mat = plain_mat(self.name + "_glove", s["gloves"], 0.65, nz=0.5)
            self.shell("gloves", self.face_in(HAND | LA, -9, wrist.z + 0.06, need=0.5), mat, 0.006, smooth=1, fold=0.002, thick=0.003, src="body", sub=0)
        if s.get("vest"):
            mat = self._mat("vest", s["vest"], size=0.25, dirt=dirt, blood=bl * 0.8, soot=soot)
            armor = s.get("armor_vest")

            def pv(c, bs):
                if bs & (UA | LA):
                    return False
                if s.get("vest_open") and c.y < J["joint-neck"].y and abs(c.x) < 0.05:
                    return False
                return not (c.z > neckz - 0.07 and abs(c.x) < 0.085) and abs(c.x) < 0.2
            self.shell("vest", self.face_in(TORSO | {"pelvis"}, self.waist - (0.0 if armor else 0.05), neckz + 0.03, pv, need=0.3), mat,
                       0.05 if armor else 0.043, smooth=14, fold=0.004 if armor else 0.012, thick=0.02 if armor else 0.01, tear=tear * 0.5, hem=0.1 + tear * 0.5, holes=holes)
        if s.get("scarf"):
            mat = self._mat("scarf", s["scarf"], dirt=dirt, blood=bl, soot=soot)
            c0 = Vector((0, J["joint-neck"].y - 0.012, self.neck + 0.005))
            for q, (dz, rr, th) in enumerate(((0.0, 0.088, 0.036), (0.035, 0.078, 0.03), (-0.025, 0.1, 0.028))):
                pts = [c0 + Vector((math.cos(a) * rr, math.sin(a) * rr * 0.95 - (0.018 if math.sin(a) < 0 else 0), dz + 0.014 * math.sin(a * 2 + q))) for a in [2 * math.pi * i / 16 for i in range(17)]]
                o = tube_mesh(self.name + "_scarf%d" % q, pts, [th * (1 + 0.22 * math.sin(i * 2.7 + q)) for i in range(17)], mat, 8, wob=0.12, seed=q)
                self._rest_attr(o); self.bone_obj(o, "spine_03" if q == 2 else "neck_01", Matrix())
        if s.get("tie"):
            mat = self._mat("tie", ("cotton_jersey", s["tie"]), dirt=0.3, blood=bl)
            y0 = J["joint-neck"].y
            pts = [Vector((0.0, y0 - 0.085, neckz - 0.02)), Vector((0.006, y0 - 0.125, neckz - 0.1)), Vector((0.02, y0 - 0.15, neckz - 0.2)), Vector((0.035, y0 - 0.155, neckz - 0.32))]
            o = tube_mesh(self.name + "_tie", pts, [0.012, 0.016, 0.021, 0.024], mat, 6); self._rest_attr(o); self.bone_obj(o, "spine_03", Matrix())
        if s.get("bandage"):
            mat = self._mat("band", ("cotton_jersey", (0.62, 0.57, 0.48)), dirt=0.6, blood=1.0)
            b_ = s["bandage"]
            if b_ == "head":
                ez = J["joint-l-eye"].z
                self.shell("band", self.face_in({"head"}, ez + 0.02, ez + 0.075, need=0.5), mat, 0.011, smooth=2, fold=0.004, thick=0.004, src="body")
            else:
                q = R_["upperarm_" + b_].head_local.lerp(R_["lowerarm_" + b_].head_local, 0.55)
                self.shell("band", self.face_in({"upperarm_" + b_}, q.z - 0.05, q.z + 0.05, need=0.5), mat, 0.034, smooth=3, fold=0.006, thick=0.005)
        self._hide_body(regions)
        self._gore_parts()

    def _shoes(self, mat):
        """Ayağın dışbükey zarfından ayakkabı: burun tek parça, taban düz (parmaklar görünmesin). Ayak kemiğine sabit."""
        me0 = self._boot_ob.data
        co = np.empty(len(me0.vertices) * 3, np.float32); me0.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        for sd, sx in (("l", 1), ("r", -1)):
            q = co[(co[:, 0] * sx > 0) & (co[:, 2] < 0.105)]
            if len(q) < 20:
                continue
            c = q.mean(0); q = c + (q - c) * np.array([1.05, 1.035, 1.0]); q[:, 2] = np.where(q[:, 2] < 0.03, 0.0, q[:, 2] + 0.004)
            bm = bmesh.new()
            for v in q:
                bm.verts.new(v)
            r_ = bmesh.ops.convex_hull(bm, input=bm.verts[:])
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
            me = bpy.data.meshes.new(self.name + "_sh"); bm.to_mesh(me); bm.free()
            ob = bpy.data.objects.new(self.name + "_shoe_" + sd, me); bpy.context.scene.collection.objects.link(ob)
            rm = ob.modifiers.new("r", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = 0.011; rm.use_smooth_shade = True
            sm = ob.modifiers.new("s", "SMOOTH"); sm.iterations = 5; sm.factor = 0.5
            bpy.context.view_layer.update()
            me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            ob.modifiers.clear(); ob.data = me2
            for p_ in me2.polygons:
                p_.use_smooth = True
            me2.materials.clear(); me2.materials.append(mat)
            self._rest_attr(ob); self.bone_obj(ob, "foot_" + sd, Matrix())

    def _rest_attr(self, ob):
        """Yardımcı nesnelere giysi malzemesinin istediği öznitelikler."""
        me = ob.data; n = len(me.vertices)
        co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co)
        a = me.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", co)
        self._masks(ob)

    def _gore_parts(self):
        s = self.s; h = self.h; J = h.joints
        fl, gt = flesh_mat(), gut_mat()
        bn = bone_mat("bone_burnt", 0.75, (0.15, 0.11, 0.08)) if s.get("burnt") else bone_mat("bone_old", 0.78, (0.5, 0.41, 0.28))
        dark = flesh_mat("flesh_dark", (0.07, 0.006, 0.006), 0.3)
        rs = random.Random(s.get("seed", 1))
        for g in s.get("gore", ()):
            if g == "ribs":
                c = self.rib_c; sx = self.rib_sx
                o = blob(self.name + "_cav", 0.1, (0.6, 0.75, 1.05), dark, rs.random() * 9); o.location = c + Vector((-0.025 * sx, 0.03, 0))
                self.bone_obj(o, "spine_03", Matrix.Translation(o.location))
                for k in range(5):
                    z = c.z + 0.085 - k * 0.042
                    pts = []
                    for i in range(9):
                        a = math.radians(-105 + i * 21)
                        pts.append(Vector((c.x + sx * (-0.045 + 0.085 * math.cos(a)), c.y + 0.035 + 0.1 * math.sin(a), z - 0.012 * math.cos(a) - 0.004 * i)))
                    if k == 1 + s.get("seed", 1) % 3:
                        pts = pts[:4]                       # kırık kaburga
                    pts = [q_ + Vector((0, 0, rs.uniform(-0.006, 0.006))) for q_ in pts]
                    o = tube_mesh(self.name + "_rib%d" % k, pts, 0.0085 + 0.002 * rs.random(), bn, 6); self.bone_obj(o, "spine_03", Matrix())
                self._kill_body([(c, 0.105)])
            elif g == "jaw":
                m_ = J["joint-mouth"]
                self._kill_body([(m_ + Vector((0, 0.012, -0.035)), 0.047), (m_ + Vector((0, -0.01, -0.012)), 0.03)])
                o = blob(self.name + "_maw", 0.04, (0.95, 0.9, 0.8), dark, 3.0); self.bone_obj(o, "head", Matrix.Translation(m_ + Vector((0, 0.03, -0.02))))
                o = blob(self.name + "_tong", 0.02, (0.8, 0.8, 2.2), gt, 5.0); self.bone_obj(o, "head", Matrix.Translation(m_ + Vector((0.006, -0.0, -0.05))))
                pts = [m_ + Vector((0.026 * math.sin(a), 0.026 - 0.032 * math.cos(a), 0.004)) for a in [math.radians(-70 + 20 * i) for i in range(8)]]
                o = tube_mesh(self.name + "_teeth", pts, 0.0055, bone_mat("teeth", 0.2), 5); self.bone_obj(o, "head", Matrix())
            elif g == "belly":
                c = Vector((0.03, J["joint-pelvis"].y - 0.105, self.waist + 0.05))
                o = blob(self.name + "_bel", 0.085, (1.0, 0.5, 0.9), dark, 2.0); self.bone_obj(o, "spine_01", Matrix.Translation(c + Vector((0, 0.03, 0))))
                for k in range(4):
                    pts = []; p = c + Vector((rs.uniform(-0.05, 0.05), -0.01, rs.uniform(-0.03, 0.03)))
                    L_ = rs.randint(7, 13)
                    for i in range(L_):
                        pts.append(p.copy()); p = p + Vector((0.03 * math.sin(i * 1.4 + k * 2), -0.012 if i < 2 else 0.008 * math.cos(i), -0.026))
                    o = tube_mesh(self.name + "_gut%d" % k, pts, [0.017 + 0.004 * math.sin(i * 2) for i in range(L_)], gt, 7); self.bone_obj(o, "pelvis" if k < 2 else "spine_01", Matrix())
            elif g == "neckhole":
                # ısırılıp koparılmış boyun: düzgün bir top değil, birbirine geçmiş kaslar, sinir telleri, açıkta omur
                p = J["joint-neck"] + Vector((0.046, -0.012, 0.018))
                for k, (dx, dy, dz, r_, sq) in enumerate(((0, 0, 0, 0.034, (0.62, 0.95, 1.1)), (0.004, -0.020, 0.022, 0.017, (0.6, 0.8, 1.5)), (0.002, 0.020, -0.016, 0.018, (0.6, 1.1, 0.9)), (0.006, 0.004, 0.030, 0.012, (0.7, 1.3, 0.8)))):
                    o = blob(self.name + "_nk%d" % k, r_, sq, fl, 4.0); self.bone_obj(o, "neck_01", Matrix.Translation(p + Vector((dx, dy, dz))) @ Euler((0.3 * k, 0.2 * k, 0.5 * k)).to_matrix().to_4x4())
                for k in range(4):
                    a = p + Vector((0.018, -0.024 + 0.015 * k, 0.034 - 0.004 * k)); b_ = p + Vector((0.021 + 0.003 * (k % 2), -0.020 + 0.013 * k, -0.036))
                    m_ = a.lerp(b_, 0.5) + Vector((-0.012 + 0.006 * (k % 2), 0.004 * k - 0.006, 0))
                    o = tube_mesh(self.name + "_nt%d" % k, [a, m_, b_] if k % 2 else [a, m_], [0.0035, 0.0022, 0.0030][:3 if k % 2 else 2], bn if k == 1 else fl, 5); self.bone_obj(o, "neck_01", Matrix())

    def _kill_body(self, holes):
        me = self.body.data
        bm = bmesh.new(); bm.from_mesh(me)
        rl = bm.verts.layers.float_vector.get("rest")
        kill = []
        for f in bm.faces:
            c = sum((v[rl] for v in f.verts), Vector()) / len(f.verts)
            if any((c - q).length < r_ for q, r_ in holes) and self._arm_d(c) > 0.09:
                kill.append(f)
        bmesh.ops.delete(bm, geom=kill, context="FACES"); bm.to_mesh(me); bm.free()

    def _hair(self):
        s = self.s; h = self.h; J = h.joints
        ez = J["joint-l-eye"].z; ey = J["joint-l-eye"].y
        hatz = s.get("hat_z", ez + 0.035)
        if s.get("hair") and not s.get("hood"):
            col, kind = s["hair"]
            mat = hair2(self.name + "_hair2", col, s.get("grey", 0.0), bool(s.get("zombie")))

            cover = bool(s.get("helmet") or s.get("hat"))

            def pred(c, bs):
                front = c.y < ey + 0.035
                if cover and (front or c.z > ez + 0.05):      # başlığın altında kalan saç: yalnız şakak ve ense
                    return False
                if front:
                    return c.z > ez + 0.045
                if c.y < ey + 0.065:
                    return c.z > ez + 0.01
                return c.z > ez - (0.05 if kind != "short" else 0.035)
            off = {"short": 0.008, "medium": 0.016, "long": 0.018, "bald": 0}[kind]
            if s.get("helmet") or s.get("hat"):
                off *= 0.4
            if kind != "bald":
                self.shell("hair", self.face_in({"head", "neck_01"}, -9, 9, pred, need=0.6), mat, off, smooth=3, fold=0.0, thick=0.004, src="body", sub=1,
                           tuft={"short": 0.007, "medium": 0.02, "long": 0.018}[kind], tear=s.get("hairloss", (0.34 if kind == "short" else 0.18) if s.get("zombie") and not cover else 0.0) * 1.6)
            if kind == "long":
                # omuza dökülen tutamlar
                rs = random.Random(s.get("seed", 3) + 9)
                nk = J["joint-neck"]
                for i in range(15):
                    a = math.radians(-20 + 220 * i / 14.0)
                    r0 = 0.083
                    top = Vector((math.cos(a) * r0 * 0.92, self.headc.y + 0.01 + math.sin(a) * r0, ez + 0.02 + 0.03 * math.sin(a)))
                    L_ = s.get("hairlen", 0.22) * rs.uniform(0.75, 1.15)
                    pts = []
                    for q in range(6):
                        u = q / 5.0
                        out = 1.0 + 0.18 * math.sin(u * 2.4)
                        pts.append(Vector((top.x * out + rs.uniform(-0.008, 0.008), self.headc.y + 0.01 + (top.y - self.headc.y - 0.01) * out + 0.02 * u + rs.uniform(-0.008, 0.008), top.z - L_ * u)))
                    o = tube_mesh(self.name + "_lock%d" % i, pts, [0.016, 0.019, 0.018, 0.015, 0.011, 0.004], mat, 6, wob=0.15, seed=i)
                    self._rest_attr(o); self.bone_obj(o, "head", Matrix())
        if s.get("beard"):
            mat = hair2(self.name + "_beard2", s["beard"], s.get("grey", 0.0))
            mouth = J["joint-mouth"]; hc = self.headc

            def pb(c, bs):
                # göze göre: bıyık burnun altında, yanaklarda favoriye doğru yükselir; dudaklar açık
                if not (c.y < hc.y + 0.0 and c.z > ez - 0.135):
                    return False
                ax_ = abs(c.x)
                top = ez - 0.052 - 0.02 * min(1.0, max(0.0, ax_ - 0.012) / 0.02) + 0.05 * max(0.0, min(1.0, (ax_ - 0.036) / 0.026))
                lip = (c.x / 0.021) ** 2 + ((c.z - (ez - 0.072)) / 0.0085) ** 2 < 1.0
                return c.z < top and not lip
            self.shell("beard", self.face_in({"head", "neck_01"}, -9, 9, pb, need=0.6), mat, 0.004, smooth=1, fold=0.0, thick=0.002, src="body", sub=1, tuft=0.006)
        if not s.get("zombie"):
            # kaşlar: yüz yüzeyine oturan iki kısa tutam
            from mathutils.bvhtree import BVHTree
            me_ = self.body.data
            bv = BVHTree.FromPolygons([v.co for v in me_.vertices], [tuple(p_.vertices) for p_ in me_.polygons])
            hm = hair2(self.name + "_brow", tuple(c * 0.7 for c in (s.get("beard") or (s.get("hair") or ((0.08, 0.06, 0.04),))[0])), s.get("grey", 0.0) * 0.6)
            for sx in (-1, 1):
                pts = []
                for q in range(6):
                    u = q / 5.0
                    o_ = Vector((sx * (0.013 + 0.034 * u), ey - 0.2, ez + 0.0145 + 0.0065 * math.sin(u * 2.2) - 0.003 * u))
                    h_ = bv.ray_cast(o_, Vector((0, 1, 0)), 0.4)[0]
                    if h_ is not None:
                        pts.append(h_ + Vector((0, 0.0005, 0)))
                e_ = J["joint-l-eye" if sx > 0 else "joint-r-eye"]
                h_ = bv.ray_cast(Vector((e_.x, ey - 0.2, e_.z - 0.0005)), Vector((0, 1, 0)), 0.4)[0]
                if h_ is not None:
                    im_ = plain_mat("iris", (0.035, 0.022, 0.014), 0.12)
                    o = blob(self.name + "_iris%d" % sx, 0.0056, (1.0, 0.22, 1.0), im_, 1.0, 0.0)
                    self.bone_obj(o, "head", Matrix.Translation(h_ + Vector((0, 0.0004, 0))))
                if len(pts) > 3:
                    o = tube_mesh(self.name + "_brow%d" % sx, pts, [0.0032, 0.0042, 0.0042, 0.0038, 0.003, 0.0016][:len(pts)], hm, 5, wob=0.1, seed=3)
                    self._rest_attr(o); self.bone_obj(o, "head", Matrix())
        hat = s.get("hat")
        if hat:
            kind, tex, tint = hat
            mat = self._mat("hat", (tex, tint), dirt=0.5, blood=0.3 if s.get("zombie") else 0.05, soot=0.3)
            zh = ez + 0.03
            self.shell("hat", self.face_in({"head"}, -9, 9, lambda c, bs: c.z > zh + max(0.0, 0.03 * (1 if c.y < ey + 0.05 else -0.6)), need=0.6), mat, 0.016, smooth=12, fold=0.006,
                       thick=0.006, src="body")
            if kind == "beanie":
                self.shell("hatb", self.face_in({"head"}, -9, 9, lambda c, bs: zh + (0.02 if c.y < ey + 0.05 else -0.02) < c.z < zh + (0.065 if c.y < ey + 0.05 else 0.03), need=0.6),
                           mat, 0.024, smooth=6, fold=0.006, thick=0.01, src="body")
            elif kind in ("cap", "police"):
                pk = plain_mat(self.name + "_peak", tuple(c * 0.6 for c in tint) if kind == "cap" else (0.012, 0.012, 0.014), 0.5)
                o = blob(self.name + "_visor", 0.075, (1.0, 0.95, 0.12), pk, 1.0, 0.02)
                self.bone_obj(o, "head", Matrix.Translation(Vector((0, ey - 0.03, zh + 0.032))) @ Euler((math.radians(12), 0, 0)).to_matrix().to_4x4())
        if s.get("hood"):
            mat = self._mat("hood", s["hood"], dirt=0.5, blood=0.4 if s.get("zombie") else 0.1, soot=0.2)
            self.shell("hood", self.face_in({"head", "neck_01"}, self.neck - 0.02, 9, lambda c, bs: c.y > ey + 0.03 or c.z > ez + 0.06, need=0.6), mat, 0.024, smooth=16, fold=0.012, thick=0.008, src="body")
        if s.get("veil"):
            mat = self._mat("veil", ("rough_linen", s["veil"]), dirt=0.6, blood=0.7)
            c = self.headc
            for i in range(9):
                a = math.radians(10 + 160 * i / 8.0)
                pts = [Vector((math.cos(a) * 0.09 * (1 + u * 1.1), c.y + 0.02 + math.sin(a) * 0.1 * (1 + u * 0.9), ez + 0.07 - 0.62 * u + 0.012 * math.sin(i * 3 + u * 9))) for u in [q / 6 for q in range(7)]]
                o = tube_mesh(self.name + "_veil%d" % i, pts, [0.02, 0.026, 0.03, 0.034, 0.036, 0.034, 0.02], mat, 5, wob=0.35, seed=i + 40)
                self._rest_attr(o); self.bone_obj(o, "head" if i % 2 else "neck_01", Matrix())

    def _gear(self):
        super()._gear()
        s = self.s; J = self.h.joints; R_ = self.h.arm.data.bones
        for ob in self.objs:
            if ob.name.startswith(self.name + "_helmet"):      # kask başa otursun: küçült, indir, kirlet
                for v in ob.data.vertices:
                    v.co = Vector((v.co.x * 0.88, v.co.y * 0.9, v.co.z * 0.95 - 0.012))
                self._rest_attr(ob); ob.data.materials.clear()
                m_ = cloth2(self.name + "_helm2", "brown_leather", s["helmet"], 0.5, dirt=0.75, wear=0.5, blood=0.4 if s.get("zombie") else 0.0, sheen=0.0, rough_mul=0.55, soot=0.5)
                ob.data.materials.append(m_)
        if s.get("helmet"):
            # kaskın içinde kalan kafatası silinir: küçültülen kasktan alın taşmasın
            ez_ = J["joint-l-eye"].z
            bm = bmesh.new(); bm.from_mesh(self.body.data); rl = bm.verts.layers.float_vector.get("rest")
            kill = [f for f in bm.faces if (sum((v[rl] for v in f.verts), Vector()) / len(f.verts)).z > ez_ + 0.024]
            bmesh.ops.delete(bm, geom=kill, context="FACES"); bm.to_mesh(self.body.data); bm.free()
        if s.get("helmet") and s.get("helmet_brim"):
            m_ = bpy.data.materials.get(self.name + "_helm2")
            top = J["joint-head-2"]; hc = self.headc
            o = blob(self.name + "_brim", 0.142, (0.92, 1.2, 0.09), m_, 1.0, 0.0)
            self._rest_attr(o); self.bone_obj(o, "head", Matrix.Translation(Vector((0, hc.y + 0.022, top.z - 0.112))))
        if s.get("canteen"):
            m_ = plain_mat(self.name + "_cant", (0.13, 0.14, 0.09), 0.6, nz=0.5)
            o = blob(self.name + "_cant", 0.06, (0.6, 1.0, 1.2), m_, 1.0, 0.02); self.bone_obj(o, "pelvis", Matrix.Translation(Vector((-0.17, J["joint-pelvis"].y + 0.06, self.waist - 0.09))))
            o = blob(self.name + "_pch", 0.065, (0.7, 1.2, 1.0), m_, 2.0, 0.04); self.bone_obj(o, "pelvis", Matrix.Translation(Vector((0.17, J["joint-pelvis"].y + 0.05, self.waist - 0.07))))
        if s.get("courier"):
            # kapağı yarı açılmış, yamulmuş teslimat kutusu ve omuz askıları
            jn = J["joint-neck"]; m_ = cloth2(self.name + "_box", "hessian_230", s["courier"], 0.6, dirt=0.9, wear=0.7, blood=0.7, sheen=0.0, rough_mul=0.7, soot=0.5, stripes=[(jn.z - 0.27, jn.z - 0.225, (0.75, 0.73, 0.64))])
            k_ = plain_mat(self.name + "_trim", (0.03, 0.03, 0.03), 0.6, nz=0.4)

            sd = Vector((s["seed"] * 1.7, 3.1, 0))
            pr_ = cloth2(self.name + "_print", "rough_linen", (0.60, 0.565, 0.47), 0.4, dirt=1.0, wear=0.8, blood=0.6, sheen=0.0, soot=0.6, grime=1.0)

            def soft(c, sz, rx, rz, puff, dent, sag):
                """Birim küp noktası -> kumaş kutunun yüzeyi: köşesi yuvarlak, yüzü şişkin, yer yer içeri göçmüş, altı sarkık."""
                R3 = Euler((math.radians(rx), 0, math.radians(rz))).to_matrix()

                def f(u, off=0.0):
                    u = Vector(u); q = Vector([max(-1.0, min(1.0, t * 2)) for t in u]); r = 0.86
                    k = Vector([max(-r, min(r, t)) for t in q]); d = q - k
                    if d.length > 1e-6:
                        q = k + d.normalized() * (1 - r) * min(1.0, d.length / (1 - r))
                    pil = (1 - q.x ** 2) * (1 - q.y ** 2) + (1 - q.y ** 2) * (1 - q.z ** 2) + (1 - q.x ** 2) * (1 - q.z ** 2)
                    n = q.normalized(); v = Vector((q.x * sz[0], q.y * sz[1], q.z * sz[2])) * 0.5
                    v += n * (puff * pil + off - dent * max(0.0, noise.noise(v * 7.5 + sd) - 0.05) * 2.2 + 0.006 * noise.noise(v * 26.0 + sd))
                    v.x *= 1.0 + sag * max(0.0, -q.z); v.x += 0.018 * noise.noise(Vector((0, 0, v.z * 6.0)) + sd)
                    return R3 @ v + c
                return f

            def emit(n, bm, mt):
                me = bpy.data.meshes.new(self.name + n); bm.normal_update(); bm.to_mesh(me); bm.free()
                for p_ in me.polygons:
                    p_.use_smooth = True
                me.materials.append(mt); o = bpy.data.objects.new(self.name + n, me); sc.collection.objects.link(o)
                self._rest_attr(o); self.bone_obj(o, "spine_03", Matrix())

            def sack(n, f, mt, cuts=11):
                bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
                bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
                for v in bm.verts:
                    v.co = f(v.co)
                emit(n, bm, mt)

            def seam(n, f, a, b, r=0.0065, off=0.002, mt=None):
                a, b = Vector(a), Vector(b)
                o = tube_mesh(self.name + n, [f(a.lerp(b, i / 12.0), off) for i in range(13)], r, mt or k_, 6, wob=0.12, seed=len(n))
                self._rest_attr(o); self.bone_obj(o, "spine_03", Matrix())
            y = jn.y + 0.27; h = 0.5
            bx = soft(Vector((0, y, jn.z - 0.2)), (0.36, 0.27, 0.37), 4, 5, 0.012, 0.030, 0.05)
            sack("_box", bx, m_)
            ld = soft(Vector((0.012, y + 0.035, jn.z + 0.035)), (0.375, 0.285, 0.032), -17, 9, 0.006, 0.020, 0.0)
            sack("_lid", ld, m_, 9)
            for i, (ax, ay) in enumerate(((-h, -h), (h, -h), (h, h), (-h, h))):       # biyeli dikişler
                bx_, by_ = ((h, -h), (h, h), (-h, h), (-h, -h))[i]
                seam("_sv%d" % i, bx, (ax, ay, -h), (ax, ay, h))
                seam("_sb%d" % i, bx, (ax, ay, -h), (bx_, by_, -h)); seam("_st%d" % i, bx, (ax, ay, h), (bx_, by_, h), 0.0085)
                seam("_sl%d" % i, ld, (ax, ay, 0), (bx_, by_, 0), 0.0095)
            # arkadaki solmuş baskı: çoğu silinmiş açık bir levha, ortasında koyu şerit
            for n, w0, z0, z1, mt, of in (("_pr", 0.36, -0.30, 0.10, pr_, 0.0035), ("_pb", 0.27, -0.16, -0.06, k_, 0.0050)):
                bm = bmesh.new(); N = 14; g = [[bm.verts.new(bx((-w0 + 2 * w0 * i / N, h, z0 + (z1 - z0) * j / N), of)) for i in range(N + 1)] for j in range(N + 1)]
                for j in range(N):
                    for i in range(N):
                        e = min(i, N - 1 - i, j, N - 1 - j); t = noise.noise(Vector((i * 0.33, j * 0.33, s["seed"] + 0.5)))
                        if t > (0.10 if e < 2 else 0.30):
                            continue                                               # yırtılıp dökülmüş yerler
                        bm.faces.new((g[j][i + 1], g[j][i], g[j + 1][i], g[j + 1][i + 1]))
                bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); emit(n, bm, mt)
            for sx in (-0.26, 0.24):                                               # kapağın sallanan kayışları
                p0 = ld((sx, h, 0), 0.004); pts = [p0 + Vector((0.010 * math.sin(i * 1.3 + sx * 9), 0.012 + 0.004 * i, -0.034 * i)) for i in range(6 if sx < 0 else 4)]
                o = tube_mesh(self.name + "_ls%d" % int(sx * 100), pts, 0.0075, k_, 5); self._rest_attr(o); self.bone_obj(o, "spine_03", Matrix())
            for sx in (-1, 1):
                pts = [Vector((sx * 0.1, jn.y + 0.13, jn.z - 0.04)), Vector((sx * 0.1, jn.y + 0.02, jn.z + 0.045)), Vector((sx * 0.105, jn.y - 0.1, jn.z - 0.03)), Vector((sx * 0.125, jn.y - 0.14, jn.z - 0.16)), Vector((sx * 0.16, jn.y - 0.06, jn.z - 0.3)), Vector((sx * 0.15, jn.y + 0.12, jn.z - 0.34))]
                o = tube_mesh(self.name + "_bs%d" % sx, pts, 0.016, k_, 6); self._rest_attr(o); self.bone_obj(o, "spine_03", Matrix())
        if s.get("strap"):
            m_ = plain_mat(self.name + "_strap", s["strap"], 0.7, nz=0.4)
            y0 = J["joint-neck"].y; z0 = self.neck
            pts = [Vector((-0.1, y0 + 0.0, z0 - 0.0)), Vector((-0.06, y0 - 0.12, z0 - 0.12)), Vector((0.02, y0 - 0.165, z0 - 0.25)), Vector((0.12, y0 - 0.13, z0 - 0.38)), Vector((0.17, y0 - 0.02, z0 - 0.45))]
            o = tube_mesh(self.name + "_strap", pts, 0.014, m_, 5); self.bone_obj(o, "spine_03", Matrix())


# ---------------------------------------------------------------- yeni silahlar
GUNS["glauncher"] = {"butt": 0.36, "kick": 0.06, "muzzle": (0, -0.47, 0.012), "grip": (0.0, 0.07, -0.085), "fore": (0.0, -0.25, -0.075),
                     "well": (0.0, -0.1, -0.02), "rack": (0.045, -0.1, 0.02), "parts": [
    ("b", (0.05, 0.16, 0.07), (0, 0.06, 0), "poly"),
    ("c", (0.062, 0.12), (0, -0.09, -0.012), "steel", {"v": 18}),
    ("c", (0.05, 0.03), (0, -0.165, -0.012), "poly", {"v": 18}),
    ("c", (0.027, 0.28), (0, -0.32, 0.012), "steel"),
    ("c", (0.031, 0.03), (0, -0.45, 0.012), "steel"),
    ("b", (0.03, 0.3, 0.018), (0, -0.2, 0.058), "poly"),
    ("b", (0.034, 0.04, 0.05), (0, -0.05, 0.09), "poly"),
    ("b", (0.032, 0.04, 0.1), (0, -0.25, -0.05), "poly", {"rx": -8}),
    ("b", (0.034, 0.045, 0.11), (0, 0.075, -0.08), "poly", {"rx": 18}),
    ("b", (0.03, 0.2, 0.025), (0, 0.23, 0.01), "steel"),
    ("b", (0.042, 0.03, 0.13), (0, 0.345, -0.03), "poly"),
    ("b", (0.012, 0.055, 0.02), (0, 0.02, -0.048), "steel"),
    ("c", (0.02, 0.075), (0, -0.1, -0.03), "brass", {"tag": "shell"}),
]}
GUNS["flame"] = {"butt": 0.16, "kick": 0.008, "muzzle": (0, -0.66, 0.03), "grip": (0.0, 0.05, -0.07), "fore": (0.0, -0.24, -0.05),
                 "well": (0, 0.02, -0.03), "rack": (0.03, 0.02, 0.03), "parts": [
    ("c", (0.017, 0.62), (0, -0.2, 0.0), "steel"),
    ("c", (0.03, 0.2), (0, 0.04, 0.0), "olive"),
    ("b", (0.035, 0.05, 0.1), (0, 0.055, -0.06), "poly", {"rx": 14}),
    ("b", (0.03, 0.045, 0.085), (0, -0.24, -0.045), "poly", {"rx": -8}),
    ("c", (0.034, 0.14), (0, -0.56, 0.012), "steel", {"rt": 0.8}),
    ("c", (0.009, 0.4), (0, -0.4, -0.022), "brass"),
    ("c", (0.007, 0.05), (0, -0.63, -0.012), "brass"),
    ("c", (0.024, 0.02), (0.03, 0.0, 0.0), "red", {"ax": "x"}),
]}


def _flame_tanks(self):
    """Sırtta iki tank, taşıma kafesi ve silaha giden hortum (hortum her pozda yeniden bükülür)."""
    J = self.h.joints; b0 = J["joint-neck"]
    tm = cloth2(self.name + "_tank", "brown_leather", (0.2, 0.21, 0.13), 0.4, dirt=0.8, wear=0.6, sheen=0.0, rough_mul=0.6, soot=0.4)
    st = plain_mat("gunsteel", (0.03, 0.03, 0.032), 0.38, 0.85)
    for x in (-0.085, 0.085):
        z0 = b0.z - 0.42; y = b0.y + 0.215
        pts = [Vector((x, y, z0 + d)) for d in (0.0, 0.012, 0.04, 0.12, 0.25, 0.36, 0.4, 0.425, 0.435)]
        o = tube_mesh(self.name + "_tk%d" % (x > 0), pts, [0.03, 0.058, 0.075, 0.078, 0.078, 0.076, 0.06, 0.03, 0.02], tm, 14); self._rest_attr(o); self.bone_obj(o, "spine_03", Matrix())
        o = tube_mesh(self.name + "_vl%d" % (x > 0), [Vector((x, y, z0 + 0.43)), Vector((x, y, z0 + 0.48))], 0.013, st, 8); self.bone_obj(o, "spine_03", Matrix())
    o = tube_mesh(self.name + "_mf", [Vector((-0.085, b0.y + 0.215, b0.z + 0.055)), Vector((0.085, b0.y + 0.215, b0.z + 0.055))], 0.01, st, 6); self.bone_obj(o, "spine_03", Matrix())
    for z in (-0.12, -0.32):
        o = tube_mesh(self.name + "_fr%d" % int(-z * 100), [Vector((-0.17, b0.y + 0.15, b0.z + z)), Vector((0.17, b0.y + 0.15, b0.z + z))], 0.013, st, 6); self.bone_obj(o, "spine_03", Matrix())
    self.hose_a = Vector((-0.085, b0.y + 0.2, b0.z - 0.42))
    self.hose = tube_mesh(self.name + "_hose", [Vector((0, 0, i * 0.05)) for i in range(17)], 0.016, plain_mat(self.name + "_hs", (0.03, 0.028, 0.026), 0.6), 7)
    self.objs.append(self.hose)

    def dyn(P):
        rig = self.rig; arm = self.h.arm.matrix_world
        A_ = rig.H["spine_03"] + rig.D["spine_03"] @ (self.hose_a - rig.head["spine_03"])
        a0 = arm @ A_
        G = self.gun.matrix_world if "_gun" in P or rig.gunM is None else arm @ rig.gunM
        b_ = G @ Vector((0, 0.14, -0.01))
        t0 = (arm.to_3x3() @ rig.D["spine_03"] @ Vector((-0.2, 0.0, -0.3))); t1 = G.to_3x3() @ Vector((0, 0.26, -0.16))
        pts = []
        for i in range(17):
            u = i / 16.0
            q = a0 * (1 - u) ** 3 + (a0 + t0) * 3 * u * (1 - u) ** 2 + (b_ + t1) * 3 * u * u * (1 - u) + b_ * u ** 3
            q.z = max(q.z, 0.02); pts.append(q)
        up = Vector((0.13, 0.27, 0.95)).normalized(); me = self.hose.data; k_ = 0
        for i, p in enumerate(pts):
            t = (pts[min(16, i + 1)] - pts[max(0, i - 1)]).normalized(); x = t.cross(up).normalized(); y = t.cross(x)
            for q in range(7):
                aa = 2 * math.pi * q / 7
                me.vertices[k_].co = p + x * math.cos(aa) * 0.016 + y * math.sin(aa) * 0.016; k_ += 1
        me.update(); self.hose.matrix_world = Matrix()
    self.dyn = dyn


# ---------------------------------------------------------------- görünüm: gece sayfalarının kıyafet ayrıntıları
def _up(n, **kw):
    SPECS[n] = dict(SPECS[n], **kw)


_LOOK = {
    "hero": dict(kneepads=(0.05, 0.05, 0.045), canteen=True, scarf=("hessian_230", (0.3, 0.24, 0.15)), soot=0.35, boot_top=0.3, helmet_brim=False, shirt=("rough_linen", (0.27, 0.29, 0.18)),
                 pants=("ribbed_corduroy", (0.24, 0.23, 0.16)), vest=("caban", (0.17, 0.18, 0.12)), armor_vest=True, helmet=(0.2, 0.22, 0.14), backpack=None, rucksack=((0.20, 0.185, 0.115), (0.17, 0.165, 0.15))),
    "survivor1": dict(hat=("beanie", "knitted_fleece", (0.16, 0.13, 0.1)), scarf=("jersey_melange", (0.34, 0.11, 0.08)), canteen=True, kneepads=(0.07, 0.06, 0.05), soot=0.35, bandage="l",
                      shirt=("denim_fabric_04", (0.24, 0.3, 0.42)), pants=("cotton_jersey", (0.2, 0.19, 0.18)), vest=("caban", (0.27, 0.23, 0.15)), jacket=True),
    "survivor2": dict(hat=("cap", "cotton_jersey", (0.2, 0.15, 0.1)), plaid=True, shirt=("poly_wool_herringbone", (0.42, 0.13, 0.09), {"plaid": (0.05, 0.05, 0.06)}), strap=(0.1, 0.07, 0.04), canteen=True, soot=0.3,
                      pants=("denim_fabric", (0.25, 0.27, 0.32)), jacket=True, bandage="r"),
    "survivor3": dict(scarf=("hessian_230", (0.36, 0.33, 0.24)), strap=(0.12, 0.1, 0.06), kneepads=(0.06, 0.06, 0.055), soot=0.3, jacket=True, shirt=("knitted_fleece", (0.3, 0.34, 0.27)),
                      hat=("beanie", "knitted_fleece", (0.3, 0.1, 0.075)), hair=((0.13, 0.075, 0.04), "long"), hairlen=0.17, pants=("stretch_poplin", (0.21, 0.21, 0.24)), backpack=None, rucksack=((0.27, 0.165, 0.095), (0.26, 0.24, 0.19))),
    "civilian": dict(sleeve="long", jacket=True, shirt=("caban", (0.36, 0.29, 0.17)), hood=None, hat=("beanie", "knitted_fleece", (0.1, 0.14, 0.2)), scarf=None, bandage="r", soot=0.3, canteen=True, boot_top=0.3,
                     pants=("denim_fabric", (0.2, 0.26, 0.38)), backpack=None, rucksack=((0.20, 0.215, 0.19), (0.215, 0.085, 0.06)), boots=(0.16, 0.12, 0.09), beard=(0.12, 0.09, 0.07)),
    "walker": dict(gore=("ribs",), shirt=("stretch_poplin", (0.46, 0.49, 0.5))),
    "walker2": dict(gore=("neckhole",), hair=((0.075, 0.05, 0.035), "long"), skirt=("poly_wool_herringbone", (0.24, 0.09, 0.08)), skirt_z=0.5, sleeve="long", coat=None, shirt=("rough_linen", (0.17, 0.29, 0.28)), pants=("stretch_poplin", (0.2, 0.17, 0.15))),
    "walker3": dict(gore=("belly",), shirt=("caban", (0.2, 0.18, 0.16)), pants=("poly_wool_herringbone", (0.24, 0.22, 0.2)), hairloss=0.4, grey=0.3, hair=((0.17, 0.15, 0.13), "short")),
    "walker4": dict(gore=("jaw",), shirt=("rough_linen", (0.3, 0.32, 0.2))),
    "walker5": dict(gore=("ribs",), hat=("police", "stretch_poplin", (0.06, 0.07, 0.13)), shirt=("stretch_poplin", (0.17, 0.22, 0.38)), pants=("poly_wool_herringbone", (0.12, 0.13, 0.2)), vest=("caban", (0.09, 0.1, 0.13)), armor_vest=True),
    "walker6": dict(gore=("belly", "neckhole"), shirt=("cotton_jersey", (0.4, 0.48, 0.5)), skirt=("cotton_jersey", (0.42, 0.49, 0.51)), soot=0.4, grey=0.4, skirt_z=0.42, skirt_loose=0.02, sleeve="short", coat=None, boots=None),
    "walker7": dict(gore=("neckhole",), vest=("cotton_jersey", (0.95, 0.33, 0.03), {"stripes": [(1.14, 1.18, (0.8, 0.8, 0.72)), (1.28, 1.32, (0.8, 0.8, 0.72))]}), vest_open=True, helmet_brim=True, helmet=(0.42, 0.29, 0.05),
                    pants=("cotton_jersey", (0.16, 0.2, 0.32)), shirt=("cotton_jersey", (0.16, 0.2, 0.32))),
    "runner": dict(gore=("jaw",), hood=None, shirt=("jersey_melange", (0.5, 0.11, 0.08))),
    "runner2": dict(gore=("ribs",), shirt=("knitted_fleece", (0.48, 0.4, 0.5))),
    "runner3": dict(gore=("neckhole",), soot=0.5, hood=("knitted_fleece", (0.05, 0.08, 0.15)), jacket=True, shirt=("knitted_fleece", (0.05, 0.08, 0.15), {"stripes": [(1.2, 1.235, (0.4, 0.39, 0.35)), (1.26, 1.275, (0.4, 0.39, 0.35))]}), pants=("cotton_jersey", (0.075, 0.085, 0.12))),
    "brute": dict(gore=("belly",), shirt=("cotton_jersey", (0.44, 0.42, 0.38))),
    "boss": dict(gore=("ribs", "jaw"), pants=("denim_fabric", (0.12, 0.14, 0.18))),
    "bloater": dict(gore=("belly",), shirt=("jersey_melange", (0.55, 0.52, 0.42))),
    "climber": dict(gore=("jaw",), pants=("cotton_jersey", (0.2, 0.19, 0.19))),
    "charred": dict(gore=("ribs",)),
    "soldier": dict(gore=("jaw",), armor_vest=True, kneepads=(0.06, 0.06, 0.05), shirt=("rough_linen", (0.25, 0.28, 0.18)), pants=("ribbed_corduroy", (0.24, 0.26, 0.17)), vest=("caban", (0.14, 0.15, 0.1)), canteen=True),
}
SPECS["fireman"] = {"zombie": 1.0, "gender": 1, "muscle": 0.75, "weight": 0.65, "height": 0.68, "skin": ZSK_GREY, "rot": 0.4,
                    "shirt": ("hessian_230", (0.3, 0.22, 0.1), {"stripes": [(1.02, 1.07, (0.85, 0.82, 0.3)), (1.24, 1.29, (0.85, 0.82, 0.3))]}), "jacket": True,
                    "pants": ("hessian_230", (0.27, 0.2, 0.1), {"stripes": [(0.3, 0.35, (0.85, 0.82, 0.3))]}), "boots": (0.03, 0.03, 0.03), "boot_top": 0.22,
                    "helmet": (0.2, 0.025, 0.02), "helmet_brim": True, "gloves": (0.1, 0.08, 0.05), "beard": (0.07, 0.05, 0.04), "hair": ((0.06, 0.05, 0.04), "short"), "tear": 0.25, "cloth_blood": 1.0, "soot": 0.8,
                    "splats": 5, "wounds": 5, "blood": 0.7, "limp": 0.3, "tilt": 8, "seed": 201, "gore": ("jaw",), "mouthblood": 1.2}
SPECS["bride"] = {"zombie": 1.0, "gender": 0, "muscle": 0.3, "weight": 0.3, "height": 0.5, "age": 0.35, "skin": (0.6, 0.57, 0.53), "rot": 0.45,
                  "shirt": ("stretch_poplin", (0.54, 0.5, 0.43)), "sleeve": "none", "tuck": True, "skirt": ("stretch_poplin", (0.55, 0.5, 0.42)), "skirt_z": 0.13, "skirt_loose": 0.035,
                  "hair": ((0.05, 0.035, 0.03), "medium"), "hairloss": 0.2, "veil": (0.56, 0.52, 0.46), "tear": 0.3, "cloth_blood": 1.5, "splats": 7, "wounds": 4, "neckbite": True, "blood": 0.9, "tilt": -10, "seed": 211,
                  "gore": ("neckhole",), "mouthblood": 1.3, "soot": 0.45}
SPECS["office"] = {"zombie": 1.0, "gender": 1, "muscle": 0.4, "weight": 0.5, "height": 0.55, "age": 0.5, "skin": ZSK_YELL, "rot": 0.6,
                   "shirt": ("poly_wool_herringbone", (0.15, 0.16, 0.2)), "jacket": True, "vest": None, "pants": ("poly_wool_herringbone", (0.15, 0.16, 0.2)), "boots": (0.05, 0.03, 0.02), "boot_top": 0.11,
                   "tie": (0.5, 0.05, 0.05), "hair": ((0.05, 0.04, 0.035), "short"), "hairloss": 0.4, "tear": 0.3, "cloth_blood": 1.1, "splats": 6, "wounds": 5, "blood": 0.7, "tilt": 12, "seed": 221, "gore": ("ribs",)}
SPECS["coat"] = {"zombie": 1.0, "gender": 0, "muscle": 0.4, "weight": 0.55, "height": 0.45, "age": 0.6, "skin": ZSK_BLUE, "rot": 0.6,
                 "shirt": ("caban", (0.36, 0.2, 0.12)), "coat": True, "jacket": True, "skirt_z": 0.38, "skirt_loose": 0.03, "pants": ("cotton_jersey", (0.12, 0.11, 0.11)), "boots": (0.07, 0.05, 0.04), "boot_top": 0.3,
                 "scarf": ("jersey_melange", (0.16, 0.3, 0.26)), "hair": ((0.3, 0.27, 0.24), "long"), "grey": 0.35, "hairloss": 0.2, "tear": 0.25, "cloth_blood": 1.2, "splats": 6, "wounds": 4, "blood": 0.7, "tilt": 16, "seed": 231,
                 "gore": ("jaw",), "mouthblood": 1.4}
# koşucular: motokurye (kask, reflektörlü mont, sırtta teslimat kutusu) ve formalı sporcu (çubuklu forma, şort)
SPECS["runner4"] = {"zombie": 1.0, "gender": 1, "muscle": 0.5, "weight": 0.4, "height": 0.52, "skin": ZSK_YELL, "rot": 0.4,
                    "shirt": ("caban", (0.62, 0.2, 0.04), {"stripes": [(1.12, 1.165, (0.82, 0.8, 0.7))]}), "jacket": True, "sleeve": "long",
                    "pants": ("denim_fabric", (0.13, 0.14, 0.17)), "boots": (0.07, 0.06, 0.055), "boot_top": 0.15, "gloves": (0.05, 0.045, 0.04), "kneepads": (0.05, 0.05, 0.05),
                    "helmet": (0.62, 0.6, 0.55), "beard": (0.05, 0.04, 0.03), "hair": ((0.05, 0.04, 0.03), "short"), "courier": (0.4, 0.12, 0.03), "tear": 0.25, "cloth_blood": 1.2, "soot": 0.4,
                    "splats": 7, "wounds": 4, "blood": 0.8, "neckbite": True, "tilt": -12, "seed": 241, "gore": ("neckhole",), "mouthblood": 1.4}
SPECS["runner5"] = {"zombie": 1.0, "gender": 1, "muscle": 0.72, "weight": 0.25, "height": 0.62, "age": 0.35, "skin": ZSK_GREY, "rot": 0.5,
                    "shirt": ("jersey_melange", (0.4, 0.28, 0.08), {"stripes": [(z_, z_ + 0.065, (0.035, 0.08, 0.065)) for z_ in (0.9, 1.03, 1.16, 1.29, 1.42)]}), "sleeve": "short",
                    "pants": ("cotton_jersey", (0.045, 0.075, 0.068)), "shorts": True, "soot": 0.7, "boots": (0.42, 0.4, 0.38), "boot_top": 0.19, "hair": ((0.07, 0.05, 0.035), "medium"), "hairloss": 0.2,
                    "tear": 0.35, "cloth_blood": 1.0, "splats": 7, "wounds": 7, "blood": 1.0, "tilt": 6, "seed": 251, "gore": ("jaw",), "mouthblood": 1.5}
for _n, _k in _LOOK.items():
    if _n in ("survivor1", "survivor2", "survivor3", "civilian"):
        for _w in ("rifle", "shotgun", "smg", "sniper", "lmg", "glauncher", "flame"):
            _s = dict(SPECS[_n], gun=_w, seed=zlib.crc32(_n.encode()) & 0xffff); _s.update(_k)
            if _w == "flame":
                _s["backpack"] = _s["rucksack"] = None
            SPECS["%s_%s" % (_n, _w)] = _s
    else:
        _up(_n, **_k)
for _w in ("shotgun", "lmg", "sniper", "glauncher"):
    SPECS["hero_" + _w] = dict(SPECS["hero"], gun=_w)
# silahsız ekip hareketleri (pansuman, sevinç): clips.act_clips
for _n in ("survivor1", "survivor2", "survivor3", "civilian", "hero"):
    _s = dict(SPECS[_n + "_rifle" if _n != "hero" else _n], act=True); _s.pop("gun", None); _s.pop("laser", None); SPECS[_n + "_act"] = _s
for _n in list(SPECS):
    if _n.endswith(("_noarm", "_work")) or _n in ("survivor1", "survivor2", "survivor3", "civilian", "crawler"):
        del SPECS[_n]
def _rucksack(self, col, roll=(0.21, 0.215, 0.17)):
    """Kanvas asker çantası: dolgun gövde, sarkan kapak, deri kayışlar, ön ve yan cepler, üstte battaniye rulosu, teneke maşrapa."""
    J = self.h.joints; jn = J["joint-neck"]; sd = float(self.s.get("seed", 41) % 97)
    can = cloth2(self.name + "_ruck", "hessian_230", col, 0.3, dirt=0.9, wear=0.6, sheen=0.2, soot=0.5)
    flap = cloth2(self.name + "_rflap", "hessian_230", tuple(c * 0.78 for c in col), 0.3, dirt=1.0, wear=0.8, sheen=0.2, soot=0.6)
    wool = cloth2(self.name + "_rroll", "caban", roll, 0.3, dirt=0.8, wear=0.5, sheen=0.3, soot=0.4)
    lth = plain_mat(self.name + "_rlth", (0.055, 0.032, 0.018), 0.6, nz=0.5)
    mtl = plain_mat("ruck_metal", (0.34, 0.31, 0.25), 0.35, 0.85)

    def add(bm, n, mt, smooth=True):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(self.name + n); bm.to_mesh(me); bm.free()
        for f in me.polygons:
            f.use_smooth = smooth
        me.materials.append(mt); o = bpy.data.objects.new(self.name + n, me); sc.collection.objects.link(o)
        self._rest_attr(o); self.bone_obj(o, "spine_03", Matrix())
        return o

    def nz(q, k, o=0.0):
        return noise.noise(Vector((q[0] * k + sd + o, q[1] * k - sd, q[2] * k + o * 2)))

    def sack(n, c, size, mt, p=3.0, taper=0.12, sag=0.10, wr=1.0, nu=26, nt=48):
        """Dolu bez torba: üstte büzgü, altta ağırlıkla genişleme, kumaş kıvrımları."""
        bm = bmesh.new(); rows = []
        for i in range(nu + 1):
            v = -1 + 2 * i / nu
            k = max(0.02, 1 - abs(v) ** 5) ** 0.38 * (1 - taper * max(0.0, v)) * (1 + sag * math.exp(-((v + 0.5) / 0.4) ** 2))
            row = []
            for j in range(nt):
                a = 2 * math.pi * j / nt; cs, sn = math.cos(a), math.sin(a)
                r = (abs(cs) ** p + abs(sn) ** p) ** (-1 / p)
                q = Vector((c[0] + size[0] / 2 * r * cs * k, c[1] + size[1] / 2 * r * sn * k, c[2] + size[2] / 2 * v))
                d = 0.012 * nz(q, 11) + 0.009 * (0.35 - abs(nz((q[0], q[1], q[2] * 2.2), 16, 5))) + 0.004 * math.sin(a * 19 + 3 * nz(q, 6)) * math.exp(-((v - 0.72) / 0.22) ** 2)
                row.append(bm.verts.new(q + Vector((cs, sn, 0)) * d * wr + Vector((0, 0, 0.012 * nz(q, 7, 3) * wr))))
            rows.append(row)
        for r0, r1 in zip(rows, rows[1:]):
            for j in range(nt):
                bm.faces.new((r0[j], r0[(j + 1) % nt], r1[(j + 1) % nt], r1[j]))
        bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
        return add(bm, n, mt)

    def sheet(n, path, hw, mt, droop=0.03, th=0.007, na=17):
        """Kenarları aşağı sarkan kapak: path orta çizgi (y, z), hw yarım genişlik."""
        bm = bmesh.new(); rows = []
        fine = []
        for (y0, z0), (y1, z1) in zip(path, path[1:]):
            fine += [(y0 + (y1 - y0) * t / 5, z0 + (z1 - z0) * t / 5) for t in range(5)]
        fine.append(path[-1])
        for i, (y, z) in enumerate(fine):
            t = i / (len(fine) - 1); row = []
            for j in range(na):
                b = -1 + 2 * j / (na - 1)
                q = Vector((b * hw * (1 - 0.06 * t), y, z - droop * abs(b) ** 3.5))
                row.append(bm.verts.new(q + Vector((0, 0.010 * nz(q, 13) + 0.006 * nz(q, 30, 2), 0.010 * nz(q, 12, 4)))))
            rows.append(row)
        for r0, r1 in zip(rows, rows[1:]):
            for j in range(na - 1):
                bm.faces.new((r0[j], r0[j + 1], r1[j + 1], r1[j]))
        o = add(bm, n, mt); m = o.modifiers.new("th", "SOLIDIFY"); m.thickness = th
        return o

    def belt(n, pts, w, side, mt, th=0.006):
        """Yassı kayış: pts orta çizgi, side genişlik yönü."""
        bm = bmesh.new(); rows = []; sv = Vector(side).normalized()
        P = [Vector(p) for p in pts]
        F = []
        for a, b in zip(P, P[1:]):
            F += [a.lerp(b, t / 4) for t in range(4)]
        F.append(P[-1])
        for i, q in enumerate(F):
            t = (F[min(i + 1, len(F) - 1)] - F[max(i - 1, 0)]).normalized(); nr = sv.cross(t).normalized()
            rows.append([bm.verts.new(q + sv * (x * w / 2) + nr * (y * th / 2)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        for r0, r1 in zip(rows, rows[1:]):
            for j in range(4):
                bm.faces.new((r0[j], r0[(j + 1) % 4], r1[(j + 1) % 4], r1[j]))
        return add(bm, n, mt, False)
    y, z = jn.y + 0.200, jn.z - 0.185
    sack("_rk", (0, y, z), (0.30, 0.185, 0.40), can)
    sack("_rkf", (0.0, y + 0.100, z - 0.075), (0.195, 0.085, 0.185), can, sag=0.14)
    for sx in (-1, 1):
        sack("_rks%d" % sx, (sx * 0.158, y + 0.005, z - 0.08), (0.075, 0.120, 0.180), can, p=2.6, wr=0.7, nt=32)
        sheet("_rksf%d" % sx, [(y - 0.05, z + 0.012), (y + 0.0, z + 0.030), (y + 0.055, z + 0.014), (y + 0.072, z - 0.035)], 0.034, flap, 0.012, na=7).data.transform(Matrix.Translation(Vector((sx * 0.162, 0, 0))))
    # kapak: sırttan üste, arkadan aşağı
    sheet("_rkl", [(y - 0.085, z + 0.165), (y - 0.03, z + 0.212), (y + 0.04, z + 0.208), (y + 0.095, z + 0.165), (y + 0.112, z + 0.090), (y + 0.116, z + 0.030)], 0.156, flap, 0.040)
    sheet("_rkfl", [(y + 0.085, z + 0.012), (y + 0.120, z + 0.022), (y + 0.150, z - 0.010), (y + 0.156, z - 0.060)], 0.092, flap, 0.018, na=11)
    for x in (-0.075, 0.075):      # kapak kayışları ve tokaları
        belt("_rkb%d" % (x > 0), [(x, y - 0.02, z + 0.222), (x, y + 0.045, z + 0.218), (x, y + 0.106, z + 0.168), (x, y + 0.124, z + 0.085), (x * 1.04, y + 0.127, z + 0.02), (x * 1.08, y + 0.118, z - 0.03)], 0.019, (1, 0, 0), lth)
        belt("_rkt%d" % (x > 0), [(x, y + 0.131, z + 0.050), (x, y + 0.133, z + 0.026)], 0.028, (1, 0, 0), mtl, 0.008)
    # battaniye rulosu: hafif eğri, ucunda sarım
    zr, yr = z + 0.262, y + 0.005
    pts = [Vector((x, yr + 0.012 * math.cos(x * 9), zr - 0.10 * x * x - 0.012 * x)) for x in [-0.215 + 0.43 * i / 16 for i in range(17)]]
    rad_ = [0.045] + [0.060 + 0.0035 * math.sin(i * 2.3 + sd) for i in range(15)] + [0.046]
    o = tube_mesh(self.name + "_rkr", pts, rad_, wool, 20, wob=0.05, seed=int(sd)); self._rest_attr(o); self.bone_obj(o, "spine_03", Matrix())
    for sx in (-1, 1):
        for k, rr in enumerate((0.046, 0.030, 0.015)):
            c = pts[0] if sx < 0 else pts[-1]
            ring = [c + Vector((sx * (0.004 + 0.002 * k), rr * math.cos(t), rr * math.sin(t))) for t in [2 * math.pi * i / 14 for i in range(15)]]
            o = tube_mesh(self.name + "_rkc%d%d" % (sx, k), ring, 0.0065, wool if k % 2 else flap, 5); self._rest_attr(o); self.bone_obj(o, "spine_03", Matrix())
        x = sx * 0.105; cz = zr - 0.10 * x * x - 0.012 * x
        ring = [Vector((x, yr + 0.012 * math.cos(x * 9) + 0.065 * math.cos(t), cz + 0.065 * math.sin(t))) for t in [2 * math.pi * i / 16 for i in range(17)]]
        belt("_rkrb%d" % sx, ring, 0.020, (1, 0, 0), lth)
    # maşrapa: yan cepten sarkar
    c = Vector((-0.205, y + 0.045, z + 0.02))
    o = tube_mesh(self.name + "_rkm", [c + Vector((0, 0, d)) for d in (-0.04, -0.038, 0.0, 0.036, 0.04)], [0.030, 0.036, 0.037, 0.038, 0.034], mtl, 12); self._rest_attr(o); self.bone_obj(o, "spine_03", Matrix())
    # omuz askıları
    for sx in (-1, 1):
        belt("_rka%d" % sx, [(sx * 0.085, jn.y + 0.120, jn.z - 0.055), (sx * 0.095, jn.y + 0.075, jn.z + 0.012), (sx * 0.102, jn.y + 0.010, jn.z + 0.034), (sx * 0.108, jn.y - 0.065, jn.z + 0.004),
                             (sx * 0.118, jn.y - 0.120, jn.z - 0.075), (sx * 0.135, jn.y - 0.130, jn.z - 0.170), (sx * 0.165, jn.y - 0.070, jn.z - 0.260), (sx * 0.170, jn.y + 0.050, jn.z - 0.320)], 0.036, (1, 0, 0), can, 0.012)


_gear0 = Char2._gear


def _gear2(self):
    _gear0(self)
    if self.s.get("rucksack"):
        _rucksack(self, *self.s["rucksack"])
    if self.s.get("gun") == "flame":
        _flame_tanks(self)


Char2._gear = _gear2


# ================================================================ bölge bossları: demiryolu ustası ve dalgıç
def iron_mat(name, tint, rust=0.6, paint=None, scale=0.55, metal=0.6, rough=0.55, blood=0.5):
    """Dökme/sac metal: pas dokusu, dökülmüş boya, kan sıçraması."""
    m, nb, b = new_mat(name)
    r = nb.rest()
    tx = nb.img(os.path.join(TEX, "rusty_metal_02", "diff.jpg"), r, scale=1.0 / scale)
    bw = nb.node("ShaderNodeRGBToBW"); nb.link(tx, bw.inputs[0])
    lum = nb.math("MULTIPLY_ADD", bw.outputs[0], 1.3, 0.45)
    comb = nb.node("ShaderNodeCombineColor")
    for i in range(3):
        nb.link(lum, comb.inputs[i])
    col = nb.mix(1.0, tint, comb.outputs[0], "MULTIPLY")
    if paint:
        pm = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(r, 9.0, 6.0, 0.7), 0.44, clamp=True), 14.0, clamp=True)
        col = nb.mix(pm, col, paint)
    k = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(r, 14.0, 7.0, 0.72), 0.62 - 0.3 * rust, clamp=True), 6.0, clamp=True)
    col = nb.mix(k, col, nb.mix(0.72, tx, (0.075, 0.036, 0.02), "MIX"))
    rough_ = rough
    if blood > 0:
        col, rough_ = blood2(nb, col, rough, blood)
    nb.link(col, b.inputs["Base Color"])
    if isinstance(rough_, float):
        b.inputs["Roughness"].default_value = rough_
    else:
        nb.link(rough_, b.inputs["Roughness"])
    nb.link(nb.math("MULTIPLY", nb.math("SUBTRACT", 1.0, k), metal), b.inputs["Metallic"])
    bump = nb.node("ShaderNodeBump", i_Strength=0.35, i_Distance=0.004)
    nb.link(nb.noise(r, 60.0, 5.0), bump.inputs["Height"]); nb.link(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def scuffed_mat(name, col, bare, rough=0.45, coat=0.0, blood=0.9, mud=1.0):
    """Darbe görmüş sert plastik: çizikler, sürtünüp matlaşmış açık yerler, kuru çamur, kan sıçraması."""
    m, nb, b = new_mat(name); r = nb.rest()
    c = nb.mix(nb.noise(r, 16.0, 5.0, 0.65), tuple(x * 0.7 for x in col), tuple(x * 1.35 for x in col))
    for sc_, vec, th, amt in ((46.0, (1.0, 0.10, 0.45), 0.640, 0.75), (58.0, (0.12, 1.0, 0.8), 0.655, 0.6), (15.0, (1.0, 1.0, 1.0), 0.570, 0.55)):
        v = nb.node("ShaderNodeVectorMath", operation="MULTIPLY"); nb.link(r, v.inputs[0]); v.inputs[1].default_value = vec
        k = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(v.outputs[0], sc_, 4.0, 0.66, 0.3), th, clamp=True), 16.0, None, True)
        c = nb.mix(nb.math("MULTIPLY", k, amt), c, bare)
    k = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(r, 8.0, 6.0, 0.70, 0.6), 0.49, clamp=True), 9.0, None, True)
    c = nb.mix(nb.math("MULTIPLY", k, 0.62 * mud), c, (0.105, 0.083, 0.060))
    rg = nb.math("MULTIPLY_ADD", k, 0.4, rough, True)
    if blood > 0:
        c, _r = blood2(nb, c, rough, blood)
    nb.link(c, b.inputs["Base Color"]); nb.link(rg, b.inputs["Roughness"]); b.inputs["Coat Weight"].default_value = coat
    bump = nb.node("ShaderNodeBump", i_Strength=0.35, i_Distance=0.004)
    nb.link(nb.noise(r, 34.0, 5.0, 0.7), bump.inputs["Height"]); nb.link(bump.outputs["Normal"], b.inputs["Normal"])
    return m


class _Kit:
    """Gövdeye oturan sert parçalar. Ölçüler iskelet uzayında (ölçeksiz insan, metre)."""

    def __init__(self, ch):
        self.ch = ch; self.J = ch.h.joints; self.n = 0
        me = ch.body.data
        rl = me.attributes["rest"].data if "rest" in me.attributes else None
        P_ = np.array([(rl[i].vector if rl else v.co)[:] for i, v in enumerate(me.vertices)])
        self.P = P_[np.abs(P_[:, 0]) < 0.42]

    def front(self, x, z, back=False):
        """(x, z) hizasında gövdenin ön (ya da arka) yüzü."""
        q = self.P[(np.abs(self.P[:, 0] - x) < 0.035) & (np.abs(self.P[:, 2] - z) < 0.035)]
        if not len(q):
            return self.J["joint-neck"].y
        return float(q[:, 1].max() if back else q[:, 1].min())

    def add(self, ob, bone, smooth=True):
        for p in ob.data.polygons:
            p.use_smooth = smooth
        self.ch._rest_attr(ob); self.ch.bone_obj(ob, bone, Matrix()); self.n += 1
        return ob

    def mesh(self, vs, fs, mat, bone, thick=0.0, bev=0.0, smooth=False):
        me = bpy.data.meshes.new("%s_k%d" % (self.ch.name, self.n)); me.from_pydata([tuple(v) for v in vs], [], fs); me.update()
        me.materials.append(mat); o = bpy.data.objects.new(me.name, me); sc.collection.objects.link(o)
        if thick:
            so = o.modifiers.new("t", "SOLIDIFY"); so.thickness = thick; so.offset = 1.0
        if bev:
            bv = o.modifiers.new("b", "BEVEL"); bv.width = bev; bv.segments = 2; bv.limit_method = "ANGLE"
        return self.add(o, bone, smooth)

    def box(self, c, d, mat, bone, R3=None, bev=0.006):
        R3 = R3 or Matrix.Identity(3); c = Vector(c)
        v = [c + R3 @ Vector((sx * d[0] / 2, sy * d[1] / 2, sz * d[2] / 2)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        return self.mesh(v, f, mat, bone, bev=bev)

    def tube(self, pts, r, mat, bone, segs=10):
        o = tube_mesh("%s_k%d" % (self.ch.name, self.n), [Vector(p) for p in pts], r, mat, segs)
        return self.add(o, bone)

    def ball(self, c, r, scl, mat, bone, rough=0.0, sub=3):
        o = blob("%s_k%d" % (self.ch.name, self.n), r, scl, mat, self.n * 1.0, rough, sub)
        for v in o.data.vertices:
            v.co += Vector(c)
        return self.add(o, bone)

    def lathe(self, c, axis, prof, mat, bone, segs=28, close=True):
        """prof: [(eksen boyunca, yarıçap)]"""
        ax = Vector(axis).normalized(); x = ax.orthogonal().normalized(); y = ax.cross(x); c = Vector(c); vs = []; fs = []
        for (h_, r_) in prof:
            vs += [c + ax * h_ + (x * math.cos(a) + y * math.sin(a)) * r_ for a in [2 * math.pi * j / segs for j in range(segs)]]
        for i in range(len(prof) - 1):
            for j in range(segs):
                a, b_ = i * segs + j, i * segs + (j + 1) % segs
                fs.append((a, b_, b_ + segs, a + segs))
        if close:
            fs.append(tuple(range(segs))[::-1]); fs.append(tuple((len(prof) - 1) * segs + j for j in range(segs)))
        return self.mesh(vs, fs, mat, bone, smooth=True)

    def plate(self, x0, x1, z0, z1, mat, bone, thick=0.012, off=0.018, back=False, n=9, cut=0.0, rivets=None, seed=1):
        """Gövdeye uyan eğri sac: kenarları hafif kırpık, perçinli."""
        rs = random.Random(seed); m_ = 7
        Y = np.zeros((n, m_)); s = 1 if back else -1
        for i in range(n):
            for j in range(m_):
                Y[i, j] = self.front(x0 + (x1 - x0) * i / (n - 1), z0 + (z1 - z0) * j / (m_ - 1), back)
        for _ in range(3):                # sac, bedenin her girintisine girmez
            Q = np.pad(Y, 1, mode="edge"); A = (Q[1:-1, 1:-1] * 2 + Q[2:, 1:-1] + Q[:-2, 1:-1] + Q[1:-1, 2:] + Q[1:-1, :-2]) / 6
            Y = np.maximum(Y, A) if back else np.minimum(Y, A)
        vs = []
        for i in range(n):
            for j in range(m_):
                x, z = x0 + (x1 - x0) * i / (n - 1), z0 + (z1 - z0) * j / (m_ - 1)
                if i in (0, n - 1): x += rs.uniform(-cut, cut)
                if j in (0, m_ - 1): z += rs.uniform(-cut, cut)
                vs.append((x, Y[i, j] + s * off, z))
        fs = [(i * m_ + j, (i + 1) * m_ + j, (i + 1) * m_ + j + 1, i * m_ + j + 1) for i in range(n - 1) for j in range(m_ - 1)]
        if back:
            fs = [f[::-1] for f in fs]
        o = self.mesh(vs, fs, mat, bone, thick=thick, bev=0.003)
        for (i, j) in (rivets if rivets is not None else [(i, j) for i in range(1, n - 1, 2) for j in (0, m_ - 1)]):
            x, y, z = vs[i * m_ + j]
            z += 0.018 if j == 0 else (-0.018 if j == m_ - 1 else 0)
            self.ball((x, y + s * (thick + 0.002), z), 0.009, (1, 0.7, 1), mat, bone, sub=1)
        return o

    def chain(self, pts, mat, bone, r=0.007, link=0.032):
        """Zincir: art arda dik açılı halkalar."""
        P_ = [Vector(p) for p in pts]; L_ = [0.0]
        for a, b_ in zip(P_, P_[1:]):
            L_.append(L_[-1] + (b_ - a).length)
        n = int(L_[-1] / (link * 0.78)); up = Vector((0.13, 0.27, 0.95))
        for k in range(n):
            d = (k + 0.5) * L_[-1] / n; i = max(q for q in range(len(L_) - 1) if L_[q] <= d)
            t = (P_[i + 1] - P_[i]).normalized(); c = P_[i].lerp(P_[i + 1], (d - L_[i]) / max(1e-6, L_[i + 1] - L_[i]))
            x = t.cross(up).normalized(); y = t.cross(x); w = x if k % 2 else y
            self.tube([c + t * math.cos(a) * link * 0.62 + w * math.sin(a) * link * 0.4 for a in [2 * math.pi * q / 10 for q in range(11)]], r, mat, bone, 5)


def _boss_rail_gear(ch):
    """Yol ustası: ray lamasından göğüslük, omuzda ray parçası, zincir, kırmızı işaret feneri, elde yol balyozu."""
    K = _Kit(ch); J = K.J; jn = J["joint-neck"]; w = ch.waist
    STEEL = iron_mat("br_steel", (0.21, 0.205, 0.2), 0.38); HAZ = iron_mat("br_haz", (0.2, 0.19, 0.18), 0.3, paint=(0.46, 0.27, 0.025)); DARK = iron_mat("br_dark", (0.09, 0.085, 0.08), 0.5)
    WOOD = plain_mat("br_wood", (0.2, 0.115, 0.055), 0.7, nz=0.8, scale=22, bumpv=0.3); GLASS = plain_mat("br_glass", (0.55, 0.02, 0.01), 0.15, nz=0.1, bumpv=0)
    em = GLASS.node_tree.nodes.get("Principled BSDF")
    if em:
        em.inputs["Emission Color"].default_value = (1.0, 0.05, 0.02, 1); em.inputs["Emission Strength"].default_value = 1.6
    z1 = jn.z - 0.1
    K.plate(-0.17, 0.165, z1 - 0.2, z1, HAZ, "spine_03", 0.014, 0.022, cut=0.012, seed=3)
    K.plate(-0.15, 0.15, z1 - 0.36, z1 - 0.215, STEEL, "spine_02", 0.012, 0.02, cut=0.008, seed=4)
    K.plate(-0.17, 0.17, z1 - 0.3, z1 + 0.02, STEEL, "spine_03", 0.012, 0.02, back=True, cut=0.012, seed=5)
    for (x0, x1, z) in ((-0.2, 0.2, w - 0.02),):      # bel çevresinde lamalar
        for k in range(5):
            xa = x0 + (x1 - x0) * k / 5
            K.plate(xa + 0.004, xa + (x1 - x0) / 5 - 0.004, z - 0.2 + 0.03 * abs(k - 2), z + 0.02, STEEL if k % 2 else DARK, "pelvis", 0.009, 0.03, n=4, cut=0.006, rivets=[(1, 6)], seed=8 + k)
    # omuzlar: sol omuzda travers bağlantı sacları, sağ omuzda kesilmiş ray
    for s_, sd in (("l", 1), ("r", -1)):
        sh = J["joint-%s-shoulder" % s_]; d = 1 if sh.x > 0 else -1
        for k in range(3):
            R3 = Euler((0, math.radians(d * (18 + 24 * k)), 0)).to_matrix()
            K.box((sh.x + d * (0.015 + 0.04 * k), sh.y - 0.005, sh.z + 0.085 - 0.045 * k), (0.105, 0.2 - 0.02 * k, 0.014), HAZ if k == 0 else STEEL, "upperarm_" + s_ if k else "clavicle_" + s_, R3, 0.004)
            for yy in (-0.07, 0.07):
                K.ball(Vector((sh.x + d * (0.015 + 0.04 * k), sh.y - 0.005 + yy, sh.z + 0.085 - 0.045 * k)) + R3 @ Vector((d * 0.03, 0, 0.011)), 0.011, (1, 1, 0.7), DARK, "upperarm_" + s_ if k else "clavicle_" + s_, sub=1)
    sr = J["joint-r-shoulder"]; d = 1 if sr.x > 0 else -1
    prof = [(-0.055, 0), (0.055, 0), (0.055, 0.012), (0.012, 0.022), (0.01, 0.085), (0.034, 0.095), (0.034, 0.13), (-0.034, 0.13), (-0.034, 0.095), (-0.01, 0.085), (-0.012, 0.022), (-0.055, 0.012)]
    y0, y1, n = sr.y - 0.2, sr.y + 0.26, len(prof)
    vs = [(sr.x * 0.72 + px, yy, sr.z + 0.105 + pz) for yy in (y0, y1) for (px, pz) in prof]
    K.mesh(vs, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)], STEEL, "clavicle_r")
    # göğüsten çapraz zincir ve bel feneri
    pts = []
    for k in range(15):
        u = k / 14.0; x, z = 0.17 - 0.36 * u, jn.z - 0.02 - 0.42 * u
        pts.append((x, K.front(x, z) - 0.05, z))
    K.chain(pts, DARK, "spine_03", 0.0075, 0.036)
    lx, lz = 0.2, w - 0.13; ly = K.front(0.15, w - 0.05) - 0.03
    K.lathe((lx, ly, lz), (0, 0, 1), [(0, 0.045), (0.012, 0.05), (0.02, 0.038)], DARK, "pelvis", 18); K.lathe((lx, ly, lz + 0.02), (0, 0, 1), [(0, 0.032), (0.03, 0.04), (0.065, 0.03)], GLASS, "pelvis", 16)
    K.lathe((lx, ly, lz + 0.085), (0, 0, 1), [(0, 0.04), (0.02, 0.034), (0.035, 0.016), (0.05, 0.014)], DARK, "pelvis", 16)
    K.tube([(lx + 0.045 * math.cos(a), ly, lz + 0.09 + 0.07 * math.sin(a)) for a in [math.radians(180 * q / 8) for q in range(9)]], 0.004, DARK, "pelvis", 5)
    # balyoz: sağ avuçta, sapı ön kola dik
    hd, el = J["joint-r-hand"], J["joint-r-elbow"]
    f = (hd - el).normalized(); g_ = hd + f * 0.075
    side = Vector((0, -1, 0)); side = (side - f * side.dot(f)).normalized()
    a, b_ = g_ - side * 0.3, g_ + side * 0.62
    K.tube([a.lerp(b_, t) for t in (0, 0.25, 0.5, 0.75, 1.0)], [0.02, 0.0165, 0.0165, 0.018, 0.02], WOOD, "hand_r", 10)
    up = side.cross(f).normalized(); hc = b_ - side * 0.03; ax = f
    K.lathe(hc - ax * 0.13, ax, [(0, 0.05), (0.012, 0.06), (0.05, 0.062), (0.075, 0.048), (0.185, 0.048), (0.21, 0.062), (0.248, 0.06), (0.26, 0.05)], STEEL, "hand_r", 8)


def _boss_sea_gear(ch):
    """Dalgıç: pirinç başlık (üç lomboz, ızgara), göğüs çanağı, kurşun ağırlıklar, kopuk hava hortumu, yosun ve ağ."""
    K = _Kit(ch); J = K.J; jn = J["joint-neck"]; w = ch.waist; hc = ch.headc
    BRASS = iron_mat("bs_brass", (0.52, 0.31, 0.1), 0.18, paint=(0.115, 0.185, 0.14), metal=0.75, rough=0.38, blood=0.35); LEAD = iron_mat("bs_lead", (0.13, 0.135, 0.14), 0.2, metal=0.5)
    GL = plain_mat("bs_glass", (0.012, 0.03, 0.028), 0.06, 0.2, nz=0.2, bumpv=0, coat=0.5); HOSE = plain_mat("bs_hose", (0.045, 0.04, 0.035), 0.6, nz=0.5); WEED = plain_mat("bs_weed", (0.03, 0.055, 0.018), 0.35, nz=0.7, scale=40)
    ROPE = plain_mat("bs_rope", (0.24, 0.19, 0.11), 0.9, nz=0.6, scale=50)
    c = Vector((0, hc.y + 0.012, hc.z + 0.012)); R_ = 0.178
    K.ball(c, R_, (1.0, 1.04, 1.06), BRASS, "head", 0.015, 4)
    K.lathe((0, c.y, jn.z + 0.018), (0, 0, 1), [(0, 0.148), (0.012, 0.168), (0.03, 0.168), (0.036, 0.15), (0.05, 0.15), (0.056, 0.163), (0.072, 0.163), (0.08, 0.14)], BRASS, "head", 32)
    for (a, e, r) in ((0, -4, 0.066), (62, -2, 0.05), (-62, -2, 0.05), (0, 52, 0.046)):       # lombozlar
        d = Vector((math.sin(math.radians(a)) * math.cos(math.radians(e)), -math.cos(math.radians(a)) * math.cos(math.radians(e)), math.sin(math.radians(e))))
        q = c + d * (R_ * 1.0)
        K.lathe(q - d * 0.02, d, [(0, r + 0.016), (0.035, r + 0.016), (0.046, r + 0.008), (0.046, r - 0.004), (0.026, r - 0.006)], BRASS, "head", 24, close=False)
        K.lathe(q + d * 0.004, d, [(0, r), (0.004, r)], GL, "head", 20)
        x = d.orthogonal().normalized(); y = d.cross(x)
        for k in range(8):
            t = 2 * math.pi * k / 8
            K.ball(q + d * 0.026 + (x * math.cos(t) + y * math.sin(t)) * (r + 0.008), 0.0075, (1, 1, 1), BRASS, "head", sub=1)
        if a != 0 or e < 0:               # koruma ızgarası
            for k in (-1, 0, 1):
                h_ = r * (0.95 if k == 0 else 0.8)
                K.tube([q + d * 0.042 + x * k * r * 0.5 - y * h_, q + d * 0.052 + x * k * r * 0.5, q + d * 0.042 + x * k * r * 0.5 + y * h_], 0.0055, BRASS, "head", 6)
    K.lathe(c + Vector((0, 0.12, 0.14)), (0, 0.65, 0.75), [(0, 0.026), (0.03, 0.026), (0.035, 0.034), (0.055, 0.034), (0.06, 0.02)], BRASS, "head", 14)
    # kopuk hava hortumu: başlığın ardından sarkıp savrulur
    p0 = c + Vector((0, 0.165, 0.185)); pts = [p0 + Vector((0.05 * math.sin(k * 0.7), 0.05 + 0.055 * k - 0.004 * k * k, 0.03 + 0.03 * k - 0.0145 * k * k)) for k in range(9)]
    K.tube(pts, 0.021, HOSE, "head", 10)
    # göğüs çanağı: omuzlara oturan bakır yaka
    vs = []; fs = []; n, m_ = 36, 6
    for j in range(m_):
        u = j / (m_ - 1.0)
        for i in range(n):
            a = 2 * math.pi * i / n; rx, ry = 0.14 + 0.1 * u, 0.14 + 0.055 * u
            x, y = rx * math.sin(a), jn.y + 0.005 - ry * math.cos(a)
            z = jn.z + 0.03 - 0.045 * u - (0.12 * u ** 1.6) * abs(math.cos(a)) ** 1.5
            if math.cos(a) > 0.2: y = min(y, K.front(max(-0.2, min(0.2, x)), z) - 0.03 * u)
            vs.append((x, y, z))
    for j in range(m_ - 1):
        for i in range(n):
            fs.append((j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n))
    K.mesh(vs, fs, BRASS, "spine_03", thick=0.008, smooth=True)
    for i in range(0, n, 3):
        p = Vector(vs[(m_ - 1) * n + i]); K.lathe(p + Vector((0, -0.004 if math.cos(2 * math.pi * i / n) > 0 else 0.004, 0.008)), (0, -math.cos(2 * math.pi * i / n) * 0.8, 0.6), [(0, 0.012), (0.012, 0.012), (0.014, 0.006), (0.022, 0.006)], BRASS, "spine_03", 6)
    # kurşun ağırlıklar ve kemer
    zc = jn.z - 0.25; yf = K.front(0, zc)
    K.box((0, yf - 0.045, zc), (0.2, 0.05, 0.15), LEAD, "spine_03", None, 0.014)
    for sx in (-1, 1):
        K.tube([(sx * 0.08, yf - 0.055, zc + 0.07), (sx * 0.12, yf - 0.04, jn.z - 0.08), (sx * 0.15, jn.y - 0.06, jn.z + 0.01), (sx * 0.14, jn.y + 0.08, jn.z - 0.01)], 0.011, ROPE, "spine_03", 7)
    ring = []
    for k in range(17):
        a = 2 * math.pi * k / 16; x = 0.2 * math.sin(a)
        ring.append((x * 1.08, (K.front(x * 0.9, w) - 0.03) if math.cos(a) >= 0 else (K.front(x * 0.9, w, True) + 0.03), w - 0.0))
    K.tube(ring, 0.018, HOSE, "pelvis", 8)
    for k in (0, 1, 2, 3, 13, 14, 15):
        p = Vector(ring[k]); a = 2 * math.pi * k / 16
        K.box(p + Vector((0.012 * math.sin(a), -0.014 * math.cos(a), -0.005)), (0.062, 0.04, 0.095), LEAD, "pelvis", Euler((0, 0, a)).to_matrix(), 0.01)
    for s_ in ("l", "r"):                 # kurşun tabanlı çizmeler
        ft = J["joint-%s-ankle" % s_]
        K.box((ft.x * 1.02, ft.y - 0.05, 0.015), (0.125, 0.31, 0.04), LEAD, "foot_" + s_, None, 0.012); K.box((ft.x * 1.02, ft.y - 0.165, 0.05), (0.118, 0.09, 0.05), BRASS, "foot_" + s_, None, 0.02)
        wr = J["joint-%s-hand" % s_]; el = J["joint-%s-elbow" % s_]; ax = (wr - el).normalized()
        K.lathe(wr - ax * 0.055, ax, [(0, 0.047), (0.008, 0.054), (0.03, 0.054), (0.038, 0.047)], BRASS, "lowerarm_" + s_, 18, close=False)
    # yosun ve ağ sarkıntıları
    rs = random.Random(5)
    for k in range(20):
        bone, x, z = rs.choice((("head", rs.uniform(-0.15, 0.15), jn.z + 0.04), ("spine_03", rs.uniform(-0.2, 0.2), jn.z - 0.12), ("pelvis", rs.uniform(-0.18, 0.18), w - 0.02), ("spine_03", rs.uniform(-0.2, 0.2), jn.z - 0.02)))
        bk = rs.random() < 0.35; y = K.front(x, min(z, jn.z - 0.06), bk) + (0.045 if bk else -0.05)
        L_ = rs.uniform(0.12, 0.34); q = rs.uniform(0, 6)
        K.tube([(x + 0.018 * math.sin(q + t * 5), y + 0.012 * math.cos(q + t * 4), z - L_ * t) for t in np.linspace(0, 1, 8)], [0.007 * (1.25 - t) for t in np.linspace(0, 1, 8)], WEED, bone, 5)


_gear1 = Char2._gear


def _gear3(self):
    _gear1(self)
    if self.s.get("rig") == "rail":
        _boss_rail_gear(self)
    elif self.s.get("rig") == "sea":
        _boss_sea_gear(self)


Char2._gear = _gear3
SPECS["boss_rail"] = {"zombie": 1.0, "gender": 1, "muscle": 1.0, "weight": 1.0, "height": 1.0, "skin": ZSK_GREY, "rot": 0.6, "shirt": ("cotton_jersey", (0.11, 0.13, 0.18)), "sleeve": "short", "jacket": True,
                      "pants": ("hessian_230", (0.17, 0.18, 0.2), {"stripes": [(0.34, 0.39, (0.75, 0.74, 0.62))]}), "boots": (0.06, 0.05, 0.04), "boot_top": 0.26, "belt": True, "gloves": (0.11, 0.085, 0.055),
                      "helmet": (0.62, 0.34, 0.015), "helmet_brim": True, "beard": (0.07, 0.06, 0.05), "tear": 0.3, "cloth_blood": 1.2, "soot": 0.7, "splats": 9, "wounds": 9, "blood": 1.0, "tilt": 4, "seed": 303, "gore": ("jaw",), "mouthblood": 1.4,
                      "gait2": "stomp", "rig": "rail", "extra": [("torso/torso-scale-horiz-incr.target.gz", 1.7), ("torso/torso-scale-depth-incr.target.gz", 1.0), ("torso/torso-vshape-incr.target.gz", 1.0), ("stomach/stomach-pregnant-incr.target.gz", 0.5)], "scale": 1.78}
SPECS["boss_sea"] = {"zombie": 1.0, "gender": 1, "muscle": 0.8, "weight": 1.0, "height": 1.0, "skin": (0.36, 0.42, 0.4), "rot": 0.9, "shirt": ("hessian_230", (0.34, 0.3, 0.2)), "sleeve": "long", "jacket": True,
                     "pants": ("hessian_230", (0.32, 0.28, 0.19)), "boots": (0.07, 0.065, 0.06), "boot_top": 0.24, "tear": 0.35, "cloth_blood": 1.0, "soot": 0.5, "splats": 6, "wounds": 6, "blood": 0.8, "tilt": 3, "seed": 317,
                     "gore": ("belly",), "gait2": "stomp", "rig": "sea", "extra": [("torso/torso-scale-horiz-incr.target.gz", 1.5), ("torso/torso-scale-depth-incr.target.gz", 0.9), ("stomach/stomach-pregnant-incr.target.gz", 1.2)], "scale": 1.8}
FRAME_MUL["boss_rail"] = 2.35
FRAME_MUL["boss_sea"] = 2.25

# ================================================================ ağır zombilerin ikinci görünüşleri
def _loop(K, z, off, n=20, half=0.21, bone_x=0.0, r=0.0):
    """Gövdeyi z hizasında saran halka (kemer, kayış)."""
    pts = []
    for k in range(n + 1):
        a = 2 * math.pi * k / n; x = half * math.sin(a)
        f = K.front(x * 0.92, z) - off if math.cos(a) >= 0 else K.front(x * 0.92, z, True) + off
        m_ = 0.5 * (K.front(x * 0.92, z) + K.front(x * 0.92, z, True))
        pts.append((x * 1.06, m_ + (f - m_) * min(1.0, abs(math.cos(a)) * 2.6), z))
    return pts


def _butcher_gear(ch):
    """Kasap: kanlı deri önlük, belde bıçak kılıfı ve masat, sağ elde satır, sol elde et kancası."""
    K = _Kit(ch); J = K.J; jn = J["joint-neck"]; w = ch.waist
    LTH = cloth2("bu_apron", "brown_leather", (0.40, 0.33, 0.26), 0.5, dirt=0.7, blood=2.4, wear=0.5, sheen=0.0, rough_mul=0.55, soot=0.25); STRAP = plain_mat("bu_strap", (0.10, 0.065, 0.04), 0.6, nz=0.6)
    STEEL = iron_mat("bu_steel", (0.34, 0.34, 0.34), 0.16, metal=0.85, rough=0.3, blood=1.1); WOOD = plain_mat("bu_wood", (0.12, 0.065, 0.035), 0.65, nz=0.8, scale=22, bumpv=0.3); DARK = iron_mat("bu_dark", (0.08, 0.075, 0.07), 0.4)
    K.plate(-0.15, 0.15, jn.z - 0.30, jn.z - 0.10, LTH, "spine_03", 0.006, 0.016, cut=0.004, rivets=[], seed=2)
    K.plate(-0.2, 0.2, w - 0.02, jn.z - 0.27, LTH, "spine_01", 0.006, 0.02, cut=0.004, rivets=[], seed=3, n=11)
    n, m_ = 13, 9; vs = []; rs = random.Random(6)          # etek kısmı: karından sarkar, altı yırtık
    for i in range(n):
        x = -0.25 + 0.5 * i / (n - 1); y0 = K.front(max(-0.2, min(0.2, x)), w - 0.01) - 0.026
        L_ = 0.47 + 0.05 * math.sin(i * 1.9) - (0.16 if i in (3, 4) else 0.0)
        for j in range(m_):
            u = j / (m_ - 1.0)
            vs.append((x * (1 + 0.10 * u), y0 + 0.05 * u * (1 - u) - 0.045 * u + 0.014 * math.sin(i * 1.55 + 0.6) * u + 0.07 * abs(x / 0.25) ** 3, w + 0.0 - L_ * u + rs.uniform(-0.006, 0.006)))
    K.mesh(vs, [(i * m_ + j, i * m_ + j + 1, (i + 1) * m_ + j + 1, (i + 1) * m_ + j) for i in range(n - 1) for j in range(m_ - 1)], LTH, "pelvis", thick=0.006, smooth=True)
    for sx in (-1, 1):
        K.tube([(sx * 0.14, K.front(sx * 0.14, jn.z - 0.12) - 0.02, jn.z - 0.12), (sx * 0.12, jn.y - 0.09, jn.z + 0.0), (sx * 0.085, jn.y + 0.02, jn.z + 0.05), (sx * 0.05, jn.y + 0.085, jn.z + 0.03), (0, jn.y + 0.1, jn.z + 0.02)], 0.012, STRAP, "spine_03", 6)
    K.tube(_loop(K, w, 0.034), 0.017, STRAP, "pelvis", 6)
    # bel: kılıfta iki bıçak ve masat
    hq = K.P[(np.abs(K.P[:, 2] - (w - 0.12)) < 0.04) & (K.P[:, 0] > 0.05) & (K.P[:, 0] < 0.235)]; bx = min(float(hq[:, 0].max()), 0.21) + 0.004; by = float(np.median(hq[:, 1])) + 0.01
    K.box((bx, by, w - 0.12), (0.035, 0.11, 0.2), STRAP, "pelvis", None, 0.01)
    for k, (dx, h_) in enumerate(((-0.025, 0.11), (0.005, 0.12), (0.032, 0.10))):
        K.tube([(bx, by + dx * 1.2, w - 0.03), (bx + 0.004, by + dx * 1.2, w - 0.03 + h_)], 0.0115, WOOD if k != 1 else STEEL, "pelvis", 8)
    # satır: sağ avuçta, ağzı aşağı-öne
    hd, el = J["joint-r-hand"], J["joint-r-elbow"]; f = (hd - el).normalized(); g_ = hd + f * 0.075
    side = Vector((0, -1, 0)); side = (side - f * side.dot(f)).normalized(); up = side.cross(f).normalized()
    a, b_ = g_ - side * 0.09, g_ + side * 0.10
    K.tube([a.lerp(b_, t) for t in (0, 0.3, 0.6, 1.0)], [0.019, 0.016, 0.017, 0.015], WOOD, "hand_r", 10)
    P_ = lambda u, v, t: b_ + side * u + f * v + up * t
    out_ = [(-0.01, -0.035), (0.30, -0.055), (0.325, -0.02), (0.32, 0.115), (0.29, 0.15), (0.02, 0.135), (0.0, 0.09)]; vs = []
    for t in (-0.0045, 0.0045):
        vs += [P_(u, v, t if v < 0.12 else t * 0.15) for u, v in out_]
    q = len(out_); K.mesh(vs, [tuple(range(q))[::-1], tuple(range(q, 2 * q))] + [(j, (j + 1) % q, q + (j + 1) % q, q + j) for j in range(q)], STEEL, "hand_r")
    # et kancası: sol avuçtan sarkan zincir
    hl, elw = J["joint-l-hand"], J["joint-l-elbow"]; fl = (hl - elw).normalized(); g0 = hl + fl * 0.08
    K.chain([g0 + Vector((0, -0.03, 0.02)), g0 + fl * 0.12, g0 + fl * 0.26], DARK, "hand_l", 0.006, 0.032)
    c = g0 + fl * 0.34; sd = Vector((0, -1, 0)); sd = (sd - fl * sd.dot(fl)).normalized()
    K.tube([g0 + fl * 0.26] + [c + fl * 0.055 * math.sin(t) + sd * 0.055 * math.cos(t) for t in [math.radians(200 - 250 * q_ / 12) for q_ in range(13)]], [0.008] * 11 + [0.006, 0.004, 0.001], STEEL, "hand_l", 8)


def _riot_gear(ch):
    """Çevik kuvvet: vizörlü kask, enselik, omuz-kol-baldır korumaları, sol kola bağlı kırık kalkan."""
    K = _Kit(ch); J = K.J; jn = J["joint-neck"]; w = ch.waist; hc = ch.headc; top = J["joint-head-2"]
    PL = plain_mat("ri_plate", (0.022, 0.024, 0.028), 0.42, nz=0.5, scale=26, bumpv=0.2); HELM = scuffed_mat("ri_helm", (0.020, 0.025, 0.040), (0.15, 0.155, 0.165), 0.46); EDGE = plain_mat("ri_edge", (0.05, 0.052, 0.056), 0.7, nz=0.4)
    VIS = scuffed_mat("ri_visor", (0.045, 0.056, 0.060), (0.24, 0.25, 0.25), 0.20, 0.35, 1.2, 0.8); WHT = iron_mat("ri_shield", (0.05, 0.055, 0.06), 0.05, paint=(0.095, 0.105, 0.12), metal=0.1, rough=0.4, blood=1.0)
    c = Vector((0, hc.y + 0.012, top.z - 0.085))
    R_ = 0.142; vs = []; fs = []
    for j in range(9):                           # kubbe
        e = math.radians(-12 + 102 * j / 8)
        for i in range(24):
            a = 2 * math.pi * i / 24; vs.append((math.sin(a) * R_ * math.cos(e), c.y - math.cos(a) * R_ * 1.08 * math.cos(e), c.z + R_ * 0.88 * math.sin(e)))
    fs = [(j * 24 + i, j * 24 + (i + 1) % 24, (j + 1) * 24 + (i + 1) % 24, (j + 1) * 24 + i) for j in range(8) for i in range(24)]
    K.mesh(vs, fs, HELM, "head", thick=0.007, smooth=True)
    # vizör: yarı kalkık, çatlak kenarlı eğri levha
    n, m_ = 13, 5; vs = []; rs = random.Random(4)
    for i in range(n):
        a = math.radians(-74 + 148 * i / (n - 1))
        for j in range(m_):
            u = j / (m_ - 1.0); r_ = 0.150 + 0.022 * math.sin(u * 2.2); z = 0.035 - 0.115 * u * (0.72 if i in (8, 9) else 1.0) + (rs.uniform(-0.008, 0.008) if j == m_ - 1 else 0)
            vs.append((math.sin(a) * r_, c.y - math.cos(a) * r_ * 1.05 - 0.012 * u, c.z + z))
    K.mesh(vs, [(i * m_ + j, (i + 1) * m_ + j, (i + 1) * m_ + j + 1, i * m_ + j + 1) for i in range(n - 1) for j in range(m_ - 1)], VIS, "head", thick=0.004, smooth=True)
    K.tube([(math.sin(math.radians(a)) * 0.15, c.y - math.cos(math.radians(a)) * 0.158, c.z + 0.04) for a in range(-84, 85, 14)], 0.0085, EDGE, "head", 6)
    for sx in (-1, 1):
        K.lathe((sx * 0.138, c.y - 0.012, c.z + 0.032), (sx, 0, 0), [(0, 0.024), (0.018, 0.024), (0.022, 0.012)], EDGE, "head", 14)
    vs = []                                      # enselik
    for i in range(9):
        a = math.radians(112 + 136 * i / 8)
        for j in range(4):
            u = j / 3.0; vs.append((math.sin(a) * (0.137 + 0.012 * u), c.y - math.cos(a) * (0.147 + 0.02 * u), c.z - 0.01 - 0.10 * u))
    K.mesh(vs, [(i * 4 + j, (i + 1) * 4 + j, (i + 1) * 4 + j + 1, i * 4 + j + 1) for i in range(8) for j in range(3)], PL, "head", thick=0.007, smooth=True)
    # göğüslük dilimleri ve omuz kapakları
    for k in range(3):
        K.plate(-0.155 + 0.012 * k, 0.155 - 0.012 * k, jn.z - 0.19 - 0.095 * k, jn.z - 0.105 - 0.095 * k, PL, "spine_03" if k < 2 else "spine_02", 0.010, 0.03, cut=0.0, rivets=[], seed=12 + k, n=9)
        K.plate(-0.15, 0.15, jn.z - 0.19 - 0.095 * k, jn.z - 0.105 - 0.095 * k, PL, "spine_03" if k < 2 else "spine_02", 0.010, 0.028, back=True, rivets=[], seed=15 + k)
    for s_ in ("l", "r"):
        sh, el, wr = J["joint-%s-shoulder" % s_], J["joint-%s-elbow" % s_], J["joint-%s-hand" % s_]; d = 1 if sh.x > 0 else -1
        ax = (el - sh).normalized(); o_ = Vector((d, 0, 0)); o_ = (o_ - ax * o_.dot(ax)).normalized(); fw = ax.cross(o_)
        for k in range(3):                       # omuz: üst üste binen üç dilim
            vs = []
            for i in range(9):
                a = math.radians(-100 + 200 * i / 8); r_ = 0.083 - 0.006 * k
                for j in range(2):
                    vs.append(sh + ax * (-0.03 + 0.052 * k + 0.062 * j) + (o_ * math.cos(a) + fw * math.sin(a)) * (r_ + 0.006 * (1 - j)))
            K.mesh(vs, [(i * 2, (i + 1) * 2, (i + 1) * 2 + 1, i * 2 + 1) for i in range(8)], PL, "upperarm_" + s_, thick=0.008, bev=0.002, smooth=True)
        af = (wr - el).normalized()
        if s_ == "r":
            K.lathe(el + af * 0.05, af, [(0, 0.055), (0.01, 0.06), (0.16, 0.05), (0.17, 0.044)], PL, "lowerarm_r", 14, close=False)
        kn, an = J["joint-%s-knee" % s_], J["joint-%s-ankle" % s_]; ab = (an - kn).normalized(); fr = Vector((0, -1, 0)); fr = (fr - ab * fr.dot(ab)).normalized(); si = ab.cross(fr)
        vs = []
        for i in range(8):                       # baldır koruması
            a = math.radians(-82 + 164 * i / 7)
            for j in range(5):
                u = j / 4.0; vs.append(kn + ab * (0.05 + 0.27 * u) + (fr * math.cos(a) + si * math.sin(a)) * (0.082 - 0.018 * u + 0.006 * math.sin(u * 3)))
        K.mesh(vs, [(i * 5 + j, (i + 1) * 5 + j, (i + 1) * 5 + j + 1, i * 5 + j + 1) for i in range(7) for j in range(4)], PL, "calf_" + s_, thick=0.008, smooth=True)
        K.ball(kn + fr * 0.055, 0.062, (1.0, 0.62, 1.1), PL, "calf_" + s_, sub=2)
    # kırık kalkan: sol ön kola kayışlı, alt yarısı kopmuş
    el, wr = J["joint-l-elbow"], J["joint-l-hand"]; af = (wr - el).normalized(); o_ = Vector((1 if el.x > 0 else -1, -0.35, 0)); o_ = (o_ - af * o_.dot(af)).normalized(); si = af.cross(o_)
    c = el.lerp(wr, 0.55) + o_ * 0.085; n, m_ = 11, 9; vs = []; rs = random.Random(9)
    for i in range(n):
        u = -1 + 2 * i / (n - 1.0); bot = 0.23 + 0.09 * math.sin(i * 2.3) + rs.uniform(-0.035, 0.035)
        for j in range(m_):
            v = -0.36 + (0.36 + bot) * j / (m_ - 1.0); v = max(v, -0.36 + 0.05 * abs(u) ** 6)
            vs.append(c + si * u * 0.235 - af * -v + o_ * (0.05 * (1 - u * u)))
    K.mesh(vs, [(i * m_ + j, (i + 1) * m_ + j, (i + 1) * m_ + j + 1, i * m_ + j + 1) for i in range(n - 1) for j in range(m_ - 1) if not (i in (7, 8) and j in (1, 2))], WHT, "lowerarm_l", thick=0.006, smooth=True)
    K.tube([Vector(vs[i * m_]) for i in range(n)], 0.009, EDGE, "lowerarm_l", 6)
    for i in (0, n - 1):
        K.tube([Vector(vs[i * m_ + j]) for j in range(m_)], 0.009, EDGE, "lowerarm_l", 6)


def _raw_torso(ch):
    """Ham gövde (giysi altındaki deri ch.body'den silinmiştir): vertex indeksleri ve ağırlıkları."""
    from human import _load_base
    ch.h.dominant_bone(); B = _load_base(); ids = sorted({i for fi in B["g"]["body"] for i in B["f"][fi][0]}); w8 = {i: [] for i in ids}
    for bn, lst in ch.h._W.items():
        for i, w in lst:
            if i in w8:
                w8[i].append((bn, w))
    TOR = ("pelvis", "spine", "clavicle", "neck", "thigh")
    return [i for i in ids if w8[i] and max(w8[i], key=lambda q: q[1])[0].startswith(TOR)], w8


def _skin_to_body(ch, obs, rigid=False):
    """Kemiğe katı bağlı kayış ve asılı parçaları en yakın gövde derisinin ağırlıklarıyla bağlar: beden bükülünce üstünde kalır, açıkta durmaz.
    rigid: parça bükülmez, tek ağırlık takımıyla taşınır (karabina)."""
    from mathutils.kdtree import KDTree
    ids, w8 = _raw_torso(ch); co = ch.h.co
    kd = KDTree(len(ids))
    for i in ids:
        kd.insert(co[i], i)
    kd.balance()

    def wts(p):
        acc = {}
        for _, i, d in kd.find_n(p, 10):
            for b, w in w8[i]:
                acc[b] = acc.get(b, 0.0) + w / (0.01 + d)
        t = sum(acc.values()) or 1.0
        return {b: w / t for b, w in acc.items() if w / t > 0.02}
    for o in obs:
        o["limb_bone"] = o.parent_bone; o.parent_type = "OBJECT"; o.parent_bone = ""; o.parent = ch.h.arm; o.matrix_parent_inverse = Matrix(); o.matrix_basis = Matrix()
        vs = o.data.vertices; c = sum((v.co for v in vs), Vector()) / len(vs); W = wts(c) if rigid else None
        for v in vs:
            for b, w in (W or wts(v.co)).items():
                (o.vertex_groups.get(b) or o.vertex_groups.new(name=b)).add([v.index], w, "REPLACE")
        m = o.modifiers.new("arm", "ARMATURE"); m.object = ch.h.arm


def _rope_gear(ch):
    """Halatlı işçi: emniyet kemeri, omuzdan çapraz halat kangalı, karabinalar, arkadan sürünen kopuk halat."""
    K = _Kit(ch); J = K.J; jn = J["joint-neck"]; w = ch.waist
    K.P = np.array([ch.h.co[i][:] for i in _raw_torso(ch)[0]])      # öndeki eller karın sanılmasın
    WEB = plain_mat("ro_web", (0.55, 0.20, 0.02), 0.75, nz=0.5, scale=40); DK = plain_mat("ro_dk", (0.05, 0.05, 0.055), 0.7, nz=0.5); ROPE = plain_mat("ro_rope", (0.42, 0.36, 0.25), 0.9, nz=0.8, scale=70, bumpv=0.5); STEEL = iron_mat("ro_st", (0.3, 0.3, 0.31), 0.2, metal=0.8, rough=0.35, blood=0.4)
    n0 = len(ch.objs)
    K.tube(_loop(K, w + 0.01, 0.024, half=0.165), 0.016, WEB, "pelvis", 6)
    K.tube(_loop(K, jn.z - 0.2, 0.022, half=0.165), 0.013, WEB, "spine_03", 6)
    for sx in (-1, 1):
        fr = []; bk = []
        for k in range(8):
            u = k / 7.0; z = w + 0.02 + (jn.z - 0.02 - w) * u; x = sx * (0.10 + 0.015 * math.sin(u * 3))
            fr.append((x, K.front(x, min(z, jn.z - 0.06)) - 0.016, z)); bk.append((x * 0.8, K.front(x * 0.8, min(z, jn.z - 0.06), True) + 0.016, z))
        for q in (fr, bk):
            K.tube(q[:4], 0.011, WEB, "spine_01", 6); K.tube(q[3:6], 0.011, WEB, "spine_02", 6); K.tube(q[5:], 0.011, WEB, "spine_03", 6)
        K.tube([fr[-1], (sx * 0.105, jn.y, jn.z + 0.045), bk[-1]], 0.012, WEB, "spine_03", 6)
        s_ = "l" if J["joint-l-knee"].x * sx > 0 else "r"; hp, kn = J["joint-%s-upper-leg" % s_] if ("joint-%s-upper-leg" % s_) in J else Vector((sx * 0.1, jn.y, w - 0.12)), J["joint-%s-knee" % s_]
        ab = (kn - hp).normalized(); x_ = ab.orthogonal().normalized(); y_ = ab.cross(x_); c = hp + ab * 0.11
        K.tube([c + (x_ * math.cos(a) + y_ * math.sin(a)) * 0.098 for a in [2 * math.pi * q / 16 for q in range(17)]], 0.012, WEB, "thigh_" + s_, 6)
    _skin_to_body(ch, ch.objs[n0:]); n0 = len(ch.objs)
    # göğüste sekiz ve karabinalar
    for (x, z, r_, m_) in ((0.0, w + 0.01, 0.028, STEEL), (0.13, w - 0.04, 0.026, STEEL), (0.165, w - 0.045, 0.026, DK), (-0.14, w - 0.04, 0.026, STEEL)):
        yy = K.front(x * 0.9, w - 0.02) - 0.034      # kemere asılı: bedene değer, açıkta durmaz
        K.tube([(x + r_ * 0.62 * math.sin(a), yy, z + r_ * 1.5 * math.cos(a)) for a in [2 * math.pi * q / 12 for q in range(13)]], 0.0055, m_, "pelvis", 6)
    _skin_to_body(ch, ch.objs[n0:], True)
    # omuzdan çapraz kangal: beş tur halat
    for t in range(5):
        pts = []
        for k in range(29):
            a = 2 * math.pi * k / 28; u = math.cos(a); v = math.sin(a)
            x = 0.19 * u + 0.012 * math.sin(t * 2.1 + a * 3); z = (jn.z - 0.19) + (0.20 + 0.012 * t) * u + 0.012 * math.cos(t * 1.7 + a * 2)
            z = min(z, jn.z + 0.045); zz = min(max(z, w), jn.z - 0.06); xx = max(-0.17, min(0.17, x))
            f_, b_ = K.front(xx, zz) - 0.03 - 0.008 * t, K.front(xx, zz, True) + 0.03 + 0.007 * t; m_ = 0.5 * (f_ + b_)
            pts.append((x, m_ + (f_ - m_ if v > 0 else b_ - m_) * min(1.0, abs(v) * 2.2), z))
        K.tube(pts, 0.0105, ROPE, "spine_02", 6)
    # arkada sarkan kopuk uç: her pozda yerçekimiyle yeniden düşer; yere değince sürünür, siperi aşarken torbaların üstüne yatar
    bk = K.front(-0.05, w, True) + 0.03; n, S_, r = 12, 6, 0.0105
    a0 = Vector((-0.05, bk, w)); ob = tube_mesh(ch.name + "_tail", [a0 + Vector((0.03 * math.sin(k * 0.8), 0.012 * k, -0.07 * k)) for k in range(n + 1)], [r] * n + [0.018], ROPE, S_)
    ch._rest_attr(ob); ch.objs.append(ob); ob["code"] = _limb_of(ch, "pelvis", a0)

    def dyn(P):
        k_ = ch.k; p = _bone_pt(ch, "pelvis", a0); root = P.get("_wall")
        d = (ch.h.arm.matrix_world.to_3x3() @ (ch.rig.D["pelvis"] @ Vector((0.0, 1.0, -0.25)))).normalized(); pts = [p]
        for i in range(n):
            d = (d * 0.62 + Vector((0.05 * math.sin(i * 0.9), 0.05, -0.55))).normalized(); q = p + d * 0.07 * k_
            if root is not None and abs(root - q.y) < 0.31 and q.z < 1.15:      # siperin üstü
                q.z = 1.15; d = Vector((d.x, max(d.y, 0.35), 0.0)).normalized()
            if q.z < 0.016:
                q.z = 0.016; d = Vector((d.x, max(d.y, 0.3), 0.0)).normalized()
            pts.append(q); p = q
        up = Vector((0.13, 0.27, 0.95)).normalized(); me = ob.data; j = 0
        for i, q in enumerate(pts):
            t = (pts[min(n, i + 1)] - pts[max(0, i - 1)]).normalized(); x = t.cross(up).normalized(); y = t.cross(x)
            for m_ in range(S_):
                aa = 2 * math.pi * m_ / S_; me.vertices[j].co = q + (x * math.cos(aa) + y * math.sin(aa)) * (r if i < n else 0.018) * k_; j += 1
        me.update(); ob.matrix_world = Matrix()
    ch.dyn = dyn


def _weld_gear(ch):
    """Yanmış kaynakçı: yüze inmiş kaynak maskesi, kavrulmuş deri önlük parçaları, boyunda hortum."""
    K = _Kit(ch); J = K.J; jn = J["joint-neck"]; w = ch.waist; hc = ch.headc
    MASK = plain_mat("we_mask", (0.026, 0.024, 0.024), 0.5, nz=0.8, scale=20, bumpv=0.35); GL = plain_mat("we_glass", (0.006, 0.010, 0.007), 0.08, 0.1, nz=0.15, bumpv=0, coat=0.6)
    GLS = plain_mat("we_glow", (0.09, 0.16, 0.10), 0.05, 0.3, nz=0.2, bumpv=0, coat=0.8); LTH = cloth2("we_apron", "brown_leather", (0.075, 0.055, 0.042), 0.5, dirt=1.0, blood=0.5, wear=0.8, sheen=0.0, rough_mul=0.9, soot=1.2); HOSE = plain_mat("we_hose", (0.03, 0.012, 0.01), 0.8, nz=0.8, scale=30)
    n, m_ = 13, 8; vs = []                      # maske: alın geniş, çene sivri kabuk
    for i in range(n):
        a = math.radians(-88 + 176 * i / (n - 1))
        for j in range(m_):
            v = j / (m_ - 1.0); r_ = 0.128 + 0.012 * math.sin(v * 3.0) - 0.030 * max(0, v - 0.6) / 0.4
            vs.append((math.sin(a) * r_, hc.y + 0.02 - (math.cos(a) * (r_ + 0.028) + 0.012 * v), hc.z + 0.135 - 0.27 * v))
    K.mesh(vs, [(i * m_ + j, (i + 1) * m_ + j, (i + 1) * m_ + j + 1, i * m_ + j + 1) for i in range(n - 1) for j in range(m_ - 1)], MASK, "head", thick=0.006, smooth=True)
    yb = hc.y + 0.02 - 0.17
    K.box((0, yb - 0.006, hc.z + 0.03), (0.125, 0.03, 0.075), MASK, "head", None, 0.006); K.box((0, yb - 0.024, hc.z + 0.03), (0.098, 0.006, 0.048), GLS, "head", None, 0.002)
    K.tube([(math.sin(math.radians(a)) * 0.104, hc.y + 0.012 - math.cos(math.radians(a)) * 0.108, hc.z + 0.055) for a in range(80, 281, 20)], 0.010, HOSE, "head", 6)
    for sx in (-1, 1):
        K.lathe((sx * 0.122, hc.y + 0.02, hc.z + 0.085), (sx, 0, 0), [(0, 0.022), (0.016, 0.022), (0.02, 0.01)], MASK, "head", 12)
    K.plate(-0.13, 0.14, jn.z - 0.36, jn.z - 0.12, LTH, "spine_03", 0.006, 0.014, cut=0.022, rivets=[], seed=22, n=11)
    n, m_ = 11, 8; vs = []; rs = random.Random(31)
    for i in range(n):
        x = -0.17 + 0.34 * i / (n - 1); y0 = K.front(x, w + 0.02) - 0.02; L_ = rs.uniform(0.2, 0.56)
        for j in range(m_):
            u = j / (m_ - 1.0); vs.append((x * (1 + 0.1 * u), y0 - 0.05 * u + 0.016 * math.sin(i * 1.7) * u, w + 0.04 - L_ * u))
    K.mesh(vs, [(i * m_ + j, i * m_ + j + 1, (i + 1) * m_ + j + 1, (i + 1) * m_ + j) for i in range(n - 1) for j in range(m_ - 1)], LTH, "pelvis", thick=0.005, smooth=True)
    K.tube(_loop(K, w + 0.02, 0.022, half=0.17), 0.013, HOSE, "pelvis", 6)
    for (s_, k0, k1) in (("r", 0.05, 0.9), ("l", 0.35, 0.95)):       # kavrulmuş uzun eldiven koncu
        el, wr = J["joint-%s-elbow" % s_], J["joint-%s-hand" % s_]; af = (wr - el).normalized(); L_ = (wr - el).length
        K.lathe(el + af * L_ * k0, af, [(0, 0.058), (0.012, 0.062), (L_ * (k1 - k0) * 0.6, 0.05), (L_ * (k1 - k0), 0.04)], LTH, "lowerarm_" + s_, 14, close=False)
    p = Vector((0.06, jn.y - 0.09, jn.z - 0.0)); K.tube([p + Vector((0.05 * math.cos(k * 0.55), -0.02 - 0.01 * k, 0.02 - 0.05 * k)) for k in range(9)], 0.010, HOSE, "spine_03", 7)


def _bun_gear(ch):
    """Ev kadını: ensede çözülmüş topuz, boyunda kopuk boncuk kolye, omuzda örgü yelek parçası."""
    K = _Kit(ch); J = K.J; jn = J["joint-neck"]; hc = ch.headc
    HR = hair2("bn_hair", (0.085, 0.07, 0.06), 0.12); BEAD = plain_mat("bn_bead", (0.5, 0.42, 0.28), 0.25, nz=0.3, coat=0.3); rs = random.Random(3)
    c = Vector((0.015, hc.y + 0.145, hc.z + 0.055)); K.ball(c, 0.052, (1.1, 0.85, 1.0), HR, "head", 0.012, 3)
    for k in range(16):                          # topuzdan kurtulmuş tutamlar
        a = rs.uniform(0, 6.28); p = c + Vector((math.cos(a) * 0.04, 0.0, math.sin(a) * 0.04)); d = Vector((math.cos(a) * 0.05, rs.uniform(0.01, 0.05), -0.05 - rs.random() * 0.07))
        K.tube([p, p + d * 0.5 + Vector((0, 0.01, 0.015)), p + d], [0.004, 0.003, 0.001], HR, "head", 5)
    for k in range(22):
        a = math.radians(-78 + 156 * k / 21); x = 0.085 * math.sin(a); z = jn.z - 0.005 - 0.075 * math.cos(a)
        K.ball((x, K.front(x, min(z, jn.z - 0.06)) - 0.008, z), 0.0085, (1, 1, 1), BEAD, "spine_03", sub=1)


def _sling_gear(ch):
    """Yaralı adam: boyundan kolunu tutan kanlı sargı askısı."""
    K = _Kit(ch); J = K.J; jn = J["joint-neck"]
    BND = cloth2("sl_band", "rough_linen", (0.40, 0.35, 0.27), 0.3, dirt=0.7, blood=1.6, wear=0.3)
    K.tube([(-0.12, K.front(-0.12, jn.z - 0.24) - 0.03, jn.z - 0.24), (-0.06, K.front(-0.06, jn.z - 0.1) - 0.02, jn.z - 0.1), (0.04, jn.y - 0.06, jn.z + 0.02), (0.075, jn.y + 0.03, jn.z + 0.045), (0.02, jn.y + 0.085, jn.z + 0.02), (-0.08, jn.y + 0.06, jn.z + 0.02), (-0.14, jn.y - 0.03, jn.z - 0.03), (-0.17, K.front(-0.15, jn.z - 0.2) - 0.03, jn.z - 0.22)], 0.016, BND, "spine_03", 6)
    el, wr = J["joint-r-elbow"], J["joint-r-hand"]; af = (wr - el).normalized(); L_ = (wr - el).length
    K.lathe(el + af * 0.0, af, [(0, 0.05), (0.02, 0.062), (L_ * 0.5, 0.056), (L_ * 0.92, 0.046)], BND, "lowerarm_r", 14, close=False)


def _child_gear(ch):
    """Kadın: göğsüne bastırdığı battaniyeye sarılı çocuk, omzunda çapraz çanta."""
    K = _Kit(ch); J = K.J; jn = J["joint-neck"]; w = ch.waist
    BL = cloth2("ch_blanket", "knitted_fleece", (0.46, 0.36, 0.2), 0.3, dirt=0.6, blood=0.2, wear=0.4, plaid=(0.30, 0.10, 0.08)); SK = plain_mat("ch_skin", (0.5, 0.33, 0.25), 0.6, nz=0.3); HR = hair2("ch_hair", (0.1, 0.06, 0.035)); BAG = cloth2("ch_bag", "hessian_230", (0.22, 0.2, 0.13), 0.4, dirt=0.7)
    zc = jn.z - 0.2; y = K.front(0.0, zc) - 0.085
    K.ball((0.015, y, zc), 0.1, (1.15, 0.86, 1.65), BL, "spine_03", 0.014, 3); K.ball((-0.055, y - 0.005, zc - 0.13), 0.082, (1.3, 0.95, 0.9), BL, "spine_03", 0.012, 3)
    K.ball((0.05, y - 0.005, zc + 0.2), 0.064, (0.92, 0.98, 1.1), SK, "spine_03", 0.0, 3); K.ball((0.053, y + 0.008, zc + 0.217), 0.068, (0.95, 0.98, 1.0), HR, "spine_03", 0.007, 3)
    K.tube([(0.055 + 0.075 * math.cos(a), y + 0.0 + 0.075 * math.sin(a), zc + 0.145 + 0.012 * math.sin(3 * a)) for a in [2 * math.pi * q / 14 for q in range(15)]], 0.022, BL, "spine_03", 6)
    for (dx, l_) in ((-0.10, 0.12), (-0.05, 0.15)):
        K.tube([(dx, y, zc - 0.17), (dx - 0.01, y - 0.015, zc - 0.17 - l_ * 0.6), (dx - 0.01, y - 0.02, zc - 0.17 - l_)], [0.03, 0.024, 0.026], SK if dx < -0.07 else BL, "spine_03", 8)
    bk = K.front(0.1, w - 0.05, True) + 0.05; K.box((0.16, bk - 0.03, w - 0.06), (0.1, 0.16, 0.2), BAG, "pelvis", None, 0.03)
    K.tube([(0.16, bk, w + 0.04), (0.08, K.front(0.08, jn.z - 0.2, True) + 0.02, jn.z - 0.22), (-0.06, jn.y + 0.09, jn.z + 0.01), (-0.11, jn.y - 0.0, jn.z + 0.035)], 0.012, BAG, "spine_03", 6)


def _hurt_gear(ch):
    """Genç adam: böğründe kan, sırtında küçük çanta, kapüşonu arkada."""
    K = _Kit(ch); J = K.J; jn = J["joint-neck"]; w = ch.waist
    BAG = cloth2("hu_bag", "hessian_380", (0.13, 0.15, 0.10), 0.45, dirt=0.7, wear=0.4); HD = cloth2("hu_hood", "jersey_melange", (0.10, 0.12, 0.17), 0.3, dirt=0.6)
    bk = K.front(0.0, w + 0.3, True); K.box((0.0, bk + 0.07, w + 0.14), (0.27, 0.15, 0.34), BAG, "spine_02", None, 0.045); K.box((0.0, bk + 0.15, w + 0.12), (0.19, 0.05, 0.16), BAG, "spine_02", None, 0.02)
    for sd in (-1, 1):
        K.tube([(sd * 0.1, bk + 0.02, w + 0.44), (sd * 0.115, jn.y + 0.02, jn.z - 0.012), (sd * 0.125, K.front(sd * 0.12, jn.z - 0.14) - 0.006, jn.z - 0.14), (sd * 0.13, K.front(sd * 0.13, jn.z - 0.28) - 0.004, jn.z - 0.28)], 0.013, BAG, "spine_03", 6)
    K.tube([(0.1 * math.sin(a), jn.y + 0.035 - 0.085 * math.cos(a), jn.z + 0.012 + 0.03 * (1 - math.cos(a)) * 0.5) for a in [2 * math.pi * q / 18 for q in range(19)]], 0.03, HD, "spine_03", 8)


_RIGS2 = {"hurt": _hurt_gear, "sling": _sling_gear, "child": _child_gear, "bun": _bun_gear, "butcher": _butcher_gear, "riot": _riot_gear, "rope": _rope_gear, "weld": _weld_gear}
_gear4_ = Char2._gear


def _gear4(self):
    _gear4_(self)
    if self.s.get("rig") in _RIGS2:
        _RIGS2[self.s["rig"]](self)


Char2._gear = _gear4
SPECS["brute2"] = {"zombie": 1.0, "gender": 1, "muscle": 0.75, "weight": 1.0, "height": 0.95, "age": 0.6, "skin": (0.5, 0.42, 0.38), "rot": 0.55, "shirt": ("cotton_jersey", (0.46, 0.45, 0.42)), "sleeve": "roll", "tuck": True,
                   "pants": ("poly_wool_herringbone", (0.13, 0.13, 0.14)), "boots": (0.42, 0.41, 0.38), "boot_top": 0.34, "belt": True, "beard": (0.05, 0.045, 0.04), "tear": 0.3, "cloth_blood": 2.2, "splats": 12, "wounds": 5,
                   "blood": 1.0, "tilt": -7, "seed": 401, "gore": ("neckhole",), "mouthblood": 1.7, "soot": 0.3, "rig": "butcher",
                   "extra": [("stomach/stomach-pregnant-incr.target.gz", 1.0), ("torso/torso-scale-horiz-incr.target.gz", 1.0), ("torso/torso-scale-depth-incr.target.gz", 0.5)], "scale": 1.2}
SPECS["soldier2"] = {"zombie": 1.0, "gender": 1, "muscle": 0.8, "weight": 0.55, "height": 0.68, "skin": ZSK_BLUE, "rot": 0.45, "shirt": ("ribbed_corduroy", (0.05, 0.056, 0.075)), "jacket": True, "sleeve": "long",
                     "pants": ("ribbed_corduroy", (0.05, 0.055, 0.07)), "boots": (0.03, 0.03, 0.03), "boot_top": 0.3, "belt": True, "gloves": (0.035, 0.035, 0.035), 
                     "tear": 0.22, "cloth_blood": 1.3, "splats": 7, "wounds": 4, "blood": 0.8, "tilt": -12, "seed": 412, "gore": ("jaw",), "mouthblood": 1.4, "soot": 0.45, "rig": "riot", "gait2": "limp"}
SPECS["bloater2"] = {"zombie": 1.0, "gender": 0, "muscle": 0.2, "weight": 1.0, "height": 0.42, "age": 0.62, "skin": (0.47, 0.37, 0.41), "rot": 1.0,
                     "shirt": ("rough_linen", (0.10, 0.19, 0.22), {"dots": ((0.72, 0.62, 0.42), (0.52, 0.13, 0.08))}), "sleeve": "short", "skirt": ("rough_linen", (0.10, 0.19, 0.22), {"dots": ((0.72, 0.62, 0.42), (0.52, 0.13, 0.08))}),
                     "skirt_z": 0.36, "skirt_loose": 0.03, "hair": ((0.085, 0.07, 0.06), "medium"), "grey": 0.12, "hairloss": 0.3, "tear": 0.24, "cloth_blood": 1.2, "soot": 0.6, "splats": 7, "wounds": 12, "blood": 0.8, "tilt": -9, "seed": 421,
                     "gore": ("belly",), "mouthblood": 1.5, "gait2": "stiff", "rig": "bun", "extra": [("stomach/stomach-pregnant-incr.target.gz", 1.0), ("torso/torso-scale-horiz-incr.target.gz", 0.8), ("stomach/stomach-pregnant-incr.target.gz", 0.5)], "scale": 1.05}
SPECS["climber2"] = {"zombie": 1.0, "gender": 1, "muscle": 0.6, "weight": 0.12, "height": 0.8, "skin": ZSK_YELL, "rot": 0.5, "shirt": ("cotton_jersey", (0.12, 0.17, 0.26)), "sleeve": "roll",
                     "pants": ("denim_fabric_04", (0.13, 0.17, 0.25)), "boots": (0.13, 0.09, 0.05), "boot_top": 0.2, "gloves": (0.17, 0.13, 0.07), "helmet": (0.55, 0.52, 0.44), "helmet_brim": True, "kneepads": (0.05, 0.05, 0.05),
                     "beard": (0.05, 0.04, 0.03), "hair": ((0.05, 0.04, 0.03), "short"), "tear": 0.35, "cloth_blood": 1.2, "splats": 7, "wounds": 5, "blood": 0.9, "tilt": -10, "seed": 431, "gore": ("neckhole",), "mouthblood": 1.4,
                     "soot": 0.4, "rig": "rope", "gait2": "run_low"}
SPECS["charred2"] = {"zombie": 1.0, "gender": 1, "muscle": 0.7, "weight": 0.35, "height": 0.62, "skin": (0.10, 0.068, 0.05), "rot": 1.0, "burnt": True, "shirt": ("hessian_230", (0.06, 0.052, 0.045)), "sleeve": "short",
                     "pants": ("hessian_230", (0.055, 0.048, 0.042)), "boots": (0.025, 0.022, 0.02), "boot_top": 0.24, "tear": 0.6, "cloth_blood": 0.5, "splats": 3, "wounds": 10, "blood": 0.6, "soot": 1.4,
                     "tilt": 9, "seed": 441, "gore": ("ribs",), "rig": "weld", "gait2": "lurch"}
FRAME_MUL["brute2"] = 1.36
FRAME_MUL["bloater2"] = 1.12
FRAME_MUL["soldier2"] = 1.08
# gara sığınan siviller (yaralı grubu gecesi): kendi küçük klip kümeleri vardır (clips.guest_clips)
SPECS["guest1"] = {"gender": 1, "muscle": 0.45, "weight": 0.5, "height": 0.52, "age": 0.62, "skin": (0.62, 0.43, 0.33), "shirt": ("poly_wool_herringbone", (0.30, 0.27, 0.22)), "jacket": True, "sleeve": "long",
                   "pants": ("denim_fabric", (0.13, 0.15, 0.2)), "boots": (0.08, 0.06, 0.045), "boot_top": 0.12, "beard": (0.3, 0.28, 0.26), "hair": ((0.22, 0.2, 0.18), "short"), "grey": 0.6, "tear": 0.18, "cloth_blood": 0.7,
                   "splats": 3, "blood": 0.3, "soot": 0.5, "seed": 505, "rig": "sling", "guest": "sling"}
SPECS["guest2"] = {"gender": 0, "muscle": 0.4, "weight": 0.42, "height": 0.45, "age": 0.35, "skin": (0.64, 0.45, 0.35), "shirt": ("caban", (0.34, 0.13, 0.10)), "jacket": True, "sleeve": "long",
                   "pants": ("cotton_jersey", (0.11, 0.11, 0.13)), "boots": (0.1, 0.07, 0.05), "boot_top": 0.28, "scarf": ("jersey_melange", (0.42, 0.40, 0.34)), "hair": ((0.12, 0.075, 0.045), "medium"), "tear": 0.08, "cloth_blood": 0.25,
                   "splats": 1, "blood": 0.1, "soot": 0.45, "seed": 516, "rig": "child", "guest": "child"}
SPECS["guest3"] = {"gender": 1, "muscle": 0.5, "weight": 0.44, "height": 0.56, "age": 0.3, "skin": (0.6, 0.41, 0.31), "shirt": ("jersey_melange", (0.12, 0.14, 0.2)), "jacket": True, "sleeve": "long",
                   "pants": ("ribbed_corduroy", (0.2, 0.17, 0.12)), "boots": (0.12, 0.11, 0.1), "boot_top": 0.1, "beard": (0.06, 0.04, 0.03), "hair": ((0.05, 0.035, 0.025), "short"), "tear": 0.12, "cloth_blood": 0.9,
                   "splats": 4, "blood": 0.35, "soot": 0.5, "seed": 527, "rig": "hurt", "guest": "hurt"}
