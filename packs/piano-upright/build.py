#!/usr/bin/env python3
# SPDX-FileCopyrightText: Conceptual Machines
# SPDX-License-Identifier: GPL-3.0-or-later
"""Builds piano-upright-v<version>.zip from the Freesound pack 17088 as downloaded.

Usage: build.py <downloaded pack folder> <output folder>
Needs numpy and soundfile (libsndfile with FLAC).
"""
import json, re, sys, zipfile
from pathlib import Path

import numpy as np
import soundfile as sf

VERSION = 1
# The files are numbered from 9 (A0); each sounds an octave above its name, so its MIDI note
# is its number plus 12 (measured, and confirmed by the recordist on Freesound).
NOTE_OFFSET = 12
MAX_SECONDS = 20.0
FADE_SECONDS = 0.3
PRE_ROLL = 0.005
MAX_GAIN_DB = 9.0


def note_of(path):
    return int(re.search(r"__(\d+)-", path.name).group(1)) + NOTE_OFFSET


def fundamental(mono, sr, onset, note):
    """The fundamental by a stiff-string fit f_k = k f0 sqrt(1 + B k^2), over more partials each pass."""
    seg = mono[onset + int(0.1 * sr):onset + int(1.1 * sr)]
    n = 1 << 19
    spectrum = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n))
    freqs = np.fft.rfftfreq(n, 1 / sr)
    db = 20 * np.log10(spectrum + 1e-12)
    f0, b = 440.0 * 2 ** ((note - 69) / 12), 0.0
    for top in (3, 6, 10, 14):
        ks, fs = [], []
        for k in range(1, top + 1):
            centre = k * f0 * np.sqrt(1 + b * k * k)
            if centre > 0.45 * sr:
                break
            band = (freqs > centre * 2 ** (-0.5 / 12)) & (freqs < centre * 2 ** (0.5 / 12))
            wide = (freqs > centre * 2 ** (-2 / 12)) & (freqs < centre * 2 ** (2 / 12))
            i = np.argmax(np.where(band, db, -np.inf))
            if db[i] - np.median(db[wide]) < 15:
                continue
            ks.append(k)
            fs.append(freqs[i])
        if len(ks) == 1:
            f0 = fs[0] / ks[0] / np.sqrt(1 + b * ks[0] ** 2)
        elif len(ks) > 1:
            k2 = np.array(ks, float) ** 2
            y = (np.array(fs) / np.array(ks)) ** 2
            slope, intercept = np.polyfit(k2, y, 1)
            f0, b = np.sqrt(intercept), max(0.0, slope / intercept)
    return f0


def stretch_cents(note):
    """A piano's stretched tuning against equal temperament: flat in the bass, sharp in the treble."""
    if note < 60:
        return -25.0 * ((60 - note) / 39) ** 2
    if note > 72:
        return 25.0 * ((note - 72) / 36) ** 2
    return 0.0


def envelope_db(mono, sr, hop=0.05):
    h = int(hop * sr)
    frames = len(mono) // h
    rms = np.sqrt(np.mean(mono[:frames * h].reshape(frames, h) ** 2, axis=1))
    return 20 * np.log10(rms + 1e-12), h


def main(src, out):
    src, out = Path(src), Path(out)
    files = sorted(src.glob("*.aiff"), key=note_of)
    assert len(files) == 88, f"expected 88 recordings, found {len(files)}"
    stage = out / f"piano-upright-v{VERSION}"
    stage.mkdir(parents=True, exist_ok=True)

    measured = []
    for path in files:
        audio, sr = sf.read(path, always_2d=True)
        mono = audio.mean(axis=1)
        peak = np.abs(mono).max()
        onset = int(np.argmax(np.abs(mono) > 0.05 * peak))
        start = max(0, onset - int(PRE_ROLL * sr))
        env, hop = envelope_db(mono[start:], sr)
        floor = np.median(env[-max(1, int(1.0 / 0.05)):])
        cut = max(env.max() - 60.0, floor + 6.0)
        below = np.nonzero(env[::-1] > cut)[0]
        length = (len(env) - below[0]) * hop if len(below) else len(env) * hop
        length = min(length + int(FADE_SECONDS * sr), int(MAX_SECONDS * sr), len(mono) - start)
        clip = audio[start:start + length].copy()
        fade = int(FADE_SECONDS * sr)
        clip[-fade:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fade)))[:, None]
        note = note_of(path)
        f0 = fundamental(mono, sr, onset, note)
        loud = 20 * np.log10(np.sqrt(np.mean(mono[onset:onset + int(0.5 * sr)] ** 2)) + 1e-12)
        measured.append(dict(path=path, note=note, clip=clip, sr=sr, f0=f0, loud=loud))

    notes = np.array([m["note"] for m in measured], float)
    loud = np.array([m["loud"] for m in measured])
    trend = np.polyval(np.polyfit(notes, loud, 3), notes)

    samples = []
    for m, t in zip(measured, trend):
        name = f"{m['note']:03d}.flac"
        sf.write(stage / name, m["clip"], m["sr"], subtype="PCM_16", format="FLAC", compression_level=1.0)
        equal = 440.0 * 2 ** ((m["note"] - 69) / 12)
        samples.append({
            "file": name,
            "rootNote": m["note"],
            "lowNote": m["note"],
            "highNote": m["note"],
            "tuneCents": round(stretch_cents(m["note"]) - 1200 * np.log2(m["f0"] / equal), 1),
            "gainDb": round(float(np.clip(t - m["loud"], -MAX_GAIN_DB, MAX_GAIN_DB)), 1),
            "source": f"https://freesound.org/s/{m['path'].name.split('__')[0]}/",
        })

    pack = {
        "id": "piano-upright",
        "version": VERSION,
        "name": "Upright Piano",
        "license": "CC0-1.0",
        "source": "https://freesound.org/people/beskhu/packs/17088/",
        "samples": samples,
    }
    (stage / "pack.json").write_text(json.dumps(pack, indent=2) + "\n")

    archive = out / f"piano-upright-v{VERSION}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_STORED) as z:
        for f in sorted(stage.iterdir()):
            info = zipfile.ZipInfo(f.name, date_time=(2026, 1, 1, 0, 0, 0))
            info.external_attr = 0o644 << 16
            z.writestr(info, f.read_bytes())
    print(archive, archive.stat().st_size)


if __name__ == "__main__":
    main(*sys.argv[1:3])
