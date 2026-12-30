# Angry Stickman Engine 2

Article → directed storyboard → narrated, choreographed 1080×1920 explainer.

## Setup
1. Get a free key at https://aistudio.google.com/apikey
2. In the repo: Settings → Secrets and variables → Actions → add `GEMINI_API_KEY`.
3. Delete the old `engine.py`, `character/` and `config.json`, copy these files in, and push.
4. Actions → Studio → Run workflow. Tick "demo" to test without a key.

Local: `pip install -r requirements.txt && playwright install chromium`, then
`python make.py --board examples/demo.json` (needs ffmpeg).

## Parts
| Job | Tool | File |
|---|---|---|
| Story selection and article text | feedparser, trafilatura | `studio/research.py` |
| Script and scene direction | Gemini free tier | `studio/director.py` |
| Storyboard checks | own rules | `studio/schema.py` |
| Narration | Kokoro (Apache 2.0) | `studio/voice.py` |
| Character, props, sets, choreography | SVG + JavaScript | `web/` |
| Music and effects | synthesised with NumPy | `studio/audio.py` |
| Rendering | Playwright + ffmpeg | `studio/render.py` |

Every render also saves its storyboard JSON. Edit it and run `--board` to re-direct a video.
Add `--stills 12` for quick check frames.

## Limits
- Animation is built from a fixed set of verbs, props and sets, combined per story; the director can draw new static props as SVG. New kinds of movement need code.
- Word timing is estimated within each phrase, so highlights can be slightly early or late.
- Mouth shapes follow loudness and spelling, not true phonemes.
- Automated checks catch unlisted numbers, not other factual errors. Watch each video before posting.
- On Gemini's free tier, Google may use prompts to improve its products.
- Fonts: Anton and DM Sans (SIL Open Font License).
