# Contributing

Thanks for helping forge better Shorts!

- **Bugs / ideas:** open an issue with your config (trimmed to the failing
  lines) and the command you ran.
- **New scenes:** add a scene type in `src/shorts_forge/render.py`, register
  it in `SCENE_TYPES` in `config.py`, and add an example line using it.
- **Tests:** `PYTHONPATH=src python -m unittest discover -s tests` must pass.
  Add a test for new config fields or maths.
- Keep captions inside the safe zone (above y≈1400) and numbers correct —
  viewers screenshot maths mistakes.
