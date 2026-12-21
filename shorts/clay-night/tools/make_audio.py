#!/usr/bin/env python3
# tools/make_audio.py — clay night v3 (12s) 사운드트랙 절차 합성 (numpy만, 0원)
# 90 BPM · C major · 2.5s부터 그루브 · 타이핑/엔터/토큰 행진/포털/마스코트 팝/박수/환호/엔드카드 차임
import numpy as np, wave

SR = 48000
DUR = 12.0
N = int(SR * DUR)
rng = np.random.default_rng(20261220)
B = 60.0 / 90.0           # 0.66667s beat
E = B / 2                 # 0.33333s eighth (3Hz — 토큰 행진/콩콩이)
Q = B / 4                 # 0.16667s
G0 = 2.5                  # 그루브 시작 (첫 컷)
BEATS = [G0 + i * B for i in range(13)]  # 2.5 ... 10.5

mel = np.zeros((N, 2)); harm = np.zeros((N, 2)); drum = np.zeros((N, 2)); fx = np.zeros((N, 2)); amb = np.zeros((N, 2))

def add(buf, sig, t0, gain=1.0, pan=0.0):
    i0 = int(round(t0 * SR))
    if i0 >= N or i0 < 0: return
    n = min(len(sig), N - i0)
    if n <= 0: return
    th = (np.clip(pan, -1, 1) + 1) * np.pi / 4
    buf[i0:i0 + n, 0] += sig[:n] * gain * np.cos(th)
    buf[i0:i0 + n, 1] += sig[:n] * gain * np.sin(th)

def bp(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))

def pluck(f, dur=1.2, amp=1.0, tau=0.40, bright=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    parts = [(1.0, 1.0, 1.0), (2.0, 0.28, 0.55), (3.0, 0.09, 0.35), (2.76, 0.16 * bright, 0.30), (5.4, 0.07 * bright, 0.18)]
    sig = np.zeros(n)
    for ratio, a, dr in parts:
        fr = f * ratio
        if fr > SR * 0.45: continue
        sig += a * np.sin(2 * np.pi * fr * t) * np.exp(-t / (tau * dr))
    sig *= 1 - np.exp(-t / 0.0025)
    nc = int(0.004 * SR)
    sig[:nc] += rng.standard_normal(nc) * np.exp(-np.arange(nc) / (0.0012 * SR)) * 0.05
    return sig * amp

def bell(f, dur=1.6, amp=1.0, tau=0.5, bright=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    parts = [(1.0, 1.0, 1.0), (2.0, 0.34, 0.62), (2.76, 0.26 * bright, 0.42), (5.4, 0.12 * bright, 0.24), (8.9, 0.05 * bright, 0.14)]
    sig = np.zeros(n)
    for ratio, a, dr in parts:
        fr = f * ratio
        if fr > SR * 0.46: continue
        sig += a * np.sin(2 * np.pi * fr * t) * np.exp(-t / (tau * dr))
    sig *= 1 - np.exp(-t / 0.002)
    return sig * amp

def ep(freqs, dur=0.9, amp=1.0, attack=0.015, tau=0.45):
    n = int(dur * SR); t = np.arange(n) / SR
    env = (1 - np.exp(-t / attack)) * np.exp(-t / tau) * np.clip((dur - t) / 0.08, 0, 1)
    sig = np.zeros(n)
    for i, f in enumerate(freqs):
        trem = 0.12 * np.sin(2 * np.pi * (4.2 + 0.3 * i) * t + i)
        sig += (np.sin(2 * np.pi * f * t + i) + 0.32 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.22) + 0.10 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t / 0.12)) * (1 + trem)
    return sig * env * amp / np.sqrt(len(freqs))

def pad(freqs, dur, amp=1.0, attack=0.5, release=0.5):
    n = int(dur * SR); t = np.arange(n) / SR
    a = np.clip(t / attack, 0, 1); r = np.clip((dur - t) / release, 0, 1)
    env = (a * a * (3 - 2 * a)) * (r * r * (3 - 2 * r))
    sig = np.zeros(n)
    for i, f in enumerate(freqs):
        for det, ph in [(-0.0025, 0.0 + i), (0.0025, 1.3 + i * 0.7)]:
            sig += np.sin(2 * np.pi * f * (1 + det) * t + ph + 0.22 * np.sin(2 * np.pi * 0.31 * t + ph)) * 0.5
    return sig * env * amp / np.sqrt(len(freqs))

def bass(f, dur=0.32, amp=1.0, tau=0.20):
    n = int(dur * SR); t = np.arange(n) / SR
    env = (1 - np.exp(-t / 0.005)) * np.exp(-t / tau) * np.clip((dur - t) / 0.04, 0, 1)
    sig = np.sin(2 * np.pi * f * t) + 0.42 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.11) + 0.14 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t / 0.06)
    return sig * env * amp

def kick(amp=1.0):
    n = int(0.32 * SR); t = np.arange(n) / SR
    f = 46 + 100 * np.exp(-t / 0.028); ph = 2 * np.pi * np.cumsum(f) / SR
    env = (1 - np.exp(-t / 0.002)) * np.exp(-t / 0.11)
    sig = np.sin(ph) * env + rng.standard_normal(n) * np.exp(-t / 0.003) * 0.04
    return sig * amp

def snap(amp=1.0, lo=900, hi=4200):
    n = int(0.18 * SR); t = np.arange(n) / SR
    noise = bp(rng.standard_normal(n), lo, hi)
    env = np.exp(-t / 0.016) + 0.6 * np.exp(-np.maximum(t - 0.012, 0) / 0.019) * (t > 0.012) + 0.5 * np.exp(-np.maximum(t - 0.025, 0) / 0.025) * (t > 0.025)
    return noise * env * amp

def shaker(amp=1.0):
    n = int(0.085 * SR); t = np.arange(n) / SR
    return bp(rng.standard_normal(n), 4500, 11500) * np.exp(-t / 0.016) * (1 - np.exp(-t / 0.0015)) * amp

def tick(f=1100.0, amp=1.0, dur=0.06):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.012) * 0.8 + bp(rng.standard_normal(n), 1800, 5200) * np.exp(-t / 0.006) * 0.35
    return sig * (1 - np.exp(-t / 0.0008)) * amp

def keyclick(amp=1.0, f=1400.0):
    n = int(0.07 * SR); t = np.arange(n) / SR
    sig = bp(rng.standard_normal(n), f * 0.7, f * 2.2) * np.exp(-t / 0.007) + np.sin(2 * np.pi * (220 + f * 0.08) * t) * np.exp(-t / 0.018) * 0.5
    return sig * (1 - np.exp(-t / 0.0007)) * amp

def boing(f0=560, f1=170, dur=0.30, amp=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t / 0.055); ph = 2 * np.pi * np.cumsum(f) / SR
    env = (1 - np.exp(-t / 0.003)) * np.exp(-t / 0.11)
    quiver = 1 + 0.2 * np.sin(2 * np.pi * 27 * t) * np.exp(-t / 0.15)
    return (np.sin(ph) + 0.3 * np.sin(2 * ph) + 0.1 * np.sin(3 * ph)) * env * quiver * amp

def thud(amp=1.0):
    n = int(0.22 * SR); t = np.arange(n) / SR
    f = 48 + 46 * np.exp(-t / 0.03); ph = 2 * np.pi * np.cumsum(f) / SR
    env = (1 - np.exp(-t / 0.002)) * np.exp(-t / 0.07)
    return (np.sin(ph) * env + bp(rng.standard_normal(n), 100, 900) * np.exp(-t / 0.02) * 0.15) * amp

def whoosh(dur=0.36, amp=1.0, f0=300, f1=2600, rising=True):
    n = int(dur * SR); t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    lo = bp(noise, f0, f0 * 3.0); hi = bp(noise, f1 * 0.45, f1 * 1.5)
    x = t / dur
    sig = lo * (1 - x) + hi * x
    env = (x ** 2.0) * np.clip((1 - x) / 0.12, 0, 1) if rising else (1 - x) ** 1.5 * np.clip(x / 0.15, 0, 1)
    return sig * env * amp

def riser(dur=0.8, amp=1.0, f0=250, f1=5200):
    n = int(dur * SR); t = np.arange(n) / SR; x = t / dur
    noise = rng.standard_normal(n)
    sig = bp(noise, f0, f0 * 4) * (1 - x) + bp(noise, f1 * 0.4, f1) * x
    tone_f = 220 * (2 ** (1.6 * x))
    tone = np.sin(2 * np.pi * np.cumsum(tone_f) / SR) * 0.22
    env = (x ** 2.2) * np.clip((1 - x) / 0.05, 0, 1)
    return (sig * 0.55 + tone) * env * amp

def swell(dur=0.9, amp=1.0):
    n = int(dur * SR); t = np.arange(n) / SR; x = t / dur
    noise = bp(rng.standard_normal(n), 2500, 10500)
    return noise * (x ** 3.0) * np.clip((1 - x) / 0.25, 0, 1) * amp

# ================= 인트로 (0–2.5s) =================
add(amb, pad([130.81, 196.0, 329.63, 493.88, 587.33], 2.9, amp=0.30, attack=0.75, release=0.5), 0.02)
for t0, f, pan in [(0.25, 1046.5, -0.35), (0.65, 1318.5, 0.25), (1.0, 1568.0, -0.1)]:
    add(amb, bell(f, dur=1.4, amp=0.075, tau=0.45), t0, pan=pan)
# 타이핑 소리 (3Hz 번갈아)
for i in range(7):
    t0 = 0.14 + i * 0.165
    add(fx, keyclick(amp=0.085, f=1250 + (i % 2) * 350), t0, pan=-0.28 + 0.12 * (i % 2))
# 손 들어 엔터 누르는 준비 + 엔터 "thock"
add(fx, whoosh(dur=0.16, amp=0.07, f0=500, f1=1800), 1.14, pan=-0.18)
add(fx, thud(amp=0.38), 16 / 12, pan=-0.1)
add(fx, keyclick(amp=0.22, f=900), 16 / 12, pan=-0.08)
add(fx, bell(523.25, dur=0.8, amp=0.13, tau=0.25), 16 / 12 + 0.02, pan=-0.05)
# 화면 켜짐 반짝임 + 푸시인 라이저
for i, (dt, f) in enumerate([(0.08, 659.25), (0.26, 783.99), (0.44, 1046.5), (0.66, 1318.51), (0.88, 1567.98)]):
    add(amb, bell(f, dur=0.9, amp=0.075, tau=0.3), 16 / 12 + dt, pan=-0.3 + 0.15 * i)
add(fx, riser(dur=0.44, amp=0.16), 2.08, pan=0.05)

# ================= 그루브 (2.5–10.5s) =================
CHORDS = [
    (G0, 2 * B, [261.63, 329.63, 392.0, 523.25], 65.41, 98.0),            # C
    (G0 + 2 * B, 2 * B, [220.0, 261.63, 329.63, 440.0], 55.0, 82.41),     # Am
    (G0 + 4 * B, 2 * B, [174.61, 220.0, 261.63, 349.23], 87.31, 130.81),  # F
    (G0 + 6 * B, 2 * B, [196.0, 246.94, 293.66, 392.0], 98.0, 146.83),    # G
    (G0 + 8 * B, B, [174.61, 220.0, 261.63, 349.23], 87.31, 130.81),      # F (1 beat)
    (G0 + 9 * B, B, [196.0, 246.94, 293.66, 392.0], 98.0, 146.83),        # G (1 beat)
    (G0 + 10 * B, 4 * B, [261.63, 329.63, 392.0, 523.25, 659.25], 65.41, 98.0),  # C (final)
]
for t0, dur, fr, r1, r2 in CHORDS:
    add(harm, ep(fr, dur=dur * 0.95, amp=0.34, tau=0.5 if dur > 0.8 else 0.35), t0)
    add(harm, pad([f * 0.5 for f in fr[:3]], dur * 0.98, amp=0.14, attack=0.06, release=0.2), t0)
    # 베이스: 8분 음표 패턴 root-root-fifth-root
    if dur >= 2 * B - 1e-6:
        pat = [r1, r1, r2, r1]
        for i, f in enumerate(pat):
            add(drum, bass(f, dur=0.30, amp=0.58), t0 + i * E)
    elif dur >= B - 1e-6:
        for i, f in enumerate([r1, r2]):
            add(drum, bass(f, dur=0.30, amp=0.58), t0 + i * E)
    else:
        add(drum, bass(r1, dur=0.85, amp=0.60), t0)
        add(drum, bass(r2 * 2, dur=0.8, amp=0.30), t0 + 2 * B)

# 멜로디 (마림바/뮤직박스 플럭, 8분 음표)
melody = [
    (G0 + 0 * E, 523.25, 0.42, -0.22), (G0 + 1 * E, 659.25, 0.38, 0.12), (G0 + 2 * E, 783.99, 0.44, -0.12), (G0 + 3 * E, 659.25, 0.34, 0.22),
    (G0 + 4 * E, 440.0, 0.40, -0.20), (G0 + 5 * E, 523.25, 0.36, 0.10), (G0 + 6 * E, 659.25, 0.42, -0.10), (G0 + 7 * E, 523.25, 0.34, 0.22),
    (G0 + 8 * E, 698.46, 0.44, -0.18), (G0 + 9 * E, 880.0, 0.38, 0.14), (G0 + 10 * E, 1046.5, 0.46, -0.08), (G0 + 11 * E, 880.0, 0.36, 0.2),
    (G0 + 12 * E, 783.99, 0.42, -0.16), (G0 + 13 * E, 987.77, 0.38, 0.12), (G0 + 14 * E, 1174.66, 0.46, -0.06), (G0 + 15 * E, 987.77, 0.36, 0.2),
    (G0 + 16 * E, 698.46, 0.42, -0.16), (G0 + 17 * E, 880.0, 0.38, 0.12), (G0 + 18 * E, 1046.5, 0.46, -0.06), (G0 + 19 * E, 880.0, 0.36, 0.2),
    (G0 + 20 * E, 783.99, 0.42, -0.16), (G0 + 21 * E, 987.77, 0.38, 0.12), (G0 + 22 * E, 1174.66, 0.46, -0.06), (G0 + 23 * E, 1567.98, 0.36, 0.2),
    (G0 + 24 * E, 1046.5, 0.44, -0.18), (G0 + 25 * E, 1318.51, 0.40, 0.14), (G0 + 26 * E, 1567.98, 0.46, -0.08), (G0 + 27 * E, 1318.51, 0.36, 0.2),
]
for t0, f, amp, pan in melody:
    tau = 0.34 * (440.0 / f) ** 0.32
    add(mel, pluck(f, dur=0.9, amp=amp, tau=tau, bright=1.1), t0, pan=pan)
# 고음 벨 장식 (두 번째 박마다)
for t0, f, pan in [(G0 + 3 * E, 1567.98, 0.25), (G0 + 7 * E, 1318.51, -0.25), (G0 + 11 * E, 1760.0, 0.25), (G0 + 15 * E, 1567.98, -0.25),
                   (G0 + 19 * E, 1760.0, 0.25), (G0 + 23 * E, 2093.0, -0.25), (G0 + 27 * E, 2093.0, 0.2)]:
    add(mel, bell(f, dur=0.8, amp=0.08, tau=0.25), t0, pan=pan)

# 드럼: 비트 1·3 킥, 비트 2·4 스냅, 8분 셰이커
for bi, tb in enumerate(BEATS[:-1]):
    in_bar = bi % 4
    if in_bar in (0, 2):
        add(drum, kick(amp=0.56), tb)
    else:
        add(drum, snap(amp=0.30, lo=1000, hi=4200), tb, pan=0.06)
for i in range(24):
    t0 = G0 + i * E
    if t0 > 10.45: break
    add(drum, shaker(amp=0.11 if i % 2 == 0 else 0.065), t0, pan=0.36)
    if i % 4 == 2:
        add(drum, shaker(amp=0.045), t0 + Q, pan=-0.36)
# 7.6 컷 임팩트 + 8.5 이후는 박수 강조
add(fx, thud(amp=0.42), 7.6, pan=-0.12)
add(fx, swell(dur=0.7, amp=0.18), 7.24, pan=0.05)
add(fx, whoosh(dur=0.20, amp=0.12, f0=700, f1=2600, rising=False), 7.5, pan=-0.05)
for t0 in [8.5, 8.5 + B, 8.5 + 2 * B]:
    add(fx, snap(amp=0.17, lo=700, hi=2600), t0, pan=-0.22)  # 메이커 손뼉
    add(fx, thud(amp=0.10), t0, pan=-0.22)

# ================= SFX: 컷/토큰 행진/포털 =================
# 2.5 컷 진입
add(fx, whoosh(dur=0.34, amp=0.22, f0=400, f1=3000), 2.32, pan=0.0)
add(fx, kick(amp=0.32), 2.5)
add(fx, swell(dur=0.5, amp=0.12), 2.5, pan=0.1)
# 토큰 런치 팝 (2.5–4.0) + 착지/행진 틱 (3Hz)
launch = [(2.50, 460, -0.3), (2.62, 520, 0.22), (2.76, 585, -0.12), (2.92, 650, 0.28), (3.08, 720, -0.24),
          (3.26, 610, 0.16), (3.46, 680, -0.18), (3.68, 760, 0.24), (3.90, 820, -0.12), (4.08, 700, 0.12)]
for t0, f0, pan in launch:
    add(fx, boing(f0=f0, f1=170, dur=0.22, amp=0.13), t0, pan=pan)
for i in range(7):
    t0 = 2.56 + i * (E / 2) * 2  # 3Hz
    add(fx, tick(f=1150 if i % 2 == 0 else 1450, amp=0.085), t0, pan=-0.42 if i % 2 == 0 else 0.42)
for i in range(6):
    t0 = 3.05 + i / 3.0
    if t0 > 4.35: break
    add(fx, tick(f=900 + (i % 3) * 140, amp=0.055, dur=0.05), t0, pan=0.3 * np.sin(i * 1.7))
# 포털 열림: 라이저 + 상승 벨 + 신비 패드
add(fx, riser(dur=0.72, amp=0.20, f0=280, f1=5600), 4.36, pan=0.18)
for i, f in enumerate([523.25, 659.25, 783.99, 987.77, 1174.66, 1318.51, 1567.98]):
    add(fx, bell(f, dur=0.9, amp=0.075 + 0.008 * i, tau=0.30), 4.58 + i * 0.105, pan=-0.3 + 0.1 * i)
add(amb, pad([523.25, 659.25, 783.99, 987.77, 1318.51], 1.3, amp=0.18, attack=0.25, release=0.55), 4.86)
# 5.583 버스트
add(fx, boing(f0=760, f1=120, dur=0.34, amp=0.36), 67 / 12, pan=0.05)
add(fx, thud(amp=0.38), 67 / 12)
spark_notes = [1046.5, 1174.66, 1318.51, 1567.98, 1760.0, 2093.0, 2349.32, 2637.02, 3135.96]
for k in range(22):
    dt = 0.02 + k * 0.034 + rng.uniform(-0.01, 0.01)
    f = float(rng.choice(spark_notes)) * float(rng.choice([1.0, 1.0, 1.5]))
    add(fx, bell(f, dur=0.55, amp=float(rng.uniform(0.045, 0.10)), tau=0.16), 67 / 12 + dt, pan=float(rng.uniform(-0.65, 0.65)))
# 마스코트 팝 3연타 (5.667 / 5.833 / 6.0) + 착지 (6.167 / 6.333 / 6.5)
for i, (t0, f, pan) in enumerate([(68 / 12, 523.25, -0.28), (70 / 12, 659.25, 0.05), (72 / 12, 783.99, 0.33)]):
    add(fx, boing(f0=560 + i * 70, f1=165 + i * 15, dur=0.28, amp=0.34), t0, pan=pan)
    add(fx, bell(f, dur=0.8, amp=0.13, tau=0.22), t0 + 0.03, pan=pan)
for i, (t0, pan) in enumerate([(74 / 12, -0.12), (76 / 12, 0.26), (78 / 12, -0.3)]):
    add(fx, thud(amp=0.32), t0, pan=pan)
# 민트 스핀 스위시 (7.0–7.5)
add(fx, whoosh(dur=0.48, amp=0.13, f0=450, f1=2400), 84 / 12, pan=-0.3)

# ================= 피날레/엔드카드 =================
# 9.33 환호 상승 반짝임
for i, f in enumerate([1046.5, 1318.51, 1567.98, 2093.0, 2637.02, 3135.96]):
    add(fx, bell(f, dur=0.9, amp=0.06 + 0.01 * i, tau=0.28), 112 / 12 + i * 0.09, pan=-0.4 + 0.16 * i)
add(fx, swell(dur=0.85, amp=0.16), 9.68, pan=0.05)
# 10.5 엔드카드 스팅어 (그루브 컷 → C 메이저 종지 + 도트매트릭스 차임)
add(fx, kick(amp=0.35), 10.5)
add(harm, pad([130.81, 196.0, 261.63, 329.63, 392.0, 523.25, 659.25, 783.99], 1.45, amp=0.34, attack=0.02, release=0.7), 10.5)
add(harm, ep([523.25, 659.25, 783.99, 1046.5], dur=1.3, amp=0.30, tau=0.55), 10.5)
for i, (dt, f, pan) in enumerate([(0.0, 1046.5, -0.25), (0.11, 1318.51, 0.0), (0.22, 1567.98, 0.25), (0.36, 2093.0, 0.0), (0.55, 1567.98, -0.18)]):
    add(fx, bell(f, dur=1.3, amp=0.14 - 0.012 * i, tau=0.40), 10.5 + dt, pan=pan)
# 엔드카드 뒤 잔잔한 뮤직박스 마무리
for dt, f, pan in [(0.42, 1318.51, 0.15), (0.72, 1046.5, -0.15), (1.02, 783.99, 0.1)]:
    add(mel, pluck(f, dur=1.1, amp=0.22, tau=0.5), 10.5 + dt, pan=pan)
# 7.95–8.2 감탄 반짝임
for dt, f, pan in [(7.70, 1567.98, -0.3), (7.86, 2093.0, 0.25), (8.02, 1760.0, -0.1)]:
    add(fx, bell(f, dur=0.8, amp=0.055, tau=0.25), dt, pan=pan)

# ================= 리버브/마스터 =================
def make_ir(decay=0.55, length=1.4, pre=0.012):
    n = int(length * SR); t = np.arange(n) / SR
    ir = rng.standard_normal((n, 2)) * np.exp(-t / decay)[:, None]
    ir = np.cumsum(ir, axis=0)
    ir = ir - np.linspace(0, 1, n)[:, None] * ir[-1]
    ir = np.diff(ir, axis=0, prepend=0)
    ir[:int(pre * SR)] = 0
    ir = ir / np.sqrt((ir ** 2).sum(axis=0, keepdims=True))
    return ir

def convolve_stereo(x, ir):
    L = len(x) + len(ir) - 1
    out = np.zeros((L, 2))
    for c in range(2):
        out[:, c] = np.fft.irfft(np.fft.rfft(x[:, c], L) * np.fft.rfft(ir[:, c], L), L)
    return out[:len(x)]

ir = make_ir()
wet_mel = convolve_stereo(mel, ir) * 0.24
wet_fx = convolve_stereo(fx, ir) * 0.26
wet_harm = convolve_stereo(harm, ir) * 0.18
wet_amb = convolve_stereo(amb, ir) * 0.25
wet_drum = convolve_stereo(drum, ir) * 0.05
mix = mel + harm + fx + drum + amb + wet_mel + wet_fx + wet_harm + wet_amb + wet_drum

for c in range(2):
    X = np.fft.rfft(mix[:, c]); f = np.fft.rfftfreq(N, 1 / SR)
    X[f < 28] *= 0.0
    mix[:, c] = np.fft.irfft(X, N)

peak = np.abs(mix).max()
mix = mix / peak * 0.94
mix = np.tanh(mix * 1.12) / np.tanh(1.12)
t = np.arange(N) / SR
fade = np.clip(t / 0.08, 0, 1) * np.clip((DUR - 0.10 - t) / 0.45, 0, 1)
mix *= fade[:, None]
mix = mix / np.abs(mix).max() * 0.89

out = 'out/clay_night.wav'
pcm = (np.clip(mix, -1, 1) * 32767.0).astype(np.int16)
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
rms = np.sqrt((mix ** 2).mean())
print(f'wrote {out} frames={N} peak={np.abs(mix).max():.3f} rms={rms:.3f} ({20*np.log10(rms):.1f} dBFS)')
for a, b in [(0, 2.5), (2.5, 5.0), (5.0, 7.6), (7.6, 10.5), (10.5, 12.0)]:
    seg = mix[int(a * SR):int(b * SR)]
    print(f'  {a:.1f}-{b:.1f}s rms={20*np.log10(np.sqrt((seg**2).mean())+1e-9):.1f} dBFS peak={np.abs(seg).max():.2f}')
