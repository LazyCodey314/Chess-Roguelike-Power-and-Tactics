"""Painted piece sets: the outline and light of a drawn set, re-made in a real material."""
import asyncio, base64, os, sys; sys.path.insert(0, '/home/claude/art/mat')
from mat import *; import mat
from playwright.async_api import async_playwright
SZ, OUT = 448, '/home/claude/adv/out/play/pieces/'; IDS = [c + t for c in 'wb' for t in 'KQRBNP']
def path(s, p): a = f'/home/claude/psets/{s}/{p}.svg'; return a if os.path.exists(a) else f'{OUT}{s}/{p}.svg'
async def raster(sets):
    R = {}
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); g = await b.new_page(viewport=dict(width=SZ, height=SZ))
        for s in sets:
            for p in IDS: await g.set_content(f'<body style="margin:0;background:transparent"><img width={SZ} height={SZ} src="data:image/svg+xml;base64,{base64.b64encode(open(path(s, p), "rb").read()).decode()}">'); await g.wait_for_timeout(25); im = await g.screenshot(omit_background=True); R[s, p] = cv2.imdecode(np.frombuffer(im, np.uint8), -1).astype(F) / 255
    return R
def ramp3(t, a, b, c): x = mix(np.ones(t.shape + (3,)) * lin(a), lin(b), ss(0, .5, t)); return mix(x, lin(c), ss(.5, 1, t))
def wood(t, s): g = nz(SZ, SZ, 2.2, 60); return t + g * .10 + np.sin((grid(SZ, SZ)[0] + 14 * nz(SZ, SZ, 40, 90)) / 7.) * .05
def vein(t, s): v = np.exp(-(np.abs(nz(SZ, SZ, 46)) / .05) ** 1.1) * .34 + np.exp(-(np.abs(nz(SZ, SZ, 24)) / .035) ** 1.1) * .16; return t + (v if s == 'b' else -v)
def glass(t, s): y = grid(SZ, SZ)[1] / SZ; return t * .8 + .22 * (1 - y) + nz(SZ, SZ, 50) * .04
def metalic(t, s): y = grid(SZ, SZ)[1] / SZ; return .5 + (t - .5) * 1.25 + .16 * np.sin(y * 17 + nz(SZ, SZ, 60) * .5)
def plain(t, s): return t + nz(SZ, SZ, 30) * .03
# name: shapes, texture, light side (shadow, body, light, line), dark side
SETS = {
    'walnut': ('celtic', wood, ('#8a5a2a', '#dcb478', '#fbe8bf', '#3a200e'), ('#1f0f07', '#5e3519', '#a8683a', '#120703')),
    'marble': ('papercut', vein, ('#8f8b86', '#dedad3', '#ffffff', '#3a3632'), ('#08090c', '#25282e', '#6a7079', '#000000')),
    'brass': ('celtic', metalic, ('#7a4a10', '#dfa63a', '#fff0b4', '#3a2206'), ('#0e1218', '#3d4753', '#a3b2c2', '#05070a')),
    'jade': ('spatial', glass, ('#5f9a80', '#b9e0c8', '#f6fff6', '#1c4a38'), ('#3a0608', '#9c1f22', '#ef6a54', '#210203')),
    'rosewood': ('papercut', plain, ('#c98a92', '#f4d3d2', '#fff7f4', '#5e2430'), ('#25060f', '#701a30', '#c04a62', '#160207')),
    'seaglass': ('spatial', glass, ('#6fa8b8', '#cdeef0', '#ffffff', '#1f4a58'), ('#04182c', '#12507a', '#4fb0d0', '#020c18')),
    'amethyst': ('merida', glass, ('#a08ac0', '#e6daf4', '#ffffff', '#3a2456'), ('#160628', '#4d2284', '#a878e0', '#0c0318')),
}
def paint(name, R):
    shape, tex, L_, D_ = SETS[name]; os.makedirs(OUT + name, exist_ok=True); mat.rng = np.random.default_rng(len(name) * 7)
    for p in IDS:
        im = R[shape, p]; a = im[..., 3]; lum = im[..., :3].mean(2); c4 = L_ if p[0] == 'w' else D_
        solid = (a > .5).astype(np.uint8); d = cv2.distanceTransform(solid, cv2.DIST_L2, 5)
        line = np.clip((.36 - lum) / .22, 0, 1) * a if p[0] == 'w' else np.exp(-(d / 5.) ** 2) * a if shape != 'merida' else np.exp(-(d / 6.) ** 2)     # the drawn lines
        dome = bevel(solid * 255, 34) + cv2.GaussianBlur(np.where(line > .4, 0, 1).astype(F), (0, 0), 3) * 9; n = normal(dome, .55); lit = np.clip(n @ L, 0, 1)
        own = cv2.GaussianBlur(lum, (0, 0), 2); own = (own - np.percentile(own[a > .5], 5)) / (np.ptp(np.percentile(own[a > .5], [5, 95])) + .05); t = np.clip(.18 + .62 * lit + (.22 * (np.clip(own, 0, 1) - .5) if shape != 'merida' else 0), 0, 1); c = ramp3(np.clip(tex(t, p[0]), 0, 1), *c4[:3])
        inner = np.clip((lum - .55) / .3, 0, 1) * (p[0] == 'b') * (shape == 'merida') * a; c = mix(c, lin(c4[2]), inner * .75); c = mix(c, lin(c4[3]), np.clip(line, 0, 1) * (.92 if p[0] == 'w' else .55)); spec = np.clip(n @ H, 0, 1) ** 46 * (.55 if tex in (glass, metalic) else .22); c = c + spec[..., None]
        if p[0] == 'b': rim = np.exp(-((d - 3) / 2.4) ** 2) * np.clip(-n[..., 1] * .9 - n[..., 0] * .3 + .35, 0, 1); c = mix(c, lin(c4[2]), rim * .8)     # a light edge, so it stands out on dark squares
        big = cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)) if p[0] == 'b' else np.ones((5, 5))); edge = c4[3] if p[0] == 'w' else c4[2]     # white pieces get a dark outline, black ones a light one
        rgb = np.clip(c, 0, 1) ** (1 / 2.2) * 255; rgb = rgb * a[..., None] + (np.array(lin(edge)) ** (1 / 2.2) * 255) * (1 - a[..., None]); o = np.dstack([rgb[..., ::-1], big * 255]); o = cv2.resize(o.astype(F), (208, 208), interpolation=cv2.INTER_AREA)
        ok, buf = cv2.imencode('.webp', np.clip(o, 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 86]); open(f'{OUT}{name}/{p}.svg', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 208 208"><image width="208" height="208" href="data:image/webp;base64,{base64.b64encode(buf).decode()}"/></svg>')
if __name__ == '__main__':
    R = asyncio.run(raster({v[0] for v in SETS.values()})); [paint(k, R) for k in SETS]
