## Jarvis CLI (Cross-Platform)

Simple, safe Jarvis-like assistant for macOS, Windows, and Linux. Text-first; optional voice.

### Features
- Open apps and URLs (`open app Notes`, `open twitter.com`)
- Web search (`search ai agents`)
- Time/date (`time`)
- Weather (`weather` or `weather London`) via OpenWeather
- Session reminders (`remind me call mom`, `list reminders`)
- Chat via OpenAI if configured, else a local fallback
- macOS TTS via `say`; optional voice input with SpeechRecognition

### Setup

**macOS/Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# Optional APIs
export OPENAI_API_KEY=sk-...
export OPENAI_MODEL=gpt-4o-mini
export OPENWEATHER_API_KEY=your_key
export OPENWEATHER_CITY="San Francisco"
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
# Optional APIs
$env:OPENAI_API_KEY="sk-..."
$env:OPENAI_MODEL="gpt-4o-mini"
$env:OPENWEATHER_API_KEY="your_key"
$env:OPENWEATHER_CITY="San Francisco"
```

**Windows (Command Prompt):**
```cmd
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
:: Set environment variables before running
set OPENAI_API_KEY=sk-...
set OPENAI_MODEL=gpt-4o-mini
set OPENWEATHER_API_KEY=your_key
set OPENWEATHER_CITY=San Francisco
```

### Run

**macOS/Linux:**
```bash
python3 jarvis.py            # REPL
python3 jarvis.py -c "time"  # one-shot
python3 jarvis.py --voice    # voice mode (optional deps)
```

**Windows:**
```cmd
python jarvis.py            # REPL
python jarvis.py -c "time"  # one-shot
python jarvis.py --voice    # voice mode (optional deps)
```

### Platform Support
- **macOS**: Uses native `open` command and `say` for TTS
- **Windows**: Uses `start` command and PowerShell TTS (fallback to pyttsx3)
- **Linux**: Uses `xdg-open` and pyttsx3 for TTS

### Notes
- Script is conservative and avoids destructive system commands
- Voice input depends on system microphone permissions and `pyaudio`
- Weather requires an API key from `https://openweathermap.org/api`
- TTS will fall back to pyttsx3 if platform-specific TTS is unavailable
- App names should match your system (e.g., "Notes" on macOS, "Notepad" on Windows)
