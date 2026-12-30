# Angry Stickman Engine

Automated vertical tech-commentary video generator. GitHub Actions runs it twice daily and stores each MP4 plus its source/script as a downloadable workflow artifact.

## Current production pipeline

- Reads technology and AI RSS feeds; skips Ask HN / Show HN / hiring posts and avoids previously used headlines.
- Writes a structured commentary script with a hook, reported facts, practical breakdown, reality check and verdict.
- Generates narration with the free Piper neural TTS voice (downloaded at runtime).
- Renders 1080x1920 scenes with articulated stickman poses, distinct visual beats, technical props, animated backgrounds and timed speech cards.
- Mixes narration with a generated electronic backing bed.
- Uses ffprobe to fail the run if the MP4 is not 1080x1920 or has no audio.
- Uploads the MP4 and script to the GitHub Actions run as an artifact for 14 days.

## Schedule

The workflow runs at 04:30 UTC and 12:30 UTC, which is 10:00 and 18:00 India Standard Time. You can also start a manual run from the repository's **Actions** tab.

## Where to find the videos

Open the repository → **Actions** → select the latest **Generate Stickman Videos** run → scroll to **Artifacts** → download the ZIP. The MP4 and matching text script are inside.

## Free-tier notes

The engine uses open-source Python packages, FFmpeg and a free Piper voice model. GitHub Actions minutes and artifact retention are subject to GitHub's current account limits. This workflow does not upload directly to YouTube, Instagram or TikTok.

## Quality status and limitations

This is a substantial replacement of the original template-card renderer, but it is not yet a fully generative animation studio. The character and technical illustrations are procedural, the backing track is generated rather than professionally composed, and scripts use source excerpts plus editorial framing rather than independent LLM research. Always review factual claims and the rendered video before publishing.

A successful workflow run confirms that the file rendered and passed basic technical checks; it does not prove that every joke, visual, pronunciation or factual statement is publication-ready.
