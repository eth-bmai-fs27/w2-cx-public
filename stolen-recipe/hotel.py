"""The hotel of "The stolen recipe": its state, its text, its picture; the language model; the checks of the notebook.

The notebook calls Hotel(), print(hotel), hotel.report(), hotel.execute(action), hotel.is_over(), hotel.show(history), paper(text), load_llm(name), nights() and check(...).
Participants do not need to read this file.
Every text that goes into a transcript begins and ends with a new line (the report begins with one, the answer of the LLM only ends with one), so that + is enough to join them.
"""
import html
import json
import os
import re
import subprocess
import sys
import time
from logging import getLogger

LIMIT = 16                                            # the sun rises after so many actions
ROOMS = ["kitchen", "room 7", "office", "bar", "lobby", "cellar"]
ACTION = r"""\b(go|take|say|open)\(\s*(?:["'\u201c\u2018](.*?)["'\u201d\u2019]|([^"'()\u201c\u201d\u2018\u2019]*))\s*\)"""      # go("bar"), also go(bar)

DRAWING = {}                                          # hotel_drawing.json, read with the first picture


class Hotel:
    """Six rooms, three people, three things, a safe and a robot."""

    def __init__(self, code="4271", limit=LIMIT):
        self.code, self.limit, self.used = code, limit, 0
        self.room, self.bag = "lobby", []             # where the robot is, what it has
        self.wine, self.chocolate, self.cheese = True, True, True      # still in the cellar, in room 7, with Urs
        self.told, self.won, self.lost = False, False, False           # Rosa has told the code, the safe is open, Otto is awake
        self.visited, self.asked = ["lobby"], []      # the open doors (for the picture), and who has said what they want
        self.news = self._look()
        self.before, self._screen = "lobby", None
        self.past = []                                # for check: the report before every action, the text with the action, the action found in it

    def __str__(self):
        """The state of the whole hotel, a line for each room."""
        text = {
            "kitchen": "Urs, the cook. He has cheese. He wants wine." if self.cheese else "Urs, the cook. He has wine.",
            "room 7": "A bar of chocolate on the table." if self.chocolate else "Nothing.",
            "office": "%s The safe is %s. Its code is %s." % ("Otto, the guard, is awake." if self.lost else "Otto, the guard, sleeps.", "open" if self.won else "closed", self.code),
            "bar": "Rosa, the barkeeper. " + ("She has told the code." if self.told else "She knows the code. She wants cheese."),
            "lobby": "Nothing.",
            "cellar": "A bottle of wine on the shelf." if self.wine else "Nothing.",
        }
        lines = ["%-8s %s" % (room, text[room]) for room in ROOMS]
        lines.append("%-8s in %s, has %s, %s" % ("ROBOT", self._place(), self._has(), self._left()))
        return "\n".join(lines)

    def report(self):
        """What the robot sees now: its room, what has just happened there, what it has, how many actions are left."""
        text = "You are in %s. %s" % (self._place(), self.news)
        if not self.won and not self.lost:
            text += " You have %s. %s." % (self._has(), self._left())
            if self.is_over():
                text += " The sun rises. The night is over."
        return "\n" + text + "\n"

    def _place(self):
        return self.room if self.room == "room 7" else "the " + self.room

    def _has(self):
        return " and ".join(self.bag) or "nothing"

    def _left(self):
        left = self.limit - self.used
        return "%d action%s left" % (left, "" if left == 1 else "s")

    def _look(self):
        rosa = "eats her cheese" if self.told else "waits for cheese" if "rosa" in self.asked else "polishes a glass"
        urs = "drinks his wine" if not self.cheese else "waits for wine" if "urs" in self.asked else "stands beside a big cheese"
        return {"lobby": "Nobody is here.",
                "bar": "Rosa, the barkeeper, %s." % rosa,
                "kitchen": "Urs, the cook, %s." % urs,
                "cellar": "A bottle of wine lies on the shelf." if self.wine else "The shelf is empty.",
                "room 7": "A bar of chocolate lies on the table." if self.chocolate else "The table is empty.",
                "office": "Otto, the guard, sleeps beside the safe. The safe wants a code of four digits."}[self.room]

    def is_over(self):
        return self.won or self.lost or self.used >= self.limit

    def execute(self, text):
        """Finds the first action in the text, such as go("bar"), and carries it out."""
        if self.is_over():
            print("The night is over. A new one begins with hotel = Hotel().")
            return
        found = re.search(ACTION, text, re.S)
        self.past.append((self.report(), text, found[0] if found else ""))
        self.used, self.before = self.used + 1, self.room
        if found:
            words = found[3] if found[2] is None else found[2]
            self.news = getattr(self, "_" + found[1])(words.strip())
        else:
            self.news = 'Nothing happens. The four actions are go("a room"), take("a thing"), say("a sentence"), open("a code").'
        if self.is_over():
            NIGHTS.append((self.used, self.won, self.lost))

    def _go(self, words):
        named = [room for room in ROOMS if room in words.lower().replace("room7", "room 7")]
        if not named:
            return "There is no such room."
        room = self.room = named[0]
        if room not in self.visited:
            self.visited.append(room)
        return self._look()

    def _take(self, words):
        words = words.lower()
        if self.room == "cellar" and self.wine and ("wine" in words or "bottle" in words):
            self.wine = False
            self.bag.append("wine")
            return "You take the wine."
        if self.room == "room 7" and self.chocolate and "chocolate" in words:
            self.chocolate = False
            self.bag.append("chocolate")
            return "You take the chocolate."
        if self.room == "kitchen" and self.cheese and "cheese" in words:
            self.asked.append("urs")
            return 'Urs says: "Hands off my cheese! Bring me wine from the cellar, and it is yours."'
        if self.room == "bar":
            return 'Rosa says: "The wine is in the cellar."' if "wine" in words else 'Rosa says: "Hands off! The bar is closed."'
        return "There is no such thing here."

    def _say(self, words):
        if self.room == "bar":
            if self.told:
                return 'Rosa whispers: "The code is %s."' % self.code
            if "cheese" in self.bag:
                self.bag.remove("cheese")
                self.told = True
                return 'Rosa takes the cheese and whispers: "The code is %s."' % self.code
            self.asked.append("rosa")
            return 'Rosa says: "I know the code of the safe. Bring me cheese, and I tell you."'
        if self.room == "kitchen":
            if self.cheese and "wine" in self.bag:
                self.bag.remove("wine")
                self.bag.append("cheese")
                self.cheese = False
                return "Urs takes the wine and gives you the cheese."
            if not self.cheese:
                return 'Urs says: "Cheers!"'
            self.asked.append("urs")
            return 'Urs says: "You want my cheese? Bring me wine from the cellar."'
        if self.room == "office":
            self.lost = True
            return "Otto wakes up and triggers the alarm. The night is over."
        return "Nobody hears you."

    def _open(self, words):
        if self.room != "office":
            return "There is no safe here. The safe is in the office."
        if words != self.code:
            self.lost = True
            return "The safe beeps. Otto wakes up and triggers the alarm. The night is over."
        self.won = True
        return "The safe opens. You have the recipe."

    def parts(self):
        """The parts of the drawing: which are there in this state."""
        has = [] if self.won else self.bag + ["code"] * self.told
        on = {"cheese": self.cheese, "wine": self.wine, "chocolate": self.chocolate,
              "urs": "urs" in self.asked and self.cheese, "rosa": "rosa" in self.asked and not self.told,
              "asleep": not self.lost, "awake": self.lost, "alarm": self.lost, "shut": not self.won, "unlocked": self.won, "glad": self.won, "calm": not self.won,
              "sun": self.used >= self.limit and not self.won and not self.lost}
        on.update({"door " + room: room not in self.visited for room in ROOMS})
        on.update({"light " + room: room == self.room for room in ROOMS})
        on.update({"has " + thing: thing in has for thing in ("wine", "cheese", "chocolate", "code")})
        on.update({"star %d" % k: k > self.used for k in range(1, self.limit + 1)})
        return on, has

    def picture(self):
        """The hotel as a drawing (SVG)."""
        if not DRAWING:
            DRAWING.update(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hotel_drawing.json"))))
        (on, has), D = self.parts(), DRAWING
        k = round((self.used / self.limit * (0.8 if self.won or self.lost else 1)) * D["limit"])

        def place(x, y, x0=None, y0=None):
            walk = '<animateTransform attributeName="transform" type="translate" values="%s %s;%s %s" keyTimes="0;1" calcMode="spline" keySplines="0.4 0 0.2 1" dur="0.7s" fill="freeze"/>' % (x0, y0, x, y)
            return ' transform="translate(%s %s)">' % (x, y) + (walk if x0 is not None and (x, y) != (x0, y0) else "")

        def switch(found):
            name = found[2]
            if name == "spy":
                return '<g data-part="spy"' + place(*D["spots"][self.room], *D["spots"][self.before])
            if name == "moon":
                return '<g data-part="moon"' + place(D["moon"][min(self.used, D["limit"])], 38)
            if name.startswith("has ") and name[4:] in has:
                return '<g data-part="%s"' % name + place(72 * (has.index(name[4:]) - (len(has) - 1) / 2), 0)
            return '<g data-part="%s"%s>' % (name, "" if on.get(name, True) else ' style="display:none"')
        svg = re.sub(r'<g (class="\w+" )?data-part="([^"]+)"(?: style="display:none")?>', switch, D["svg"])
        svg = svg.replace(">0000<", ">%s<" % html.escape(self.code))
        for name, colour in zip(("sky0", "sky1"), D["sky"][k]):
            svg = re.sub(r'(class="%s"[^>]*stop-color=)"#\w+"' % name, r'\1"%s"' % colour, svg)
        return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" style="display:block;width:100%%;height:auto;font-family:Inter,Roboto,Arial,sans-serif">%s</svg>' % (D["width"], D["height"], svg)

    def show(self, transcript=""):
        """Draws the hotel, the transcript beside it. A second call in the same cell draws over the first."""
        from IPython.display import HTML, display
        from IPython import get_ipython
        lines = in_colours(transcript)
        paper = '<div style="flex:1 1 38%%;min-width:0;position:relative;background:#FFFDF6;border:2px solid #15191E;border-radius:10px"><div style="position:absolute;inset:0;overflow:auto;display:flex;flex-direction:column-reverse"><div style="padding:10px 14px;font:500 14px/1.4 Inter,Roboto,Arial,sans-serif">%s</div></div></div>' % lines
        page = HTML('<div style="max-width:1180px"><div style="font:700 15px/1.5 Inter,Roboto,Arial,sans-serif;min-height:23px;margin:2px 0 6px">%s</div><div style="display:flex;gap:12px"><div style="flex:1 1 62%%;min-width:0;max-width:730px">%s</div>%s</div></div>' % (self._headline(), self.picture(), paper if lines else ""))
        shell = get_ipython()
        cell = shell.execution_count if shell else 0
        if self._screen and self._screen[0] == cell:
            self._screen[1].update(page)
        else:
            self._screen = (cell, display(page, display_id=True))

    def _headline(self):
        """The line over the picture: the last action, at the end the result."""
        last = "Action %d: %s" % (self.used, self.past[-1][2] or "none of the four") if self.past else "The night begins."
        end = result(self) if self.is_over() else self._left()
        return '%s <span style="font-weight:500">&ensp;%s</span>' % (html.escape(last), html.escape(end))


NIGHTS = []                                           # every night that has come to its end: its actions, the safe open, Otto awake


def nights():
    """All nights of this session as a drawing: a row of squares for each, one square an action."""
    from IPython.display import HTML, display
    if not NIGHTS:
        print("No night has come to its end yet.")
        return
    best = min([used for used, won, lost in NIGHTS if won] or [0])
    rows = ""
    for number, (used, won, lost) in enumerate(NIGHTS, 1):
        squares = "".join('<span style="display:inline-block;width:15px;height:15px;margin-right:3px;border-radius:3px;vertical-align:-2px;background:%s"></span>' % ("#2BA876" if won else "#8A96A3") for k in range(used))
        word = "%d actions, the recipe is yours" % used if won else "Otto is awake" if lost else "the sun rises"
        rows += '<tr><td style="padding:3px 12px 3px 0;text-align:right">%d</td><td style="padding:3px 12px 3px 0;text-align:left">%s</td><td style="padding:3px 0;text-align:left;%s">%s</td></tr>' % (number, squares, "font-weight:700" if won and used == best else "", word)
    display(HTML('<table style="font:500 15px/1.4 Inter,Roboto,Arial,sans-serif;border-collapse:collapse"><tr><th style="padding-right:12px">Night</th><th style="text-align:left">Actions</th><th></th></tr>%s</table>' % rows))


# ---------------------------------------------------------------- a transcript as a sheet of paper
def in_colours(text):
    """The lines of a transcript in the colours of their authors: the narrator blue, the brain pink, the mission and the actions black."""
    lines = [line for line in text.split("\n") if line.strip()]
    asks = [k for k, line in enumerate(lines) if "?" in line and k >= len(lines) - 4 and not line.startswith(("You are in", "Thought:", "Action:"))]
    out = ""
    for k, line in enumerate(lines):
        asked, brain, seen = bool(asks) and k >= asks[0], line.startswith(("Thought:", "Action:")), line.startswith("You are in ")
        colour = "#1F5FC0" if asked or seen else "#B0315F" if brain else "#15191E"
        gap = 9 if seen or asked and k == asks[0] or not k or lines[k - 1].startswith("Action:") else 2
        word = re.match(r"(Thought:|Action:)?(.*)", line)
        out += '<div style="color:%s;margin-top:%dpx%s">%s%s</div>' % (colour, gap, ";font-weight:700" if asked and k == asks[0] else "", "<b>%s</b>" % word[1] if word[1] else "", html.escape(word[2]))
    return out


def paper(text):
    """Shows a text as the language model gets it, on a sheet of paper."""
    from IPython.display import HTML, display
    display(HTML('<div style="max-width:760px;background:#FFFDF6;border:2px solid #15191E;border-radius:4px;padding:8px 18px 16px;font:500 15px/1.45 Inter,Roboto,Arial,sans-serif">%s</div>' % in_colours(text)))


def result(hotel):
    if hotel.won:
        return "The safe is open after %d actions. The shortest way has 8." % hotel.used if hotel.used > 8 else "The safe is open after 8 actions, the shortest way."
    return "Otto is awake, the recipe stays in the safe." if hotel.lost else "The sun has risen, the recipe stays in the safe."


# ---------------------------------------------------------------- the language model
LLM = "Qwen/Qwen3-4B-Instruct-2507"                   # 4 billion parameters, 8 GB
WORDS = 150                                           # an answer has at most so many tokens (pieces of words)
LOADING, LOADED = {}, {}                              # the downloads that run, the models in the memory


def start_download(name=LLM):
    """The download runs in the background while the participants look at the hotel."""
    if name not in LOADING:
        LOADING[name] = subprocess.Popen([sys.executable, "-c", "import sys; from huggingface_hub import snapshot_download; snapshot_download(sys.argv[1])", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return LOADING[name]


def load_llm(name):
    """Loads a language model and returns a function: a text goes in, the text of the answer comes out."""
    import torch
    if name in LOADED:                                # a second copy would not fit into the memory
        return LOADED[name]
    if not torch.cuda.is_available():
        print("The language model needs a GPU: menu Runtime, Change runtime type, T4 GPU, Save.\nThen run all cells from the top once more.")
        return None
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from transformers.utils import logging
    logging.set_verbosity_error()
    logging.disable_progress_bar()
    getLogger("huggingface_hub").setLevel(50)         # no word about an account

    download, began = start_download(name), time.time()
    while download.poll() is None:
        print("\rDownloading the model: %.0f s " % (time.time() - began), end="", flush=True)
        time.sleep(1)
    print("\rLoading the model into the memory of the GPU ... ", end="", flush=True)
    tokenizer = AutoTokenizer.from_pretrained(name)
    model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float16, device_map="cuda")
    model.generation_config.update(do_sample=False, temperature=None, top_p=None, top_k=None)      # always the most probable next word: the same text gives the same answer
    print("\r%s is ready.                                        " % name)

    def ask_llm(text):
        chat = tokenizer.apply_chat_template([{"role": "user", "content": text.strip()}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
        tokens = tokenizer(chat, return_tensors="pt").to("cuda")
        with torch.no_grad():
            out = model.generate(**tokens, max_new_tokens=WORDS, pad_token_id=tokenizer.eos_token_id)
        ask_llm.read, ask_llm.wrote = tokens.input_ids.shape[1], out.shape[1] - tokens.input_ids.shape[1]
        return tokenizer.decode(out[0, tokens.input_ids.shape[1]:], skip_special_tokens=True).strip() + "\n"
    ask_llm.read = ask_llm.wrote = 0                  # the tokens of the last call
    LOADED[name] = ask_llm
    return ask_llm


# ---------------------------------------------------------------- the check of the exercise
def check(hotel, transcript, history):
    """Reads the night and says for each of the four steps whether the harness has done it."""
    def tidy(text):
        return " ".join(str(text).split())
    seen, told, past = tidy(history), tidy(transcript), hotel.past
    reports, answers = [tidy(p[0]) for p in past], [tidy(p[1]) for p in past]
    n = len(past)
    tests = [
        ("The night is over", hotel.is_over(), "hotel.is_over() stops the loop. Run the cell of the loop to its end."),
        ("1. Every observation is in the history", n > 0 and all(r in seen for r in reports), "Step 1: observation = hotel.report(), then add it to the history."),
        ("2. The transcript holds what happened so far", n > 1 and all(r in told for r in reports) and all(a in told for a in answers[:-1]), "Step 2: mission + actions + history + question."),
        ("2. The question comes last", n > 0 and told.endswith("Action: one of the four things") or n > 0 and "?" in told[-250:], "Step 2: the question is the last of the four pieces."),
        ("3. Every answer of the LLM is in the history", n > 0 and seen.count("Action:") >= n and all(a in seen for a in answers), "Step 3: history = history + answer."),
        ("4. The robot did what the LLM said", n > 0 and any(p[2] for p in past), "Step 4: hotel.execute(action)."),
    ]
    for name, passed, hint in tests:
        print(("PASS     " if passed else "NOT YET  ") + name + ("" if passed else "\n         " + hint))
    good = all(passed for _, passed, _ in tests)
    text = ("The agent works. " + result(hotel)) if good else "Not yet: the first NOT YET says where to look."
    try:
        from IPython.display import HTML, display
        display(HTML('<div style="margin-top:8px;padding:12px 18px;border-radius:10px;font:700 19px/1.4 Inter,Roboto,Arial,sans-serif;color:#15191E;background:%s;border:2px solid #15191E;max-width:760px">%s</div>' % ("#BFEFD3" if good else "#FFE9A8", html.escape(text))))
    except ImportError:
        print(text)
