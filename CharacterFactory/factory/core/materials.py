"""Materialbibliothek (prozedurale PBR-Materialien), 1:1 aus build_character.py (Zeilen 25-256)."""
import bpy


def lin(c):
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c)


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]


def bump_for(nt, b, kind, scale, strength, dist):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if kind == "weave":
        tex = nt.nodes.new("ShaderNodeTexChecker")
        tex.inputs["Scale"].default_value = scale
    else:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = scale
        tex.inputs["Detail"].default_value = 6
    nt.links.new(tc.outputs["Object"], tex.inputs["Vector"])
    bn = nt.nodes.new("ShaderNodeBump")
    bn.inputs["Strength"].default_value = strength
    bn.inputs["Distance"].default_value = dist
    nt.links.new(tex.outputs["Fac"], bn.inputs["Height"])
    nt.links.new(bn.outputs["Normal"], b.inputs["Normal"])


def mat(name, rgb, rough=0.5, bump=None, rvar=None, **inp):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*lin(rgb), 1)
    b.inputs["Roughness"].default_value = rough
    for k, v in inp.items():
        b.inputs[k.replace("_", " ")].default_value = v
    if bump:
        bump_for(nt, b, *bump)
    if rvar:
        lo, hi, sc = rvar
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tx = nt.nodes.new("ShaderNodeTexNoise")
        tx.inputs["Scale"].default_value = sc
        tx.inputs["Detail"].default_value = 4
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = lo
        mr.inputs["To Max"].default_value = hi
        nt.links.new(tc.outputs["Object"], tx.inputs["Vector"])
        nt.links.new(tx.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    return m


def tone(m, lo, scale, detail=5, ao=0.0):
    """dezente Farbvariation (Gebrauchsspuren/Faerbung): Basisfarbe * Rauschen(lo..1)."""
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    base = b.inputs["Base Color"].default_value[:]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tx = nt.nodes.new("ShaderNodeTexNoise")
    tx.inputs["Scale"].default_value = scale
    tx.inputs["Detail"].default_value = detail
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = lo
    mr.inputs["To Max"].default_value = 1.0
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = "MULTIPLY"
    mx.inputs["Factor"].default_value = 1.0
    mx.inputs["A"].default_value = base
    nt.links.new(tc.outputs["Object"], tx.inputs["Vector"])
    nt.links.new(tx.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mx.inputs["B"])
    mx.inputs["B"].default_value = (1, 1, 1, 1)
    # Wert (grau) -> RGBA
    cm = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(mr.outputs["Result"], cm.inputs[0])
    nt.links.new(mr.outputs["Result"], cm.inputs[1])
    nt.links.new(mr.outputs["Result"], cm.inputs[2])
    nt.links.new(cm.outputs["Color"], mx.inputs["B"])
    out = mx.outputs["Result"]
    if ao > 0:                                                         # Ambient Occlusion vertieft Falten/Naehte/Fugen
        an = nt.nodes.new("ShaderNodeAmbientOcclusion")
        an.inputs["Distance"].default_value = 0.10
        mr2 = nt.nodes.new("ShaderNodeMapRange")
        mr2.inputs["To Min"].default_value = 1.0 - ao
        mr2.inputs["To Max"].default_value = 1.0
        nt.links.new(an.outputs["AO"], mr2.inputs["Value"])
        cm2 = nt.nodes.new("ShaderNodeCombineColor")
        for i_ in range(3):
            nt.links.new(mr2.outputs["Result"], cm2.inputs[i_])
        m3 = nt.nodes.new("ShaderNodeMix")
        m3.data_type = "RGBA"
        m3.blend_type = "MULTIPLY"
        m3.inputs["Factor"].default_value = 1.0
        nt.links.new(out, m3.inputs["A"])
        nt.links.new(cm2.outputs["Color"], m3.inputs["B"])
        out = m3.outputs["Result"]
    nt.links.new(out, b.inputs["Base Color"])


def fabric(m, kind, scale, strength, dist=0.003):
    """Gewebe/Fasern: feine Wave-Baender (Faden) * Noise (Faserflaum) als zweite Bump-Ebene ueber der bestehenden."""
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    old = b.inputs["Normal"].links[0].from_socket if b.inputs["Normal"].links else None
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = "BANDS"
    wv.bands_direction = {"rib": "Z", "twill": "DIAGONAL", "flat": "X"}[kind]
    wv.inputs["Scale"].default_value = scale
    wv.inputs["Distortion"].default_value = 1.5
    wv.inputs["Detail"].default_value = 2
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale * 6
    nz.inputs["Detail"].default_value = 8
    mm = nt.nodes.new("ShaderNodeMath")
    mm.operation = "MULTIPLY_ADD"
    mm.inputs[1].default_value = 0.6
    mm.inputs[2].default_value = 0.4
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], mm.inputs[0])
    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    nt.links.new(wv.outputs["Fac"], m2.inputs[0])
    nt.links.new(mm.outputs["Value"], m2.inputs[1])
    bn = nt.nodes.new("ShaderNodeBump")
    bn.inputs["Strength"].default_value = strength
    bn.inputs["Distance"].default_value = dist
    nt.links.new(m2.outputs["Value"], bn.inputs["Height"])
    if old is not None:
        nt.links.new(old, bn.inputs["Normal"])
    nt.links.new(bn.outputs["Normal"], b.inputs["Normal"])



def create_materials():
    """Erzeugt alle MAT_* und gibt das Dict M zurueck."""
    M = {}
    M["skin"] = mat("MAT_Skin", (0.93, 0.56, 0.38), 0.68, bump=("noise", 520, 0.16, 0.003), rvar=(0.58, 0.80, 7.0), Subsurface_Weight=0.5, Subsurface_Scale=0.20, Specular_IOR_Level=0.12)
    M["skin"].node_tree.nodes["Principled BSDF"].inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
    M["freckle"] = mat("MAT_Freckles", (0.86, 0.40, 0.24), 0.7)
    M["hoodie"] = mat("MAT_Hoodie_Red", (0.50, 0.010, 0.026), 0.9, bump=("noise", 330, 0.22, 0.006), rvar=(0.82, 0.97, 5.0), Sheen_Weight=0.08, Specular_IOR_Level=0.2)
    M["rib"] = mat("MAT_Hoodie_Rib", (0.50, 0.015, 0.035), 0.88, bump=("weave", 220, 0.25, 0.004))
    M["cord"] = mat("MAT_Hoodie_Cords", (0.95, 0.95, 0.93), 0.8, bump=("noise", 120, 0.3, 0.01))
    M["denim"] = mat("MAT_Denim", (0.08, 0.13, 0.28), 0.85, bump=("weave", 260, 0.3, 0.004))
    M["seam"] = mat("MAT_Denim_Seam", (0.62, 0.45, 0.20), 0.8)
    M["shoe"] = mat("MAT_Sneakers", (0.90, 0.90, 0.92), 0.6, bump=("noise", 350, 0.12, 0.004))
    M["sole"] = mat("MAT_Sneaker_Sole", (0.24, 0.24, 0.26), 0.72, bump=("noise", 300, 0.2, 0.004))
    M["shoe2"] = mat("MAT_Sneaker_Overlay", (0.74, 0.74, 0.77), 0.5, bump=("noise", 260, 0.12, 0.003))
    M["rubber_w"] = mat("MAT_Sneaker_Rubber", (0.90, 0.90, 0.88), 0.42)
    M["nylon"] = mat("MAT_Backpack", (0.05, 0.05, 0.06), 0.75, bump=("weave", 300, 0.3, 0.004))
    M["metal"] = mat("MAT_Details", (0.75, 0.74, 0.7), 0.4, Metallic=0.8)
    M["gold"] = mat("MAT_Logo_Gold", (0.9, 0.62, 0.12), 0.5, Metallic=0.35)
    M["brow"] = mat("MAT_Eyebrows", (0.16, 0.055, 0.025), 0.55)
    M["mouth"] = mat("MAT_Mouth", (0.17, 0.02, 0.03), 0.5)
    M["teeth"] = mat("MAT_Teeth", (0.95, 0.94, 0.9), 0.35)
    M["tongue"] = mat("MAT_Tongue", (0.85, 0.28, 0.32), 0.5)
    M["lash"] = mat("MAT_Lashline", (0.05, 0.03, 0.02), 0.5)
    M["sclera"] = mat("MAT_Eyes", (0.97, 0.97, 0.98), 0.1, Coat_Weight=1.0)
    M["pupil"] = mat("MAT_Pupils", (0.01, 0.01, 0.01), 0.1, Coat_Weight=1.0)
    M["thread"] = mat("MAT_Hoodie_Seam", (0.20, 0.003, 0.009), 0.9)
    M["stitch_bag"] = mat("MAT_Backpack_Stitch", (0.17, 0.17, 0.18), 0.8)
    M["stitch_shoe"] = mat("MAT_Sneaker_Stitch", (0.60, 0.60, 0.64), 0.8)


    fabric(M["hoodie"], "flat", 140, 0.25)
    fabric(M["denim"], "twill", 200, 0.35)
    fabric(M["nylon"], "flat", 220, 0.2)
    fabric(M["rib"], "rib", 90, 0.35)
    tone(M["hoodie"], 0.86, 4.0, ao=0.5)
    tone(M["denim"], 0.78, 5.0, ao=0.45)
    tone(M["shoe"], 0.90, 6.0, ao=0.35)
    tone(M["shoe2"], 0.92, 6.0, ao=0.3)
    tone(M["nylon"], 0.70, 5.0, ao=0.4)
    tone(M["skin"], 0.93, 3.0, ao=0.18)
    tone(M["rib"], 0.9, 6.0, ao=0.5)
    M["hoodie"].node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 0.30
    M["hoodie"].node_tree.nodes["Principled BSDF"].inputs["Sheen Roughness"].default_value = 0.45

    m, nt, hb = new_mat("MAT_Hair")
    hb.inputs["Roughness"].default_value = 0.55
    hb.inputs["Specular IOR Level"].default_value = 0.18
    hb.inputs["Coat Weight"].default_value = 0.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    no = nt.nodes.new("ShaderNodeTexNoise")
    no.inputs["Scale"].default_value = 3.2
    no.inputs["Detail"].default_value = 3
    nt.links.new(tc.outputs["Object"], no.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = (*lin((0.10, 0.035, 0.014)), 1)
    cr.color_ramp.elements[1].color = (*lin((0.40, 0.150, 0.050)), 1)
    nt.links.new(no.outputs["Fac"], cr.inputs["Fac"])
    _an = nt.nodes.new("ShaderNodeAmbientOcclusion")                       # Haare: Tiefe zwischen den Straehnen
    _an.inputs["Distance"].default_value = 0.14
    _mr = nt.nodes.new("ShaderNodeMapRange")
    _mr.inputs["To Min"].default_value = 0.30
    _mr.inputs["To Max"].default_value = 1.0
    nt.links.new(_an.outputs["AO"], _mr.inputs["Value"])
    _cm = nt.nodes.new("ShaderNodeCombineColor")
    for _i in range(3):
        nt.links.new(_mr.outputs["Result"], _cm.inputs[_i])
    _mx = nt.nodes.new("ShaderNodeMix")
    _mx.data_type = "RGBA"
    _mx.blend_type = "MULTIPLY"
    _mx.inputs["Factor"].default_value = 1.0
    nt.links.new(cr.outputs["Color"], _mx.inputs["A"])
    nt.links.new(_cm.outputs["Color"], _mx.inputs["B"])
    nt.links.new(_mx.outputs["Result"], hb.inputs["Base Color"])
    hb.inputs["Specular IOR Level"].default_value = 0.18
    hb.inputs["Sheen Weight"].default_value = 0.25
    M["hair"] = m

    m, nt, ib = new_mat("MAT_Iris")
    ib.inputs["Roughness"].default_value = 0.12
    ib.inputs["Coat Weight"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    gr = nt.nodes.new("ShaderNodeTexGradient")
    gr.gradient_type = "SPHERICAL"
    nt.links.new(tc.outputs["Generated"], gr.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.35
    cr.color_ramp.elements[0].color = (*lin((0.12, 0.05, 0.02)), 1)
    cr.color_ramp.elements[1].position = 0.85
    cr.color_ramp.elements[1].color = (*lin((0.72, 0.38, 0.12)), 1)
    nt.links.new(gr.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], ib.inputs["Base Color"])
    M["iris"] = m

    m, nt, sb = new_mat("MAT_Eye_Highlight")
    sb.inputs["Base Color"].default_value = (1, 1, 1, 1)
    sb.inputs["Emission Color"].default_value = (1, 1, 1, 1)
    sb.inputs["Emission Strength"].default_value = 6.0
    M["spec"] = m


    return M
