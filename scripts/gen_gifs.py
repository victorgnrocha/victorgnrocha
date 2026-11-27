"""Renderiza os GIFs 3D do README a partir dos modelos oficiais em MuJoCo.

- Unitree Go2: mujoco_menagerie/unitree_go2 (go2.xml)
- Seeed reBot Arm B601-RS: Seeed-Projects/reBotArmController_ROS2
  (src/rebotarm_mujoco_rs/models/rs_arm.xml + description/RS/meshes)

Cada pasta de modelo precisa de um stage.xml que inclui o modelo e define
luzes, chão e fundo preto (ver STAGE abaixo, gerado automaticamente).

Uso:
  MUJOCO_GL=egl python gen_gifs.py --go2 <pasta_go2> --arm <pasta_arm> --out assets
Dependências: mujoco, numpy, pillow
"""
import argparse, math, os
import numpy as np
import mujoco
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, SS = 600, 360, 2          # tamanho final e supersampling
FPS = 25
INK = (242, 242, 242); MUTED = (154, 154, 154); LINE = (38, 38, 38)
ACC = (102, 51, 153); BLUE = (43, 108, 176)

STAGE = """<mujoco model="stage">
  <include file="{inc}"/>
  <visual>
    <headlight diffuse="0.42 0.42 0.42" ambient="0.2 0.2 0.22" specular="0.1 0.1 0.1"/>
    <rgba haze="0 0 0 1"/>
    <quality shadowsize="8192" offsamples="8"/>
    <map znear="0.01" shadowclip="2.5"/>
    <global offwidth="{w}" offheight="{h}"/>
  </visual>
  <asset>
    <texture type="skybox" builtin="flat" rgb1="0 0 0" rgb2="0 0 0" width="32" height="32"/>
    <material name="stagefloor" rgba="0 0 0 1" reflectance="0.3"/>
  </asset>
  <worldbody>
    <light name="key" pos="1.2 -1.0 2.2" dir="-0.45 0.4 -0.8" directional="true" diffuse="0.9 0.9 0.9" castshadow="true"/>
    <light name="rim" pos="-1.5 1.5 1.2" dir="0.6 -0.6 -0.4" directional="true" diffuse="0.26 0.24 0.34" castshadow="false"/>
    <geom name="stagefloor" size="0 0 0.05" type="plane" material="stagefloor" contype="0" conaffinity="0"/>
  </worldbody>
</mujoco>
"""


def load(folder, inc):
    path = os.path.join(folder, "_stage.xml")
    with open(path, "w") as fh:
        fh.write(STAGE.format(inc=inc, w=W * SS, h=H * SS))
    m = mujoco.MjModel.from_xml_path(path)
    return m, mujoco.MjData(m)


# ---------------------------------------------------------------- helpers
def smooth(t):  # smoothstep 0..1
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def keyed(t, keys):
    """Interpolação suave entre keyframes [(tempo, valor_np), ...]."""
    if t <= keys[0][0]:
        return np.array(keys[0][1], float)
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            u = smooth((t - t0) / (t1 - t0))
            return np.array(v0, float) * (1 - u) + np.array(v1, float) * u
    return np.array(keys[-1][1], float)


def fonts(root):
    inter = os.path.join(root, "InterTight.ttf")
    mono = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
    title = ImageFont.truetype(inter, 17 * SS) if os.path.exists(inter) else ImageFont.truetype(mono, 16 * SS)
    try:
        title.set_variation_by_axes([600])
    except Exception:
        pass
    return title, ImageFont.truetype(mono, 11 * SS)


def background():
    """Fundo do cartão: preto, grade de pontos e brilhos roxo/azul (mesmo visual do SVG antigo)."""
    w, h = W * SS, H * SS
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    img = np.zeros((h, w, 3), np.float32)
    def glow(cx, cy, r, col, a):
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
        k = np.clip(1 - d, 0, 1) * a
        return k[..., None] * np.array(col, np.float32)
    img += glow(0.9 * w, 0, 0.6 * math.hypot(w, h) / 1.2, ACC, .28)
    img += glow(0, h, 0.55 * math.hypot(w, h) / 1.2, BLUE, .14)
    g = 24 * SS
    dots = ((xx % g - g / 2) ** 2 + (yy % g - g / 2) ** 2) <= (1.1 * SS) ** 2
    img[dots] = img[dots] * .84 + np.array([190, 170, 230]) * .16
    return img


def overlay(draw, f_title, f_mono, name, sub, tag, t):
    s = SS
    draw.text((28 * s, 30 * s), name, font=f_title, fill=INK)
    draw.text((28 * s, 55 * s), sub, font=f_mono, fill=MUTED)
    a = 0.25 + 0.75 * (0.5 + 0.5 * math.cos(2 * math.pi * t / 1.6))
    red = tuple(int(c * a) for c in (255, 59, 48))
    tw = draw.textlength(tag, font=f_mono)
    x = W * s - 28 * s - tw
    draw.ellipse((x - 14 * s, 33 * s, x - 7 * s, 40 * s), fill=red)
    draw.text((x, 29 * s), tag, font=f_mono, fill=MUTED)


class Shot:
    def __init__(self, m, d, cam, root):
        self.m, self.d, self.cam = m, d, cam
        self.r = mujoco.Renderer(m, H * SS, W * SS)
        self.floor = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "stagefloor")
        self.bg = background()
        self.f_title, self.f_mono = fonts(root)
        yy = np.linspace(0, 1, H * SS)[:, None, None]
        self.fade = np.clip((1 - yy) * 1.6, 0, 1)  # reflexo some perto da borda de baixo

    def frame(self, labels, t):
        self.r.update_scene(self.d, self.cam)
        rgb = self.r.render().astype(np.float32)
        self.r.enable_segmentation_rendering()
        self.r.update_scene(self.d, self.cam)
        seg = self.r.render()[..., 0]
        self.r.disable_segmentation_rendering()
        robot = ((seg >= 0) & (seg != self.floor)).astype(np.float32)
        robot = np.asarray(Image.fromarray((robot * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)),
                           np.float32)[..., None] / 255
        # fora do robô: tela (screen) entre o fundo e o reflexo/sombra
        bgmix = 255 - (255 - self.bg) * (255 - rgb * self.fade) / 255
        out = rgb * robot + bgmix * (1 - robot)
        im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
        overlay(ImageDraw.Draw(im), self.f_title, self.f_mono, *labels, t)
        im = im.resize((W, H), Image.LANCZOS)
        # cantos arredondados + borda
        mask = Image.new("L", (W * SS, H * SS), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, W * SS - 1, H * SS - 1), 18 * SS, fill=255)
        mask = mask.resize((W, H), Image.LANCZOS)
        card = Image.new("RGB", (W, H), (0, 0, 0))  # transparência em GIF serrilha; canto fica preto
        card.paste(im, (0, 0), mask)
        ImageDraw.Draw(card).rounded_rectangle((0, 0, W - 1, H - 1), 18, outline=LINE)
        return card


def save_gif(frames, path):
    # paleta global a partir de uma amostra de quadros (evita cintilação)
    sample = Image.new("RGB", (W, H * 6 + 8))
    for j in range(8):  # tons do ponto vermelho piscante garantidos na paleta
        sample.paste(tuple(int(c * (0.25 + 0.75 * j / 7)) for c in (255, 59, 48)), (j * 8, H * 6, j * 8 + 8, H * 6 + 8))
    for i, k in enumerate(np.linspace(0, len(frames) - 1, 6).astype(int)):
        sample.paste(frames[k], (0, H * i))
    pal = sample.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    q[0].save(path, save_all=True, append_images=q[1:], duration=int(1000 / FPS), loop=0, optimize=True, disposal=1)
    print(path, len(frames), "quadros", os.path.getsize(path) // 1024, "KB")


# ---------------------------------------------------------------- Go2: mortal para trás
def go2(folder, root, out):
    m, d = load(folder, "go2.xml")
    feet = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) for n in ("FL", "FR", "RL", "RR")]
    foot_r = m.geom_size[feet[0]][0]
    cam = mujoco.MjvCamera()
    cam.lookat[:] = [0.0, 0.0, 0.5]; cam.distance = 2.05; cam.azimuth = -62; cam.elevation = -5
    shot = Shot(m, d, cam, root)

    STAND = [0.9, -1.8]
    # (tempo, [coxa_frente, joelho_frente, coxa_tras, joelho_tras])
    legs = [(0.0, STAND * 2), (0.5, STAND * 2), (0.95, [1.35, -2.55, 1.35, -2.55]),   # agacha
            (1.15, [0.35, -1.0, 0.75, -1.05]),                                      # impulso: estica
            (1.3, [1.6, -2.6, 1.6, -2.6]), (1.48, [1.6, -2.6, 1.6, -2.6]),          # grupado no ar
            (1.66, [0.75, -1.5, 0.75, -1.5]),                                       # prepara pouso
            (1.86, [1.25, -2.45, 1.25, -2.45]),                                     # absorve
            (2.4, STAND * 2), (3.2, STAND * 2)]
    T = 3.2
    t_off, t_land = 1.12, 1.68      # sai do chão / toca o chão
    g = 9.81
    frames = []
    for i in range(int(T * FPS)):
        t = i / FPS
        lv = keyed(t, legs)
        # pitch: nariz sobe e gira -2π (mortal para trás) entre impulso e pouso
        u = (t - 0.98) / (t_land - 0.98)
        theta = -2 * math.pi * (smooth(u) * 0.15 + 0.85 * min(max(u, 0), 1)) if u > 0 else 0.0
        theta = theta if u < 1 else -2 * math.pi
        if u < 0:   # leve inclinação para trás durante o agachamento
            theta = -0.12 * smooth((t - 0.5) / 0.45)
        d.qpos[:] = 0
        d.qpos[3:7] = [math.cos(theta / 2), 0, math.sin(theta / 2), 0]
        breath = 0.006 * math.sin(2 * math.pi * t / 1.7) if (t < 0.5 or t > 2.4) else 0
        for k in range(4):
            front = k < 2
            d.qpos[7 + 3 * k: 10 + 3 * k] = [0, lv[0 if front else 2] - breath * 4, lv[1 if front else 3] + breath * 8]
        d.qpos[2] = 1.0
        mujoco.mj_forward(m, d)
        ground_z = d.qpos[2] - (min(d.geom_xpos[f][2] for f in feet) - foot_r)
        if t_off < t < t_land:
            # trajetória balística entre z de saída e de chegada
            tau = t - t_off; Tf = t_land - t_off
            z0, z1 = 0.33, 0.30
            vz = (z1 - z0 + 0.5 * g * Tf ** 2) / Tf
            z = z0 + vz * tau - 0.5 * g * tau ** 2
            d.qpos[2] = max(z, ground_z)
        else:
            d.qpos[2] = ground_z
        mujoco.mj_forward(m, d)
        frames.append(shot.frame(("Unitree Go2", "12-DoF · mortal para trás", "backflip"), t))
    save_gif(frames, os.path.join(out, "go2.gif"))


# ---------------------------------------------------------------- reBot Arm: dando oi
def arm(folder, root, out):
    m, d = load(folder, "rs_arm.xml")
    cam = mujoco.MjvCamera()
    cam.lookat[:] = [-0.02, 0.0, 0.43]; cam.distance = 1.34; cam.azimuth = -72; cam.elevation = -4
    shot = Shot(m, d, cam, root)

    REST = [0, 0.15, 0.25, 0, 0, 0, 0]
    UP = [0, 1.2, 2.6, 0.0, 0, 0, 0]
    T = 4.6
    keys = [(0.0, REST), (0.35, REST), (1.2, UP), (3.5, UP), (4.3, REST), (T, REST)]
    frames = []
    for i in range(int(T * FPS)):
        t = i / FPS
        q = keyed(t, keys)
        # aceno: punho (j4) balança com o cotovelo (j3) acompanhando, envelope suave
        env = smooth((t - 1.0) / 0.35) * (1 - smooth((t - 3.25) / 0.35))
        w = 2 * math.pi * 1.45 * (t - 1.0)
        q[3] += env * 0.95 * math.sin(w)
        q[2] += env * 0.16 * math.sin(w - 0.6)
        q[5] += env * 0.25 * math.sin(w)
        q[0] += env * 0.10 * math.sin(w * 0.5)
        grip = env * (0.5 + 0.5 * math.sin(w * 2))      # garra abre/fecha como "mão"
        d.qpos[:] = 0
        d.qpos[:6] = q[:6]
        lo, hi = m.jnt_range[6]
        d.qpos[6] = d.qpos[7] = d.qpos[8] = lo + (hi - lo) * 0.6 * grip if hi > lo else 0
        mujoco.mj_forward(m, d)
        frames.append(shot.frame(("reBot Arm B601-RS", "Seeed Studio · 6-DoF · dando oi", "olá!"), t))
    save_gif(frames, os.path.join(out, "rs601.gif"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--go2", required=True); ap.add_argument("--arm", required=True)
    ap.add_argument("--fonts", default=".", help="pasta com InterTight.ttf (opcional)")
    ap.add_argument("--out", default="assets"); ap.add_argument("--only", choices=["go2", "arm"])
    a = ap.parse_args()
    if a.only != "arm":
        go2(a.go2, a.fonts, a.out)
    if a.only != "go2":
        arm(a.arm, a.fonts, a.out)
