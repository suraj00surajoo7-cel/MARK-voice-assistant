"""MARK - voice assistant in one file (Windows).

Install: pip install flask requests wikipedia pyjokes pyautogui pillow psutil pypdf python-docx
Run:     python mark_assistant.py     (opens in your browser; use Chrome or Edge)
"""
import datetime
import os
import random
import re
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote, quote_plus

import pyjokes
import requests
import wikipedia
from flask import Flask, abort, jsonify, request

BASE_DIR = Path(__file__).resolve().parent
NAME_FILE = BASE_DIR / "assistant_name.txt"
USER_FILE = BASE_DIR / "user_name.txt"
NOTE_FILE = BASE_DIR / "note.txt"
MUSIC_DIR = Path.home() / "Music"
DEFAULT_CITY = "Bengaluru"

replies, answers = [], []
state = {"pending": None, "voice": None, "more": False}
book = {"name": "", "parts": [], "pos": 0}


class NeedInput(Exception):
    pass


# ---------- talking to the browser ----------
def speak(text) -> None:
    replies.append(str(text))


def listen(prompt: str = "") -> str:
    """Use a queued follow-up answer, or ask the user and wait."""
    if answers:
        return answers.pop(0)
    if prompt:
        speak(prompt)
    raise NeedInput


def confirm(action: str) -> bool:
    return listen(f"Do you really want to {action}? Say yes or no.") in ("yes", "yes please", "confirm")


# ---------- helpers ----------
def has(query: str, *phrases: str) -> bool:
    """Whole-word match, so 'up' does not match 'update'."""
    return any(re.search(rf"\b{re.escape(p)}\b", query) for p in phrases)


def after(query: str, *phrases: str) -> str:
    """Text following the first matching phrase."""
    for p in phrases:
        match = re.search(rf"\b{re.escape(p)}\b(.*)", query)
        if match:
            return match.group(1).strip()
    return ""


def load_name() -> str:
    try:
        return NAME_FILE.read_text(encoding="utf-8").strip() or "Mark"
    except FileNotFoundError:
        return "Mark"


def keys(*combo: str) -> None:
    import pyautogui
    pyautogui.hotkey(*combo)


def open_url(url: str, message: str) -> None:
    speak(message)
    webbrowser.open(url)


# ---------- features ----------
def tell_time() -> None:
    speak(f"The time is {datetime.datetime.now():%I:%M %p}")


def tell_date() -> None:
    now = datetime.datetime.now()
    speak(f"Today is {now:%A}, {now.day} {now:%B %Y}")


def wiki(topic: str) -> None:
    topic = topic or listen("What should I look up?")
    if not topic:
        return
    try:
        speak(wikipedia.summary(topic, sentences=2, auto_suggest=False))
    except wikipedia.DisambiguationError as e:
        speak("That could mean several things: " + ", ".join(e.options[:3]))
    except wikipedia.PageError:
        open_url(f"https://www.google.com/search?q={quote_plus(topic)}",
                 "No Wikipedia page found, so I am searching Google.")


def news() -> None:
    reply = requests.get("https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en", timeout=10)
    reply.raise_for_status()
    speak("Here are the top headlines.")
    for item in ET.fromstring(reply.content).findall("./channel/item")[:5]:
        speak(item.findtext("title"))


def weather(city: str) -> None:
    city = city or DEFAULT_CITY
    reply = requests.get(f"https://wttr.in/{quote(city)}",
                         params={"format": "%C, %t, feels like %f"}, timeout=10)
    reply.raise_for_status()
    speak(f"Weather in {city}: {reply.text.strip()}")


def take_note() -> None:
    note = listen("What should I write?")
    if note:
        with NOTE_FILE.open("a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M}  {note}\n")
        speak("Note saved.")


def play_music() -> None:
    songs = [p for p in MUSIC_DIR.glob("*") if p.suffix.lower() in (".mp3", ".wav", ".m4a", ".flac")]
    if not songs:
        speak("I could not find any songs in your Music folder.")
        return
    song = random.choice(songs)
    speak(f"Playing {song.stem}")
    os.startfile(song)


def open_vscode() -> None:
    path = shutil.which("code")
    if path:
        speak("Opening VS Code")
        subprocess.Popen([path])
    else:
        speak("I could not find VS Code on this computer.")


def power(action: str, flags: list) -> None:
    if confirm(action):
        speak(f"Okay, I will {action} now.")
        subprocess.run(["shutdown", *flags], check=True)
    else:
        speak("Cancelled.")


# ---------- command router ----------
KEY_COMMANDS = [
    (("minimize window", "minimise window", "minimize the window", "minimise the window"), ("win", "down")),
    (("maximize window", "maximise window", "maximize the window", "maximise the window"), ("win", "up")),
    (("show desktop", "minimize all", "minimise all"), ("win", "d")),
    (("new tab",), ("ctrl", "t")),
    (("new file",), ("ctrl", "n")),
    (("switch tab", "switch the tab"), ("ctrl", "tab")),
    (("switch window", "switch the window", "switch windows"), ("alt", "tab")),
    (("increase volume", "volume up"), ("volumeup",)),
    (("decrease volume", "volume down"), ("volumedown",)),
    (("mute",), ("volumemute",)),
    (("pause", "resume"), ("playpause",)),
    (("press up", "scroll up"), ("up",)),
    (("press down", "scroll down"), ("down",)),
    (("press left",), ("left",)),
    (("press right",), ("right",)),
    (("press enter",), ("enter",)),
]


def handle(q: str) -> bool:
    """Run one command. Return False to quit. Specific phrases come first."""
    if has(q, "exit", "terminate", "goodbye", "go offline"):
        speak("Going offline. See you later.")
        return False

    # things that take free text go first, so words inside them are not mistaken for commands
    if has(q, "write a note", "take a note", "make a note"):
        take_note()
    elif q.startswith("type "):
        import pyautogui
        pyautogui.write(q[5:])
    elif has(q, "wikipedia"):
        wiki(q.replace("wikipedia", "").replace("search", "").strip())
    elif has(q, "youtube"):
        term = re.sub(r"\b(open|search|on|youtube|for|play)\b", "", q).strip()
        term = term or listen("What should I search on YouTube?")
        open_url(f"https://www.youtube.com/results?search_query={quote_plus(term)}", "Opening YouTube")
    elif has(q, "where is"):
        place = after(q, "where is")
        open_url(f"https://www.google.com/maps/search/{quote(place)}", f"Showing {place} on the map")
    elif has(q, "weather"):
        weather(after(q, "weather in", "weather at", "weather for"))
    elif has(q, "search for", "search", "who is"):
        term = after(q, "search for", "search") or q
        open_url(f"https://www.google.com/search?q={quote_plus(term)}", f"Searching for {term}")

    # apps and sites
    elif has(q, "open google"):
        open_url("https://www.google.com", "Opening Google")
    elif has(q, "open facebook"):
        open_url("https://www.facebook.com", "Opening Facebook")
    elif has(q, "open chrome"):
        speak("Opening Chrome")
        os.startfile("chrome")
    elif has(q, "open vscode", "open vs code"):
        open_vscode()
    elif has(q, "open calculator"):
        speak("Opening calculator")
        subprocess.Popen("calc.exe")
    elif has(q, "open this pc"):
        subprocess.Popen(["explorer", "shell:MyComputerFolder"])
    elif has(q, "open python"):
        subprocess.Popen([sys.executable], creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
    elif has(q, "play music", "play song"):
        play_music()

    # information and chat
    elif has(q, "news"):
        news()
    elif has(q, "joke"):
        speak(pyjokes.get_joke())
    elif has(q, "time"):
        tell_time()
    elif has(q, "date", "today"):
        tell_date()
    elif has(q, "change your name"):
        name = listen("What would you like to call me?")
        if name:
            NAME_FILE.write_text(name.title(), encoding="utf-8")
            speak(f"Alright, I am {name.title()} now.")
    elif has(q, "my name is"):
        name = after(q, "my name is").title()
        USER_FILE.write_text(name, encoding="utf-8")
        speak(f"Nice to meet you, {name}.")
    elif has(q, "about me", "do you know me", "user details"):
        if USER_FILE.exists():
            speak(f"Your name is {USER_FILE.read_text(encoding='utf-8')}.")
        else:
            speak("I don't know you yet. Say: my name is, followed by your name.")
    elif has(q, "who are you", "how are you developed"):
        speak(f"I am {load_name()}, a voice assistant written in Python.")
    elif has(q, "how are you"):
        speak("I'm fine, thank you. How can I help?")
    elif has(q, "hello", "hi", load_name().lower()):
        speak("Hello! How can I help?")
    elif has(q, "help", "what can you do"):
        speak("I can search Google, YouTube and Wikipedia, open apps, tell the time, date, "
              "news and weather, take notes, play music and control windows and volume.")

    # power (always confirmed)
    elif has(q, "shutdown", "shut down"):
        power("shut down", ["/s", "/t", "10"])
    elif has(q, "restart"):
        power("restart", ["/r", "/t", "10"])
    elif has(q, "hibernate", "sleep my"):
        power("hibernate", ["/h"])

    # keyboard and mouse
    elif has(q, "close window", "close the window"):
        keys("alt", "f4")
    elif has(q, "click"):
        import pyautogui
        pyautogui.click()
    else:
        for phrases, combo in KEY_COMMANDS:
            if has(q, *phrases):
                keys(*combo)
                break
        else:
            speak("Sorry, I don't know that command yet. Say help to hear what I can do.")
    return True


# ---------- screenshot, system and reading ----------
def screenshot() -> None:
    import pyautogui
    folder = Path.home() / "Pictures" / "MarkScreenshots"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"shot_{datetime.datetime.now():%Y%m%d_%H%M%S}.png"
    time.sleep(3)  # time to switch to the window you want
    pyautogui.screenshot().save(path)
    speak(f"Screenshot saved in Pictures, Mark Screenshots, as {path.name}")


def document_text(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        return " ".join(page.extract_text() or "" for page in PdfReader(path).pages)
    if path.suffix.lower() == ".docx":
        from docx import Document
        return " ".join(p.text for p in Document(path).paragraphs)
    return path.read_text(encoding="utf-8", errors="ignore")


def find_document(name: str):
    words = name.split()
    home = Path.home()
    roots = [BASE_DIR] + [base / d for base in (home, home / "OneDrive")
                          for d in ("Documents", "Downloads", "Desktop")]
    for root in roots:
        for path in root.rglob("*"):
            if (path.suffix.lower() in (".pdf", ".docx", ".txt", ".md")
                    and all(w in path.stem.lower() for w in words)):
                return path
    return None


def next_part() -> None:
    if book["pos"] >= len(book["parts"]):
        speak("There is nothing more to read.")
        return
    speak(book["parts"][book["pos"]])
    book["pos"] += 1
    state["more"] = book["pos"] < len(book["parts"])


def read_aloud(q: str) -> None:
    name = re.sub(r"\b(read|me|to|the|a|an|my|book|document|file|called|named|please)\b", " ", q)
    name = " ".join(name.split()) or listen("Which book or document should I read?")
    path = find_document(name)
    if not path:
        speak(f"I could not find {name} in Documents, Downloads or Desktop.")
        return
    text = " ".join(document_text(path).split())
    if not text:
        speak("That file has no readable text. It may be a scanned copy.")
        return
    sentences = re.split(r"(?<=[.!?]) ", text)
    book.update(name=path.stem, pos=0,
                parts=[" ".join(sentences[i:i + 4]) for i in range(0, len(sentences), 4)])
    speak(f"Reading {path.stem}.")
    next_part()


APPS = {"notepad": "notepad.exe", "paint": "mspaint.exe", "task manager": "taskmgr.exe",
        "command prompt": "cmd.exe", "file explorer": "explorer.exe"}


def system_task(q: str) -> bool:
    """Commands added on top of the originals. Return True if handled."""
    if has(q, "continue reading"):
        next_part()
    elif q.startswith("read "):
        read_aloud(q)
    elif has(q, "female voice", "male voice"):
        state["voice"] = "female" if has(q, "female voice") else "male"
        speak(f"I will use a {state['voice']} voice now.")
    elif has(q, "screenshot", "screen shot"):
        screenshot()
    elif has(q, "lock computer", "lock the computer", "lock screen"):
        speak("Locking your computer.")
        subprocess.Popen(["rundll32.exe", "user32.dll,LockWorkStation"])
    elif has(q, "battery", "system status"):
        import psutil
        battery = psutil.sensors_battery()
        charge = f"Battery {battery.percent:.0f} percent. " if battery else ""
        speak(f"{charge}Processor {psutil.cpu_percent(0.5)} percent, "
              f"memory {psutil.virtual_memory().percent} percent.")
    elif has(q, "create folder", "create a folder"):
        name = after(q, "folder").replace("named", "").replace("called", "")
        name = re.sub(r"[^\w \-]", "", name).strip() or "New folder"
        (Path.home() / "Desktop" / name).mkdir(parents=True, exist_ok=True)
        speak(f"Folder {name} is on your desktop.")
    elif has(q, "open settings"):
        speak("Opening settings")
        os.startfile("ms-settings:")
    elif has(q, "open downloads", "open documents", "open desktop", "open pictures"):
        folder = q.split("open ")[1].split()[0]
        speak(f"Opening {folder}")
        os.startfile(Path.home() / folder.title())
    else:
        for app_name, exe in APPS.items():
            if has(q, f"open {app_name}"):
                speak(f"Opening {app_name}")
                subprocess.Popen(exe, creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
                return True
        return False
    return True


# ---------- command router ----------
KEY_COMMANDS = [
    (("minimize window", "minimise window", "minimize the window", "minimise the window"), ("win", "down")),
    (("maximize window", "maximise window", "maximize the window", "maximise the window"), ("win", "up")),
    (("show desktop", "minimize all", "minimise all"), ("win", "d")),
    (("new tab",), ("ctrl", "t")),
    (("new file",), ("ctrl", "n")),
    (("switch tab", "switch the tab"), ("ctrl", "tab")),
    (("switch window", "switch the window", "switch windows"), ("alt", "tab")),
    (("increase volume", "volume up"), ("volumeup",)),
    (("decrease volume", "volume down"), ("volumedown",)),
    (("mute",), ("volumemute",)),
    (("pause", "resume"), ("playpause",)),
    (("press up", "scroll up"), ("up",)),
    (("press down", "scroll down"), ("down",)),
    (("press left",), ("left",)),
    (("press right",), ("right",)),
    (("press enter",), ("enter",)),
]


def handle(q: str) -> bool:
    """Run one command. Return False to quit. Specific phrases come first."""
    if has(q, "exit", "terminate", "goodbye", "go offline"):
        speak("Going offline. See you later.")
        return False

    if not has(q, "write a note", "take a note", "make a note") and not q.startswith("type ") and system_task(q):
        return True

    # things that take free text go first, so words inside them are not mistaken for commands
    if has(q, "write a note", "take a note", "make a note"):
        take_note()
    elif q.startswith("type "):
        import pyautogui
        pyautogui.write(q[5:])
    elif has(q, "wikipedia"):
        wiki(q.replace("wikipedia", "").replace("search", "").strip())
    elif has(q, "youtube"):
        term = re.sub(r"\b(open|search|on|youtube|for|play)\b", "", q).strip()
        term = term or listen("What should I search on YouTube?")
        open_url(f"https://www.youtube.com/results?search_query={quote_plus(term)}", "Opening YouTube")
    elif has(q, "where is"):
        place = after(q, "where is")
        open_url(f"https://www.google.com/maps/search/{quote(place)}", f"Showing {place} on the map")
    elif has(q, "weather"):
        weather(after(q, "weather in", "weather at", "weather for"))
    elif has(q, "search for", "search", "who is"):
        term = after(q, "search for", "search") or q
        open_url(f"https://www.google.com/search?q={quote_plus(term)}", f"Searching for {term}")

    # apps and sites
    elif has(q, "open google"):
        open_url("https://www.google.com", "Opening Google")
    elif has(q, "open facebook"):
        open_url("https://www.facebook.com", "Opening Facebook")
    elif has(q, "open chrome"):
        speak("Opening Chrome")
        os.startfile("chrome")
    elif has(q, "open vscode", "open vs code"):
        open_vscode()
    elif has(q, "open calculator"):
        speak("Opening calculator")
        subprocess.Popen("calc.exe")
    elif has(q, "open this pc"):
        subprocess.Popen(["explorer", "shell:MyComputerFolder"])
    elif has(q, "open python"):
        subprocess.Popen([sys.executable], creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
    elif has(q, "play music", "play song"):
        play_music()

    # information and chat
    elif has(q, "news"):
        news()
    elif has(q, "joke"):
        speak(pyjokes.get_joke())
    elif has(q, "time"):
        tell_time()
    elif has(q, "date", "today"):
        tell_date()
    elif has(q, "change your name"):
        name = listen("What would you like to call me?")
        if name:
            NAME_FILE.write_text(name.title(), encoding="utf-8")
            speak(f"Alright, I am {name.title()} now.")
    elif has(q, "my name is"):
        name = after(q, "my name is").title()
        USER_FILE.write_text(name, encoding="utf-8")
        speak(f"Nice to meet you, {name}.")
    elif has(q, "about me", "do you know me", "user details"):
        if USER_FILE.exists():
            speak(f"Your name is {USER_FILE.read_text(encoding='utf-8')}.")
        else:
            speak("I don't know you yet. Say: my name is, followed by your name.")
    elif has(q, "who are you", "how are you developed"):
        speak(f"I am {load_name()}, a voice assistant written in Python.")
    elif has(q, "how are you"):
        speak("I'm fine, thank you. How can I help?")
    elif has(q, "hello", "hi", load_name().lower()):
        speak("Hello! How can I help?")
    elif has(q, "help", "what can you do"):
        speak("I can search Google, YouTube and Wikipedia, open apps, tell the time, date, "
              "news and weather, take notes, play music and control windows and volume.")

    # power (always confirmed)
    elif has(q, "shutdown", "shut down"):
        power("shut down", ["/s", "/t", "10"])
    elif has(q, "restart"):
        power("restart", ["/r", "/t", "10"])
    elif has(q, "hibernate", "sleep my"):
        power("hibernate", ["/h"])

    # keyboard and mouse
    elif has(q, "close window", "close the window"):
        keys("alt", "f4")
    elif has(q, "click"):
        import pyautogui
        pyautogui.click()
    else:
        for phrases, combo in KEY_COMMANDS:
            if has(q, *phrases):
                keys(*combo)
                break
        else:
            speak("Sorry, I don't know that command yet. Say help to hear what I can do.")
    return True


# ---------- web server and page ----------
COMMANDS = {
    "Read aloud": ["read the book <name>", "read document <name>", "read my note", "continue reading"],
    "System": ["take a screenshot", "lock computer", "battery", "open settings", "open task manager",
               "open notepad", "open paint", "open command prompt", "open file explorer",
               "open downloads", "create folder <name>", "shutdown", "restart", "hibernate"],
    "Apps and web": ["open chrome", "open vs code", "open calculator", "open google", "open youtube",
                     "search <topic>", "wikipedia <topic>", "where is <place>", "play music"],
    "Info": ["time", "date", "news", "weather in <city>", "joke", "help"],
    "Window and keys": ["close window", "minimize window", "maximize window", "show desktop",
                        "new tab", "switch window", "volume up", "volume down", "mute", "pause",
                        "type <text>", "press enter", "scroll down", "click"],
    "Voice and Mark": ["female voice", "male voice", "take a note", "change your name",
                       "my name is <name>", "stop listening", "exit"],
}

PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Mark</title><style>
:root{color-scheme:dark}
body{margin:0;background:#0d0b1f;color:#d9d4ff;font:15px/1.6 Consolas,"Cascadia Mono",monospace}
main{max-width:760px;margin:auto;padding:16px}
button,select,input{font:inherit;color:inherit;background:#1b1740;border:1px solid #5b4fb0;border-radius:4px;padding:6px 10px}
#core{display:block;margin:auto;width:min(320px,90vw);aspect-ratio:1;cursor:pointer;background:none;border:0;padding:0}
#status{text-align:center;margin:4px}
.bar{display:flex;gap:8px;justify-content:center;flex-wrap:wrap}
#term{margin-top:12px;border:1px solid #5b4fb0;border-radius:6px;background:#080714;padding:12px}
#log{height:240px;overflow-y:auto;white-space:pre-wrap;overflow-wrap:anywhere}
#log p{margin:0}.you{color:#6ff2c4}
form{display:flex;gap:8px;color:#6ff2c4}#text{flex:1;min-width:0;border:0;background:none;padding:0}
</style></head><body><main>
<button id="core" aria-label="Turn microphone on or off"><canvas id="orb" width="640" height="640" style="width:100%"></canvas></button>
<p id="status">Click the sphere to talk</p>
<div class="bar"><select id="voice" aria-label="Voice"><option value="female">Female voice</option><option value="male">Male voice</option></select>
<button id="stop">Stop speaking</button><button id="clear">Clear</button></div>
<div id="term"><div id="log" aria-live="polite"></div>
<form id="form"><label for="text">you&gt;</label><input id="text" autocomplete="off" autofocus></form></div>
<details><summary>Commands</summary>__COMMANDS__</details></main><script>
const $=id=>document.getElementById(id), queue=[], past=[];
let on=false, busy=false, hearing=false, run=0, rec, analyser, data, at=0, level=0;
const names={female:/female|zira|heera|neerja|swara|samantha|jenny|aria/i, male:/\bmale|david|ravi|prabhat|guy|george|daniel/i};
function add(t,cls){const p=document.createElement("p");p.textContent=t;p.className=cls||"";$("log").append(p);$("log").scrollTop=$("log").scrollHeight}
function status(){$("status").textContent=busy?"Speaking":on?"Listening":"Click the sphere to talk"}

// sphere of points; each point follows one frequency band of the mic
const g=$("orb").getContext("2d"), N=700;
const points=Array.from({length:N},(_,i)=>{const y=1-2*(i+.5)/N, r=Math.sqrt(1-y*y), a=i*2.39996;return[r*Math.cos(a),y,r*Math.sin(a)]});
const calm=matchMedia("(prefers-reduced-motion: reduce)").matches;
function draw(ms){
  const t=ms/1000, turn=calm?0:t*.35;
  if(analyser)analyser.getByteFrequencyData(data);
  let sum=0;if(analyser&&on&&!busy)for(const v of data)sum+=v;
  // the browser does not expose the speech audio, so Mark's own voice is simulated
  const target=busy?.3+.2*Math.sin(t*9)*Math.sin(t*3.7):analyser?sum/data.length/128:0;
  level+=(target-level)*.2;
  g.clearRect(0,0,640,640);
  points.forEach(([x,y,z],i)=>{
    const band=analyser&&on&&!busy?data[Math.floor(Math.abs(y)*(data.length*.6))]/255:level*(.5+.5*Math.sin(y*8+t*6));
    const k=190*(1+band*.45+(calm?0:.02*Math.sin(t*2+i)));
    const rx=x*Math.cos(turn)-z*Math.sin(turn), rz=x*Math.sin(turn)+z*Math.cos(turn);
    g.globalAlpha=.3+.7*(rz+1)/2;
    g.fillStyle=busy?"#ffd27a":on?"#6ff2c4":"#b79bff";
    g.beginPath();g.arc(320+rx*k,320+y*k,1.5+2*(rz+1)/2+band*3,0,7);g.fill();
  });
  requestAnimationFrame(draw);
}
requestAnimationFrame(draw);

async function openAudio(){
  if(analyser)return;
  try{
    const stream=await navigator.mediaDevices.getUserMedia({audio:true});
    const ctx=new AudioContext(), node=ctx.createAnalyser();
    node.fftSize=256;ctx.createMediaStreamSource(stream).connect(node);
    data=new Uint8Array(node.frequencyBinCount);analyser=node;
  }catch{add("Could not open the mic for the animation.")}
}
function mic(){if(rec&&on&&!busy&&!hearing){hearing=true;rec.start()}}
function say(list,more){
  if(!list.length){busy=false;status();mic();return}
  busy=true;status();if(hearing)rec.abort();
  const voices=speechSynthesis.getVoices().filter(v=>v.lang.startsWith("en"));
  const voice=voices.find(v=>names[$("voice").value].test(v.name));
  list.forEach((t,i)=>{
    const u=new SpeechSynthesisUtterance(t);u.voice=voice||voices[0]||null;u.rate=0.88;u.pitch=0.95;
    if(i===list.length-1)u.onend=()=>{busy=false;status();more?send("continue reading",true):mic()};
    queue.push(u);speechSynthesis.speak(u)});
}
async function send(text,quiet){
  if(!text.trim())return;
  if(!quiet)add("you> "+text,"you");
  if(/stop listening/i.test(text)){on=false;if(rec)rec.abort();status();return}
  const mine=++run;speechSynthesis.cancel();busy=true;status();
  try{
    const r=await fetch("/command",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text})});
    const d=await r.json();if(mine!==run)return;
    if(d.voice)$("voice").value=d.voice;
    d.replies.forEach(t=>add("mark> "+t));say(d.replies,d.more);
  }catch{busy=false;status();add("Cannot reach Mark. Is the Python file still running?")}
}
$("stop").onclick=()=>{run++;speechSynthesis.cancel();busy=false;status();mic()};
$("clear").onclick=()=>$("log").textContent="";
$("form").onsubmit=e=>{e.preventDefault();const t=$("text").value;if(t.trim())past.push(t);at=past.length;send(t);$("text").value=""};
$("text").onkeydown=e=>{
  if(e.key!=="ArrowUp"&&e.key!=="ArrowDown")return;
  e.preventDefault();at=Math.max(0,Math.min(past.length,at+(e.key==="ArrowUp"?-1:1)));$("text").value=past[at]||""};
const R=window.SpeechRecognition||window.webkitSpeechRecognition;
if(R){rec=new R();rec.lang="en-IN";
  rec.onresult=e=>send(e.results[0][0].transcript);
  rec.onend=()=>{hearing=false;setTimeout(mic,300)};
  rec.onerror=e=>{if(!["no-speech","aborted"].includes(e.error)){on=false;status();add("Mic problem: "+e.error)}};
  $("core").onclick=async()=>{on=!on;status();if(on){await openAudio();mic()}else rec.abort()};
}else add("Voice input needs Chrome or Edge. You can still type.");
add("mark> Ready. Type a command, or click the sphere and speak.");
</script></body></html>"""

app = Flask(__name__)
lock = threading.Lock()


@app.before_request
def local_only():
    if request.host not in ("127.0.0.1:5000", "localhost:5000"):
        abort(403)


@app.get("/")
def home():
    listing = "".join(f"<p><b>{group}:</b> {', '.join(items)}</p>" for group, items in COMMANDS.items())
    return PAGE.replace("__COMMANDS__", listing.replace("<name>", "(name)").replace("<topic>", "(topic)")
                        .replace("<place>", "(place)").replace("<city>", "(city)").replace("<text>", "(text)"))


@app.post("/command")
def command():
    if not request.is_json:
        abort(415)
    text = str(request.json.get("text", "")).lower().strip(" .!?")
    with lock:
        replies.clear()
        answers.clear()
        state.update(voice=None, more=False)
        query, given = text, []
        if state["pending"]:
            query, previous = state["pending"]
            given = previous + [text]
        state["pending"] = None
        answers.extend(given)
        try:
            if query:
                handle(query)
        except NeedInput:
            state["pending"] = (query, given)
        except Exception as e:
            print(f"Error: {e}")
            speak("Sorry, I could not do that.")
        return jsonify(replies=replies.copy(), voice=state["voice"], more=state["more"])


if __name__ == "__main__":
    threading.Timer(1, webbrowser.open, ["http://127.0.0.1:5000"]).start()
    app.run(host="127.0.0.1", port=5000)
