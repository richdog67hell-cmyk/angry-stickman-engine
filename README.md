# Angry Stickman Engine

Automated vertical tech-commentary video generator. GitHub Actions runs it twice daily and stores each MP4 plus its source/script as a downloadable workflow artifact.

## Rendering pipeline

- Reads AI and technology RSS feeds and selects a fresh story.
- Generates a structured, sarcastic commentary script with source attribution.
- Synthesizes narration using the free Piper neural voice.
- Renders a 1080×1920 animated broadcast layout with an articulated stickman rig, animated facial features, blinking, gestural arm poses, weight shifts, technical infographics, moving HUD details, scene-specific palettes and kinetic captions.
- Creates a rhythmic electronic backing bed and mixes it below the narration.
- Validates the output with ffprobe before uploading the MP4 and matching script.
- Uses GitHub Actions cache to carry used-story history between runs.

## Schedule

The workflow runs at 04:30 UTC and 12:30 UTC (10:00 and 18:00 India Standard Time). A push to main also triggers a test render. Manual runs are available from the repository's Actions tab.

## Artifacts

Open Actions → select the latest Generate Stickman Videos run → scroll to Artifacts → download the ZIP. It contains the MP4 and its source/script text file.

## Cost and limitations

The renderer uses open-source Python packages, FFmpeg and a free Piper voice model. GitHub Actions minutes and artifact retention remain subject to GitHub account limits. The workflow does not publish directly to social platforms.

This is a procedural 2D motion-graphics renderer, not a full animation studio. It now has more deliberate character acting and scene design, but it does not yet have hand-animated frame-by-frame acting, phoneme-aligned lip sync, professionally recorded voice acting, licensed music/SFX, photoreal product footage, or an LLM research/editorial pipeline. A successful render only confirms technical validity; it is not a guarantee of publication-ready quality. Review the script, pronunciation, factual claims and finished video before publishing.
