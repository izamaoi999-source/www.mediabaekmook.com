# 40초 세로 쇼츠: 민주당 '억까' 논란 BEST 5 (시네마틱 슬라이드쇼)
import os, wave, subprocess, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, DUR = 1080, 1920, 30, 40.0
N = int(FPS * DUR)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)

FB = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FR = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FEB = FB

def font(path, size): return ImageFont.truetype(path, size, index=1 if path.endswith(".ttc") else 0)

ITEMS = [
    dict(rank=5, title="‘이모’ 질의 해프닝", date="2022.05 · 법무장관 인사청문회",
         claim="논문 공저자 ‘이 모 교수’를\n장관 딸의 ‘이모’로 착각해 추궁",
         result="‘이모’는 존재하지 않았다\n이 씨 성의 교수였을 뿐", accent=(64, 170, 255)),
    dict(rank=4, title="천공 관저 개입 의혹", date="2022~2023 · 야권 제기",
         claim="역술인 천공이 대통령 관저\n선정에 관여했다는 의혹",
         result="경찰 수사 결과\n영상 속 인물은 천공이 아니었다", accent=(170, 110, 255)),
    dict(rank=3, title="사드 전자파 공포", date="2016~ · 성주 배치 반대",
         claim="“전자파로 주민 건강 위협”\n참외까지 불안감 확산",
         result="2023 환경영향평가\n최대치도 인체보호기준의 약 0.2%", accent=(40, 210, 170)),
    dict(rank=2, title="후쿠시마 ‘핵폐수’ 공세", date="2023 · 장외 집회·서명운동",
         claim="“우리 바다·수산물이 위험하다”\n수산업계 매출 직격탄",
         result="방류 이후 국내 해역 방사능\n정상 범위 유지", accent=(255, 170, 40)),
    dict(rank=1, title="청담동 술자리 의혹", date="2022.10 · 국정감사",
         claim="대통령·법무장관이 심야에\n로펌 변호사들과 술자리",
         result="제보 근거였던 첼리스트\n“거짓말이었다” 경찰 진술", accent=(255, 60, 70)),
]
INTRO, SLIDE = 4.0, 6.4
OUTRO0 = INTRO + SLIDE * len(ITEMS)  # 36.0

# ---------- 나레이션 (artlist.io 생성, 한국어) ----------
# vo.mp3 안의 구간(초): (시작, 끝, 결과문장 시작)  — 무음 검출로 분할
VO_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "vo.mp3")
VO_SEGS = [(0.0, 3.30, None), (0.0, 5.49, 2.16), (10.88, 17.18, 13.63), (18.22, 25.37, 21.14),
           (26.33, 33.15, 29.50), (34.47, 40.97, 37.84), (42.37, 45.48, None)]
# 5위 구간은 "오위" 발음 교정을 위해 별도 재생성본 사용
VO_ALT = {1: os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "vo_rank5.mp3")}
VO_LEAD, VO_FIT = 0.15, 6.0
def vo_tempo(i):
    a, b, _ = VO_SEGS[i]; return max(1.0, (b - a) / VO_FIT) if 0 < i < 6 else 1.0
VO_START = [0.35] + [INTRO + k * SLIDE + VO_LEAD for k in range(5)] + [OUTRO0 + 0.2]
REVEAL = [VO_LEAD + (VO_SEGS[k + 1][2] - VO_SEGS[k + 1][0]) / vo_tempo(k + 1) - 0.1 for k in range(5)]

def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def ease_back(x):
    x = min(max(x, 0), 1); c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

# ---------- 배경 ----------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
vign = 1 - 0.75 * np.clip(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2, 0, 1)
def make_bg(accent, seed):
    rng = np.random.default_rng(seed)
    a = np.array(accent, np.float32) / 255
    base = np.zeros((H, W, 3), np.float32) + np.array([0.025, 0.03, 0.045])
    for _ in range(3):  # 은은한 빛 번짐
        cx, cy, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(500, 1000)
        g = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r)))[..., None]
        base += g * a * rng.uniform(0.09, 0.17)
    # 사선 광선
    beam = np.exp(-((xx * 0.6 - yy * 0.3 + rng.uniform(-200, 200) - 100) ** 2) / (2 * 90 ** 2))[..., None]
    base += beam * a * 0.10
    # 가로 스캔라인 질감
    base *= (0.94 + 0.06 * (np.sin(yy / 2.0) > 0))[..., None]
    base *= vign[..., None]
    return Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8)).resize((int(W * 1.12), int(H * 1.12)), Image.BICUBIC)

def push_in(img, t, total):
    s = 1.0 + 0.10 * (t / total)
    bw, bh = img.size
    cw, ch = int(bw / (1.12 / 1.0) / s * 1.0), int(bh / 1.12 / s)
    cw, ch = int(W / s * 1.0), int(H / s)
    cw, ch = min(cw * 1, bw), min(ch, bh)
    x0, y0 = (bw - cw) // 2, (bh - ch) // 2
    return img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BILINEAR)

# ---------- 텍스트 레이어 ----------
def text_layer(lines, fnt, fill, spacing=18, stroke=0, shadow=True, align="center", glow=None):
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    bb = d0.multiline_textbbox((0, 0), lines, font=fnt, spacing=spacing, align=align, stroke_width=stroke)
    w, h = int(bb[2] - bb[0] + 80), int(bb[3] - bb[1] + 80)
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if shadow or glow:
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(sh).multiline_text((40 - bb[0], 44 - bb[1]), lines, font=fnt, spacing=spacing, align=align,
                                          fill=(glow + (200,)) if glow else (0, 0, 0, 200), stroke_width=stroke)
        sh = sh.filter(ImageFilter.GaussianBlur(14 if glow else 8))
        lay.alpha_composite(sh)
        if glow: lay.alpha_composite(sh)
    ImageDraw.Draw(lay).multiline_text((40 - bb[0], 40 - bb[1]), lines, font=fnt, spacing=spacing, align=align,
                                       fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
    return lay

def box(w, h, fill, outline=None, r=28, wd=4):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=fill, outline=outline, width=wd)
    return im

def put(frame, lay, cx, cy, alpha=1.0, scale=1.0, dx=0, dy=0):
    if alpha <= 0.01: return
    if scale != 1.0:
        lay = lay.resize((max(1, int(lay.width * scale)), max(1, int(lay.height * scale))), Image.BICUBIC)
    if alpha < 1.0:
        lay = lay.copy(); a = lay.getchannel("A").point(lambda v: int(v * alpha)); lay.putalpha(a)
    frame.alpha_composite(lay, (int(cx - lay.width / 2 + dx), int(cy - lay.height / 2 + dy)))

DISC = text_layer("※ 언론 공개 보도 기반 · 정치 의견 콘텐츠", font(FR, 30), (200, 200, 210, 170), shadow=False)
WHITE, DIM = (245, 245, 250, 255), (190, 195, 210, 255)

# 인트로
bg_intro = make_bg((255, 60, 70), 1)
L_intro = dict(
    k=text_layer("국민 눈높이로 본", font(FB, 52), (255, 210, 120, 255)),
    t1=text_layer("민주당", font(FEB, 150), WHITE, glow=(255, 60, 70)),
    t2=text_layer("‘억까’ 논란", font(FEB, 150), (255, 70, 80, 255), glow=(255, 60, 70)),
    t3=text_layer("BEST 5", font(FEB, 210), WHITE, glow=(255, 200, 80)),
    s=text_layer("결국 사실이 아니었던 의혹·공세들", font(FB, 50), DIM),
)

# 슬라이드
SL = []
for i, it in enumerate(ITEMS):
    ac = it["accent"]
    SL.append(dict(
        bg=make_bg(ac, 10 + i),
        num=text_layer(f"{it['rank']:02d}", font(FEB, 360), ac + (255,), glow=ac),
        rk=text_layer("RANK", font(FB, 46), ac + (255,), shadow=False),
        title=text_layer(it["title"], font(FEB, 96), WHITE, glow=(0, 0, 0)),
        date=text_layer(it["date"], font(FB, 42), DIM),
        cl_tag=text_layer("주장", font(FB, 44), (20, 20, 25, 255), shadow=False),
        claim=text_layer(it["claim"], font(FB, 54), WHITE, spacing=22),
        rs_tag=text_layer("결과", font(FB, 44), (20, 20, 25, 255), shadow=False),
        result=text_layer(it["result"], font(FEB, 62), ac + (255,), spacing=22, glow=(0, 0, 0)),
        stamp=text_layer("팩트체크", font(FEB, 64), (255, 255, 255, 255), shadow=False),
        ac=ac,
    ))

bg_out = make_bg((255, 200, 80), 99)
L_out = dict(
    q=text_layer("여러분이 생각하는\n‘억까’ 1위는?", font(FEB, 112), WHITE, spacing=30, glow=(255, 160, 40)),
    c=text_layer("댓글로 알려주세요 👇".replace(" 👇", ""), font(FB, 60), (255, 210, 120, 255)),
    sub=text_layer("구독 · 좋아요", font(FEB, 64), (20, 20, 25, 255), shadow=False),
)

rng = np.random.default_rng(7)
GRAIN = [rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(8)]

def render(fi):
    t = fi / FPS
    if t < INTRO:
        lt = t
        fr = push_in(bg_intro, lt, INTRO).convert("RGBA")
        put(fr, L_intro["k"], W / 2, 560, ease((lt - 0.2) / 0.4), dy=-30 * (1 - ease((lt - 0.2) / 0.4)))
        put(fr, L_intro["t1"], W / 2, 760, ease((lt - 0.35) / 0.4), dx=-200 * (1 - ease((lt - 0.35) / 0.5)))
        put(fr, L_intro["t2"], W / 2, 940, ease((lt - 0.55) / 0.4), dx=200 * (1 - ease((lt - 0.55) / 0.5)))
        p = (lt - 0.95) / 0.45
        put(fr, L_intro["t3"], W / 2, 1170, ease(p), scale=0.6 + 0.4 * ease_back(p) if p > 0 else 0.6)
        put(fr, L_intro["s"], W / 2, 1380, ease((lt - 1.6) / 0.5))
        seg0 = 0.0; seglen = INTRO
    elif t < OUTRO0:
        idx = int((t - INTRO) // SLIDE); lt = t - INTRO - idx * SLIDE; s = SL[idx]
        fr = push_in(s["bg"], lt, SLIDE).convert("RGBA")
        p = (lt - 0.05) / 0.45
        put(fr, s["num"], W / 2, 520, ease(p), scale=(1.8 - 0.8 * ease(p)) if p > 0 else 1.8)
        put(fr, s["rk"], W / 2, 330, ease((lt - 0.3) / 0.3))
        put(fr, s["title"], W / 2, 770, ease((lt - 0.35) / 0.4), dy=50 * (1 - ease((lt - 0.35) / 0.4)))
        put(fr, s["date"], W / 2, 870, ease((lt - 0.55) / 0.4))
        # 주장 박스
        pa = ease((lt - 0.9) / 0.45)
        if pa > 0:
            put(fr, box(920, 260, (255, 255, 255, 26), (255, 255, 255, 90)), W / 2, 1080, pa, dx=-120 * (1 - pa))
            put(fr, box(130, 64, (220, 220, 225, 255), r=14), 175 + 65, 950, pa, dx=-120 * (1 - pa))
            put(fr, s["cl_tag"], 240, 950, pa, dx=-120 * (1 - pa))
            put(fr, s["claim"], W / 2, 1095, pa, dx=-120 * (1 - pa))
        # 결과 박스 (반전)
        RV = REVEAL[idx]; pr = (lt - RV) / 0.4
        if pr > 0:
            e = ease(pr); ac = s["ac"]
            put(fr, box(920, 280, (ac[0] // 6, ac[1] // 6, ac[2] // 6, 225), ac + (255,), wd=6), W / 2, 1420, e, scale=0.9 + 0.1 * ease_back(pr))
            put(fr, box(130, 64, ac + (255,), r=14), 240, 1280, e)
            put(fr, s["rs_tag"], 240, 1280, e)
            put(fr, s["result"], W / 2, 1435, e, scale=0.9 + 0.1 * ease_back(pr))
            ps = (lt - RV - 0.5) / 0.25
            if ps > 0:
                st = box(330, 110, (0, 0, 0, 0), ac + (255,), r=16, wd=8)
                st.alpha_composite(s["stamp"], ((330 - s["stamp"].width) // 2, (110 - s["stamp"].height) // 2))
                st = st.rotate(-12, expand=True, resample=Image.BICUBIC)
                put(fr, st, 830, 1600, ease(ps), scale=2.2 - 1.2 * ease(ps))
        seg0 = INTRO + idx * SLIDE; seglen = SLIDE
    else:
        lt = t - OUTRO0
        fr = push_in(bg_out, lt, DUR - OUTRO0).convert("RGBA")
        p = (lt - 0.1) / 0.5
        put(fr, L_out["q"], W / 2, 820, ease(p), scale=0.85 + 0.15 * ease_back(p) if p > 0 else 0.85)
        put(fr, L_out["c"], W / 2, 1100, ease((lt - 0.7) / 0.4))
        pb = (lt - 1.2) / 0.4
        if pb > 0:
            pulse = 1 + 0.04 * math.sin(lt * 8)
            put(fr, box(460, 120, (255, 60, 70, 255), r=60), W / 2, 1330, ease(pb), scale=pulse)
            put(fr, L_out["sub"], W / 2, 1330, ease(pb), scale=pulse)
        seg0 = OUTRO0; seglen = DUR - OUTRO0

    put(fr, DISC, W / 2, H - 150, 0.9)
    a = np.asarray(fr.convert("RGB")).astype(np.float32)
    # 필름 그레인 + 플리커
    g = GRAIN[fi % 8]; g = np.repeat(np.repeat(g, 2, 0), 2, 1)
    a += g[..., None] * 9
    a *= 0.97 + 0.03 * math.sin(fi * 1.7)
    # 컬러 그레이딩 (틸&오렌지 느낌)
    a[..., 0] *= 1.03; a[..., 2] = a[..., 2] * 0.96 + 6
    # 전환: 시작 시 화이트 플래시, 끝에서 페이드 아웃
    lt = t - seg0
    if seg0 > 0 and lt < 0.18: a = a + (255 - a) * (1 - lt / 0.18) * 0.85
    if seglen - lt < 0.2 and t < DUR - 0.25: a *= 0.35 + 0.65 * ((seglen - lt) / 0.2)
    if t < 0.4: a *= t / 0.4
    if DUR - t < 0.6: a *= (DUR - t) / 0.6
    # 시네마 레터박스
    bar = int(70 + 30 * (1 - ease(min(t / 1.0, 1))))
    a[:bar] = 0; a[H - bar:] = 0
    return np.clip(a, 0, 255).astype(np.uint8)

# ---------- 사운드 ----------
SR = 44100
def make_audio(path):
    n = int(SR * DUR); tt = np.arange(n) / SR; ar = np.random.default_rng(3)
    lfo = 0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * tt)
    drone = (np.sin(2 * np.pi * 55 * tt) + 0.6 * np.sin(2 * np.pi * 82.4 * tt) + 0.35 * np.sin(2 * np.pi * 110.3 * tt)) * 0.10 * lfo
    noise = ar.normal(0, 1, n); k = np.ones(400) / 400; pad = np.convolve(noise, k, "same") * 0.6 * lfo
    out = drone + pad
    # 펄스(심장박동) 리듬, 슬라이드 동안 점점 빨라짐
    for b in np.arange(INTRO, OUTRO0, 0.8):
        i0 = int(b * SR); L = int(0.25 * SR); e = np.exp(-np.arange(L) / (0.05 * SR))
        out[i0:i0 + L] += np.sin(2 * np.pi * 50 * np.arange(L) / SR) * e * 0.35
    def hit(at, amp=1.0):
        i0 = int(at * SR); L = min(int(1.6 * SR), n - i0)
        x = np.arange(L) / SR; f = 120 * np.exp(-x * 3) + 35
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 2.2)
        s += ar.normal(0, 1, L) * np.exp(-x * 14) * 0.5
        out[i0:i0 + L] += s * 0.8 * amp
    def whoosh(at, d=0.5, amp=0.5):
        i0 = int((at - d) * SR); L = int(d * SR); env = np.linspace(0, 1, L) ** 2
        w = np.convolve(ar.normal(0, 1, L), np.ones(30) / 30, "same") * env
        out[i0:i0 + L] += w * amp * 3
    def ding(at):
        i0 = int(at * SR); L = int(1.0 * SR); x = np.arange(L) / SR
        out[i0:i0 + L] += (np.sin(2 * np.pi * 880 * x) + 0.5 * np.sin(2 * np.pi * 1320 * x)) * np.exp(-x * 5) * 0.18
    hit(0.95 + 0.1, 1.1)
    for i in range(len(ITEMS)):
        s0 = INTRO + i * SLIDE
        whoosh(s0); hit(s0 + 0.05); hit(s0 + REVEAL[i] + 0.05, 0.6); ding(s0 + REVEAL[i] + 0.5)
    whoosh(OUTRO0); hit(OUTRO0 + 0.1)
    fade = np.ones(n); fl = int(1.2 * SR); fade[-fl:] = np.linspace(1, 0, fl); fade[:int(0.3 * SR)] = np.linspace(0, 1, int(0.3 * SR))
    out = np.tanh(out * fade * 1.2) * 0.8
    # 나레이션 합성 + 덕킹
    vo = np.zeros(n, np.float32)
    if os.path.exists(VO_SRC):
        for i, (a, b, _) in enumerate(VO_SEGS):
            raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(a), "-to", str(b), "-i", VO_ALT.get(i, VO_SRC),
                                  "-af", f"atempo={vo_tempo(i):.4f},afade=t=in:d=0.03,afade=t=out:st={max(0,(b-a)/vo_tempo(i)-0.08):.3f}:d=0.08",
                                  "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
            seg = np.frombuffer(raw, np.float32); i0 = int(VO_START[i] * SR)
            seg = seg[:n - i0]; vo[i0:i0 + len(seg)] += seg
        vo = vo / (np.abs(vo).max() + 1e-6) * 0.92
        env = np.convolve(np.abs(vo), np.ones(4410) / 4410, "same")
        duck = 1 - 0.6 * np.clip(env / 0.05, 0, 1)
        out = out * duck * 0.7 + vo
        out = out / max(1.0, np.abs(out).max() / 0.97)
    st = np.stack([out, out], 1)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((st * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    wav = os.path.join(OUT, "audio.wav"); make_audio(wav)
    mp4 = os.path.join(OUT, "minjoo_eokka_best5_shorts.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-maxrate", "8M", "-bufsize", "16M",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4],
                         stdin=subprocess.PIPE)
    for fi in range(N):
        p.stdin.write(render(fi).tobytes())
        if fi % 150 == 0: print(f"{fi}/{N}", flush=True)
    p.stdin.close(); p.wait(); print("done", mp4)
