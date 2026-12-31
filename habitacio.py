"""Dibuixa la meva habitació en píxels amb dades reals i la desa com a SVG.

  python habitacio.py                 dades en viu (GitHub + Open-Meteo)
  python habitacio.py --dades x.json  dades d'un fitxer, per provar
"""
import argparse, json, math, os, random, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont

USUARI = "Rafan93"
LAT, LON = 41.45, 2.247          # Badalona
W, H = 320, 156
TERRA = 120
FONT = ImageFont.load_default_imagefont()
AVORRITS = ("merge ", "add files via upload", "initial commit", "update readme")
COLOR = {"HTML": "#d9663c", "JavaScript": "#e3c04a", "Python": "#4a7fb5", "Java": "#a8553a",
         "CSS": "#6a5aa8", "TypeScript": "#3f74b8", None: "#8b8f98"}


# ---------- dades ----------
def baixa(url):
    cap = {"User-Agent": USUARI}
    if "api.github.com" in url and os.getenv("GITHUB_TOKEN"):
        cap["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=cap), timeout=20) as r:
        return json.load(r)


def dades_en_viu():
    gh = "https://api.github.com"
    repos = [r for r in baixa(f"{gh}/users/{USUARI}/repos?per_page=100&sort=pushed")
             if not r["fork"] and r["name"] != USUARI]
    commits = []
    for r in repos[:8]:
        try:
            llista = baixa(f"{gh}/repos/{USUARI}/{r['name']}/commits?author={USUARI}&per_page=10")
        except urllib.error.HTTPError:      # repositori buit
            continue
        commits += [[c["commit"]["author"]["date"], r["name"], c["commit"]["message"].split("\n")[0]]
                    for c in llista]
    t = baixa(f"https://api.open-meteo.com/v1/forecast?latitude={LAT}&longitude={LON}"
              "&current=temperature_2m,weather_code&daily=sunrise,sunset"
              "&timezone=Europe%2FMadrid&forecast_days=1")
    return {"projectes": [[r["name"], r["language"]] for r in repos], "commits": commits,
            "ara": datetime.now(ZoneInfo("Europe/Madrid")).strftime("%Y-%m-%dT%H:%M"),
            "graus": t["current"]["temperature_2m"], "codi": t["current"]["weather_code"],
            "surt": t["daily"]["sunrise"][0], "pon": t["daily"]["sunset"][0]}


# ---------- píxels -> SVG ----------
def hexa(p):
    return "#%02x%02x%02x" % p[:3]


def camins(im):
    """Ajunta els píxels del mateix color en tires i en fa un camí per color."""
    px, tires = im.convert("RGBA").load(), {}
    for y in range(im.height):
        x = 0
        while x < im.width:
            c, x0 = px[x, y], x
            while x < im.width and px[x, y] == c:
                x += 1
            if c[3]:
                tires.setdefault(hexa(c), []).append(f"M{x0} {y}h{x-x0}v1h-{x-x0}z")
    return "".join(f'<path fill="{c}" d="{"".join(t)}"/>' for c, t in tires.items())


def capa(w=W, h=H):
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    return im, d


def barreja(a, b, t):
    a, b = (tuple(int(c[i:i+2], 16) for i in (1, 3, 5)) for c in (a, b))
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))


# ---------- escena ----------
def moment(d):
    m = lambda s: int(s[11:13]) * 60 + int(s[14:16])
    ara, surt, pon = m(d["ara"]), m(d["surt"]), m(d["pon"])
    if min(abs(ara - surt), abs(ara - pon)) <= 40:
        return "capvespre"
    return "dia" if surt < ara < pon else "nit"


def temps(c):
    if c <= 1: return "clar"
    if c == 2: return "mig"
    if c in (3, 45, 48): return "tapat"
    if 71 <= c <= 77 or c in (85, 86): return "neu"
    return "pluja"


CEL = {"dia": ["#6fb1dc", "#86c0e2", "#a1cfe6", "#c3dfe8"],
       "capvespre": ["#4d5b8c", "#96698f", "#d98474", "#f0b379"],
       "nit": ["#121a33", "#17213d", "#1e2a49", "#273656"]}
MAR = {"dia": "#2f7396", "capvespre": "#5a5078", "nit": "#14233c"}
FX, FY, FW, FH = 12, 14, 100, 62          # vidre de la finestra


def finestra(mom, tmp, mati):
    im, d = capa(FW, FH)
    gris = {"dia": "#a3adb5", "capvespre": "#7d7587", "nit": "#1f2532"}[mom]
    nuvolat = tmp in ("tapat", "pluja", "neu")
    cel = [barreja(c, gris, .75) if nuvolat else c for c in CEL[mom]]
    mar = barreja(MAR[mom], gris, .35) if nuvolat else MAR[mom]
    hor = 38
    for i, c in enumerate(cel):
        d.rectangle([0, i * 10, FW, hor], fill=c)
        if i:                                 # trama entre franges
            for x in range(0, FW, 2):
                d.point((x, i * 10 - 1), fill=c)
    r = random.Random(7)
    if not nuvolat:
        if mom == "nit":
            for _ in range(26):
                d.point((r.randrange(FW), r.randrange(30)), fill=r.choice(["#dfe6f2", "#8492b0"]))
            d.ellipse([74, 6, 84, 16], fill="#ece7d3")
            d.ellipse([71, 4, 80, 13], fill=cel[0])
        elif mom == "dia":
            d.ellipse([72, 5, 83, 16], fill="#fbeeb4")
        elif mati:                            # a Badalona el sol surt del mar, però no s'hi pon
            d.ellipse([66, 27, 82, 43], fill="#fbd592")
    d.rectangle([0, hor, FW, FH], fill=mar)
    clar, fosc = barreja(mar, "#ffffff", .22), barreja(mar, "#000000", .18)
    for y in range(hor + 2, FH - 8, 3):
        for _ in range(5):
            x = r.randrange(FW); d.line([x, y, x + r.randrange(2, 7), y], fill=r.choice([clar, fosc]))
    # Pont del Petroli: tauler llarg i pilars en creu, cap a l'horitzó
    p = {"dia": "#5b5a58", "capvespre": "#3a3143", "nit": "#0c1322"}[mom]
    pl = barreja(p, "#ffffff", .25)
    d.polygon([(0, 38), (70, 36), (70, 37), (0, 41)], fill=p)
    d.line([0, 37, 70, 35], fill=pl)
    x, pas = 3, 13.0
    while x < 68:
        baix = round(54 - x * .2)
        d.line([x, 39, x, baix], fill=p)
        if pas > 8: d.line([x + 1, 39, x + 1, baix], fill=p)
        d.line([x, 34, x, 37], fill=pl)
        if mom != "dia": d.point((x, 33), fill="#ffd98a")
        x += round(pas); pas *= .86
    d.rectangle([66, 33, 72, 36], fill=p); d.line([68, 37, 68, 41], fill=p); d.line([71, 37, 71, 41], fill=p)
    s = {"dia": "#d9c28f", "capvespre": "#8f6f6b", "nit": "#2c3245"}[mom]
    d.polygon([(0, 55), (40, 57), (FW, 60), (FW, FH), (0, FH)], fill=s)
    d.line([0, 54, 40, 56], fill=clar); d.line([40, 56, FW, 59], fill=clar)
    return im


def nuvol(mom, tmp):
    im, d = capa(30, 10)
    c = {"dia": "#f3f6f7", "capvespre": "#e9b7a2", "nit": "#38445f"}[mom]
    if tmp in ("tapat", "pluja", "neu"): c = barreja(c, "#6d757e", .5)
    d.rectangle([3, 5, 27, 8], fill=c); d.rectangle([0, 7, 29, 8], fill=c)
    d.rectangle([7, 2, 15, 6], fill=c); d.rectangle([14, 3, 22, 6], fill=c)
    d.line([2, 9, 27, 9], fill=barreja(c, "#40506a", .25))
    return im


def habitacio(dades, mom):
    im, d = capa()
    nit = mom == "nit"
    f = lambda c: barreja(c, "#141a30", .48) if nit else (barreja(c, "#7a4a4a", .14) if mom == "capvespre" else c)
    paret, fusta = f("#b9c0b4"), f("#a8744a")
    d.rectangle([0, 0, W, TERRA], fill=paret)
    d.rectangle([0, TERRA - 5, W, TERRA - 1], fill=f("#e4e2d6"))
    d.line([0, TERRA - 1, W, TERRA - 1], fill=f("#8d9288"))
    d.rectangle([0, TERRA, W, H], fill=f("#8d6242"))
    r = random.Random(3)
    for i, y in enumerate(range(TERRA, H, 9)):   # parquet
        d.line([0, y, W, y], fill=f("#744e34"))
        for x in range(r.randrange(40), W, 62):
            d.line([x, y, x, y + 8], fill=f("#744e34"))
        for _ in range(7):
            x = r.randrange(W); d.line([x, y + 4, x + r.randrange(5, 16), y + 4], fill=f("#9a6e4c"))
    # finestra: marc i ampit (el vidre queda foradat)
    d.rectangle([FX - 4, FY - 4, FX + FW + 3, FY + FH + 3], fill=f("#efeee6"))
    d.rectangle([FX - 1, FY - 1, FX + FW, FY + FH], fill=f("#9b9f98"))
    d.rectangle([FX - 7, FY + FH + 3, FX + FW + 6, FY + FH + 6], fill=f("#f7f6ee"))
    d.line([FX - 7, FY + FH + 7, FX + FW + 6, FY + FH + 7], fill=f("#8d9288"))
    d.rectangle([FX, FY, FX + FW - 1, FY + FH - 1], fill=(0, 0, 0, 0))
    d.rectangle([FX + FW // 2 - 1, FY, FX + FW // 2 + 1, FY + FH], fill=f("#efeee6"))
    # taula de DJ sota la finestra
    d.rectangle([14, 104, 110, 107], fill=fusta); d.line([14, 108, 110, 108], fill=f("#744e34"))
    for x in (18, 103): d.rectangle([x, 109, x + 3, TERRA + 8], fill=f("#83583a"))
    d.rectangle([20, 94, 104, 103], fill=f("#2a2c31")); d.rectangle([20, 94, 104, 95], fill=f("#45484f"))
    for x in (26, 78):
        d.ellipse([x, 88, x + 20, 98], fill=f("#17181b")); d.ellipse([x + 7, 91, x + 13, 95], fill=f("#c8483b"))
    for i, x in enumerate(range(52, 73, 5)):     # faders i botons
        d.line([x, 97, x, 102], fill=f("#6c7078")); d.rectangle([x - 1, 98 + i * 7 % 4, x + 1, 99 + i * 7 % 4], fill=f("#e8e6dc"))
    # prestatge: un llibre per projecte, del color del llenguatge
    d.rectangle([126, 29, 262, 31], fill=fusta); d.line([126, 32, 262, 32], fill=f("#744e34"))
    for x in (134, 252): d.rectangle([x, 33, x + 1, 36], fill=f("#744e34"))
    x = 131
    for nom, ll in dades["projectes"][:14]:
        k = sum(map(ord, nom)); w, h = 6 + k % 3, 15 + k % 6
        if x + w > 195: break
        c = f(COLOR.get(ll, COLOR[None]))
        d.rectangle([x, 28 - h, x + w - 1, 28], fill=c)
        d.line([x + w - 1, 28 - h, x + w - 1, 28], fill=barreja(c, "#000000", .28))
        for yy in (31 - h, 25): d.line([x, yy, x + w - 2, yy], fill=barreja(c, "#ffffff", .5))
        x += w + (1 if k % 4 else 0)
    # copa de bàsquet i planta
    d.rectangle([232, 14, 240, 20], fill=f("#d9b04a")); d.line([230, 15, 230, 18], fill=f("#d9b04a")); d.line([242, 15, 242, 18], fill=f("#d9b04a"))
    d.line([230, 15, 242, 15], fill=f("#edcf7c")); d.rectangle([235, 21, 237, 24], fill=f("#b18a35")); d.rectangle([232, 25, 240, 28], fill=f("#3b3d42"))
    d.rectangle([248, 22, 256, 28], fill=f("#c46a48"))
    for a, b in ((-5, 13), (-2, 10), (1, 9), (4, 11), (7, 14)):
        d.line([252, 21, 252 + a, b], fill=f("#4f7d4d")); d.point((252 + a + 1, b), fill=f("#6b9a62"))
    # escriptori i pantalla
    d.rectangle([118, 108, 268, 111], fill=fusta); d.line([118, 112, 268, 112], fill=f("#744e34"))
    for x in (122, 261): d.rectangle([x, 113, x + 3, TERRA + 12], fill=f("#83583a"))
    d.rectangle([186, 101, 200, 107], fill=f("#3b3d42")); d.rectangle([176, 106, 210, 107], fill=f("#4a4d53"))
    d.rectangle([122, 39, 264, 101], fill="#24262b"); d.line([122, 39, 264, 39], fill="#474a52")
    d.rectangle([125, 42, 261, 98], fill="#10151c")
    # termòmetre: graus reals de Badalona
    g = f"{round(dades['graus'])}°"
    d.rectangle([199, 15, 225, 28], fill=f("#e8e6dc")); d.rectangle([201, 17, 223, 26], fill="#1d2a24")
    d.text((213 - d.textlength(g, font=FONT) // 2, 16), g, font=FONT, fill="#a9e2b5")
    # cistella
    d.rectangle([272, 34, 314, 62], fill=f("#f4f3ec")); d.rectangle([272, 34, 314, 62], outline=f("#5f646b"))
    d.rectangle([285, 45, 301, 57], outline=f("#c8483b"))
    # catifa
    d.polygon([(128, 137), (256, 137), (266, 151), (118, 151)], fill=f("#39536b"))
    d.line([126, 140, 258, 140], fill=f("#d8d2bd")); d.line([121, 148, 263, 148], fill=f("#d8d2bd"))
    return im, f


def xarxa(f, inflada):
    im, d = capa(24, 18)
    b, c = f("#dcdcd4"), 2 if inflada else 0
    for i in range(5):
        x = 3 + i * 4
        d.line([x, 2, 6 + i * 2.6 + (i - 2) * c * .6, 14 + c], fill=b)
        d.line([x + 1, 2, 6 + (4 - i) * 2.6, 14], fill=barreja(b, "#777777", .3))
    d.rectangle([0, 0, 22, 1], fill=f("#d9572b"))
    return im


def pilota(f):
    im, d = capa(13, 13)
    d.ellipse([0, 0, 12, 12], fill=f("#d97b35")); n = f("#5a2f17")
    d.line([6, 0, 6, 12], fill=n); d.line([0, 6, 12, 6], fill=n)
    d.arc([-7, 0, 3, 12], -70, 70, fill=n); d.arc([9, 0, 19, 12], 110, 250, fill=n)
    d.point([(3, 2), (4, 2), (3, 3)], fill=f("#f0a868"))
    rodona = Image.new("1", im.size)
    ImageDraw.Draw(rodona).ellipse([0, 0, 12, 12], fill=1)
    im.paste((0, 0, 0, 0), mask=Image.eval(rodona.convert("L"), lambda v: 255 - v))
    return im


def tir():
    """Trajectòria: entra per la dreta, encistella, bota i se'n va rodant."""
    p, cx = [], 287
    for i in range(15):
        t = i / 14; p.append((322 + (cx - 322) * t, 92 * (1 - t) + 42 * t - 4 * 46 * t * (1 - t)))
    y = 42; v = 1.0
    while y < 124: p.append((cx, y)); y += v * 2.2; v += .75
    x = cx
    for alt, n in ((38, 12), (17, 8), (6, 5)):
        for i in range(n):
            t = i / n; x += .7; p.append((x, 124 - 4 * alt * t * (1 - t)))
    while x < 324: x += 1.1; p.append((x, 124))
    return p


def pantalla(commits):
    """Línies del monitor. Si un missatge no hi cap, salta de línia."""
    nets, vist = [], set()
    for data, repo, msg in sorted(commits, reverse=True):
        if msg.lower().startswith(AVORRITS) or (repo, msg) in vist: continue
        vist.add((repo, msg)); nets.append((data, repo, msg))
    lin = []
    for data, repo, msg in nets[:8]:
        lin.append((f"{data[8:10]}/{data[5:7]} {repo}"[:22], "#7fc48f"))
        act = ""
        for p in msg.split():
            if act and len(act) + len(p) + 1 > 21: lin.append((act, "#dfe5ea")); act = p
            else: act = (act + " " + p).strip()
        lin.append((act[:21], "#dfe5ea")); lin.append(("", "#000000"))
    return lin or [("encara no hi ha res", "#dfe5ea"), ("", "#000000")]


def svg(dades):
    mom, tmp = moment(dades), temps(dades["codi"])
    fons, f = habitacio(dades, mom)
    css, cos = [], []
    cos.append(f'<g transform="translate({FX} {FY})">{camins(finestra(mom, tmp, dades["ara"][11:13] < "12"))}')
    n = camins(nuvol(mom, tmp))
    quants = {"clar": [], "mig": [(6, 70), (17, 95)]}.get(tmp, [(2, 60), (9, 80), (4, 100), (15, 72)])
    for i, (y, s) in enumerate(quants):
        cos.append(f'<g class="nuv" style="animation-duration:{s}s;animation-delay:-{i*23+9}s"><g transform="translate(0 {y})">{n}</g></g>')
    css.append(f".nuv{{animation:nuv 60s steps({FW+30}) infinite}}@keyframes nuv{{from{{transform:translateX(-30px)}}to{{transform:translateX({FW}px)}}}}")
    if tmp in ("pluja", "neu"):
        r, neu = random.Random(5), tmp == "neu"
        t = "".join(f"M{r.randrange(FW)} {r.randrange(FH)}h1v{1 if neu else 4}h-1z" for _ in range(45))
        c = "#ffffff" if neu else "#c9dbe6"
        cos.append(f'<g class="plu"><path fill="{c}" d="{t}"/><path transform="translate(0 -{FH})" fill="{c}" d="{t}"/></g>')
        css.append(f".plu{{animation:plu {6 if neu else .7}s steps({FH if neu else 14}) infinite}}@keyframes plu{{to{{transform:translateY({FH}px)}}}}")
    cos.append("</g>")
    # tapa el que surt del vidre
    cos[0] = '<g clip-path="url(#v)">' + cos[0]; cos.append("</g>")
    cos.append(camins(fons))
    # plats girant
    for x in (26, 78):
        for k in range(4):
            a = k * math.pi / 2 + .4
            px, py = round(x + 10 + 7.5 * math.cos(a)), round(93 + 3.4 * math.sin(a))
            cos.append(f'<rect class="pl" style="animation-delay:{k*.3-1.2:.1f}s" x="{px}" y="{py}" width="2" height="1" fill="{f("#b9bcc4")}"/>')
    css.append(".pl{opacity:0;animation:pl 1.2s step-end infinite}@keyframes pl{0%{opacity:1}25%{opacity:0}}")
    # monitor
    lin = pantalla(dades["commits"]); alt = len(lin) * 11
    im, d = capa(134, alt)
    for i, (t, c) in enumerate(lin): d.text((0, i * 11), t, font=FONT, fill=c)
    t = camins(im)
    cos.append(f'<g clip-path="url(#m)"><g transform="translate(128 43)"><g class="log">{t}<g transform="translate(0 {alt})">{t}</g></g></g></g>')
    css.append(f".log{{animation:log {len(lin)*1.5:.0f}s steps({alt}) infinite}}@keyframes log{{to{{transform:translateY(-{alt}px)}}}}")
    # tir a cistella
    p = tir(); dur, fps = 11, 24; tot = dur * fps
    k = "".join(f"{i/tot*100:.2f}%{{transform:translate({round(x)}px,{round(y)}px)}}" for i, (x, y) in enumerate(p))
    css.append(f".pil{{animation:pil {dur}s step-end infinite}}@keyframes pil{{{k}{len(p)/tot*100:.2f}%,to{{transform:translate(330px,124px)}}}}")
    a, b = 17 / tot * 100, 25 / tot * 100
    css.append(f".xa{{animation:xa {dur}s step-end infinite}}.xb{{opacity:0;animation:xb {dur}s step-end infinite}}"
               f"@keyframes xa{{0%{{opacity:1}}{a:.2f}%{{opacity:0}}{b:.2f}%{{opacity:1}}}}@keyframes xb{{0%{{opacity:0}}{a:.2f}%{{opacity:1}}{b:.2f}%{{opacity:0}}}}")
    cos.append(f'<g class="pil" transform="translate(330 124)">{camins(pilota(f))}</g>')
    cos.append(f'<g transform="translate(282 58)"><g class="xa">{camins(xarxa(f, 0))}</g><g class="xb">{camins(xarxa(f, 1))}</g></g>')
    css.append("@media(prefers-reduced-motion:reduce){*{animation:none!important}}")
    desc = f"La meva habitació a Badalona, {round(dades['graus'])} graus"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W*3}" height="{H*3}" shape-rendering="crispEdges" role="img" aria-label="{desc}">'
            f'<style>{"".join(css)}</style><clipPath id="v"><path d="M{FX} {FY}h{FW}v{FH}h-{FW}z"/></clipPath>'
            f'<clipPath id="m"><path d="M125 42h137v57h-137z"/></clipPath>{"".join(cos)}</svg>')


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--dades"); a.add_argument("--surt", default="habitacio.svg"); a = a.parse_args()
    if a.dades:
        with open(a.dades, encoding="utf-8") as fitxer: dades = json.load(fitxer)
    else:
        dades = dades_en_viu()
    with open(a.surt, "w", encoding="utf-8") as fitxer: fitxer.write(svg(dades))
