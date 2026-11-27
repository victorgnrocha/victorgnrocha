"""Gera o SVG animado (SMIL) das camadas para o README.

Uso: python3 scripts/gen_animations.py assets
"""
import math, sys, os

OUT = sys.argv[1]
INK = "#F2F2F2"; INK2 = "#C8C8C8"; MUTED = "#9A9A9A"; LINE = "#262626"
ACC = "#663399"; ACCL = "#9F7AEA"
FONT = "font-family=\"'Inter Tight',system-ui,-apple-system,'Segoe UI',sans-serif\""
MONO = "font-family=\"ui-monospace,SFMono-Regular,Menlo,Consolas,monospace\""

def f(x): return f"{x:.2f}".rstrip("0").rstrip(".")

def frame(w, h, inner, title):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{title}">
<title>{title}</title>
<defs>
  <pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="12" cy="12" r="1.1" fill="rgba(190,170,230,.16)"/></pattern>
  <radialGradient id="glowA" cx="90%" cy="0%" r="60%"><stop offset="0" stop-color="{ACC}" stop-opacity=".28"/><stop offset="1" stop-color="{ACC}" stop-opacity="0"/></radialGradient>
  <radialGradient id="glowB" cx="0%" cy="100%" r="55%"><stop offset="0" stop-color="#2B6CB0" stop-opacity=".14"/><stop offset="1" stop-color="#2B6CB0" stop-opacity="0"/></radialGradient>
  <clipPath id="card"><rect width="{w}" height="{h}" rx="18"/></clipPath>
</defs>
<g clip-path="url(#card)">
<rect width="{w}" height="{h}" fill="#000"/>
<rect width="{w}" height="{h}" fill="url(#dots)"/>
<rect width="{w}" height="{h}" fill="url(#glowA)"/>
<rect width="{w}" height="{h}" fill="url(#glowB)"/>
{inner}
</g>
<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="17.5" fill="none" stroke="{LINE}"/>
</svg>
'''

def label(x, y, name, sub):
    return (f'<text x="{x}" y="{y}" {FONT} font-size="17" font-weight="600" letter-spacing="-.01em" fill="{INK}">{name}</text>'
            f'<text x="{x}" y="{y+20}" {MONO} font-size="11.5" fill="{MUTED}">{sub}</text>')

def live(x, y, text):
    return (f'<circle cx="{x}" cy="{y-4}" r="3.5" fill="#FF3B30"><animate attributeName="opacity" values="1;.25;1" dur="1.6s" repeatCount="indefinite"/></circle>'
            f'<text x="{x+10}" y="{y}" {MONO} font-size="11" fill="{MUTED}">{text}</text>')

# ------------------------------------------------------------------ GO2
def ik2(fx, fy, L1, L2, knee_back=True):
    d = math.hypot(fx, fy); d = min(d, L1 + L2 - 1e-3)
    a = (L1**2 - L2**2 + d**2) / (2 * d); hh = math.sqrt(max(L1**2 - a**2, 0))
    mx, my = fx * a / d, fy * a / d
    k1 = (mx + hh * fy / d, my - hh * fx / d); k2 = (mx - hh * fy / d, my + hh * fx / d)
    kx, ky = min(k1, k2) if knee_back else max(k1, k2)
    a1 = math.degrees(math.atan2(-kx, ky))
    tot = math.degrees(math.atan2(-(fx - kx), fy - ky))
    return a1, tot - a1

def go2():
    W, H = 600, 360
    T = 0.72; N = 36; s = 24; lift = 20
    L1, L2 = 58, 62
    hipy = 190; ground = 292
    def foot(ph):
        ph %= 1
        if ph < .5:   # apoio: pé vai de +s a -s no chão
            u = ph / .5; return s - 2 * s * u, 0
        u = (ph - .5) / .5
        return -s + 2 * s * (.5 - .5 * math.cos(math.pi * u)), -lift * math.sin(math.pi * u)
    def leg(hx, phase0, near):
        a1s, a2s = [], []
        for i in range(N + 1):
            fx, dy = foot(i / N + phase0)
            a1, a2 = ik2(fx + 4, ground - hipy + dy - (0 if near else 6), L1, L2)
            a1s.append(f(a1)); a2s.append(f(a2))
        col = INK if near else "#5A5A5A"; fill = "#0B0B0B" if near else "#050505"; sw = 2 if near else 1.6
        jc = ACCL if near else "#4B3A66"
        return f'''<g transform="translate({hx},{hipy - (0 if near else 6)})">
 <g><animateTransform attributeName="transform" type="rotate" dur="{T}s" repeatCount="indefinite" values="{';'.join(a1s)}"/>
  <path d="M-9,-6 Q-11,{L1/2} -6,{L1} L6,{L1} Q11,{L1/2} 9,-6 Z" fill="{fill}" stroke="{col}" stroke-width="{sw}" stroke-linejoin="round"/>
  <g transform="translate(0,{L1})">
   <g><animateTransform attributeName="transform" type="rotate" dur="{T}s" repeatCount="indefinite" values="{';'.join(a2s)}"/>
    <path d="M-5,0 L-3,{L2-6} L3,{L2-6} L5,0 Z" fill="{fill}" stroke="{col}" stroke-width="{sw}" stroke-linejoin="round"/>
    <circle cy="{L2-3}" r="5.5" fill="{fill}" stroke="{col}" stroke-width="{sw}"/>
   </g>
   <circle r="6" fill="#000" stroke="{jc}" stroke-width="{sw}"/>
  </g>
  <circle r="9" fill="#000" stroke="{jc}" stroke-width="{sw}"/>
 </g>
</g>'''
    rear, front = 218, 368
    far = leg(rear + 8, 0.0, False) + leg(front + 8, 0.5, False)
    near = leg(rear, 0.5, True) + leg(front, 0.0, True)
    speed = 4 * s / T  # px/s do chão
    period = 26
    gdur = period / speed
    # LiDAR: leque de raios saindo do queixo
    lx, ly = 452, 202
    rays = "".join(
        f'<line x1="{lx}" y1="{ly}" x2="{lx + 190*math.cos(math.radians(a))}" y2="{ly + 190*math.sin(math.radians(a))}" stroke="{ACCL}" stroke-width="1" opacity="{0.55 - abs(a-30)/90:.2f}"/>'
        for a in range(8, 56, 6))
    cloud = ""
    import random; random.seed(7)
    for i in range(26):
        x = random.uniform(470, 585); y = ground + random.uniform(-2, 2)
        if random.random() < .35: y = random.uniform(230, ground)  # obstáculos/ruído
        b = random.uniform(0, 1.2)
        cloud += f'<circle cx="{f(x)}" cy="{f(y)}" r="1.6" fill="{ACCL}" opacity="0"><animate attributeName="opacity" values="0;.9;0" dur="1.2s" begin="{b:.2f}s" repeatCount="indefinite"/></circle>'
    bob = f'<animateTransform attributeName="transform" type="translate" dur="{T/2}s" repeatCount="indefinite" values="0,0;0,-2.5;0,0" keyTimes="0;.5;1" calcMode="spline" keySplines=".45 0 .55 1;.45 0 .55 1"/>'
    body = f'''<g transform="translate(0,18)">
<path d="M196,160 Q192,146 206,142 L392,138 Q414,137 424,146 L448,166 Q456,176 452,186 L440,192 Q430,196 416,194 L214,192 Q198,190 196,178 Z" fill="#0B0B0B" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>
<path d="M232,142 L240,152 L380,150 L392,139" fill="none" stroke="{MUTED}" stroke-width="1.4"/>
<path d="M300,160 L360,160" stroke="{MUTED}" stroke-width="1.4" stroke-linecap="round"/>
<rect x="250" y="156" width="36" height="16" rx="3" fill="none" stroke="{MUTED}" stroke-width="1.4"/>
<path d="M424,148 L440,166" stroke="{MUTED}" stroke-width="1.4"/>
<circle cx="442" cy="160" r="2.2" fill="{ACCL}"/>
<ellipse cx="{lx-2}" cy="{ly-18}" rx="9" ry="7" fill="#000" stroke="{ACCL}" stroke-width="2"/>
<circle cx="{lx-2}" cy="{ly-18}" r="2.4" fill="{ACCL}"><animate attributeName="opacity" values="1;.3;1" dur="1.2s" repeatCount="indefinite"/></circle></g>'''
    scan = f'''<g opacity=".9"><g>{rays}<animateTransform attributeName="transform" type="rotate" values="-6 {lx} {ly};8 {lx} {ly};-6 {lx} {ly}" dur="2.4s" repeatCount="indefinite" calcMode="spline" keySplines=".45 0 .55 1;.45 0 .55 1"/></g></g>'''
    inner = f'''
{label(28, 44, "Unitree Go2", "locomoção · percepção · LiDAR L1")}
{live(470, 40, "trot gait")}
<line x1="0" y1="{ground+2}" x2="{W}" y2="{ground+2}" stroke="{LINE}" stroke-width="1"/>
<line x1="-60" y1="{ground+12}" x2="{W+60}" y2="{ground+12}" stroke="#3A3A3A" stroke-width="2" stroke-dasharray="14 12">
 <animate attributeName="stroke-dashoffset" from="0" to="{period}" dur="{gdur:.3f}s" repeatCount="indefinite"/></line>
{cloud}
<g>{bob}
{far}
{scan}
{body}
{near}
</g>'''
    return frame(W, H, inner, "Animação do robô quadrúpede Unitree Go2 andando")

# ------------------------------------------------------------------ RS601
def rs601():
    W, H = 600, 360
    table = 292; cube = 22
    bx, sy = 270, 214           # ombro
    L1, L2, LT = 104, 92, 58    # braço, antebraço, punho→centro do cubo
    pick = (440, table - cube / 2); place = (120, table - cube / 2)
    def ik(tx, ty, tool=180):
        # ponto do punho: sobe LT a partir do alvo com ferramenta apontando para baixo
        r = math.radians(tool)
        wx, wy = tx - LT * math.sin(r), ty + LT * math.cos(r)
        dx, dy = wx - bx, wy - sy
        d = min(math.hypot(dx, dy), L1 + L2 - .1)
        c2 = (d * d - L1 * L1 - L2 * L2) / (2 * L1 * L2)
        q2 = math.acos(max(-1, min(1, c2)))
        # ângulo absoluto (0 = para cima, + horário)
        base = math.degrees(math.atan2(dx, -dy))
        alpha = math.degrees(math.atan2(L2 * math.sin(q2), L1 + L2 * math.cos(q2)))
        side = 1 if dx >= 0 else -1
        a1 = base - side * alpha
        a2 = side * math.degrees(q2)
        a3 = tool - a1 - a2
        return a1, a2, a3
    up = 66
    P = {
        "home": (8, 62, 110 - 70),
        "apick": ik(pick[0], pick[1] - up), "pick": ik(*pick),
        "aplace": ik(2*bx - place[0], place[1] - up), "place": ik(2*bx - place[0], place[1]),
    }
    P["home"] = ik(330, 150, 150)
    seq = [  # (t, pose, garra aberta?)
        (0.00, "home", 1), (0.12, "apick", 1), (0.22, "pick", 1), (0.29, "pick", 0),
        (0.39, "apick", 0), (0.60, "aplace", 0), (0.70, "place", 0), (0.77, "place", 1),
        (0.87, "aplace", 1), (1.00, "home", 1)]
    D = 9
    kt = ";".join(f(t) for t, _, _ in seq)
    ks = ";".join([".45 0 .25 1"] * (len(seq) - 1))
    def anim(idx):
        v = ";".join(f(P[p][idx]) for _, p, _ in seq)
        return f'<animateTransform attributeName="transform" type="rotate" values="{v}" keyTimes="{kt}" calcMode="spline" keySplines="{ks}" dur="{D}s" repeatCount="indefinite"/>'
    grip = ";".join(("15" if o else "11") for _, _, o in seq)
    def finger(sign):
        return (f'<g><animateTransform attributeName="transform" type="translate" values="{";".join(f(sign*int(g))+",0" for g in grip.split(";"))}" keyTimes="{kt}" calcMode="spline" keySplines="{ks}" dur="{D}s" repeatCount="indefinite"/>'
                f'<path d="M-3,-34 L3,-34 L3,-60 L0,-64 L-3,-60 Z" fill="#0B0B0B" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/></g>')
    def vis(vals):  # opacidade discreta
        return f'<animate attributeName="opacity" values="{vals}" keyTimes="0;.29;.77;.9;1" calcMode="discrete" dur="{D}s" repeatCount="indefinite"/>'
    cubeR = lambda cx, cy, extra="": (f'<g transform="translate({f(cx)},{f(cy)})">{extra}<rect x="{-cube/2}" y="{-cube/2}" width="{cube}" height="{cube}" rx="3" fill="{ACC}" stroke="{ACCL}" stroke-width="1.5"/>'
                                      f'<path d="M{-cube/2+5},{-cube/2+5} L{cube/2-5},{-cube/2+5}" stroke="#C9B3F5" stroke-width="1.2" opacity=".6"/></g>')
    pick_cube = f'<g opacity="1">{vis("1;0;0;1;1")}{cubeR(*pick)}</g>'
    place_cube = f'<g opacity="0">{vis("0;0;1;0;0")}{cubeR(*place)}</g>'
    carried = f'<g opacity="0">{vis("0;1;0;0;0")}{cubeR(0, -LT)}</g>'
    # caixa de percepção em volta do cubo a pegar
    bb = f'''<g opacity="0"><animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;.04;.24;.29;1" dur="{D}s" repeatCount="indefinite"/>
<g transform="translate({pick[0]},{pick[1]})" fill="none" stroke="{ACCL}" stroke-width="1.5">
<path d="M-20,-12 V-20 H-12 M12,-20 H20 V-12 M20,12 V20 H12 M-12,20 H-20 V12"/></g>
<text x="{pick[0]+26}" y="{pick[1]+4}" {MONO} font-size="10.5" fill="{ACCL}">cube 0.97</text></g>'''
    tgt = f'''<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;.33;.38;.7;.75;1" dur="{D}s" repeatCount="indefinite"/>
<ellipse cx="{place[0]}" cy="{table+1}" rx="22" ry="5" fill="none" stroke="{ACCL}" stroke-width="1.5" stroke-dasharray="4 3"/>
<text x="{place[0]-20}" y="{table+22}" {MONO} font-size="10.5" fill="{ACCL}">goal</text></g>'''
    # trajetória planejada
    path = (f'<path d="M{pick[0]},{pick[1]-6} L{pick[0]},{pick[1]-up} Q{(pick[0]+place[0])/2},{place[1]-up-70} {place[0]},{place[1]-up} L{place[0]},{place[1]-6}" '
            f'fill="none" stroke="{ACCL}" stroke-width="1.3" stroke-dasharray="3 6" opacity=".55">'
            f'<animate attributeName="stroke-dashoffset" from="0" to="-18" dur="1s" repeatCount="indefinite"/></path>')
    yaw = ";".join(("1,1" if p in ("home","apick","pick") else "-1,1") for _, p, _ in seq)
    arm_open = f'<g transform="translate({bx},0)"><g><animateTransform attributeName="transform" type="scale" values="{yaw}" keyTimes="{kt}" calcMode="spline" keySplines="{ks}" dur="{D}s" repeatCount="indefinite"/><g transform="translate({-bx},0)">'
    arm = arm_open + f'''<g transform="translate({bx},{sy})">
 <g>{anim(0)}
  <path d="M-13,0 L-10,{-L1} L10,{-L1} L13,0 Z" fill="#0B0B0B" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>
  <line x1="0" y1="-18" x2="0" y2="{-L1+18}" stroke="{MUTED}" stroke-width="1.3"/>
  <g transform="translate(0,{-L1})">
   <g>{anim(1)}
    <path d="M-10,0 L-7,{-L2} L7,{-L2} L10,0 Z" fill="#0B0B0B" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>
    <g transform="translate(0,{-L2})">
     <g>{anim(2)}
      {carried}
      <rect x="-7" y="-26" width="14" height="26" rx="4" fill="#0B0B0B" stroke="{INK}" stroke-width="2"/>
      <rect x="-20" y="-36" width="40" height="10" rx="3" fill="#0B0B0B" stroke="{INK}" stroke-width="2"/>
      <circle cy="-31" r="2" fill="{ACCL}"/>
      {finger(-1)}{finger(1)}
     </g>
     <circle r="8" fill="#000" stroke="{ACCL}" stroke-width="2"/>
    </g>
   </g>
   <circle r="10" fill="#000" stroke="{ACCL}" stroke-width="2"/>
  </g>
 </g>
 <circle r="13" fill="#000" stroke="{ACCL}" stroke-width="2"/><circle r="3" fill="{ACCL}"/>
</g></g></g></g>'''
    base = f'''<path d="M{bx-38},{table} L{bx-30},{sy+34} L{bx+30},{sy+34} L{bx+38},{table} Z" fill="#0B0B0B" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>
<rect x="{bx-24}" y="{sy+8}" width="48" height="30" rx="6" fill="#0B0B0B" stroke="{INK}" stroke-width="2"/>
<g><ellipse cx="{bx}" cy="{sy+46}" rx="30" ry="5" fill="none" stroke="{MUTED}" stroke-width="1.3"/>
<circle cx="{bx}" cy="{sy+51}" r="2.4" fill="{ACCL}"><animate attributeName="cx" values="{bx};{bx+24};{bx-24};{bx}" keyTimes="0;.3;.7;1" dur="{D}s" repeatCount="indefinite"/></circle></g>'''
    inner = f'''
{label(28, 44, "RebotArm RS601", "6-DoF · visão · pick &amp; place")}
{live(470, 40, "planning")}
<line x1="0" y1="{table}" x2="{W}" y2="{table}" stroke="#3A3A3A" stroke-width="2"/>
<line x1="0" y1="{table+10}" x2="{W}" y2="{table+10}" stroke="{LINE}"/>
{path}{tgt}{bb}{pick_cube}{place_cube}
{base}
{arm}'''
    return frame(W, H, inner, "Animação do braço robótico RebotArm RS601 fazendo pick and place")

# ------------------------------------------------------------------ camadas
def layers():
    W, H = 1220, 200
    cols = [(40, "Hardware", ["sensores · atuadores", "Go2 · RS601"], False),
            (430, "Camada de inteligência", ["percepção · decisão", "controle · segurança"], True),
            (820, "Software", ["ROS2 · aplicações", "interfaces · dados"], False)]
    out = ""
    for x, t, lines, hi in cols:
        stroke = ACCL if hi else "#3A3A3A"; fill = "rgba(102,51,153,.16)" if hi else "rgba(255,255,255,.04)"
        out += f'<rect x="{x}" y="40" width="360" height="120" rx="20" fill="{fill}" stroke="{stroke}" stroke-width="{1.6 if hi else 1}"/>'
        out += f'<text x="{x+28}" y="86" {FONT} font-size="24" font-weight="600" letter-spacing="-.02em" fill="{INK}">{t}</text>'
        for i, l in enumerate(lines):
            out += f'<text x="{x+28}" y="{116+i*22}" {MONO} font-size="15" fill="{ACCL if hi else MUTED}">{l}</text>'
    for x0, x1 in ((400, 430), (790, 820)):
        out += f'<line x1="{x0}" y1="100" x2="{x1}" y2="100" stroke="{ACCL}" stroke-width="1.5"/>'
    # pulsos atravessando as camadas, nos dois sentidos
    for i, (y, d, rev) in enumerate([(70, 3.2, False), (100, 3.2, True), (130, 3.2, False)]):
        xs = "40;1180" if not rev else "1180;40"
        out += (f'<circle cy="{y}" r="3" fill="{ACCL}"><animate attributeName="cx" values="{xs}" dur="{d}s" begin="{i*1.05:.2f}s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.08;.92;1" dur="{d}s" begin="{i*1.05:.2f}s" repeatCount="indefinite"/></circle>')
    return frame(W, H, out, "Diagrama: hardware, camada de inteligência e software")

# go2/rs601 agora são GIFs 3D gerados por scripts/gen_gifs.py
for name, fn in (("layers.svg", layers),):
    with open(os.path.join(OUT, name), "w") as fh: fh.write(fn())
print("ok")
