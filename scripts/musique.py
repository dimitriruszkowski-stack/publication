#!/usr/bin/env python3
"""Génère la musique de fond du compte : composition originale, 100 % produite par ce script.

Aucun échantillon externe : batterie, basse et accords sont synthétisés ici.
Licence : CC0 (domaine public), voir musique/LICENCES.md.
Sortie : musique/fond-energique.wav (stéréo, 44,1 kHz, ~64 s, boucle de 8 mesures à 124 BPM).
"""
import wave
from pathlib import Path
import numpy as np

SR = 44100
BPM = 124
BEAT = 60 / BPM
BAR = 4 * BEAT
N_BARS = 32
DUREE = N_BARS * BAR
rng = np.random.default_rng(2027)
t_all = np.arange(int(DUREE * SR)) / SR
L = np.zeros_like(t_all)
R = np.zeros_like(t_all)


def place(sig, start, gain_l=1.0, gain_r=1.0):
    i = int(start * SR)
    j = min(len(L), i + len(sig))
    L[i:j] += sig[: j - i] * gain_l
    R[i:j] += sig[: j - i] * gain_r


def env(n, a=0.005, d=0.2):
    t = np.arange(n) / SR
    e = np.minimum(1, t / a) * np.exp(-t / d)
    return e


def kick():
    n = int(0.35 * SR); t = np.arange(n) / SR
    f = 50 + 110 * np.exp(-t * 30)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 7) * 0.9


def snare():
    n = int(0.25 * SR); t = np.arange(n) / SR
    noise = rng.standard_normal(n) * np.exp(-t * 18)
    tone = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 25)
    return (noise * 0.35 + tone * 0.3)


def hat(open_=False):
    n = int((0.18 if open_ else 0.05) * SR); t = np.arange(n) / SR
    x = rng.standard_normal(n)
    x = np.diff(np.concatenate([[0], x]))  # passe-haut grossier
    return x * np.exp(-t * (12 if open_ else 60)) * 0.12


def note_hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def saw(f, dur, d=0.25, amp=0.25):
    n = int(dur * SR); t = np.arange(n) / SR
    x = 2 * ((t * f) % 1) - 1
    # léger filtrage passe-bas par moyenne glissante
    k = 6
    x = np.convolve(x, np.ones(k) / k, mode="same")
    return x * env(n, 0.003, d) * amp


def pad(freqs, dur, amp=0.07):
    n = int(dur * SR); t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t) for f in freqs)
    e = np.minimum(1, t / 0.15) * np.minimum(1, (dur - t) / 0.2)
    return x * e * amp


# Progression la mineur pop : Am - F - C - G (une mesure chacun)
prog = [(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [48, 52, 55, 60]), (55, [55, 59, 62])]
K, S, H, HO = kick(), snare(), hat(), hat(True)
for b in range(N_BARS):
    t0 = b * BAR
    section = b // 8  # 0 intro, 1 couplet, 2 refrain, 3 refrain+
    root, chord = prog[b % 4]
    # batterie
    for q in range(4):
        if section > 0 or q in (0, 2):
            place(K, t0 + q * BEAT)
        if section > 0 and q in (1, 3):
            place(S, t0 + q * BEAT, 0.9, 1.0)
        for e in range(2):
            place(HO if (e == 1 and section >= 2) else H, t0 + q * BEAT + e * BEAT / 2, 0.7, 1.0)
    # basse en croches
    for e in range(8):
        if section == 0 and e % 2:
            continue
        oct_ = 12 if (e in (3, 7) and section >= 2) else 0
        place(saw(note_hz(root - 12 + oct_), BEAT / 2, 0.12, 0.22), t0 + e * BEAT / 2)
    # nappe d'accords
    place(pad([note_hz(m) for m in chord], BAR), t0, 1.0, 0.85)
    # arpège lead au refrain
    if section >= 2:
        motif = [0, 1, 2, 1, 2, 3 % len(chord), 2, 1]
        for e, k in enumerate(motif):
            m = chord[k % len(chord)] + 12
            place(saw(note_hz(m), BEAT / 2, 0.1, 0.1), t0 + e * BEAT / 2, 0.75, 1.0)

st = np.stack([L, R], axis=1)
# fondu d'entrée et de sortie
f = int(0.5 * SR)
st[:f] *= np.linspace(0, 1, f)[:, None]
st[-2 * f:] *= np.linspace(1, 0, 2 * f)[:, None]
st = np.tanh(st * 1.2)  # saturation douce
st /= np.max(np.abs(st)) / 0.89
out = Path(__file__).resolve().parent.parent / "musique" / "fond-energique.wav"
with wave.open(str(out), "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype("<i2").tobytes())
print(f"✓ {out} ({DUREE:.1f} s)")
