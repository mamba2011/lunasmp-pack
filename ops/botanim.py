# Анимированная аватарка и баннер бота (как у GTA5RP).
# Без аргументов: делает GIF и шлёт предпросмотр в logs-bota. С "apply": ставит их боту.
import base64, io, json, math, os, random, re, subprocess, sys, urllib.request, uuid
PREVIEW = "1577076307009863782"; API = "https://discord.com/api/v10"
BASE = os.path.expanduser("~/apps/lunasmp-bot")
try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--user", "--break-system-packages", "pillow"])
    import site; sys.path.append(site.getusersitepackages())
    from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
def token():
    for k in ("DISCORD_TOKEN", "BOT_TOKEN", "TOKEN"):
        if os.environ.get(k): return os.environ[k]
    pat = re.compile(r"^[\w-]{20,}\.[\w-]{5,}\.[\w-]{20,}$")
    for fn in (".env", "config.json"):
        p = os.path.join(BASE, fn)
        if os.path.exists(p):
            for m in re.finditer(r"([A-Za-z0-9_\-\.]{50,})", open(p, encoding="utf-8").read()):
                if pat.match(m.group(1)): return m.group(1)
    sys.exit("token not found")
UA = "VertexBot (anim, 1.0)"
def req(method, path, body=None):
    H = {"Authorization": "Bot " + TOK, "User-Agent": UA, "Content-Type": "application/json"}
    r = urllib.request.Request(API + path, method=method, headers=H,
                               data=json.dumps(body).encode() if body is not None else None)
    with urllib.request.urlopen(r) as resp:
        t = resp.read(); return json.loads(t) if t else None
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA})) as r: return r.read()

N, DUR = 36, 60  # кадров, мс на кадр (~2.2 c цикл)

def accent(img):
    s = img.convert("RGB").resize((48, 48)); best, bs = (120, 90, 255), 0
    for c in s.getdata():
        mx, mn = max(c), min(c); sat = (mx - mn) * mx
        if sat > bs: bs, best = sat, c
    return best

def shine(size, t, mask):
    w, h = size; band = Image.new("L", (w * 3, h * 3), 0); d = ImageDraw.Draw(band)
    cx = int(-w * 0.6 + t * w * 2.2) + w
    for i in range(-40, 41):
        a = int(150 * math.exp(-(i / 18) ** 2)); d.line([(cx + i, 0), (cx + i, h * 3)], fill=a)
    band = band.rotate(28, resample=Image.BICUBIC).crop((w, h, 2 * w, 2 * h))
    return ImageChops.multiply(band, mask)

def avatar_frames(src):
    S = 320; av = src.convert("RGBA").resize((S, S), Image.LANCZOS)
    circ = Image.new("L", (S, S), 0); ImageDraw.Draw(circ).ellipse((0, 0, S - 1, S - 1), fill=255)
    mask = ImageChops.multiply(av.split()[3], circ); col = accent(av); frames = []
    for f in range(N):
        t = f / N; fr = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        g = Image.new("RGBA", (S, S), col + (0,)); gm = Image.new("L", (S, S), 0)
        k = 0.5 + 0.5 * math.sin(2 * math.pi * t)
        ImageDraw.Draw(gm).ellipse((4, 4, S - 5, S - 5), outline=int(120 + 135 * k), width=10)
        g.putalpha(gm.filter(ImageFilter.GaussianBlur(6)))
        inner = av.copy(); inner.putalpha(mask)
        sc = 1 + 0.025 * k; isz = int(S * 0.9 * sc); off = (S - isz) // 2
        inner = inner.resize((isz, isz), Image.LANCZOS)
        fr.alpha_composite(g); fr.alpha_composite(inner, (off, off))
        sh = shine((isz, isz), (t * 1.6) % 1.6 if t < 0.6 else 2, inner.split()[3])
        wl = Image.new("RGBA", (isz, isz), (255, 255, 255, 0)); wl.putalpha(sh)
        fr.alpha_composite(wl, (off, off)); frames.append(fr)
    return frames

def font(sz):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(p): return ImageFont.truetype(p, sz)
    try: return ImageFont.load_default(sz)
    except TypeError: return ImageFont.load_default()

def banner_frames(src, old_banner=None):
    W, H = 680, 240; random.seed(7); col = accent(src)
    if old_banner:
        bg = old_banner.convert("RGB").resize((W, H), Image.LANCZOS)
    else:
        bg = Image.new("RGB", (W, H)); px = bg.load()
        for y in range(H):
            for x in range(W):
                u = x / W; v = y / H
                px[x, y] = (int(8 + 30 * u * (1 - v)), int(10 + 8 * v), int(30 + 50 * u + 20 * v))
        neb = Image.new("RGB", (W, H), (0, 0, 0)); nd = ImageDraw.Draw(neb)
        nd.ellipse((380, -60, 760, 260), fill=tuple(int(c * 0.55) for c in col))
        nd.ellipse((-80, 120, 260, 360), fill=(40, 20, 90))
        bg = ImageChops.add(bg, neb.filter(ImageFilter.GaussianBlur(70)))
    stars = [(random.uniform(0, W), random.uniform(0, H), random.uniform(0.6, 2.2), random.uniform(0, 1)) for _ in range(90)]
    logo = src.convert("RGBA").resize((150, 150), Image.LANCZOS)
    cm = Image.new("L", (150, 150), 0); ImageDraw.Draw(cm).ellipse((0, 0, 149, 149), fill=255)
    logo.putalpha(ImageChops.multiply(logo.split()[3], cm))
    f1, f2 = font(46), font(20); frames = []
    for f in range(N):
        t = f / N; fr = bg.copy().convert("RGBA"); d = ImageDraw.Draw(fr)
        for (x, y, r, ph) in stars:
            xx = (x - t * 40 * r) % W; a = int(110 + 145 * (0.5 + 0.5 * math.sin(2 * math.pi * (t + ph))))
            d.ellipse((xx - r, y - r, xx + r, y + r), fill=(255, 255, 255, a))
        if t < 0.45:  # падающая звезда
            p = t / 0.45; sx, sy = 120 + p * 380, 20 + p * 90
            for i in range(26):
                q = i / 26; d.line([(sx - 9 * i, sy - 2.6 * i), (sx - 9 * (i + 1), sy - 2.6 * (i + 1))],
                                   fill=(255, 255, 255, int(230 * (1 - q) * (1 - p * 0.5))), width=2)
        if not old_banner:
            d.text((44, 74), "VERTEX SMP™", font=f1, fill=(255, 255, 255, 255))
            d.text((46, 134), "vertex-smp.ru  ·  Java 1.21.11", font=f2, fill=(200, 200, 255, 230))
        k = 0.5 + 0.5 * math.sin(2 * math.pi * t)
        gl = Image.new("RGBA", (200, 200), col + (0,)); gm = Image.new("L", (200, 200), 0)
        ImageDraw.Draw(gm).ellipse((20, 20, 179, 179), fill=int(60 + 90 * k))
        gl.putalpha(gm.filter(ImageFilter.GaussianBlur(18)))
        fr.alpha_composite(gl, (480, 20)); fr.alpha_composite(logo, (505, 45))
        sh = shine((150, 150), (t * 1.6) % 1.6 if t < 0.6 else 2, logo.split()[3])
        wl = Image.new("RGBA", (150, 150), (255, 255, 255, 0)); wl.putalpha(sh); fr.alpha_composite(wl, (505, 45))
        frames.append(fr.convert("RGB"))
    return frames

def to_gif(frames, matte=(49, 51, 56)):
    out = []
    for fr in frames:
        if fr.mode == "RGBA":
            b = Image.new("RGB", fr.size, matte); b.paste(fr, mask=fr.split()[3]); fr = b
        out.append(fr)
    pal = out[len(out) // 2].quantize(colors=255, method=Image.MEDIANCUT)
    q = [o.quantize(palette=pal, dither=Image.FLOYDSTEINBERG) for o in out]
    bio = io.BytesIO(); q[0].save(bio, "GIF", save_all=True, append_images=q[1:], duration=DUR, loop=0, disposal=1)
    return bio.getvalue()

def avatar_gif(frames):
    # прозрачный фон за кругом: альфа-маска на общей палитре
    S = frames[0].size[0]; rgb = [Image.new("RGB", (S, S), (49, 51, 56)) for _ in frames]
    for r, fr in zip(rgb, frames): r.paste(fr, mask=fr.split()[3])
    pal = rgb[len(rgb) // 2].quantize(colors=254, method=Image.MEDIANCUT); q = []
    for r, fr in zip(rgb, frames):
        p = r.quantize(palette=pal, dither=Image.FLOYDSTEINBERG)
        m = fr.split()[3].point(lambda a: 255 if a <= 90 else 0)
        p.paste(255, mask=m); q.append(p)
    bio = io.BytesIO()
    q[0].save(bio, "GIF", save_all=True, append_images=q[1:], duration=DUR, loop=0, transparency=255, disposal=2)
    return bio.getvalue()

def post_files(ch, text, files):
    H = {"Authorization": "Bot " + TOK, "User-Agent": UA}; b = uuid.uuid4().hex
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"payload_json\"\r\nContent-Type: application/json\r\n\r\n"
            + json.dumps({"content": text}) + "\r\n").encode()
    for i, (fn, data) in enumerate(files):
        body += (f"--{b}\r\nContent-Disposition: form-data; name=\"files[{i}]\"; filename=\"{fn}\"\r\n"
                 "Content-Type: image/gif\r\n\r\n").encode() + data + b"\r\n"
    body += f"--{b}--\r\n".encode()
    r = urllib.request.Request(API + f"/channels/{ch}/messages", method="POST", data=body,
                               headers=dict(H, **{"Content-Type": "multipart/form-data; boundary=" + b}))
    urllib.request.urlopen(r).read()

def main(src=None, old_banner=None):
    av = avatar_gif(avatar_frames(src)); bn = to_gif(banner_frames(src, old_banner))
    return av, bn

if __name__ == "__main__":
    if "--local" in sys.argv:  # тест без Discord
        src = Image.open(sys.argv[2]); av, bn = main(src)
        open("avatar.gif", "wb").write(av); open("banner.gif", "wb").write(bn)
        print(len(av) // 1024, "KB /", len(bn) // 1024, "KB"); sys.exit()
    TOK = token(); me = req("GET", "/users/@me")
    if not me.get("avatar"): sys.exit("У бота нет аватарки — сначала поставь обычную.")
    ext = "png"; src = Image.open(io.BytesIO(get(f"https://cdn.discordapp.com/avatars/{me['id']}/{me['avatar']}.{ext}?size=512")))
    old = None
    if me.get("banner") and "newbanner" not in sys.argv:
        old = Image.open(io.BytesIO(get(f"https://cdn.discordapp.com/banners/{me['id']}/{me['banner']}.png?size=1024")))
    av, bn = main(src, old)
    print("avatar", len(av) // 1024, "KB | banner", len(bn) // 1024, "KB")
    if "apply" in sys.argv:
        req("PATCH", "/users/@me", {"avatar": "data:image/gif;base64," + base64.b64encode(av).decode(),
                                    "banner": "data:image/gif;base64," + base64.b64encode(bn).decode()})
        print("ГОТОВО: анимированные аватарка и баннер поставлены боту", me["username"])
    else:
        post_files(PREVIEW, "**Предпросмотр анимации бота** (ещё не поставлено)", [("avatar.gif", av), ("banner.gif", bn)])
        print("Предпросмотр отправлен в logs-bota. Чтобы поставить: botanim apply")
