# MARK: Voice Assistant

MARK is a voice assistant for Windows, written in Python in a single file. It runs a small Flask server on your computer and opens in your browser, where you can speak or type commands. It can search the web, open apps, control windows and volume, take notes, read documents aloud and report the news and weather. An animated sphere reacts while it listens and speaks.

## Requirements

- Windows
- Python 3.10 or newer
- Google Chrome or Microsoft Edge (needed for voice input)
- A microphone (optional if you only type)
- Internet connection for voice recognition, news, weather and Wikipedia

## Installation

Keep `mark_assistant.py` and `requirements.txt` in the same folder. Open a terminal in that folder and run:

```
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
```

In PowerShell, if activation is blocked, use Command Prompt instead.

## Run

```
python mark_assistant.py
```

The page opens at http://127.0.0.1:5000. If it opens in another browser, copy the address into Chrome or Edge. To stop the program, press `Ctrl+C` in the terminal.

## How to use

1. Click the sphere and allow microphone access.
2. Speak a command, or type it in the box and press Enter.
3. Click the sphere again, or say "stop listening", to turn the mic off.

- Choose a female or male voice from the menu.
- **Stop speaking** interrupts a reply, and **Clear** empties the log.
- Use the Up and Down arrow keys to repeat typed commands.
- When MARK asks a question (such as "yes or no"), reply by voice or text.

## Commands

Replace words in `<brackets>` with your own.

### Reading and notes
| Command | What it does |
|---|---|
| `read the book <name>` / `read document <name>` | Reads a PDF, DOCX, TXT or MD file whose file name matches |
| `continue reading` | Reads the next part |
| `take a note` / `write a note` / `make a note` | Asks what to write and saves it |
| `read my note` | Reads your saved notes |

Documents are searched in the program folder and in Documents, Downloads and Desktop (including OneDrive). Scanned PDFs cannot be read.

### System
| Command | What it does |
|---|---|
| `take a screenshot` | Captures the screen after 3 seconds, saved in `Pictures\MarkScreenshots` |
| `lock computer` | Locks the PC |
| `battery` / `system status` | Shows battery, CPU and memory use |
| `create folder <name>` | Creates a folder on the Desktop |
| `open settings` | Opens Windows Settings |
| `shutdown` / `restart` / `hibernate` | Asks for confirmation first |

### Apps and web
| Command | What it does |
|---|---|
| `open notepad` / `paint` / `task manager` / `command prompt` / `file explorer` | Opens the app |
| `open calculator` / `chrome` / `vs code` / `python` / `this pc` | Opens the app or location |
| `open downloads` / `documents` / `desktop` / `pictures` | Opens the folder |
| `open google` / `open facebook` | Opens the website |
| `youtube <topic>` | Searches YouTube |
| `search <topic>` / `who is <name>` | Searches Google |
| `wikipedia <topic>` | Reads a short summary |
| `where is <place>` | Opens Google Maps |
| `play music` | Plays a random song from your Music folder |

Say each app or folder name in full, for example `open paint` or `open documents`.

### Information and chat
| Command | What it does |
|---|---|
| `time` / `date` | Tells the time or date |
| `news` | Reads the top 5 headlines (India) |
| `weather` / `weather in <city>` | Current weather (default: Bengaluru) |
| `joke` | Tells a joke |
| `hello` / `how are you` / `who are you` | Small talk |
| `my name is <name>` | Remembers your name |
| `about me` | Tells you your saved name |
| `change your name` | Renames the assistant |
| `help` | Lists what it can do |

### Window, keyboard and mouse
| Command | What it does |
|---|---|
| `close window` | Closes the active window |
| `minimize window` / `maximize window` / `show desktop` | Manages windows |
| `new tab` / `new file` / `switch tab` / `switch window` | Keyboard shortcuts |
| `volume up` / `volume down` / `mute` | Controls volume |
| `pause` / `resume` | Plays or pauses media |
| `scroll up` / `scroll down` | Presses the Up or Down arrow |
| `press left` / `press right` / `press enter` | Presses the key |
| `type <text>` | Types the text (in lowercase) |
| `click` | Clicks at the mouse position |

These act on whichever window is active. When typing commands into the MARK page, that window is the browser itself.

### Voice and exit
| Command | What it does |
|---|---|
| `female voice` / `male voice` | Changes the voice |
| `stop listening` | Turns off the mic |
| `exit` / `goodbye` | Says goodbye (press `Ctrl+C` to actually stop the program) |

## Files created

MARK saves these next to the script: `note.txt`, `user_name.txt` and `assistant_name.txt`.

## Troubleshooting

- **Voice input not working:** use Chrome or Edge, allow the microphone and check your internet connection.
- **"Cannot reach Mark":** make sure the Python program is still running.
- **"Sorry, I could not do that":** check the terminal for the error message.
