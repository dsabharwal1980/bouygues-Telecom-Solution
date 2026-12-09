import json, os, subprocess, sys, asyncio
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import edge_tts

BASE = '/workspace/Atlas/video'
SHOTS = f'{BASE}/shots'
OUT = f'{BASE}/build'
FF = '/home/appuser/.local/lib/python3.11/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2'
W, H = 1920, 1080
NAVY = (2, 44, 95); NAVY2 = (0, 30, 72); SKY = (143, 207, 253); PANEL = (235, 235, 235); WHITE = (255, 255, 255)
INK = (24, 38, 62); MUTED = (92, 108, 130); ORANGE = (240, 128, 40)
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(sz, bold=False): return ImageFont.truetype(FB if bold else F, sz)
os.makedirs(OUT, exist_ok=True)

def wrap(d, text, fnt, maxw):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=fnt) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def bg_title():
    im = Image.new('RGB', (W, H), NAVY); d = ImageDraw.Draw(im)
    d.ellipse((1250, -520, 2350, 520), fill=SKY)
    return im, d

def caption_bar(d, text):
    d.rectangle((0, H - 96, W, H), fill=NAVY2)
    d.rectangle((0, H - 96, 10, H), fill=SKY)
    d.text((44, H - 48), text, font=font(34, True), fill=WHITE, anchor='lm')

def screen(s):
    im = Image.new('RGB', (W, H), NAVY); d = ImageDraw.Draw(im)
    px, py, pw, ph = 70, 34, W - 140, H - 96 - 34 - 26
    d.rounded_rectangle((px, py, px + pw, py + ph), radius=18, fill=PANEL)
    shot = Image.open(f"{SHOTS}/{s['img']}").convert('RGB')
    m = 22; aw, ah = pw - 2 * m, ph - 2 * m
    r = min(aw / shot.width, ah / shot.height)
    shot = shot.resize((int(shot.width * r), int(shot.height * r)), Image.LANCZOS)
    sx, sy = px + (pw - shot.width) // 2, py + (ph - shot.height) // 2
    sh = Image.new('RGBA', (shot.width + 30, shot.height + 30), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle((15, 15, shot.width + 15, shot.height + 15), fill=(0, 0, 0, 70))
    sh = sh.filter(ImageFilter.GaussianBlur(8)); im.paste(sh, (sx - 12, sy - 8), sh)
    im.paste(shot, (sx, sy))
    caption_bar(d, s['caption'])
    return im

def title(s):
    im, d = bg_title()
    d.text((120, 430), s['eyebrow'], font=font(36), fill=SKY)
    y = 490
    for ln in wrap(d, s['headline'], font(84, True), 1500): d.text((120, y), ln, font=font(84, True), fill=WHITE); y += 100
    d.text((120, y + 20), s['sub'], font=font(44), fill=WHITE)
    d.text((120, y + 86), s['sub2'], font=font(34), fill=SKY)
    return im

def chapter(s):
    im, d = bg_title()
    d.text((120, 380), f"Chapter {s['num']}", font=font(40), fill=SKY)
    d.text((120, 440), s['headline'], font=font(96, True), fill=WHITE)
    d.text((120, 580), s['sub'], font=font(44), fill=WHITE)
    d.rectangle((120, 670, 360, 678), fill=SKY)
    return im

def agenda(s):
    im = Image.new('RGB', (W, H), NAVY); d = ImageDraw.Draw(im)
    d.text((120, 120), s['headline'], font=font(72, True), fill=WHITE)
    d.rectangle((120, 225, 360, 233), fill=SKY)
    y = 300
    for it in s['items']: d.text((140, y), it, font=font(44), fill=WHITE); y += 100
    return im

def card(d, x, y, w, h):
    d.rounded_rectangle((x, y, x + w, y + h), radius=20, fill=WHITE)

def personas(s):
    im = Image.new('RGB', (W, H), NAVY); d = ImageDraw.Draw(im)
    d.text((120, 90), s['headline'], font=font(68, True), fill=WHITE); d.rectangle((120, 185, 360, 193), fill=SKY)
    ppl = s['people']; cw, ch, gap = 326, 640, 22; x = (W - (cw * len(ppl) + gap * (len(ppl) - 1))) // 2; y = 270
    cols = [(1, 112, 211), (6, 165, 154), (240, 128, 40), (218, 159, 1), (92, 108, 130)]
    for i, (n, role, job) in enumerate(ppl):
        card(d, x, y, cw, ch)
        cx = x + cw // 2; d.ellipse((cx - 70, y + 50, cx + 70, y + 190), fill=cols[i % 5])
        ini = ''.join(p[0] for p in n.split()[:2]).upper()
        d.text((cx, y + 120), ini, font=font(56, True), fill=WHITE, anchor='mm')
        yy = y + 230
        for ln in wrap(d, n, font(34, True), cw - 40): d.text((cx, yy), ln, font=font(34, True), fill=INK, anchor='ma'); yy += 44
        yy += 6
        for ln in wrap(d, role, font(26), cw - 40): d.text((cx, yy), ln, font=font(26), fill=(1, 112, 211), anchor='ma'); yy += 34
        yy += 26
        for ln in wrap(d, job, font(27), cw - 46): d.text((cx, yy), ln, font=font(27), fill=MUTED, anchor='ma'); yy += 36
        x += cw + gap
    return im

def rules(s):
    im = Image.new('RGB', (W, H), NAVY); d = ImageDraw.Draw(im)
    d.text((120, 90), s['headline'], font=font(68, True), fill=WHITE); d.rectangle((120, 185, 360, 193), fill=SKY)
    tiles = s['tiles']; tw, th, gap = 395, 560, 28; x = (W - (tw * 4 + gap * 3)) // 2; y = 290
    for i, (num, lab, det) in enumerate(tiles):
        card(d, x, y, tw, th); d.rectangle((x, y, x + tw, y + 14), fill=ORANGE if i == 2 else SKY)
        d.text((x + tw // 2, y + 160), num, font=font(150, True), fill=NAVY, anchor='mm')
        yy = y + 290
        for ln in wrap(d, lab, font(38, True), tw - 50): d.text((x + tw // 2, yy), ln, font=font(38, True), fill=INK, anchor='ma'); yy += 48
        yy += 20
        for ln in wrap(d, det, font(29), tw - 60): d.text((x + tw // 2, yy), ln, font=font(29), fill=MUTED, anchor='ma'); yy += 38
        x += tw + gap
    return im

def table(s):
    im = Image.new('RGB', (W, H), NAVY); d = ImageDraw.Draw(im)
    d.text((120, 90), s['headline'], font=font(68, True), fill=WHITE); d.rectangle((120, 185, 360, 193), fill=SKY)
    x0, x1, y = 120, W - 120, 260
    widths = [0.20, 0.45, 0.35] if len(s['cols']) == 3 else [1 / len(s['cols'])] * len(s['cols'])
    xs = [x0];
    for wv in widths: xs.append(xs[-1] + int((x1 - x0) * wv))
    rows = s['rows']; rh_head = 80
    card(d, x0, y, x1 - x0, rh_head + 150 * len(rows) + 20)
    for i, c in enumerate(s['cols']): d.text((xs[i] + 30, y + 40), c.upper(), font=font(28, True), fill=MUTED, anchor='lm')
    y += rh_head
    for r in rows:
        d.line((x0 + 20, y, x1 - 20, y), fill=(220, 226, 234), width=2)
        for i, c in enumerate(r):
            f_ = font(34, True) if i == 0 else font(32)
            col = NAVY if i == 0 else INK
            yy = y + 30
            for ln in wrap(d, c, f_, xs[i + 1] - xs[i] - 50)[:3]: d.text((xs[i] + 30, yy), ln, font=f_, fill=col); yy += 42
        y += 150
    return im

DRAW = {'screen': screen, 'title': title, 'chapter': chapter, 'agenda': agenda, 'personas': personas, 'rules': rules, 'table': table}

async def tts(text, path, voice):
    await edge_tts.Communicate(text, voice, rate='-4%').save(path)

def dur(path):
    p = subprocess.run([FF, '-i', path], capture_output=True, text=True).stderr
    t = p.split('Duration: ')[1].split(',')[0]; h, m, sec = t.split(':'); return int(h) * 3600 + int(m) * 60 + float(sec)

def main(only=None):
    sb = json.load(open(f'{BASE}/storyboard.json'))
    segs = []
    for s in sb['scenes']:
        if only and s['id'] not in only: continue
        png, mp3, mp4 = f"{OUT}/{s['id']}.png", f"{OUT}/{s['id']}.mp3", f"{OUT}/{s['id']}.mp4"
        DRAW[s['kind']](s).save(png)
        if not os.path.exists(mp3) or os.path.getmtime(mp3) < os.path.getmtime(f'{BASE}/storyboard.json'):
            asyncio.run(tts(s['say'], mp3, sb['voice']))
        lead, tail = 0.5, 0.9
        total = dur(mp3) + lead + tail
        subprocess.run([FF, '-y', '-loop', '1', '-framerate', '25', '-i', png, '-i', mp3,
            '-filter_complex', f"[0:v]fade=t=in:st=0:d=0.35,fade=t=out:st={total-0.35:.2f}:d=0.35,format=yuv420p[v];[1:a]adelay={int(lead*1000)}|{int(lead*1000)},apad=whole_dur={total:.2f},aresample=44100[a]",
            '-map', '[v]', '-map', '[a]', '-t', f'{total:.2f}', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-r', '25',
            '-c:a', 'aac', '-b:a', '160k', '-ac', '2', mp4], capture_output=True, check=True)
        segs.append(mp4); print(s['id'], f'{total:.1f}s', flush=True)
    if only: return
    with open(f'{OUT}/list.txt', 'w') as f:
        for m in segs: f.write(f"file '{m}'\n")
    final = f'{BASE}/Bouygues_Agentic_Quote_to_Order_Business_Video.mp4'
    subprocess.run([FF, '-y', '-f', 'concat', '-safe', '0', '-i', f'{OUT}/list.txt', '-c', 'copy', '-movflags', '+faststart', final], capture_output=True, check=True)
    print('final', final, f'{dur(final):.0f}s')

if __name__ == '__main__':
    main(sys.argv[1:] or None)
