# Phase 80 - Windows quick start

Install-and-Start.cmd sets up an isolated Python environment and opens the model menu. Returning users can launch from the same folder without reinstalling dependencies. Setup checks for missing application files before installing packages.

# Phase 79 - Connection recovery

Retry now checks local status without resending commands. Failed checks clear stale readings and preserve the last reply. Expired sessions require a fresh launch.

# Phase 78 - Dashboard status

Select Phase 78 beside Data activity to see the running version, chat configuration, speech services, CPU and memory. The panel uses existing status checks and hides old readings on disconnect.

# Phase 77 - Lighter dashboard

Smaller canvas buffers for the inner rings and core. Conserve mode lowers the rendering resolution. After 30 seconds in a hidden tab, the dashboard releases its drawing buffers and rebuilds them when visible. Audio and background tasks keep their existing behavior.

# Phase 76 - Background operations

Start System audit or Assist > Workflows > Team plan, then select Run in background. The status bar lets you return to one audit and one plan in the same tab. Reopen a job to stop it. Closing its panel normally cancels it. Clearing chat, leaving the page or ending the session discards the results. Requests already sent may consume quota. No unattended desktop actions are enabled.

# Phase 75 - Daily priorities

The planner, priority briefing and focus suggestions favor unfinished checklists when overdue status and priority are tied. Resume hints identify the first open step. Suggested schedules leave the configured buffer before reminder and active client follow-up times and reserve the due minute. They do not estimate follow-up duration or change the calendar. The local priority briefing still works without Google.

# Phase 74 - Screen comparison and troubleshooting

In Assist > Screen help, review an image and choose Compare locally with next image. Capture or open the same view, then review the second image. Amber highlights indicate pixel differences, not proof of success. Use matching crops and review masks on each image. Clear comparison or close Assist to release the reference. The optional Verify a result mode sends the current reviewed image and question to Gemini only when requested.

# Phase 73 - Desktop workspace drafts

In Assist > Workflows, choose Web development, Client review or Content planning. Try "Prepare client review workspace". Each template opens an editable draft. Use a copy and Append steps to combine saved workflows without changing the originals. Up to eight steps run in order after approval. Dry run shows destinations without opening apps or sites.

# Phase 72 - Hands-free wake detection

Wake checks no longer suggest the wake word to the decoder. The detector rejects partially uncertain phrases and tails of overlong speech. While a check is in progress, one recent retry can wait in tab memory for up to 1.8 seconds of eligibility. Hidden tabs pause wake checks. Keep the dashboard visible, say Jarvis or Hey Jarvis, and wait for the tone before speaking.

# Phase 71 - Hindi and Hinglish speech

Voice settings now include a Hinglish example. Hindi speech expands dates, rupee amounts, percentages and clock times into spoken words and uses Hindi letter names for common abbreviations. Custom pronunciation entries still take priority. Natural pacing adds a slightly longer pause after Hindi sentence endings. Steady pacing and transcript text stay unchanged.

# Phase 70 - Speech startup

Local voice preparation now starts during recording when memory allows. Streaming replies can start speaking at a trailing question mark, exclamation mark or Hindi sentence ending. Exact short synthesized phrases can replay in the same tab for up to 90 seconds with the same voice and settings. The cache holds at most eight decoded clips and 1 MiB of audio, skips previews and memory conservation mode, and clears on new topic, chat clear, page exit or speed reset. Microphone recordings are excluded. The speed panel counts reused clips. Recording duration and silence settings are unchanged.

# Phase 69 - Saved note controls

Use Memory > Pause saved notes to start a new topic without attaching notes in this tab. Resume starts another topic. Reloading resets the switch. Messages still go to the selected provider. The transcript shows the number of notes attached to model requests. Matching topic notes are ranked by keyword relevance, with space for one shared preference in the six-note budget.

# Phase 68 - Voice checklist navigation

Say "List checklists", then "Start checklist Demo" for an active checklist named Demo. Use "Next step", "Checklist progress", "Complete step one" or "Undo step one". The selection lasts for consecutive checklist commands within five minutes, in this tab. Select again after editing or changing topics. Commands use local planner data. This update does not enable hands-free listening automatically.

# Phase 67 - Planner checklists

Open New item or Edit. Add up to 12 steps, one per line, or insert the draft and review template. Save locally and select a step to check or uncheck it. The next open step is highlighted. Completing all steps closes the task. Recurring checks reset on each scheduled date. Reordering preserves matching step names. Time estimates still cover whole open tasks.

# Phase 66 - Reminders and daily briefings

- Snooze a due reminder or client follow-up locally for 10, 30 or 60 minutes. Nearby reminders are flagged within five minutes of a proposed snooze time. Phone copies stay unchanged.
- Morning cards show the due count, next reminder time and tight spacing. The local priority briefing reports how long the oldest reminder has been overdue.
- A missed chime waits for an eligible reminder refresh. Keep the console open and visible with audio enabled and hands-free off for chimes. Existing quiet hours apply.

# Phase 65 - Conversation context

Short follow-ups retain excerpts from long exchanges within the existing 17-message, 18,000-character conversation window. Try "explain the second one" after a numbered list. For ambiguous selections the model is asked to clarify. Short follow-ups do not offer model tools. New topic still separates conversations. No new persistent storage is used.

# Phase 64 - Voice update

- The first unpunctuated streaming segment now looks for a word boundary at 26 characters instead of 34. Later segments keep their previous limit.
- Hindi speech uses familiar clock phrases and spoken forms for common English terms. The transcript stays unchanged.
- Wake matching accepts explicit spelling variants and split words. Unlisted fuzzy matches no longer trigger listening.
- Run Check-Installation.cmd for offline tests. A live microphone test is still recommended.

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
