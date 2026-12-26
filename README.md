# shorts-forge

Forge faceless explainer Shorts from a JSON script — neural voiceover,
pure-code animation, bold captions, procedural music. No camera, no stock
footage, no AI-video credits.

![Example cover: Roz ₹1 Lakh kharch karo toh ₹100 Crore](assets/example-cover.jpg)

You write the lines and pick a scene per line; shorts-forge speaks them with
a neural voice at normal 1x speed, animates 1080×1920 scenes in code
(Pillow), mixes generated background music ducked under the voice, and
exports a finished MP4 plus a vertical cover image.

## Quickstart

Requirements: Python 3.10+ and [ffmpeg](https://ffmpeg.org/) on your PATH.

```bash
git clone https://github.com/<your-username>/shorts-forge.git
cd shorts-forge
pip install -r requirements.txt

PYTHONPATH=src python -m shorts_forge build examples/wealth-scale.json \
    -o output.mp4 --cover cover.jpg
```

Or install it as a package:

```bash
pip install .
shorts-forge build examples/wealth-scale.json -o output.mp4 --cover cover.jpg
```

Offline smoke test (placeholder tones instead of a real voice):

```bash
PYTHONPATH=src python -m shorts_forge build examples/wealth-scale.json \
    --demo-voice -o smoke.mp4
```

## The example: wealth scale

`examples/wealth-scale.json` answers *"Roz ₹1 lakh kharch karo, toh ₹100
crore kab khatam hoga?"* — ₹1 crore lasts 100 days, ₹10 crore 1,000 days
(2.7 years), ₹100 crore 10,000 days (27.4 years). Money towers grow, day
counters race, and the punchline lands: the rich vs super-rich gap is time,
not money. Branding, amounts, tiers, voice and every line come from the
config — change them and forge your own.

## Config format

```json
{
  "title": "My video title",
  "brand": "My Channel",
  "tagline": "One line every day",
  "daily_label": "₹1 LAKH",
  "symbol": "₹",
  "voice": { "name": "hi-IN-SwaraNeural", "rate": "+0%" },
  "tiers": [
    { "label": "₹1 CRORE", "short": "₹1 Cr", "days": 100 }
  ],
  "lines": [
    {
      "scene": "hook",
      "say": "सोचिए, अगर रोज़ एक लाख रुपये खर्च करें…",
      "captions": [
        { "at": 0.0, "text": "Roz ₹1 LAKH kharch karo..." },
        { "at": 0.45, "text": "toh kab khatam hoga?", "accent": true }
      ]
    }
  ]
}
```

- `say` — the spoken line. Write Hindi in Devanagari so lakh/crore and
  numbers pronounce correctly. English works too; pick a matching voice.
- `voice.name` — any [edge-tts](https://github.com/rany2/edge-tts) voice,
  e.g. `hi-IN-SwaraNeural`, `hi-IN-MadhurNeural`, `en-IN-NeerjaNeural`.
  `voice.rate` defaults to `+0%` — normal 1x speed, fluent delivery.
- `scene` — one of `hook`, `tier`, `timeline`, `punchline`, `endcard`.
  - `tier` scenes take a `tier` index and show money towers + a racing
    day counter for every tier up to that one.
  - `timeline` takes `stages` (list of labels shown as numbered cards).
  - `punchline` takes `left`, `right` and a big `word` reveal over a clock.
- `captions` — on-screen text switches at `at`, a fraction (0–1) through
  the line's narration. `accent: true` renders gold. `\n` makes two lines.

Scene timing is derived from the actual voiceover durations, so captions
and counters stay in sync whatever the voice does.

## Features

- 1080×1920, 30fps H.264 + AAC, loudness-normalised to −14 LUFS
- Hindi/English neural TTS at normal speed, silence-trimmed per line
- Pure-code scenes: hook, wealth-scale towers, timeline, punchline, end card
- Bold captions above the bottom UI safe zone, progress bar, brand header
- Procedural background music + scene SFX, ducked under speech — no assets,
  no copyright worries
- Vertical cover image generated from the same config

## Roadmap

- More scene templates (map zoom, evidence board, comparison bars)
- Word-level caption highlighting
- 16:9 output for long-form explainers
- Theme colours and fonts from config

## Contributing

Issues and pull requests are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).
Run the tests with:

```bash
PYTHONPATH=src python -m unittest discover -s tests
```

## License

[MIT](LICENSE)
