# Phase 63 · Windows release

## Installation

Extract a fresh ZIP and run Setup-Jarvis.cmd with 64-bit Python 3.13 installed. Use Start-Groq.cmd for hidden, session-only key entry or Start-Jarvis.cmd to select a provider. Type B to check local performance without using API quota. Check-Installation.cmd repeats setup and runs automated checks. See README.md for voice files and optional Google access.

## Changes since the previous public build

- Groq Auto can select a model and switch on eligible failures before a reply starts. Model availability and quota vary by provider.
- Mixed desktop requests become editable drafts. Use Data activity to require review or pause actions. These settings reset on restart.
- New topic keeps your transcript while excluding earlier chat from new replies. Saved preferences still apply.
- The planner supports focus limits. Screen help supports checking progress on a new image with reviewed context.
- Local speech models use adaptive memory limits. Hands-free mode requires an explicit start.
- The launcher includes offline checks for arithmetic, language changes, drafts and scheduling.

## Upgrade and limitations

Stop the old launcher before upgrading. Keep a private backup of your public JarvisVoiceConsole data folder. Use a fresh source folder and do not commit private configuration. No private installation, API keys, model weights or personal records are included. This release does not transfer private desktop data.

The Windows test checks setup and local logic. It does not verify voice quality, cloud access, pairing, OAuth or physical desktop actions. The dashboard requires an active launcher. Sign-in, downloads, model use and third-party services may have separate costs.
