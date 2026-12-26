# Angry Stickman Engine

A free, scheduled short-video generator for an angry stickman who explains AI tools and new technology.

## What it does
- Runs twice daily from GitHub Actions (10:00 and 18:00 India time).
- Reads public technology RSS feeds.
- Selects a fresh story and builds a short, punchy explainer script.
- Generates speech locally with `espeak-ng`.
- Draws animated stickman scenes with Pillow and renders vertical MP4 with FFmpeg.
- Uploads each MP4 as a GitHub Actions artifact and publishes it as a GitHub Release asset.

## Cost and limitations
The code uses free/open-source software and GitHub-hosted runners. GitHub Actions has usage limits depending on account and repository visibility. This version does not call a paid AI API: scripts are template-generated from RSS headlines and summaries. It is a reliable free baseline, not a fully generative LLM newsroom.

## Setup
1. Create a **public** GitHub repository named `angry-stickman-engine` (public repositories generally provide the simplest free Actions usage).
2. Upload/push all files in this folder to the repository's default branch.
3. In **Settings → Actions → General**, allow GitHub Actions.
4. In **Settings → Actions → General → Workflow permissions**, enable **Read and write permissions** so the workflow can publish Releases.
5. Open **Actions**, enable the workflow if prompted, then choose **Run workflow** to test it.
6. The scheduled workflow produces one video per run. Runs are scheduled at 04:30 and 12:30 UTC (10:00 and 18:00 IST).

## Output
MP4s are attached to a GitHub Release named `daily-videos` and are also uploaded as workflow artifacts. Download them from the repository's **Releases** or the completed workflow run.

## Customization
Edit `config.json` to change the RSS feeds, video duration, voice speed, and channel name.

## Important
- RSS feeds can occasionally be unavailable or publish duplicate stories.
- The workflow does not auto-upload to YouTube, Instagram, or TikTok; those platforms require account credentials and separate integration.
- Review generated facts before publishing. RSS-derived summaries are intentionally cautious and may need editorial checking.
