"""Voiceover (edge-tts neural voices, normal 1x by default) and the
procedural music/SFX mix, ducked under the voice. No audio assets needed."""
from __future__ import annotations

import asyncio
import os
import subprocess
import wave
from pathlib import Path

import numpy as np

from .config import ProjectConfig

SR = 48000


def _synth_line(text: str, voice: str, rate: str, out_mp3: Path) -> None:
    try:
        import edge_tts
        import edge_tts.communicate as _ec
        # Behind TLS-intercepting proxies the bundled CA store may not
        # verify; prefer the system CA bundle when one is available.
        import ssl
        cafile = os.environ.get("SSL_CERT_FILE") or \
            "/etc/ssl/certs/ca-certificates.crt"
        if os.path.exists(cafile):
            _ec.SSL_CTX = ssl.create_default_context(cafile=cafile)
    except ImportError as exc:
        raise RuntimeError(
            "edge-tts is not installed. Run: pip install edge-tts "
            "(or use --demo-voice for an offline smoke render)") from exc

    async def run() -> None:
        comm = edge_tts.Communicate(
            text, voice, rate=rate,
            proxy=os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY"))
        await comm.save(str(out_mp3))

    asyncio.run(run())


def _decode_wav(mp3: Path, wav: Path) -> np.ndarray:
    # Trim the silence padding TTS engines add at both ends of a line,
    # so scene timing tracks the actual speech.
    trim = ("silenceremove=start_periods=1:start_threshold=-45dB:"
            "start_silence=0.05,areverse,"
            "silenceremove=start_periods=1:start_threshold=-45dB:"
            "start_silence=0.05,areverse")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp3),
                    "-af", trim, "-ar", str(SR), "-ac", "1", str(wav)],
                   check=True)
    with wave.open(str(wav)) as w:
        data = np.frombuffer(w.readframes(w.getnframes()),
                             dtype=np.int16).astype(np.float32) / 32768
    return data


def synthesize_voice(cfg: ProjectConfig, workdir: Path,
                     demo: bool = False) -> list[np.ndarray]:
    """One mono float32 clip per line. demo=True makes soft placeholder
    tones (offline smoke tests only — not a real voice)."""
    clips = []
    for i, line in enumerate(cfg.lines, 1):
        if demo:
            seconds = max(1.6, len(line.say.split()) / 2.4)
            t = np.arange(int(seconds * SR)) / SR
            clips.append((0.12 * np.sin(2 * np.pi * 220 * t)
                          * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t))
                          ).astype(np.float32))
            continue
        mp3 = workdir / f"line{i}.mp3"
        _synth_line(line.say, cfg.voice, cfg.voice_rate, mp3)
        clips.append(_decode_wav(mp3, workdir / f"line{i}.wav"))
    return clips


def _music(total: float) -> np.ndarray:
    """Gentle Am-F-C-G arpeggio + bass + kick, generated from sine waves."""
    n = int(total * SR)
    music = np.zeros(n, dtype=np.float32)
    roots = [110.0, 87.31, 130.81, 98.0]
    beat, bar = 60 / 112, 60 / 112 * 4
    for b in range(int(total / bar) + 1):
        root, t0 = roots[b % 4], b * bar
        for k, mult in enumerate([2, 3, 4, 6, 4, 3, 2, 3]):
            i, length = int((t0 + k * beat / 2) * SR), int(0.42 * SR)
            if i >= n:
                break
            seg = np.arange(min(length, n - i)) / SR
            music[i:i + len(seg)] += (0.055 * np.sin(2 * np.pi * root * mult * seg)
                                      * np.exp(-seg * 7))
        i, length = int(t0 * SR), int(bar * SR)
        if i < n:
            seg = np.arange(min(length, n - i)) / SR
            music[i:i + len(seg)] += (0.07 * np.sin(2 * np.pi * root / 2 * seg)
                                      * (0.7 + 0.3 * np.sin(2 * np.pi * seg / bar)))
    for b in range(int(total / beat) + 1):
        i, length = int(b * beat * SR), int(0.16 * SR)
        if i >= n:
            break
        seg = np.arange(min(length, n - i)) / SR
        freq = 120 * np.exp(-seg * 18) + 45
        music[i:i + len(seg)] += (0.16 * np.sin(2 * np.pi * np.cumsum(freq) / SR)
                                  * np.exp(-seg * 22))
    return music


def mix_audio(clips: list[np.ndarray], starts: list[float],
              total: float, out_wav: Path) -> Path:
    """Voice + ducked procedural music + scene pops/booms -> stereo WAV."""
    voice = np.zeros(int(total * SR), dtype=np.float32)
    for start, clip in zip(starts, clips):
        i = int(start * SR)
        voice[i:i + len(clip)] += clip[:max(0, len(voice) - i)]

    music = _music(total)
    env = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode="same")
    music *= 1 - 0.55 * np.clip(env * 6, 0, 1)  # duck under speech

    sfx = np.zeros_like(voice)

    def tone(at: float, f0: float, f1: float, dur: float, amp: float) -> None:
        i, length = int(at * SR), int(dur * SR)
        if i >= len(sfx):
            return
        seg = np.arange(min(length, len(sfx) - i)) / SR
        freq = f0 + (f1 - f0) * seg / dur
        sfx[i:i + len(seg)] += (amp * np.sin(2 * np.pi * np.cumsum(freq) / SR)
                                * np.exp(-seg * 6))

    for start, clip in zip(starts, clips):
        tone(start, 500, 900, 0.18, 0.10)                       # scene pop
        tone(start + len(clip) / SR * 0.8, 160, 55, 0.5, 0.22)  # reveal boom

    mix = np.clip(voice * 0.95 + music + sfx, -0.98, 0.98)
    fade = int(0.4 * SR)
    mix[-fade:] *= np.linspace(1, 0, fade)
    stereo = np.stack([mix, mix], axis=1)
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((stereo * 32767).astype(np.int16).tobytes())
    return out_wav
