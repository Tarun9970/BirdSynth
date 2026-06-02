import tkinter as tk
from tkinter import ttk
import numpy as np
import sounddevice as sd
import threading

# ── GLOBAL CONFIG ────────────────────────────────────────────────────────────
SAMPLE_RATE = 44100

# ── COLOUR PALETTE ───────────────────────────────────────────────────────────
BG      = "#0d1117"   # deepest background
BG2     = "#161b22"   # card background
BG3     = "#21262d"   # slider trough / inset
BORDER  = "#30363d"   # subtle borders
TEXT    = "#e6edf3"   # primary text
TEXT2   = "#8b949e"   # muted text

BLUE_D  = "#1f6feb";  BLUE_L  = "#58a6ff"
GREEN_D = "#1a7f37";  GREEN_L = "#3fb950"
AMBER_D = "#9a6700";  AMBER_L = "#d29922"
PURP_D  = "#6e40c9";  PURP_L  = "#bc8cff"
RED_D   = "#6e1a1a";  RED_L   = "#f85149"

KEY_META = {
    "chirp":            ("A", "SINGLE CHIRP",    "Marinelli expressive burst",  BLUE_D,  BLUE_L),
    "trill":            ("S", "CANARY TRILL",     "Rapid glottic flutter",       GREEN_D, GREEN_L),
    "pulse":            ("D", "HAWK / CROW CALL", "Slow warning pulses",         AMBER_D, AMBER_L),
    "background_drone": ("F", "FOREST DRONE",     "4-second ambient layer",      PURP_D,  PURP_L),
}

# ── REAL-TIME AUDIO MIXER ────────────────────────────────────────────────────
class AudioMixer:
    """
    Runs a persistent sd.OutputStream whose callback sums all active
    voices on every audio block — true polyphonic mixing.
    """
    def __init__(self):
        self.voices: list[dict] = []
        self.lock = threading.Lock()
        self.stream = sd.OutputStream(
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="float32",
            blocksize=512,
            callback=self._callback,
        )
        self.stream.start()

    def _callback(self, outdata, frames, time_info, status):
        mixed = np.zeros(frames, dtype="float32")
        with self.lock:
            finished = []
            for i, v in enumerate(self.voices):
                end = v["pos"] + frames
                chunk = v["data"][v["pos"]:end]
                mixed[: len(chunk)] += chunk
                v["pos"] = end
                if v["pos"] >= len(v["data"]):
                    finished.append(i)
            for i in reversed(finished):
                self.voices.pop(i)
        # Soft clip — prevents digital distortion when many layers stack
        np.tanh(mixed, out=mixed)
        outdata[:] = mixed.reshape(-1, 1)

    def add_voice(self, waveform: np.ndarray):
        with self.lock:
            self.voices.append({"data": waveform.astype("float32"), "pos": 0})

    def voice_count(self) -> int:
        with self.lock:
            return len(self.voices)

    def stop_all(self):
        with self.lock:
            self.voices.clear()

    def close(self):
        self.stop_all()
        self.stream.stop()
        self.stream.close()


mixer = AudioMixer()

# ── WAVEFORM SYNTHESIS ────────────────────────────────────────────────────────
def create_chirp_waveform(pitch, speed, croak, style, duration=1.5):
    """
    FM + AM synthesis with:
    - Bounded LFO pitch drift (replaces v8 unbounded random walk)
    - Marinelli odd-ratio FM modulation
    - AM larynx flutter
    - tanh syrinx saturation
    """
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)

    # ── Bounded organic pitch wobble (LFO, not random walk) ──────────────────
    lfo_rate  = np.random.uniform(3.0, 8.0)          # 3–8 Hz
    lfo_depth = np.random.uniform(0.5, 2.5)          # ±2.5 Hz max drift
    lfo_phase = np.random.uniform(0, 2 * np.pi)
    pitch_drift = lfo_depth * np.sin(2 * np.pi * lfo_rate * t + lfo_phase)

    # ── Rhythm / envelope mask ────────────────────────────────────────────────
    rhythm_mask = np.zeros_like(t)
    if style == "chirp":
        chirp_phase = np.clip(t / 0.25, 0, 1)
        rhythm_mask = np.sin(np.pi * chirp_phase) * np.exp(-3.5 * chirp_phase)
    elif style == "trill":
        trill_freq  = (speed * 0.12) + 6.0
        rhythm_mask = (np.sin(2 * np.pi * trill_freq * t) + 1.0) * 0.5
        rhythm_mask = np.power(rhythm_mask, 3.0)
    elif style == "pulse":
        rhythm_mask = np.clip(np.sin(2 * np.pi * 3.5 * t), 0, 1) ** 2
    else:  # drone
        rhythm_mask = np.ones_like(t)

    # ── FM oscillators ────────────────────────────────────────────────────────
    base_freq   = pitch * 10
    pitch_sweep = base_freq * np.exp(-3.0 * (t % 0.35))
    modulator   = np.sin(2 * np.pi * speed * 8 * t)
    fm_depth    = (croak * 14) * rhythm_mask
    inst_freq   = base_freq + (pitch_sweep * 0.25) + (modulator * fm_depth) + pitch_drift
    inst_freq   = np.maximum(inst_freq, 20)
    phase       = 2 * np.pi * np.cumsum(inst_freq) / SAMPLE_RATE
    carrier     = np.sin(phase)

    # ── AM larynx flutter ─────────────────────────────────────────────────────
    am_wave    = (np.sin(2 * np.pi * ((speed * 4) + 45) * t) + 1.0) * 0.5
    am_depth   = (croak / 160.0) * 0.75
    vol_shaker = 1.0 - (am_depth * (1.0 - am_wave))

    # ── Syrinx tanh saturation ────────────────────────────────────────────────
    raw       = carrier * vol_shaker
    distorted = np.tanh(raw * 2.0)
    fade      = np.linspace(1.0, 0.0, len(t)) ** 2
    return distorted * rhythm_mask * fade * 0.25


def trigger_layer(style_key: str):
    p, s, c = pitch_var.get(), speed_var.get(), croak_var.get()
    dur      = 4.0 if style_key == "background_drone" else 1.5
    style    = "drone" if style_key == "background_drone" else style_key

    def _generate():
        waveform = create_chirp_waveform(p, s, c, style, duration=dur)
        mixer.add_voice(waveform)
        update_voice_count()

    threading.Thread(target=_generate, daemon=True).start()
    flash_key(style_key)


def panic_stop():
    mixer.stop_all()
    flash_key("panic")
    update_voice_count()


# ── UI HELPERS ────────────────────────────────────────────────────────────────
key_widgets: dict[str, tuple] = {}   # style → (canvas, rect_id, dim_color, lit_color)

def flash_key(style_key: str):
    if style_key not in key_widgets:
        return
    canvas, rect_id, dim, lit = key_widgets[style_key]
    canvas.itemconfig(rect_id, fill=lit)
    canvas.after(200, lambda: canvas.itemconfig(rect_id, fill=dim))

def update_voice_count():
    count = mixer.voice_count()
    voice_label.config(
        text=f"{'●' * min(count, 8)}{'○' * max(0, 8 - count)}  {count} active layer{'s' if count != 1 else ''}",
        fg=GREEN_L if count > 0 else TEXT2,
    )
    root.after(250, update_voice_count)   # poll every 250 ms


# ── BUILD UI ──────────────────────────────────────────────────────────────────
root = tk.Tk()
root.title("Aves Synth v9")
root.geometry("560x740")
root.configure(bg=BG)
root.resizable(False, False)

# ── Header ────────────────────────────────────────────────────────────────────
hdr = tk.Frame(root, bg=BG)
hdr.pack(fill="x", padx=24, pady=(22, 6))

tk.Label(hdr, text="AVES", font=("Courier", 30, "bold"), bg=BG, fg=BLUE_L).pack(side="left")
tk.Label(hdr, text=" SYNTH", font=("Courier", 30, "bold"), bg=BG, fg=TEXT).pack(side="left")
tk.Label(hdr, text=" v9", font=("Courier", 14), bg=BG, fg=TEXT2).pack(side="left", pady=(12, 0))
tk.Label(hdr, text="FM / AM Bird Instrument", font=("Courier", 9), bg=BG, fg=TEXT2).pack(side="right", pady=(14, 0))

tk.Frame(root, bg=BORDER, height=1).pack(fill="x", padx=24)

# ── Sliders ───────────────────────────────────────────────────────────────────
# Configure ttk style once
style_obj = ttk.Style()
style_obj.theme_use("clam")
style_obj.configure(
    "Synth.Horizontal.TScale",
    background=BG2,
    troughcolor=BG3,
    sliderthickness=20,
    sliderrelief="flat",
    borderwidth=0,
)

def make_slider(label, from_, to_, default, accent_color):
    card = tk.Frame(root, bg=BG2, highlightbackground=BORDER, highlightthickness=1)
    card.pack(fill="x", padx=24, pady=6)

    top = tk.Frame(card, bg=BG2)
    top.pack(fill="x", padx=14, pady=(10, 0))
    tk.Label(top, text=label, font=("Courier", 10, "bold"), bg=BG2, fg=TEXT).pack(side="left")
    val_lbl = tk.Label(top, text=str(default), font=("Courier", 10, "bold"), bg=BG2, fg=accent_color)
    val_lbl.pack(side="right")

    var = tk.DoubleVar(value=default)
    ttk.Scale(
        card, from_=from_, to=to_, orient="horizontal", length=508,
        variable=var, style="Synth.Horizontal.TScale",
        command=lambda v: val_lbl.config(text=f"{float(v):.0f}"),
    ).pack(padx=14, pady=(4, 12))

    return var

pitch_var = make_slider("VOICE PITCH",        80,  800, 450, BLUE_L)
speed_var = make_slider("VIBRATION SPEED",     1,  150,  40, GREEN_L)
croak_var = make_slider("FM / AM CROAK DEPTH", 0,  120,  30, AMBER_L)

# ── Voice layer meter ─────────────────────────────────────────────────────────
meter_frame = tk.Frame(root, bg=BG)
meter_frame.pack(fill="x", padx=24, pady=(4, 0))
voice_label = tk.Label(
    meter_frame,
    text="○○○○○○○○  0 active layers",
    font=("Courier", 9),
    bg=BG, fg=TEXT2,
)
voice_label.pack(side="right")

# ── Performance keys section ──────────────────────────────────────────────────
tk.Frame(root, bg=BORDER, height=1).pack(fill="x", padx=24, pady=(10, 0))
tk.Label(root, text="PERFORMANCE KEYS", font=("Courier", 9, "bold"), bg=BG, fg=TEXT2).pack(pady=(8, 4))

KEY_W, KEY_H = 512, 58

for style_key, (char, name, desc, dim, lit) in KEY_META.items():
    c = tk.Canvas(root, width=KEY_W, height=KEY_H, bg=BG, highlightthickness=0)
    c.pack(pady=3)

    rect = c.create_rectangle(0, 0, KEY_W, KEY_H, fill=dim, outline=BORDER, width=1)

    # Key badge
    c.create_rectangle(0, 0, 46, KEY_H, fill=lit, outline="")
    c.create_text(23, KEY_H // 2, text=char, font=("Courier", 20, "bold"), fill=BG, anchor="center")

    # Labels
    c.create_text(60, 19, text=name, font=("Courier", 12, "bold"), fill=TEXT, anchor="w")
    c.create_text(60, 38, text=desc,  font=("Courier", 9),           fill=TEXT2, anchor="w")

    key_widgets[style_key] = (c, rect, dim, lit)
    c.bind("<Button-1>", lambda e, sk=style_key: trigger_layer(sk))

# ── Panic bar ─────────────────────────────────────────────────────────────────
pc = tk.Canvas(root, width=KEY_W, height=44, bg=BG, highlightthickness=0)
pc.pack(pady=(10, 0))
panic_rect = pc.create_rectangle(0, 0, KEY_W, 44, fill=RED_D, outline=BORDER, width=1)
pc.create_text(KEY_W // 2, 22, text="[ SPACEBAR ]  ·  PANIC STOP — MUTE ALL",
               font=("Courier", 10, "bold"), fill=RED_L)
key_widgets["panic"] = (pc, panic_rect, RED_D, RED_L)
pc.bind("<Button-1>", lambda e: panic_stop())

# ── Footer ────────────────────────────────────────────────────────────────────
tk.Label(
    root,
    text="FM + AM + tanh syrinx  ·  real-time mixer  ·  polyphonic layering",
    font=("Courier", 8), bg=BG, fg=BORDER,
).pack(pady=(12, 0))

# ── Key bindings ──────────────────────────────────────────────────────────────
root.bind("<a>",     lambda e: trigger_layer("chirp"))
root.bind("<s>",     lambda e: trigger_layer("trill"))
root.bind("<d>",     lambda e: trigger_layer("pulse"))
root.bind("<f>",     lambda e: trigger_layer("background_drone"))
root.bind("<space>", lambda e: panic_stop())

# ── Startup ───────────────────────────────────────────────────────────────────
def on_close():
    mixer.close()
    root.destroy()

root.protocol("WM_DELETE_WINDOW", on_close)
update_voice_count()
root.mainloop()