# Jarvis Voice Console

A Windows desktop assistant with a browser dashboard, local speech recognition and synthesis, and Gemini for conversation. Speak English, Hindi or Hinglish, type a question, or use the local shortcuts for time, date and simple arithmetic.

**Status** \u00b7 Experimental Windows release. Run as a standard user on a trusted personal computer. This project publishes the custom console built alongside [OpenJarvis](https://github.com/open-jarvis/OpenJarvis). It runs in its own Python environment.

## Client priorities and scheduling (Phases 43 and 44)

This update brings two features from the desktop build to the public console.

- Type or say **Sales priorities**, **Who should I contact first?** or **आज सबसे पहले किसे कॉल करूँ?** to see up to three follow-ups. Clear client filters to see the shortlist.
- Jarvis ranks due reminders first, then reminders later today, then unscheduled proposals, contacted leads and new leads. It skips completed and lost records. Internal next steps appear on screen and stay out of the spoken shortlist.
- Choose **Schedule** to select a local time, use a preset or clear a reminder. Jarvis warns about other client reminders less than 15 minutes away. Only **Save record** makes the change. Keep the console open for reminders. No messages are sent to clients.

Existing users can stop Jarvis, update the source and restart. These two features require no extra dependencies. Run the offline checks with python -m unittest discover and, with Node.js installed, node slots.cjs and node queue.cjs.

## Phase 22 | Voice and privacy

Existing users should stop the launcher, update the source and rerun the requirements installation below.

- **Voice settings → Hindi voice** offers Omega, Psi, Alpha and Beta. Preview the Hindi example before saving. Devanagari triggers the Hindi speaker. Romanized Hindi may still use the English voice.
- **Block mic** stops microphone streams and discards the current recording. Typing remains available. After unblocking, enable hands-free mode again when ready. Requests already sent cannot be recalled.
- **Data activity** counts local and external operations including failed attempts. Other browser and network activity can fall outside these counters.
- Sessions expire after 30 minutes without interaction or eight hours total. Wake scans and routine polling do not renew the session. Restart the launcher to reconnect.

### Optional Windows privacy setup

After installing dependencies, close Jarvis and use these tools as a standard Windows user.

1. Run **Protect-Jarvis-Key.cmd** to enter a hidden key or copy GEMINI_API_KEY into Windows DPAPI storage. The protected copy takes precedence. Existing environment entries remain until removed separately. Other programs running as your Windows user may also access it.
2. For HTTPS, run **Enable-Jarvis-HTTPS.cmd**. Review the fingerprint before typing TRUST and approving Windows prompts. This changes your current Windows user trust store for a self-signed, non-CA server certificate for 127.0.0.1. Trust applies across ports. Restart and verify HTTPS in Data activity. Do not bypass browser warnings. Your browser may require fresh permissions.
3. The certificate lasts 89 days from creation. Stop Jarvis and run **Remove-Jarvis-HTTPS.cmd** to remove trust and return to loopback HTTP. Run setup again to renew.

## Start with text

Use 64-bit Python 3.13 on Windows, a recent Chrome or Edge browser, and PowerShell in the extracted project folder.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\Start-Jarvis.cmd
```

Try **15 percent of 1000**. The local answer should be 150. Missing voice models may show a warning until you finish voice setup. Close the dashboard and press Ctrl+C in the launcher to stop the server.

### Gemini conversation

Get your own key from [Google AI Studio](https://aistudio.google.com/apikey). For a session-only key, use these commands in the same PowerShell window. The four-question check uses Gemini quota and may incur charges.

```powershell
$secret = Read-Host "Gemini API key" -AsSecureString
$env:GEMINI_API_KEY = [System.Net.NetworkCredential]::new("", $secret).Password
.\.venv\Scripts\python.exe -I JarvisHUD.py --quality-test
.\Start-Jarvis.cmd
Remove-Item Env:GEMINI_API_KEY
```

An existing GEMINI_API_KEY environment variable is also recognized. GEMINI_MODEL optionally selects a preferred model. A passing check covers only the four sample prompts.

## Enable voice

1. Download [Kokoro ONNX model and voice files](https://github.com/thewh1teagle/kokoro-onnx/releases) named `kokoro-v1.0.onnx` and `voices-v1.0.bin`. Place both in `%USERPROFILE%\AppData\Local\JarvisVoiceConsole\KokoroBritish-v1`. Create the folder if needed.
2. Cache the multilingual Whisper base model once with internet access.

```powershell
.\.venv\Scripts\python.exe -c "from faster_whisper import WhisperModel; WhisperModel('base', device='cpu', compute_type='int8')"
```

3. Restart the launcher. Allow microphone access, enable hands-free mode, say **Jarvis**, wait for listening, then ask a question. Say **Jarvis, stop** during playback. Wake detection can miss speech or trigger unexpectedly. Use manual input when needed.

## Optional Google account

Install the libraries below. Set up a desktop OAuth client with the Gmail, Calendar, Tasks and Drive APIs enabled. Place your own `credentials.json` in `%LOCALAPPDATA%\JarvisVoiceConsole\google` and run the connector. Review the scopes before connecting. The connector can read mail and Drive data, compose mail and modify events and tasks. Its connection test prints account information locally.

```powershell
.\.venv\Scripts\python.exe -m pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib
.\Connect-Google.cmd
```

## Privacy and permissions

- The launcher binds to loopback. Keep the dashboard URL private. Do not expose the server to the public internet.
- Speech processing runs locally. Gemini conversations can send transcripts, context and tool results to Google. Web searches and browsing contact external services.
- Desktop tools can open apps and websites, find files, control media and lock the screen. Some actions run immediately. Review confirmation cards before approving changes.
- Local databases, logs and Google tokens use the JarvisVoiceConsole data folder. The browser can retain preferences, and generated greetings may be cached next to the launcher. Never commit credentials, recordings or session links.

## Development

Run `.\.venv\Scripts\python.exe -m unittest -v test_console` for offline smoke tests. Report bugs with Windows and Python versions and redacted reproduction steps. Keep sensitive details out of public issues.

## License

[MIT](LICENSE) covers this repository's code. External models, libraries and cloud services have their own terms. This independent project does not distribute model weights, account credentials or the upstream OpenJarvis installation.
