# Jarvis Voice Console · Phase 80

Windows assistant for English, Hindi and Hinglish. Run a local check, use the model picker, or start Groq Auto with a temporary key. The public build uses a generic greeting and a separate JarvisVoiceConsole data folder. The package contains source code and tests. Bring your own API access and optional voice models.

[Download the Windows source ZIP](https://github.com/soubhagyathakur2000-sketch/jarvis-voice-console/archive/refs/heads/main.zip) · [Release notes](CHANGELOG.md) · [Windows checks](https://github.com/soubhagyathakur2000-sketch/jarvis-voice-console/actions)

## Quick start on Windows

Install 64-bit Python 3.13, extract the ZIP to a new writable folder and double-click **Install-and-Start.cmd**. It runs setup once and opens the model menu. Press B for a local check or Q to exit. To use Groq without saving a key, exit the menu and open Start-Groq.cmd. For a repair, run Setup-Jarvis.cmd. For updates, extract a fresh folder. Keep your previous folder until the new version works.

## Manual setup on Windows

1. Install 64-bit Python 3.13 with the Windows launcher or add Python to PATH. Use a standard Windows account and a recent Chrome or Edge browser.
2. Extract the entire ZIP to a new writable folder. Keep the files together. Stop any older Jarvis session with Ctrl+C before launching this one.
3. Open Setup-Jarvis.cmd. It creates a .venv in this folder, installs requirements with pip, checks dependencies and runs four offline benchmarks. Installation requires internet and may take several minutes. If a package fails, check the first error before retrying.
4. For a first Groq session, open Start-Groq.cmd and enter your own key at the hidden prompt. Get a key from [Groq Console](https://console.groq.com/keys). This launcher runs Groq Auto directly and does not save the supplied key. Close the launcher with Ctrl+C when finished.
5. For the menu, open Start-Jarvis.cmd. B runs local checks without a key. Q exits. Enter chooses Groq Auto if GROQ_API_KEY is configured. T1 uses API quota. Option 5 uses a configured Gemini key. Option 8 needs an existing Ollama server and the model listed in the menu. Plans, availability and charges depend on your account.
6. Try typing **12 x 3** in the dashboard. The local answer should be 36. The console may show voice unavailable until you install the optional models.

On another computer, copy only this clean ZIP. Create a new environment there. Do not copy a previous .venv, API keys, Google tokens, certificates or memory databases. This release does not migrate private OpenJarvis data. The public data folder is under your Windows profile in AppData/Local/JarvisVoiceConsole. Back it up privately before replacing an earlier public build.

## Check without a cloud key

After setup, open PowerShell in this folder and run the following commands.

~~~powershell
.\.venv\Scripts\python.exe -I -B JarvisHUD.py --offline-check
.\.venv\Scripts\python.exe -B -m unittest discover -v
~~~

The optional dashboard tests use Node.js. Run node queue.cjs and node slots.cjs. One automated test simulates a missing Gemini key. The expected 401 message is harmless when the final result says OK.

## Installation test

Run **Check-Installation.cmd** in an extracted source folder for an unattended setup and test run. This uses the project environment, contacts the Python package index and needs no account credentials. It checks dependencies, exercises the launcher and runs Python tests. With Node.js available it also runs the two dashboard tests. It does not activate the microphone, send model prompts or change certificate trust.

## What changed

- Groq Auto can switch between 120B and 20B. Short questions use recent response times. The dashboard shows timing samples under Data activity.
- Choose Review all before trying PC commands. Standard permits some immediate actions. Pause stops new PC actions, Google writes and workflow runs. Running actions, reads, plans and reminders are separate. The mode resets to Standard after a server restart.
- Try **Open Notepad, set volume to 30 percent, then open Calculator**. Review or cancel the draft before running. Close steps can affect multiple windows.
- Use **New topic** to leave previous chat out of new replies. Shared preferences still apply. Use **Interrupt & speak** to change questions.
- Set a focus length under Assist, Reminders, Proactive alerts and quiet hours. Keep Jarvis open for alerts.
- Screen help sends the reviewed image to Gemini even with another chat provider. Redact sensitive areas before sending. Check progress can include the previous goal, question and answer.
- Hands-free listening starts off. Turn it on explicitly in the dashboard. Voice loading adapts to available RAM. Cold starts can take longer. Offline benchmarks measure local logic only.

## Privacy and troubleshooting

Chat and relevant context go to the selected model. Google tools, screen analysis and web searches can still use the internet. Do not share session links or pairing codes. Review reports before sharing. The optional phone companion should only be used on a trusted network. Home Wi-Fi mode uses unencrypted HTTP and Windows may block it. Leave it off if unavailable. The setup script does not change firewall rules or certificate trust.

If a browser fails to open, check the default browser. If port 8787 is occupied, close your previous launcher before retrying. If setup cannot find Python, check python -V or py -3.13 -V. Use a fresh folder if a previous virtual environment has the wrong version. For a key error check the chosen provider. A menu key marked configured has not necessarily passed an API test.

### Optional Windows privacy setup

After installing dependencies, close Jarvis and use these tools as a standard Windows user.

1. Run **Protect-Jarvis-Key.cmd** to enter a hidden key or copy GEMINI_API_KEY into Windows DPAPI storage. The protected copy takes precedence. Existing environment entries remain until removed separately. Other programs running as your Windows user may also access it.
2. For HTTPS, run **Enable-Jarvis-HTTPS.cmd**. Review the fingerprint before typing TRUST and approving Windows prompts. This changes your current Windows user trust store for a self-signed, non-CA server certificate for 127.0.0.1. Trust applies across ports. Restart and verify HTTPS in Data activity. Do not bypass browser warnings. Your browser may require fresh permissions.
3. The certificate lasts 89 days from creation. Stop Jarvis and run **Remove-Jarvis-HTTPS.cmd** to remove trust and return to loopback HTTP. Run setup again to renew.

### Gemini conversation

Get your own key from [Google AI Studio](https://aistudio.google.com/apikey). For a session-only key, use these commands in the same PowerShell window. The four-question check uses Gemini quota and may incur charges.

```powershell
$secret = Read-Host "Gemini API key" -AsSecureString
$env:GEMINI_API_KEY = [System.Net.NetworkCredential]::new("", $secret).Password
.\.venv\Scripts\python.exe -I JarvisHUD.py --quality-test
.\Start-Jarvis.cmd  # choose option 5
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

## License

[MIT](LICENSE) covers this repository's code. External models, libraries and cloud services have their own terms. This independent project does not distribute model weights, account credentials or the upstream OpenJarvis installation.
