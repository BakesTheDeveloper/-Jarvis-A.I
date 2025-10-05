#!/usr/bin/env python3

"""
Jarvis-like CLI assistant for macOS, Windows, and Linux (text-first, optional voice).

Features (safe by default):
- Open apps/sites, search web, tell time/date
- Simple reminders (in-memory for session)
- Weather via OpenWeather (requires OPENWEATHER_API_KEY)
- LLM chat if OPENAI_API_KEY is present, otherwise rule-based fallback
- Optional voice input (SpeechRecognition + pyaudio) and cross-platform TTS

Usage:
  python jarvis.py           # interactive REPL
  python jarvis.py -c "open mail"  # one-shot command

Config via env:
  OPENAI_API_KEY, OPENAI_MODEL (default: gpt-4o-mini)
  OPENWEATHER_API_KEY, OPENWEATHER_CITY (optional)

This script avoids destructive commands. Extend commands cautiously.
"""

import argparse
import datetime
import json
import os
import re
import shlex
import subprocess
import sys
import textwrap
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


# ------------------------ Utilities ------------------------


def run(cmd: List[str]) -> Tuple[int, str, str]:
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    out, err = proc.communicate()
    return proc.returncode, out.strip(), err.strip()


def say(text: str) -> None:
    """Cross-platform text-to-speech output."""
    if not text:
        return
    
    # Try platform-specific TTS first (faster)
    if sys.platform == "darwin":  # macOS
        try:
            subprocess.Popen(["say", text])
            return
        except Exception:
            pass
    elif sys.platform == "win32":  # Windows
        try:
            # PowerShell command for Windows TTS
            ps_cmd = f'Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak("{text}")'
            subprocess.Popen(["powershell", "-Command", ps_cmd], 
                           stdout=subprocess.DEVNULL, 
                           stderr=subprocess.DEVNULL)
            return
        except Exception:
            pass
    
    # Fallback to pyttsx3 for cross-platform support
    try:
        import pyttsx3
        engine = pyttsx3.init()
        engine.say(text)
        engine.runAndWait()
    except Exception:
        pass  # Silently fail if TTS not available


def open_app(app_name: str) -> str:
    """Cross-platform application opener."""
    if sys.platform == "darwin":  # macOS
        cmd = ["open", "-a", app_name]
    elif sys.platform == "win32":  # Windows
        cmd = ["start", "", app_name]
        # Windows 'start' needs to be run through shell
        try:
            subprocess.Popen(cmd, shell=True)
            return f"Opened {app_name}."
        except Exception as e:
            return f"Couldn't open {app_name}: {e}"
    else:  # Linux
        # Try common Linux app launchers
        for launcher in ["xdg-open", "gnome-open", "kde-open"]:
            try:
                code, out, err = run([launcher, app_name])
                if code == 0:
                    return f"Opened {app_name}."
            except Exception:
                continue
        return f"Couldn't open {app_name}: No suitable launcher found."
    
    code, out, err = run(cmd)
    if code == 0:
        return f"Opened {app_name}."
    return f"Couldn't open {app_name}: {err or out or 'unknown error'}."


def open_url(url: str) -> str:
    """Cross-platform URL opener."""
    if not re.match(r"^https?://", url):
        url = "https://" + url
    
    if sys.platform == "darwin":  # macOS
        cmd = ["open", url]
    elif sys.platform == "win32":  # Windows
        cmd = ["start", "", url]
        try:
            subprocess.Popen(cmd, shell=True)
            return f"Opened {url}."
        except Exception as e:
            return f"Couldn't open {url}: {e}"
    else:  # Linux
        cmd = ["xdg-open", url]
    
    code, out, err = run(cmd)
    if code == 0:
        return f"Opened {url}."
    return f"Couldn't open {url}: {err or out or 'unknown error'}."


def search_web(query: str) -> str:
    q = re.sub(r"\s+", "+", query.strip())
    return open_url(f"https://www.google.com/search?q={q}")


def get_time_date() -> str:
    now = datetime.datetime.now()
    return now.strftime("%A, %B %d %Y, %I:%M %p")


def get_weather(city: Optional[str] = None) -> str:
    api_key = os.getenv("OPENWEATHER_API_KEY")
    if not api_key:
        return "Weather not configured. Set OPENWEATHER_API_KEY."
    if not city:
        city = os.getenv("OPENWEATHER_CITY", "")
        if not city:
            return "Please specify a city or set OPENWEATHER_CITY."
    import urllib.request
    import urllib.parse

    params = urllib.parse.urlencode({"q": city, "appid": api_key, "units": "metric"})
    url = f"https://api.openweathermap.org/data/2.5/weather?{params}"
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data.get("cod") != 200:
            return f"Weather error: {data.get('message', 'unknown error')}"
        main = data.get("main", {})
        weather = data.get("weather", [{}])[0]
        temp = main.get("temp")
        feels = main.get("feels_like")
        desc = weather.get("description", "").capitalize()
        city_name = data.get("name", city)
        return f"{city_name}: {desc}. {temp}°C, feels like {feels}°C."
    except Exception as e:
        return f"Weather fetch failed: {e}"


# ------------------------ LLM Adapter ------------------------


class ChatAdapter:
    def chat(self, messages: List[Dict[str, str]]) -> str:
        raise NotImplementedError


class OpenAIChatAdapter(ChatAdapter):
    def __init__(self, api_key: str, model: str = "gpt-4o-mini") -> None:
        self.api_key = api_key
        self.model = model

    def chat(self, messages: List[Dict[str, str]]) -> str:
        try:
            import requests
        except Exception:
            return "Requests not installed. Run: pip install requests"
        try:
            url = "https://api.openai.com/v1/chat/completions"
            headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
            payload = {"model": self.model, "messages": messages, "temperature": 0.7}
            resp = requests.post(url, headers=headers, json=payload, timeout=30)
            if resp.status_code != 200:
                return f"LLM error: {resp.status_code} {resp.text[:200]}"
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()
        except Exception as e:
            return f"LLM request failed: {e}"


class FallbackChatAdapter(ChatAdapter):
    def chat(self, messages: List[Dict[str, str]]) -> str:
        user = ""
        for m in reversed(messages):
            if m.get("role") == "user":
                user = m.get("content", "")
                break
        if not user:
            return "Hello! How can I help?"
        # Simple patterns
        if re.search(r"time|date", user, re.I):
            return get_time_date()
        if re.search(r"weather|temperature", user, re.I):
            return get_weather()
        return "I'm a local helper. Try commands: open app <name>, open <url>, search <query>, weather <city>."


def build_adapter() -> ChatAdapter:
    key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    if key:
        return OpenAIChatAdapter(key, model)
    return FallbackChatAdapter()


# ------------------------ Command Router ------------------------


@dataclass
class CommandResult:
    output: str
    speak: bool = False


class Jarvis:
    def __init__(self) -> None:
        self.adapter = build_adapter()
        self.reminders: List[str] = []

    def handle(self, text: str) -> CommandResult:
        t = text.strip()
        if not t:
            return CommandResult("", False)

        # system / exit
        if t.lower() in {"exit", "quit", "bye"}:
            return CommandResult("Goodbye!", True)

        # open app
        m = re.match(r"^open app (.+)$", t, re.I)
        if m:
            return CommandResult(open_app(m.group(1)), False)

        # open url or site
        m = re.match(r"^open (.+)$", t, re.I)
        if m:
            target = m.group(1).strip()
            if "." in target or target.startswith("http"):
                return CommandResult(open_url(target), False)
            return CommandResult(open_app(target), False)

        # search
        m = re.match(r"^search (.+)$", t, re.I)
        if m:
            return CommandResult(search_web(m.group(1)), False)

        # time/date
        if re.match(r"^(time|date)$", t, re.I):
            return CommandResult(get_time_date(), True)

        # weather
        m = re.match(r"^weather(?: (.+))?$", t, re.I)
        if m:
            city = m.group(1) if m.group(1) else None
            return CommandResult(get_weather(city), True)

        # reminders (session-only)
        m = re.match(r"^remind me (.+)$", t, re.I)
        if m:
            note = m.group(1).strip()
            self.reminders.append(note)
            return CommandResult(f"Noted: {note}", True)
        if t.lower() == "list reminders":
            if not self.reminders:
                return CommandResult("No reminders yet.", True)
            return CommandResult("Reminders:\n- " + "\n- ".join(self.reminders), False)

        # fallback to chat
        platform_name = {"darwin": "Mac", "win32": "Windows", "linux": "Linux"}.get(sys.platform, "system")
        reply = self.adapter.chat([
            {"role": "system", "content": f"You are a concise helpful {platform_name} assistant. Avoid unsafe commands."},
            {"role": "user", "content": t},
        ])
        return CommandResult(reply, True)


def print_help() -> None:
    help_text = textwrap.dedent(
        """
        Commands:
          open app <name>       Open an application (e.g., open app Notes, open app Notepad)
          open <url|name>       Open a website or app
          search <query>        Google search
          time | date           Current time/date
          weather [city]        Weather (needs OPENWEATHER_API_KEY)
          remind me <text>      Add a session reminder
          list reminders        List reminders
          exit | quit           Exit

        Chat:
          Free-form questions are answered via OpenAI if configured, else a local fallback.

        Voice (optional):
          Install: pip install SpeechRecognition pyaudio pyttsx3
          Start voice mode: python jarvis.py --voice
          Press Enter to start/stop listening.
        """
    ).strip()
    print(help_text)


def voice_loop(jarvis: Jarvis) -> None:
    try:
        import speech_recognition as sr
    except Exception:
        print("Voice deps missing. Run: pip install SpeechRecognition pyaudio")
        return
    recognizer = sr.Recognizer()
    mic = sr.Microphone()
    print("Voice mode: press Enter to start/stop listening, empty line to exit.")
    while True:
        try:
            key = input("[Enter=toggle, blank=quit] ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if key.strip() == "":
            break
        print("Listening...")
        with mic as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(source, phrase_time_limit=8)
        try:
            text = recognizer.recognize_google(audio)
            print(f"You: {text}")
        except Exception as e:
            print(f"Didn't catch that: {e}")
            continue
        res = jarvis.handle(text)
        print(f"Jarvis: {res.output}")
        if res.speak:
            say(res.output)
        if res.output.lower().startswith("goodbye"):
            break


def repl(jarvis: Jarvis) -> None:
    print("Jarvis CLI (type 'help' for commands, 'exit' to quit)")
    while True:
        try:
            line = input("> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not line:
            continue
        if line.strip().lower() == "help":
            print_help()
            continue
        res = jarvis.handle(line)
        print(res.output)
        if res.speak:
            say(res.output)
        if res.output.lower().startswith("goodbye"):
            break


def main() -> None:
    parser = argparse.ArgumentParser(description="Jarvis-like CLI for macOS, Windows, and Linux")
    parser.add_argument("-c", "--command", help="Run a single command and exit")
    parser.add_argument("--voice", action="store_true", help="Enable voice interaction mode")
    args = parser.parse_args()

    jarvis = Jarvis()
    if args.command:
        res = jarvis.handle(args.command)
        print(res.output)
        if res.speak:
            say(res.output)
        return
    if args.voice:
        voice_loop(jarvis)
    else:
        repl(jarvis)


if __name__ == "__main__":
    main()
