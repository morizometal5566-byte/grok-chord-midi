#!/usr/bin/env python3
"""chordmidi - roman-numeral chord progressions to MIDI, with an optional Grok mood mode.

Offline:  python chordmidi.py --key C --prog "I V vi IV" -o pop.mid
Mood:     python chordmidi.py --mood "rainy night city pop" -o mood.mid
          (uses Grok when XAI_API_KEY is set, otherwise a built-in mood table)
"""
from __future__ import annotations

import argparse
import re
import sys

import grok_client
import midi

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
FLATS = {"Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#", "Bb": "A#"}
SCALES = {"major": [0, 2, 4, 5, 7, 9, 11], "minor": [0, 2, 3, 5, 7, 8, 10]}
ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7}
QUALITIES = {
    "maj": [0, 4, 7], "min": [0, 3, 7], "dim": [0, 3, 6], "aug": [0, 4, 8],
    "7": [0, 4, 7, 10], "maj7": [0, 4, 7, 11], "m7": [0, 3, 7, 10], "m7b5": [0, 3, 6, 10],
    "dim7": [0, 3, 6, 9], "sus2": [0, 2, 7], "sus4": [0, 5, 7], "add9": [0, 4, 7, 14], "madd9": [0, 3, 7, 14],
}
TOKEN_RE = re.compile(r"^(?P<acc>[b#]?)(?P<rn>VII|vii|III|iii|IV|iv|VI|vi|II|ii|V|v|I|i)"
                      r"(?P<q>°7|ø7|°|ø|\+|maj7|M7|m7b5|7|sus2|sus4|add9|dim7|dim|aug)?$")

MOOD_TABLE = {
    "happy": ("major", "I V vi IV"), "bright": ("major", "I IV vi V"), "sad": ("minor", "i bVI bIII bVII"),
    "melancholy": ("major", "vi IV I V"), "epic": ("minor", "i bVI bIII bVII"), "dark": ("minor", "i iv bVI V7"),
    "chill": ("major", "IVmaj7 iii7 vi7 V7"), "jazzy": ("major", "ii7 V7 Imaj7 vi7"), "city pop": ("major", "IVmaj7 V7 iii7 vi7"),
    "lofi": ("major", "ii7 V7 Imaj7 Imaj7"), "dreamy": ("major", "Imaj7 IVmaj7 Imaj7 IVmaj7"), "tense": ("minor", "i bII i V7"),
    "anime": ("major", "IVmaj7 V7 iii7 vi7"), "edm": ("minor", "i bVI bIII bVII"), "nostalgic": ("major", "I iii IV iv"),
}
MOOD_JA = {"明るい": "happy", "悲しい": "sad", "切ない": "melancholy", "壮大": "epic", "暗い": "dark", "チル": "chill",
           "ジャズ": "jazzy", "シティポップ": "city pop", "ローファイ": "lofi", "夢": "dreamy", "緊張": "tense",
           "アニソン": "anime", "懐かしい": "nostalgic", "夜": "city pop", "雨": "melancholy"}


def parse_key(key: str) -> int:
    k = key.strip()
    k = k[0].upper() + k[1:]
    k = FLATS.get(k, k)
    if k not in NOTE_NAMES:
        raise ValueError(f"unknown key: {key}")
    return NOTE_NAMES.index(k)


def chord_from_roman(token: str, key_pc: int, mode: str) -> tuple[str, list[int]]:
    """Return (chord name, pitch classes relative to C=0 as absolute semitone offsets)."""
    m = TOKEN_RE.match(token.strip())
    if not m:
        raise ValueError(f"cannot parse chord token: {token!r}")
    rn, q, acc = m.group("rn"), m.group("q") or "", m.group("acc")
    degree = ROMAN[rn.lower()]
    # Accidentals are relative to the MAJOR scale (bVII = flat seven), like most DAW chord tools.
    base_scale = SCALES["major"] if acc else SCALES[mode]
    root = (key_pc + base_scale[degree - 1] + (-1 if acc == "b" else 1 if acc == "#" else 0)) % 12
    upper = rn.isupper()
    if q in ("°", "dim"):
        quality = "dim"
    elif q in ("°7", "dim7"):
        quality = "dim7"
    elif q in ("ø", "ø7", "m7b5"):
        quality = "m7b5"
    elif q in ("+", "aug"):
        quality = "aug"
    elif q in ("maj7", "M7"):
        quality = "maj7"
    elif q == "7":
        quality = "7" if upper else "m7"
    elif q in ("sus2", "sus4"):
        quality = q
    elif q == "add9":
        quality = "add9" if upper else "madd9"
    else:
        quality = "maj" if upper else "min"
    suffix = {"maj": "", "min": "m", "madd9": "madd9"}.get(quality, quality)
    return NOTE_NAMES[root] + suffix, [root + i for i in QUALITIES[quality]]


def voice_lead(chords: list[list[int]], center: int = 60) -> list[list[int]]:
    """Choose inversions that minimise movement between chords (close voicing around `center`)."""
    voiced, prev = [], None
    for pcs in chords:
        candidates = []
        n = len(pcs)
        for inv in range(n):
            notes = [p + (12 if i < inv else 0) for i, p in enumerate(pcs)]
            notes = sorted(notes)
            for shift in range(-24, 25, 12):
                cand = [x + center - 12 + shift for x in notes]
                if 48 <= min(cand) and max(cand) <= 84:
                    candidates.append(cand)
        if prev is None:
            best = min(candidates, key=lambda c: abs(sum(c) / len(c) - center))
        else:
            pmean = sum(prev) / len(prev)
            best = min(candidates, key=lambda c: sum(min(abs(x - y) for y in prev) for x in c) + abs(sum(c) / len(c) - pmean) * 0.5)
        voiced.append(best)
        prev = best
    return voiced


def offline_mood(mood: str) -> tuple[str, str, str]:
    text = mood.lower()
    for ja, en in MOOD_JA.items():
        if ja in mood:
            text += " " + en
    for name, (mode, prog) in MOOD_TABLE.items():
        if name in text:
            return mode, prog, f"built-in preset '{name}'"
    return "major", MOOD_TABLE["happy"][1], "built-in default (no mood keyword matched)"


GROK_PROMPT = (
    "You are a songwriting assistant. Suggest ONE chord progression for the mood below. "
    "Reply with JSON only: {\"key\": \"C\", \"mode\": \"major|minor\", \"progression\": [\"I\", \"V\", \"vi\", \"IV\"], "
    "\"bpm\": 100, \"explanation\": \"one or two sentences\"}. Use 4-8 roman numerals. Allowed suffixes: "
    "maj7, 7, sus2, sus4, add9, dim, aug, °, ø; prefix b or # for borrowed chords (e.g. bVII). Mood: "
)


def grok_mood(mood: str, model: str | None = None) -> dict:
    reply = grok_client.chat([{"role": "user", "content": GROK_PROMPT + mood}], model=model)
    data = grok_client.extract_json(reply)
    prog = data.get("progression")
    if isinstance(prog, str):
        prog = prog.split()
    if not isinstance(prog, list) or not 1 <= len(prog) <= 16:
        raise ValueError("Grok reply had no usable progression")
    mode = data.get("mode", "major") if data.get("mode") in SCALES else "major"
    key = str(data.get("key", "C"))
    for tok in prog:
        chord_from_roman(str(tok), parse_key(key), mode)  # validate every token
    bpm = data.get("bpm")
    bpm = float(bpm) if isinstance(bpm, (int, float)) and 40 <= bpm <= 240 else None
    return {"key": key, "mode": mode, "progression": " ".join(map(str, prog)), "bpm": bpm,
            "explanation": str(data.get("explanation", ""))[:500]}


def build_midi(names_pcs, bpm: float, beats_per_chord: float, repeat: int, bass: bool, ppq: int = 480):
    voiced = voice_lead([pcs for _, pcs in names_pcs])
    meta = midi.Track("chordmidi")
    meta.tempo(0, bpm)
    meta.time_signature(0)
    chords = midi.Track("Chords")
    bassline = midi.Track("Bass")
    length = int(beats_per_chord * ppq)
    tick = 0
    for _ in range(repeat):
        for (name, pcs), notes in zip(names_pcs, voiced):
            chords.meta(tick, 0x06, name.encode())  # marker with chord name
            for n in notes:
                chords.note(tick, length - 10, n, 90, channel=0)
            if bass:
                root = 36 + pcs[0] % 12
                bassline.note(tick, length - 10, root, 100, channel=1)
            tick += length
    tracks = [meta, chords] + ([bassline] if bass else [])
    return midi.build(tracks, ppq)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Roman numeral chord progressions -> MIDI (optional Grok mood mode)")
    p.add_argument("--key", default=None, help="key, e.g. C, F#, Bb (default C)")
    p.add_argument("--mode", choices=list(SCALES), default=None)
    p.add_argument("--prog", help='progression, e.g. "I V vi IV" or "ii7 V7 Imaj7"')
    p.add_argument("--mood", help="describe a mood (Japanese or English); uses Grok if XAI_API_KEY is set")
    p.add_argument("--offline", action="store_true", help="never call the Grok API")
    p.add_argument("--model", help="Grok model (default: $XAI_MODEL or grok-4.7)")
    p.add_argument("--bpm", type=float, default=None)
    p.add_argument("--beats", type=float, default=4, help="beats per chord (default 4 = one bar)")
    p.add_argument("--repeat", type=int, default=2)
    p.add_argument("--no-bass", action="store_true")
    p.add_argument("-o", "--out", default="progression.mid")
    a = p.parse_args(argv)

    key, mode, prog, bpm, note = a.key or "C", a.mode or "major", a.prog, a.bpm, ""
    if not prog and not a.mood:
        prog = "I V vi IV"
    if a.mood and not prog:
        result = None
        if not a.offline and grok_client.has_key():
            try:
                result = grok_mood(a.mood, a.model)
                note = "Grok: " + result["explanation"]
            except (grok_client.GrokUnavailable, ValueError) as exc:
                print(f"[info] Grok unavailable ({exc}); using built-in moods", file=sys.stderr)
        if result:
            key = a.key or result["key"]
            mode = a.mode or result["mode"]
            prog = result["progression"]
            bpm = bpm or result["bpm"]
        else:
            mode_o, prog, note = offline_mood(a.mood)
            mode = a.mode or mode_o
            if not grok_client.has_key() and not a.offline:
                note += " (set XAI_API_KEY for Grok suggestions)"
    try:
        kpc = parse_key(key)
        names_pcs = [chord_from_roman(t, kpc, mode) for t in prog.split()]
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    data = build_midi(names_pcs, bpm or 100, a.beats, max(1, a.repeat), not a.no_bass)
    with open(a.out, "wb") as fh:
        fh.write(data)
    print(f"key {NOTE_NAMES[kpc]} {mode} | {prog}")
    print("chords: " + " - ".join(n for n, _ in names_pcs))
    if note:
        print(note)
    print(f"wrote {a.out} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
