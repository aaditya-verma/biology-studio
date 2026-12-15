# scene.py - the studio's reusable Blender look module (R1a split of LD1 v1.3): tokens, materials, lights, backdrop, engine
# settings, masked warm grade and the dE00 probe. look_dev.py (the LD1 hero shot) and shots.py (every S1E01 shot) both use it.
# Owner doc: tools/look-dev/README.md; look rules: studio-docs/build/visual-style.md. The system-Python helpers (GPU, hashes) sit here too.
import hashlib, math, subprocess, threading

try:
    import bpy
except ImportError:      # system Python: only the helpers below are usable
    bpy = None

# EDIT: D-031 germ-layer tokens (sRGB hex), copied from src/css/app.css :root --g-* (the owner of the values; keep in step)
TOKENS = {"ecto": "#0072B2", "meso": "#D55E00", "endo": "#E6CF3A", "ctx": "#828A99"}
# EDIT: render albedo per layer - tuned with the ΔE00 probe (--only still) so the *rendered* layer lands within ΔE00 8 of
# its token after SSS, light and AgX (visual-style §5); the token itself never changes
ALBEDO = {**TOKENS, "ecto": "#00538F", "endo": "#F5D21C"}
BACKDROP = ((0.03, 0.011, 0.015), (0.16, 0.055, 0.06))   # far warm background shell: dark rose -> warm glow behind
# EDIT: the LD1 hero shot's cell sizes: the SSS depth and the border bump are tied to them
CELL = 0.15             # cell diameter at the cut face (exaggerated ~2x so cells read at 720p)
DOME = 0.085            # dorsal-surface cell domes (apical ends of the columnar ectoderm cells)

AGX_LOOK = "None"           # EDIT: AgX look
LAYER_SAT = 1.0             # EDIT: scene-linear saturation on the germ layers only, before AgX (AgX greys strong colours;
                            # with this the rendered layers stay near their tokens - checked by the ΔE00 probe)
BACK_COLOR = (1.0, 0.5, 0.34)
WORLD_COLOR = (0.075, 0.03, 0.038)

# EDIT: grade (ASC CDL, scene-linear, applied in the compositor to everything except the three germ layers)
GRADE = {"slope": (1.10, 0.95, 0.96), "offset": (0.006, 0.001, 0.003), "power": (0.97, 1.0, 1.0)}


# ---------------------------------------------------------------------------------------------- system helpers
def sh(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception as e:  # noqa: BLE001
        return f"n/a ({e.__class__.__name__})"


def gpu_info():
    q = sh(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"])
    parts = [x.strip() for x in q.split(",")]
    return {"gpu": parts[0] if parts else q, "driver": parts[1] if len(parts) > 1 else "n/a",
            "vram_total": parts[2] if len(parts) > 2 else "n/a"}


def vram_used():
    q = sh(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"])
    try:
        return int(q.splitlines()[0])
    except Exception:  # noqa: BLE001
        return None


class VramSampler(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.peak, self.stop = 0, threading.Event()

    def run(self):
        while not self.stop.is_set():
            v = vram_used()
            if v is not None:
                self.peak = max(self.peak, v)
            self.stop.wait(1.0)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ------------------------------------------------------------------------------------------------------ colour
def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_lin(h):
    h = h.lstrip("#")
    return tuple(srgb_to_lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))


# --------------------------------------------------------------------------------------------- LD1 v1.3 materials
def principled(name, token, sss=0.0, transmission=0.0, coat=0.0, rough=0.45, alpha=1.0, pattern=None, bump=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    base = hex_lin(ALBEDO[token]) + (1.0,)
    bsdf.inputs["Base Color"].default_value = base
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Subsurface Weight"].default_value = sss
    if sss:
        bsdf.subsurface_method = "RANDOM_WALK"
        bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.55, 0.35)
        bsdf.inputs["Subsurface Scale"].default_value = 0.4 * CELL / 2   # ~0.4 cell radius (G-Art r1)
    bsdf.inputs["Transmission Weight"].default_value = transmission
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Alpha"].default_value = alpha
    if transmission:
        bsdf.inputs["IOR"].default_value = 1.35   # thin fluid-filled membrane
        bsdf.inputs["Specular IOR Level"].default_value = 0.3   # no mirror: a membrane, not a shell (G-Art/G-Sci r1)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if pattern:
        # colour never the only cue (H5): dots / diagonal / horizontal lines darken the base by 18 %
        if pattern == "dots":
            v = nt.nodes.new("ShaderNodeTexVoronoi")
            v.inputs["Scale"].default_value = 1 / 0.11
            v.inputs["Randomness"].default_value = 0.0
            nt.links.new(tc.outputs["Object"], v.inputs["Vector"])
            cut = nt.nodes.new("ShaderNodeMath"); cut.operation = "LESS_THAN"
            cut.inputs[1].default_value = 0.28
            nt.links.new(v.outputs["Distance"], cut.inputs[0])
        else:
            w = nt.nodes.new("ShaderNodeTexWave")
            w.bands_direction = "DIAGONAL" if pattern == "diag" else "Z"
            # Blender wave bands: n = coord * scale * 20 (axis) or * 10 (diagonal) -> period 2*pi / (20 * scale)
            period = 0.14
            w.inputs["Scale"].default_value = 2 * math.pi / ((10 * math.sqrt(2) if pattern == "diag" else 20) * period)
            w.inputs["Distortion"].default_value = 0.0
            nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
            cut = nt.nodes.new("ShaderNodeMath"); cut.operation = "GREATER_THAN"
            cut.inputs[1].default_value = 0.72
            nt.links.new(w.outputs["Fac"], cut.inputs[0])
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs[6].default_value = base
        mix.inputs[7].default_value = tuple(c * 0.86 for c in base[:3]) + (1.0,)
        nt.links.new(cut.outputs[0], mix.inputs[0])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    if sss:
        # nucleus: attribute `nucw` (cut-face cells only; slabs read 0) darkens the base to 58 %
        at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "nucw"
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.05, 0.3
        nt.links.new(at.outputs["Fac"], mr.inputs["Value"])
        nm = nt.nodes.new("ShaderNodeMix"); nm.data_type = "RGBA"
        src = bsdf.inputs["Base Color"].links[0].from_socket if bsdf.inputs["Base Color"].is_linked else None
        if src is not None:
            nt.links.new(src, nm.inputs[6])
        else:
            nm.inputs[6].default_value = base
        nm.inputs[7].default_value = tuple(c * 0.34 for c in base[:3]) + (1.0,)
        nt.links.new(mr.outputs["Result"], nm.inputs[0])
        # groove floor shading: attribute `grv` (ectoderm only) darkens the trough so it never reads as a ridge (G-Sci r1)
        ga = nt.nodes.new("ShaderNodeAttribute"); ga.attribute_name = "grv"
        gm = nt.nodes.new("ShaderNodeMix"); gm.data_type = "RGBA"; gm.blend_type = "MULTIPLY"
        nt.links.new(nm.outputs[2], gm.inputs[6])
        gm.inputs[7].default_value = (0.38, 0.38, 0.42, 1.0)
        nt.links.new(ga.outputs["Fac"], gm.inputs[0])
        nt.links.new(gm.outputs[2], bsdf.inputs["Base Color"])
    if bump:
        # cell borders: Voronoi distance-to-edge -> shallow grooves between cells
        vb = nt.nodes.new("ShaderNodeTexVoronoi")
        vb.feature = "DISTANCE_TO_EDGE"
        vb.inputs["Scale"].default_value = 1 / DOME
        nt.links.new(tc.outputs["Object"], vb.inputs["Vector"])
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = bump
        b.inputs["Distance"].default_value = 0.02
        nt.links.new(vb.outputs["Distance"], b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    try:  # Eevee Next: ray-traced refraction for the membranes
        m.use_raytrace_refraction = transmission > 0
    except AttributeError:
        pass
    return m


def materials(yolk_d):
    """The LD1 v1.3 set: ecto, meso, endo, membrane (amnion), yolk, dust."""
    M = {
        "ecto": principled("ecto", "ecto", sss=0.55, coat=0.1, rough=0.5, pattern="dots", bump=0.35),
        "meso": principled("meso", "meso", sss=0.55, coat=0.2, rough=0.42, pattern="diag", bump=0.25),
        "endo": principled("endo", "endo", sss=0.5, coat=0.2, rough=0.42, pattern="horiz", bump=0.25),
        "membrane": principled("membrane", "ctx", sss=0.0, transmission=0.8, coat=0.2, rough=0.42),
        "dust": principled("dust", "ctx", rough=0.6),
    }
    M["yolk"] = principled("yolk", "ctx", sss=0.0, transmission=0.35, coat=0.2, rough=0.42)
    for key, deep in (("membrane", False), ("yolk", True)):
        mt = M[key].node_tree
        b_ = mt.nodes["Principled BSDF"]
        col = b_.inputs["Base Color"].default_value[:]
        lw = mt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
        edge = mt.nodes.new("ShaderNodeMix"); edge.data_type = "RGBA"
        edge.inputs[6].default_value = col
        edge.inputs[7].default_value = tuple(min(1, c * 1.8) for c in col[:3]) + (1,)
        mt.links.new(lw.outputs["Facing"], edge.inputs[0])           # fresnel edge: the wall reads as a thin membrane
        out_col = edge.outputs[2]
        if deep:   # yolk sac: darker toward the floor + less transmission there, so it reads as a deep, fluid-filled sac (G-Sci r2)
            tc_ = mt.nodes.new("ShaderNodeTexCoord")
            sep = mt.nodes.new("ShaderNodeSeparateXYZ")
            mt.links.new(tc_.outputs["Object"], sep.inputs[0])
            mr_ = mt.nodes.new("ShaderNodeMapRange")
            mr_.inputs["From Min"].default_value, mr_.inputs["From Max"].default_value = -0.6 - yolk_d, -0.6
            mr_.inputs["To Min"].default_value, mr_.inputs["To Max"].default_value = 0.08, 1.0
            mt.links.new(sep.outputs["Z"], mr_.inputs["Value"])
            dk = mt.nodes.new("ShaderNodeMix"); dk.data_type = "RGBA"; dk.blend_type = "MULTIPLY"
            dk.inputs[0].default_value = 1.0
            mt.links.new(out_col, dk.inputs[6])
            cmb = mt.nodes.new("ShaderNodeCombineXYZ")
            for i_ in range(3):
                mt.links.new(mr_.outputs["Result"], cmb.inputs[i_])
            mt.links.new(cmb.outputs[0], dk.inputs[7])
            out_col = dk.outputs[2]
            b_.inputs["Transmission Weight"].default_value = 0.35
        mt.links.new(out_col, b_.inputs["Base Color"])
    em = M["dust"].node_tree.nodes["Principled BSDF"]
    em.inputs["Emission Color"].default_value = (1.0, 0.75, 0.62, 1)
    em.inputs["Emission Strength"].default_value = 0.6
    return M


def backdrop(new_obj):
    """backdrop: a far shell (background, not tissue) - dark rose with a warm glow behind the subject, soft noise;"""
    import bmesh
    # always far out of focus, graded with the background
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=60.0)
    bmat = bpy.data.materials.new("backdrop")
    bmat.use_nodes = True
    bn = bmat.node_tree
    for n in list(bn.nodes):
        bn.nodes.remove(n)
    o_ = bn.nodes.new("ShaderNodeOutputMaterial")
    emi = bn.nodes.new("ShaderNodeEmission")
    tc = bn.nodes.new("ShaderNodeTexCoord")
    nrm = bn.nodes.new("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"
    bn.links.new(tc.outputs["Object"], nrm.inputs[0])
    dot = bn.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = (0.0, -0.97, 0.25)
    bn.links.new(nrm.outputs[0], dot.inputs[0])
    noi = bn.nodes.new("ShaderNodeTexNoise"); noi.inputs["Scale"].default_value = 0.06
    bn.links.new(tc.outputs["Object"], noi.inputs["Vector"])
    add = bn.nodes.new("ShaderNodeMath"); add.operation = "MULTIPLY_ADD"
    bn.links.new(noi.outputs["Fac"], add.inputs[0]); add.inputs[1].default_value = 0.45
    bn.links.new(dot.outputs["Value"], add.inputs[2])
    mr = bn.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.1; mr.inputs["From Max"].default_value = 1.2
    bn.links.new(add.outputs[0], mr.inputs["Value"])
    mx = bn.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs[6].default_value = BACKDROP[0] + (1,); mx.inputs[7].default_value = BACKDROP[1] + (1,)
    bn.links.new(mr.outputs["Result"], mx.inputs[0])
    bn.links.new(mx.outputs[2], emi.inputs["Color"])
    bn.links.new(emi.outputs[0], o_.inputs["Surface"])
    bd = new_obj("Backdrop", bm, bmat)
    bd.visible_shadow = False


def world_light(scene):
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = WORLD_COLOR + (1,)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0


def area(scene, name, loc, target, power, size, color=(1, 1, 1)):
    from mathutils import Vector
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.size, ld.color = power, size, color
    ob = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(ob)
    ob.location = loc
    ob.visible_glossy = False          # Cycles: no softbox reflected in the membranes
    ld.specular_factor = 0.0           # Eevee: same (no hotspot in the amnion, G-Art/G-Sci r1)
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


def engine(scene, s):
    """Cycles (OptiX + OptiX denoise) or Eevee Next, from the run settings `s`; returns (device, denoiser)."""
    device = "n/a"
    denoiser = "n/a"
    if s["engine"] == "cycles":
        scene.render.engine = "CYCLES"
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        names = []
        for d in prefs.devices:
            d.use = d.type == "OPTIX"
            if d.use:
                names.append(d.name)
        scene.cycles.device = "GPU" if names else "CPU"
        device = "OptiX: " + ", ".join(names) if names else "CPU (no OptiX device!)"
        if not names and not s["debug"]:
            raise RuntimeError("no OptiX device: refusing to time Cycles on the CPU (use --debug to allow)")
        scene.cycles.samples = s["samples"]
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.02
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = "OPTIX"
        scene.cycles.seed = s["seed"]
        scene.cycles.use_animated_seed = False
        scene.cycles.max_bounces = 12
        scene.cycles.transmission_bounces = 8
        scene.cycles.transparent_max_bounces = 8
        denoiser = "OptiX"
    else:
        ids = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in ids else "BLENDER_EEVEE"
        ee = scene.eevee
        ee.taa_render_samples = s["samples"]
        for attr, val in (("use_raytracing", True), ("use_shadows", True), ("shadow_ray_count", 2),
                          ("shadow_step_count", 8), ("use_volumetric_shadows", False)):
            try:
                setattr(ee, attr, val)
            except (AttributeError, TypeError):
                pass
        try:
            ee.ray_tracing_options.resolution_scale = "1"
        except (AttributeError, TypeError):
            pass
        device = "GPU (Eevee Next)"
    scene.view_layers[0].use_pass_cryptomatte_object = True
    return device, denoiser


def grade_nodes(scene, layer_objs):
    """compositor: CDL warm grade everywhere except the three germ layers (cryptomatte mask)"""
    scene.use_nodes = True
    nt = scene.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    rl = nt.nodes.new("CompositorNodeRLayers")
    comp = nt.nodes.new("CompositorNodeComposite")
    cb = nt.nodes.new("CompositorNodeColorBalance")
    cb.correction_method = "OFFSET_POWER_SLOPE"
    cb.slope, cb.offset, cb.power = GRADE["slope"], GRADE["offset"], GRADE["power"]
    nt.links.new(rl.outputs["Image"], cb.inputs["Image"])

    def crypto(names):
        c = nt.nodes.new("CompositorNodeCryptomatteV2")
        c.source = "RENDER"
        c.scene = scene
        try:
            c.layer_name = "ViewLayer.CryptoObject"
        except TypeError:
            pass
        c.matte_id = ", ".join(names)
        nt.links.new(rl.outputs["Image"], c.inputs["Image"])
        return c

    layers_mask = crypto(sum(layer_objs.values(), []))
    mix = nt.nodes.new("CompositorNodeMixRGB")
    nt.links.new(layers_mask.outputs["Matte"], mix.inputs[0])
    nt.links.new(cb.outputs["Image"], mix.inputs[1])     # fac 0 = graded (background, light, dust, ctx)
    hs = nt.nodes.new("CompositorNodeHueSat")
    hs.inputs["Saturation"].default_value = LAYER_SAT
    nt.links.new(rl.outputs["Image"], hs.inputs["Image"])
    nt.links.new(hs.outputs["Image"], mix.inputs[2])     # fac 1 = germ layers: no grade, AgX saturation compensation only
    nt.links.new(mix.outputs["Image"], comp.inputs["Image"])
    return nt, crypto, mix.outputs["Image"], hs.outputs["Image"]   # graded frame, ungraded frame (D-118)


def tri_count(bpy, scene):
    dg = bpy.context.evaluated_depsgraph_get()
    n = 0
    for o in scene.objects:
        if o.type != "MESH":
            continue
        oe = o.evaluated_get(dg)
        me = oe.to_mesh()
        me.calc_loop_triangles()
        n += len(me.loop_triangles)
        oe.to_mesh_clear()
    return n


def probe_outputs(nt, crypto, graded, raw, probe, masks):
    """File outputs for the probe: one EXR mask per layer + the frame with and without the grade (PNG, through AgX)."""
    fo = nt.nodes.new("CompositorNodeOutputFile")
    fo.base_path = str(probe)
    fo.format.file_format = "OPEN_EXR"
    fo.file_slots.clear()
    for key, names in masks:
        fo.file_slots.new(f"mask_{key}_")
        nt.links.new(crypto(names).outputs["Matte"], fo.inputs[f"mask_{key}_"])
    fp = nt.nodes.new("CompositorNodeOutputFile")
    fp.base_path = str(probe)
    fp.format.file_format = "PNG"
    fp.format.color_mode = "RGB"
    fp.file_slots.clear()
    for key, sock in (("graded_", graded), ("ungraded_", raw)):
        fp.file_slots.new(key)
        nt.links.new(sock, fp.inputs[key])


def delta_e_probe_at(probe, frame, final, layers, tokens):
    """delta_e_probe for a frame rendered by shots.py (the final frame sits outside the probe folder)"""
    import shutil
    for old in probe.glob("final*.png"):
        old.unlink()
    shutil.copy2(final, probe / "final.png")
    return delta_e_probe(probe, frame, layers, tokens)


def delta_e_probe(probe, frame, layers=("ecto", "meso", "endo"), tokens=None):
    """Per layer, on in-mask pixels (D-118, visual-style §5): GATED = the grade's own shift, graded vs ungraded frame, ΔE00 <= 8;
    REPORTED only = the rendered mean vs the D-031 token (AgX + SSS + nuclei move it)."""
    tokens = tokens or TOKENS
    import numpy as np

    def load(p):
        im = bpy.data.images.load(str(p))
        a = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], im.channels)
        return a

    def to_lab(rgb):  # rgb: sRGB-encoded 0..1, (..., 3)
        c = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
        m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
        xyz = c @ m.T / np.array([0.95047, 1.0, 1.08883])
        f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
        return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

    def de00(l1, l2):
        L1, a1, b1 = l1
        L2, a2, b2 = l2
        C1, C2 = math.hypot(a1, b1), math.hypot(a2, b2)
        Cb = (C1 + C2) / 2
        G = 0.5 * (1 - math.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
        a1p, a2p = a1 * (1 + G), a2 * (1 + G)
        C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
        h1 = math.degrees(math.atan2(b1, a1p)) % 360
        h2 = math.degrees(math.atan2(b2, a2p)) % 360
        dL, dC = L2 - L1, C2p - C1p
        dh = 0 if C1p * C2p == 0 else (h2 - h1 if abs(h2 - h1) <= 180 else h2 - h1 - 360 if h2 > h1 else h2 - h1 + 360)
        dH = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dh / 2))
        Lb, Cbp = (L1 + L2) / 2, (C1p + C2p) / 2
        hb = (h1 + h2) / 2 if abs(h1 - h2) <= 180 else (h1 + h2 + 360) / 2 if h1 + h2 < 360 else (h1 + h2 - 360) / 2
        if C1p * C2p == 0:
            hb = h1 + h2
        T = (1 - 0.17 * math.cos(math.radians(hb - 30)) + 0.24 * math.cos(math.radians(2 * hb))
             + 0.32 * math.cos(math.radians(3 * hb + 6)) - 0.20 * math.cos(math.radians(4 * hb - 63)))
        SL = 1 + 0.015 * (Lb - 50) ** 2 / math.sqrt(20 + (Lb - 50) ** 2)
        SC, SH = 1 + 0.045 * Cbp, 1 + 0.015 * Cbp * T
        RT = (-2 * math.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7))
              * math.sin(math.radians(60 * math.exp(-(((hb - 275) / 25) ** 2)))))
        return math.sqrt((dL / SL) ** 2 + (dC / SC) ** 2 + (dH / SH) ** 2 + RT * (dC / SC) * (dH / SH))

    final = load(sorted(probe.glob("final*.png"))[-1])[..., :3]
    lab = to_lab(final)
    lab_g = to_lab(load(probe / f"graded_{frame:04d}.png")[..., :3])
    lab_u = to_lab(load(probe / f"ungraded_{frame:04d}.png")[..., :3])
    out = {}
    for key in layers:
        mf = [probe / f"mask_{key}_{frame:04d}.exr"]
        if not mf[0].exists():
            out[key] = "no mask"
            continue
        mask = load(mf[-1])[..., 0]
        sel = mask > 0.95          # fully covered pixels only: drops edges mixed by anti-aliasing / DOF
        if sel.sum() < 50:
            out[key] = f"only {int(sel.sum())} px"
            continue
        mean = lab[sel].mean(0)
        px = lab[sel]
        lit = px[px[:, 0] >= np.median(px[:, 0])].mean(0)   # lit cell body: brighter half (drops nuclei + shadow)
        h = tokens[key].lstrip("#")
        tok = to_lab(np.array([[int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]]))[0]
        shift = de00(tuple(lab_u[sel].mean(0)), tuple(lab_g[sel].mean(0)))   # the gate (D-118 b)
        out[key] = {"px": int(sel.sum()), "mean_lab": [round(float(v), 1) for v in mean],
                    "token_lab": [round(float(v), 1) for v in tok], "de00": round(de00(tuple(tok), tuple(mean)), 1),
                    "grade_shift_de00": round(shift, 2), "pass_le_8": shift <= 8,
                    "lit_lab": [round(float(v), 1) for v in lit], "de00_lit": round(de00(tuple(tok), tuple(lit)), 1)}
    return out


# =====================================================================================================================
# R1a look (LD1.q5 = carry): packed glassy cells whose edges glow under the backlight, clear warm membranes, a tissue
# environment in depth, a camera-relative light rig. LD1's functions above stay as they were (the hero shot still uses them).
# =====================================================================================================================
# EDIT: every S1E01 token (values copied from src/css/app.css :root --g-*, --accent; keep in step)
TOKENS_ALL = {**TOKENS, "epi": "#56B4E9", "hypo": "#BDD9B8", "noto": TOKENS["meso"], "accent": "#994774"}
# EDIT: render albedo (AgX greys strong colours): deeper than the token so the rendered layer reads as its token
ALBEDO_ALL = {**TOKENS_ALL, "ecto": "#0060A8", "epi": "#3FA4E4", "hypo": "#9CCB94", "meso": "#D85600", "endo": "#F0CB18", "noto": "#E06A10"}
EDGE_TINT, EDGE_GLOW = 0.72, 0.85       # EDIT: cell edges: share of white mixed in, emission strength
NUC_DARK = 0.30                         # EDIT: nucleus brightness against its cell
KEY_R, BACK_R, FILL_R = 860.0, 3200.0, 150.0      # EDIT: light power (W) at RIG_D from the subject
RIG_D = 7.0
ENV_DARK, ENV_MID, ENV_LIGHT = (0.022, 0.009, 0.009), (0.110, 0.052, 0.043), (0.32, 0.185, 0.145)   # EDIT: tissue background
VESSEL_RED, VESSEL_DUSK = (0.098, 0.034, 0.028), (0.060, 0.036, 0.050)
MEMBRANE_TINT = {"vertebra": (1.0, 0.80, 0.68), "amnion": (1.0, 0.80, 0.68), "yolk": (1.0, 0.83, 0.60)}


class N:
    """Small node-tree helper: N(tree).add("ShaderNodeMix", data_type="RGBA") and n.link(a, b)."""

    def __init__(self, nt):
        self.nt = nt

    def add(self, kind, inputs=None, **props):
        n = self.nt.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (inputs or {}).items():
            if hasattr(v, "is_output"):
                self.nt.links.new(v, n.inputs[k])
            else:
                n.inputs[k].default_value = v
        return n

    def link(self, a, b):
        self.nt.links.new(a, b)

    def math(self, op, a, b=0.0, clamp=False):
        n = self.add("ShaderNodeMath", {0: a, 1: b}, operation=op, use_clamp=clamp)
        return n.outputs[0]

    def mix(self, fac, a, b, blend="MIX"):
        return self.add("ShaderNodeMix", {0: fac, 6: a, 7: b}, data_type="RGBA", blend_type=blend).outputs[2]

    def value(self, name, v):
        n = self.add("ShaderNodeValue", name=name)
        n.outputs[0].default_value = v
        return n.outputs[0]


def col4(c):
    return tuple(c[:3]) + (1.0,)


def glass_cells(name, token, token_b=None, pattern=None, sss=0.75, outlined=False):
    """Glassy epithelium: random-walk SSS body, darker nucleus (attribute `nuc`, drawn where its length < 1), lighter glowing edge.
    Live values (set per frame with set_values): mix (token -> token_b), dim (0..1 to context grey), alpha, glow (with attribute `hl`)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = N(m.node_tree)
    b = m.node_tree.nodes["Principled BSDF"]
    out = m.node_tree.nodes["Material Output"]
    A = col4(hex_lin(ALBEDO_ALL[token]))
    B = col4(hex_lin(ALBEDO_ALL[token_b or token]))
    base = t.mix(t.value("mix", 0.0), A, B)
    if pattern:      # H5: colour is never the only cue
        tc = t.add("ShaderNodeTexCoord").outputs["Object"]
        if pattern == "dots":
            v = t.add("ShaderNodeTexVoronoi", {"Vector": tc, "Scale": 1 / 0.05, "Randomness": 0.0})
            cut = t.math("LESS_THAN", v.outputs["Distance"], 0.30)
            if token == "epi":      # epiblast = open rings; they fill to the ectoderm's dots as `mix` goes 0 -> 1 (same drawings as the app)
                hole = t.math("MULTIPLY", t.math("SUBTRACT", 1.0, m.node_tree.nodes["mix"].outputs[0]), 0.17)
                cut = t.math("MULTIPLY", cut, t.math("GREATER_THAN", v.outputs["Distance"], hole))
        else:
            w = t.add("ShaderNodeTexWave", {"Vector": tc, "Distortion": 0.0}, bands_direction={"diag": "DIAGONAL", "horiz": "Z", "vert": "Y"}[pattern])
            w.inputs["Scale"].default_value = 2 * math.pi / ((10 * math.sqrt(2) if pattern == "diag" else 20) * (0.075 if pattern == "diag" else 0.055))
            cut = t.math("GREATER_THAN", w.outputs["Fac"], 0.74)
        base = t.mix(t.math("MULTIPLY", cut, 0.22), base, (0.0, 0.0, 0.0, 1.0))
    # edge: facing ratio -> lighter, glowing rim (the QR03 cell outline)
    lw = t.add("ShaderNodeLayerWeight", {"Blend": 0.5}).outputs["Facing"]
    edge = t.math("POWER", lw, 2.6 if not outlined else 1.7, True)
    pale = t.mix(EDGE_TINT + (0.12 if outlined else 0), base, (1.0, 0.93, 0.86, 1.0))
    body = t.mix(edge, base, pale)
    # nucleus
    nuc = t.add("ShaderNodeVectorMath", {0: t.add("ShaderNodeAttribute", attribute_name="nuc").outputs["Vector"]}, operation="LENGTH").outputs["Value"]
    inside = t.add("ShaderNodeMapRange", {"Value": nuc, "From Min": 1.08, "From Max": 0.86, "To Min": 0.0, "To Max": 1.0}).outputs["Result"]
    core = t.add("ShaderNodeMapRange", {"Value": nuc, "From Min": 0.42, "From Max": 0.30, "To Min": 0.0, "To Max": 1.0}).outputs["Result"]
    dark = t.mix(1.0, base, (NUC_DARK, NUC_DARK, NUC_DARK * 1.08, 1.0), "MULTIPLY")
    body = t.mix(inside, body, dark)
    body = t.mix(t.math("MULTIPLY", core, 0.5), body, (0.01, 0.008, 0.012, 1.0))
    # groove floor (attribute grv) darker, so the streak never reads as a ridge (G-Sci, LD1)
    grv = t.add("ShaderNodeAttribute", attribute_name="grv").outputs["Fac"]
    body = t.mix(t.math("MULTIPLY", grv, 0.95, True), body, (0.10, 0.10, 0.16, 1.0), "MULTIPLY")
    # dim = context: grey, dark, no glow; `hl` (node / streak weight) stays lit
    hl = t.add("ShaderNodeAttribute", attribute_name="hl").outputs["Fac"]
    dim = t.math("MULTIPLY", t.value("dim", 0.0), t.math("SUBTRACT", 1.0, hl, True), True)
    grey = t.mix(edge, (0.085, 0.078, 0.088, 1.0), (0.30, 0.27, 0.28, 1.0))
    body = t.mix(dim, body, grey)
    b.inputs["Roughness"].default_value = 0.30
    b.inputs["Coat Weight"].default_value = 0.6
    b.inputs["Coat Roughness"].default_value = 0.18
    b.inputs["Subsurface Weight"].default_value = sss
    b.subsurface_method = "RANDOM_WALK"
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.62, 0.45)
    b.inputs["Subsurface Scale"].default_value = 0.045
    t.link(body, b.inputs["Base Color"])
    t.link(pale, b.inputs["Emission Color"])
    glow = t.value("glow", 0.0)
    lit = t.math("SUBTRACT", 1.0, t.math("MULTIPLY", dim, 0.8))
    em = t.math("MULTIPLY", t.math("MULTIPLY", edge, EDGE_GLOW), lit)
    em = t.math("MULTIPLY", em, t.math("SUBTRACT", 1.0, t.math("MULTIPLY", grv, 0.9)))      # no bright outlines down in the groove
    em = t.math("ADD", em, t.math("MULTIPLY", t.math("MULTIPLY", hl, glow), t.math("MULTIPLY", t.math("ADD", edge, 0.12), t.math("SUBTRACT", 1.0, grv))))
    t.link(em, b.inputs["Emission Strength"])
    tr = t.add("ShaderNodeBsdfTransparent")
    alpha = t.value("alpha", 1.0)
    # a see-through layer is an outline: its margin (attribute rim), the lit part (hl) and faint cell edges, dorsal faces only
    nz = t.add("ShaderNodeSeparateXYZ", {0: t.add("ShaderNodeNewGeometry").outputs["Normal"]}).outputs["Z"]
    up = t.add("ShaderNodeMapRange", {"Value": nz, "From Min": 0.05, "From Max": 0.55}).outputs["Result"]
    solid = t.math("GREATER_THAN", alpha, 0.9)
    thin = t.math("MULTIPLY", t.math("ADD", t.math("ADD", t.math("MULTIPLY", alpha, t.math("ADD", 0.12, edge)), t.math("MULTIPLY", t.add("ShaderNodeAttribute", attribute_name="rim").outputs["Fac"], 0.45)), hl, True), up)
    a = t.math("ADD", solid, t.math("MULTIPLY", t.math("SUBTRACT", 1.0, solid), thin), True)
    ms = t.add("ShaderNodeMixShader", {0: a, 1: tr.outputs[0], 2: b.outputs[0]})
    t.link(ms.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "DITHERED"
    return m


def set_values(mat, **kw):
    for k, v in kw.items():
        n = mat.node_tree.nodes.get(k)
        if n is not None:
            n.outputs[0].default_value = v


def clear_membrane(name, kind):
    """Amnion / yolk sac: a clear warm bubble - see-through face-on, bright at the rim, so it reads as a hollow, fluid-filled sac."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = N(m.node_tree)
    b = m.node_tree.nodes["Principled BSDF"]
    out = m.node_tree.nodes["Material Output"]
    tint = MEMBRANE_TINT[kind]
    lw = t.add("ShaderNodeLayerWeight", {"Blend": 0.30}).outputs["Facing"]
    edge = t.math("POWER", lw, 1.5, True)
    tc = t.add("ShaderNodeTexCoord").outputs["Object"]
    noise = t.add("ShaderNodeTexNoise", {"Vector": tc, "Scale": 2.6, "Detail": 3.0}).outputs["Fac"]
    # a hollow sac: pale lit lip at the cut, the inside falling into shade with depth (attribute `dep`)
    dep = t.add("ShaderNodeAttribute", attribute_name="dep").outputs["Fac"]
    lip = t.add("ShaderNodeMapRange", {"Value": dep, "From Min": 0.045, "From Max": 0.015}).outputs["Result"]
    if kind == "vertebra":
        lip = 0.0
    far = t.math("POWER", dep, 0.55)
    inner = (0.085, 0.034, 0.022) if kind == "yolk" else (0.42, 0.25, 0.20) if kind == "amnion" else tint
    col = t.mix(t.math("MULTIPLY", far, 0.94), col4(tint), col4(inner))
    t.link(t.mix(lip, col, (1.0, 0.90, 0.78, 1.0)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.25
    b.inputs["Coat Weight"].default_value = 0.3
    b.inputs["Subsurface Weight"].default_value = 0.2
    b.inputs["Subsurface Scale"].default_value = 0.05
    b.inputs["Emission Color"].default_value = col4(tint)
    shade = t.math("SUBTRACT", 1.0, t.math("MULTIPLY", far, 0.92))
    t.link(t.math("ADD", t.math("MULTIPLY", t.math("MULTIPLY", edge, 0.34), shade), t.math("MULTIPLY", lip, 0.45)), b.inputs["Emission Strength"])
    lo, hi = (0.05, 0.62) if kind != "yolk" else (0.50, 0.80)
    a = t.math("ADD", lo, t.math("MULTIPLY", edge, hi - lo))
    a = t.math("MULTIPLY", a, t.math("ADD", 0.75, t.math("MULTIPLY", noise, 0.5)), True)
    a = t.math("ADD", a, t.math("MULTIPLY", lip, 0.9), True)
    tr = t.add("ShaderNodeBsdfTransparent")
    ms = t.add("ShaderNodeMixShader", {0: t.math("MULTIPLY", a, t.value("alpha", 1.0)), 1: tr.outputs[0], 2: b.outputs[0]})
    t.link(ms.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "DITHERED"
    return m


def flat_emission(name, rgb, strength=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = N(m.node_tree)
    e = t.add("ShaderNodeEmission", {"Color": col4(rgb), "Strength": t.value("glow", strength)})
    t.link(e.outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    return m


def tissue_material(name, dark, mid, light, scale=0.5):
    """Background tissue: lit diffuse + a lighter rim, with fine mottling. Background only; always graded."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = N(m.node_tree)
    b = m.node_tree.nodes["Principled BSDF"]
    h = t.add("ShaderNodeAttribute", attribute_name="hgt").outputs["Fac"]
    tc = t.add("ShaderNodeTexCoord").outputs["Object"]
    n = t.add("ShaderNodeTexNoise", {"Vector": tc, "Scale": scale, "Detail": 5.0}).outputs["Fac"]
    f = t.math("ADD", t.math("MULTIPLY", h, 0.75), t.math("MULTIPLY", n, 0.35), True)
    ramp = t.add("ShaderNodeValToRGB", {"Fac": f})
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.10, col4(dark)
    e[1].position, e[1].color = 0.95, col4(light)
    x = ramp.color_ramp.elements.new(0.52)
    x.color = col4(mid)
    lw = t.add("ShaderNodeLayerWeight", {"Blend": 0.30}).outputs["Facing"]
    c = t.mix(t.math("MULTIPLY", t.math("POWER", lw, 2.0), 0.55), ramp.outputs["Color"], col4(light))
    t.link(c, b.inputs["Base Color"])
    t.link(c, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.03
    b.inputs["Roughness"].default_value = 0.38
    b.inputs["Coat Weight"].default_value = 0.25
    b.inputs["Subsurface Weight"].default_value = 0.0
    return m


def mesh_obj(scene, coll, name, V, F, mats, smooth=True):
    import numpy as np
    me = bpy.data.meshes.new(name)
    V = np.asarray(V, np.float32)
    F = np.asarray(F, np.int32)
    k = F.shape[1]
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, k, dtype=np.int32))
    me.update(calc_edges=True)
    if smooth:
        me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
        me.materials.append(m)
    return ob


def set_attr(ob, name, data, kind="FLOAT"):
    import numpy as np
    me = ob.data
    at = me.attributes.get(name) or me.attributes.new(name, kind, "POINT")
    at.data.foreach_set("vector" if kind == "FLOAT_VECTOR" else "value", np.asarray(data, np.float32).ravel())


def tissue_environment(scene, coll, frame, scale, seed, vessels=True):
    """The tissue the disc sits in, far behind it: a folded, bowl-shaped wall, soft villi toward the edges of the frame and
    vessels on the wall. `frame` = 4x4 matrix whose -Z looks away from the camera, origin at the subject. Background only: out of
    focus, graded, no token colours (the bluish vessels are a dull dusk, far from --g-ecto)."""
    import numpy as np
    from mathutils import Vector, noise
    rng = np.random.default_rng(seed + 5)
    off = Vector(rng.uniform(-50, 50, 3).tolist())
    n, S0 = 190, 17.0

    def wall_z(x, y):
        r = math.hypot(x, y)
        p = Vector((x * 0.16, y * 0.16, 0.0)) + off
        w = noise.noise(p * 0.8) * 1.6
        folds = 1 - abs(noise.noise(Vector((x * 0.21 + w, y * 0.13 + w * 0.6, 3.0)) + off)) * 2.0
        fine = noise.noise(p * 5.0) * 0.5 + noise.noise(p * 11.0) * 0.2
        h = 0.62 * folds + 0.25 * fine + 0.12
        return -12.5 + 0.026 * r * r + 2.3 * h + 0.9 * noise.noise(p * 1.7), max(0.0, min(1.0, 0.5 + 0.55 * h - 0.1))

    g = np.linspace(-S0, S0, n)
    V, H = [], []
    for y in g:
        for x in g:
            z, h = wall_z(x, y)
            V.append((x, y, z))
            H.append(h * (0.50 + 0.50 * min(1.0, (x * x + y * y) / 64.0)))      # darker behind the subject
    i, j = np.meshgrid(np.arange(n - 1), np.arange(n - 1))
    a = (j * n + i).ravel()
    F = np.stack([a, a + 1, a + n + 1, a + n], 1)
    wall = mesh_obj(scene, coll, "EnvWall", V, F, tissue_material("env_wall", ENV_DARK, ENV_MID, ENV_LIGHT, 0.9))
    set_attr(wall, "hgt", H)
    obs = [wall]
    # villi: soft fingers rising from the wall, denser toward the frame edge (the middle stays calm behind the subject)
    Vv, Fv, Hv, o = [], [], [], 0
    ring = 10
    for _ in range(420):
        r, th = 3.2 + 10.5 * math.sqrt(rng.uniform()), rng.uniform(0, 2 * math.pi)
        x, y = r * math.cos(th), r * math.sin(th)
        if noise.noise(Vector((x * 0.22, y * 0.22, 9.0)) + off) < 0.02 - 0.02 * (r - 6):
            continue
        z0, _h = wall_z(x, y)
        ln, rad = rng.uniform(1.0, 2.3), rng.uniform(0.20, 0.36)
        tip = Vector((x * (1 - 0.10 * ln), y * (1 - 0.10 * ln), z0 + ln)) + Vector(rng.uniform(-0.3, 0.3, 3).tolist())
        base = Vector((x, y, z0 - 0.4))
        ax = (tip - base).normalized()
        u = ax.orthogonal().normalized()
        v = ax.cross(u)
        for k, (t, q) in enumerate(((0, 1.0), (0.35, 0.92), (0.7, 1.0), (0.88, 0.86), (0.97, 0.5), (1.0, 0.05))):
            c = base.lerp(tip, t)
            for s in range(ring):
                an = 2 * math.pi * s / ring
                Vv.append(tuple(c + (u * math.cos(an) + v * math.sin(an)) * rad * q))
                Hv.append(0.25 + 0.7 * t)
            if k:
                b0 = o + (k - 1) * ring
                Fv += [(b0 + s, b0 + (s + 1) % ring, b0 + ring + (s + 1) % ring, b0 + ring + s) for s in range(ring)]
        o += 6 * ring
    if Vv:
        vl = mesh_obj(scene, coll, "EnvVilli", Vv, Fv, tissue_material("env_villi", ENV_DARK, tuple(c * 1.15 for c in ENV_MID), ENV_LIGHT, 2.0))
        set_attr(vl, "hgt", Hv)
        obs.append(vl)
    if vessels:
        for nm, rgb, cnt in (("EnvVesselsRed", VESSEL_RED, 7), ("EnvVesselsDusk", VESSEL_DUSK, 5)):
            cu = bpy.data.curves.new(nm, "CURVE")
            cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", 1.0, 2

            def walk(x, y, an, rad, left, depth):
                pts = []
                for _s in range(left):
                    z, _ = wall_z(x, y)
                    pts.append((x, y, z + rad * 0.55, rad))
                    an += rng.normal(0, 0.20)
                    x, y, rad = x + 0.42 * math.cos(an), y + 0.42 * math.sin(an), rad * 0.975
                    if depth < 3 and rng.uniform() < 0.12:
                        walk(x, y, an + rng.choice([-1, 1]) * rng.uniform(0.5, 0.9), rad * 0.68, int(left * 0.55), depth + 1)
                    if abs(x) > S0 or abs(y) > S0:
                        break
                if len(pts) > 3:
                    sp = cu.splines.new("POLY")
                    sp.points.add(len(pts) - 1)
                    for q, (px, py, pz, pr) in zip(sp.points, pts):
                        q.co, q.radius = (px, py, pz, 1.0), pr
                    sp.use_smooth = True
            for _ in range(cnt):
                th = rng.uniform(0, 2 * math.pi)
                walk(12 * math.cos(th), 12 * math.sin(th), th + math.pi + rng.uniform(-0.7, 0.7), rng.uniform(0.13, 0.26), 34, 0)
            m = bpy.data.materials.new(nm)
            m.use_nodes = True
            b = m.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = col4(rgb)
            b.inputs["Roughness"].default_value = 0.35
            b.inputs["Coat Weight"].default_value = 0.4
            ob = bpy.data.objects.new(nm, cu)
            cu.materials.append(m)
            coll.objects.link(ob)
            obs.append(ob)
    from mathutils import Matrix
    for ob in obs:
        ob.matrix_world = frame @ Matrix.Scale(scale, 4)
        ob.visible_shadow = False
    return obs


def light_rig(scene, subject, env, target, cam_dir, scale):
    """Soft key from cranial-dorsal, strong warm backlight behind the subject (edge glow), weak cool fill; a separate lamp lights the
    environment only (light linking), so background brightness never changes the tissue."""
    from mathutils import Vector
    up, cran = Vector((0, 0, 1)), Vector((0, 1, 0))
    cam_dir = Vector(cam_dir).normalized()
    side = cam_dir.cross(up)
    side = side.normalized() if side.length > 0.2 else Vector((1, 0, 0))
    tup = side.cross(cam_dir).normalized()               # screen up
    D, p = RIG_D * scale, scale * scale
    t = Vector(target)

    def lamp(name, d, power, size, color, coll, gloss=False):
        ob = area(scene, name, t + d.normalized() * D, t, power * p, size * scale, color)
        ob.light_linking.receiver_collection = coll
        ob.visible_glossy = gloss
        return ob
    lamp("Key", up * 0.9 + cran * 0.45 + cam_dir * 0.75 - side * 0.35, KEY_R, 4.5, (1.0, 0.96, 0.92), subject, cam_dir.z < 0.5)      # from above its mirror image would sit on the layers
    lamp("Back", -cam_dir * 1.0 + tup * 0.55 + side * 0.35, BACK_R, 6.0, BACK_COLOR, subject, True)
    lamp("Back2", -cam_dir * 0.8 - tup * 0.5 - side * 0.6, BACK_R * 0.45, 5.0, (1.0, 0.62, 0.45), subject)
    lamp("Fill", cam_dir * 1.0 - tup * 0.3 + side * 0.6, FILL_R, 6.0, (0.88, 0.92, 1.0), subject)
    e = area(scene, "EnvKey", t + (cam_dir * 2.0 + tup * 9.0 - side * 8.0) * scale, t - cam_dir * 12 * scale, 3800 * p, 4.0 * scale, (1.0, 0.80, 0.66))
    e.light_linking.receiver_collection = env
    e2 = area(scene, "EnvRim", t + (-cam_dir * 6.0 - tup * 7.0 + side * 10.0) * scale, t - cam_dir * 12 * scale, 1900 * p, 4.0 * scale, (1.0, 0.55, 0.40))
    e2.light_linking.receiver_collection = env
