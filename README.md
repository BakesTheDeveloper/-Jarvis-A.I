## Jarvis CLI (macOS)

Simple, safe Jarvis-like assistant for macOS. Text-first; optional voice.

### Features
- Open apps and URLs (`open app Notes`, `open twitter.com`)
- Web search (`search ai agents`)
- Time/date (`time`)
- Weather (`weather` or `weather London`) via OpenWeather
- Session reminders (`remind me call mom`, `list reminders`)
- Chat via OpenAI if configured, else a local fallback
- macOS TTS via `say`; optional voice input with SpeechRecognition

### Setup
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

### Run
```bash
python3 jarvis.py            # REPL
python3 jarvis.py -c "time"  # one-shot
python3 jarvis.py --voice    # voice mode (optional deps)
```

### Notes
- Script is conservative and avoids destructive system commands.
- Voice input depends on system microphone permissions and `pyaudio`.
- Weather requires an API key from `https://openweathermap.org/api`.
- Works best on macOS (uses `open` and `say`).

