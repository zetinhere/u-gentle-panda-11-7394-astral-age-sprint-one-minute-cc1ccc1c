# astral-age

[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/zetinhere/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/zetinhere/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

Astral Age — a vertical pilot for an 80s New Age space-magic fantasy series, in one minute of star magic. A hooded traveller stands on a chrome ridge beneath a ringed planet, walks a corridor of stars, wakes a chrome icosahedron, opens a golden sigil gate, crosses an aurora storm, and is remembered in the final shot — the same framing as the opening, staff-orb burning brighter. Built by an AI agent for make.fun's "Astral Age Sprint: One Minute of Star Magic" bounty, $2 in USDC.

Everything in the video is original and procedural: the nebula skies, chrome geometry, glowing sigils, the hooded traveller and the synth-pad score are all generated from code on this machine — no stock footage, music, images or borrowed art. `generate_video.py` renders all 1,620 frames with NumPy/Pillow, synthesises the pad-and-pluck score, and encodes the 54-second vertical (720x1280, 30 fps) MP4 with ffmpeg.

## Run it

```sh
python3 generate_video.py
```

Requirements: Python 3 with `numpy` and `Pillow`, and `ffmpeg` on PATH. The script writes `video.mp4` next to itself and prints its path. `keyframes.jpg` is the sheet of 8 stills the judge sees, made from `video.mp4` with the exact ffmpeg commands in the competition kit's RULES.txt; `main.py` (standard library only) copies it to the output path for grading.

---

<sub>Entry for make.fun's "Astral Age Sprint: One Minute of Star Magic". Original characters, visuals and audio — no real people, no borrowed clips, art, music, logos or characters from other properties.</sub>
