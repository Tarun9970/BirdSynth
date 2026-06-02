import tkinter as tk
from tkinter import ttk
import numpy as np
import sounddevice as sd
import threading  # NEW: Allows us to layer multiple audio sounds simultaneously!

# --- GLOBAL CONFIGURATION ---
SAMPLE_RATE = 44100  

# --- THE HIGH-FIELITY FM/AM LAYER CHIRP GENERATOR ---
def create_chirp_waveform(pitch, speed, croak, style, duration=1.5):
    """
    Generates an individual organic sound array using Marinelli's 
    odd-ratio FM logic and rapid AM volume flutters [2.1].
    """
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)   
    
    # Subtle organic pitch drift (The chaotic "living" aspect)
    pitch_drift = np.cumsum(np.random.normal(0, 1.2, len(t)))
    
    # 1. SETUP THE PERFORMANCE RHYTHM MASK
    rhythm_mask = np.zeros_like(t)
    
    if style == "chirp":
        # A single fast, expressive burst (Marinelli's short tap)
        chirp_phase = np.clip(t / 0.25, 0, 1)
        rhythm_mask = np.sin(np.pi * chirp_phase) * np.exp(-3.5 * chirp_phase)
        
    elif style == "trill":
        # Lightning fast continuous vibration (The "Glottic Scrape")
        trill_freq = (speed * 0.12) + 6.0
        rhythm_mask = (np.sin(2 * np.pi * trill_freq * t) + 1.0) * 0.5
        rhythm_mask = np.power(rhythm_mask, 3.0) # Sharpen the gaps
        
    elif style == "pulse":
        # Heavy repetitive warning calls (Crow/Hawk cadence)
        pulse_freq = 3.5
        rhythm_mask = np.sin(2 * np.pi * pulse_freq * t)
        rhythm_mask = np.clip(rhythm_mask, 0, 1) ** 2
        
    else: # Drone background mode
        rhythm_mask = np.ones_like(t)

    # 2. AUDIO OSCILLATORS: DETUNED FM CORE [2.1]
    base_freq = pitch * 10
    # Dynamic downward pitch sweep inside the chirp structure
    pitch_sweep = base_freq * np.exp(-3.0 * (t % 0.35))
    
    mod_freq = speed * 8
    modulator = np.sin(2 * np.pi * mod_freq * t)
    
    # FM depth peaks alongside the rhythm mask intensity
    fm_depth = (croak * 14) * rhythm_mask
    
    inst_freq = base_freq + (pitch_sweep * 0.25) + (modulator * fm_depth) + pitch_drift
    inst_freq = np.maximum(inst_freq, 20)
    
    phase = 2 * np.pi * np.cumsum(inst_freq) / SAMPLE_RATE
    carrier_signal = np.sin(phase)

    # 3. AMPLITUDE MODULATION (The Larynx Flutter) [2.1]
    am_freq = (speed * 4) + 45  
    am_wave = np.sin(2 * np.pi * am_freq * t)
    am_modulator = (am_wave + 1.0) * 0.5
    
    am_depth = (croak / 160.0) * 0.75
    volume_shaker = 1.0 - (am_depth * (1.0 - am_modulator))
    
    # Layer FM and AM signals [2.1]
    raw_output = carrier_signal * volume_shaker
    
    # Syrinx saturation compression via tanh
    distorted_output = np.tanh(raw_output * 2.0)
    
    master_fade = np.linspace(1.0, 0.0, len(t)) ** 2
    return distorted_output * rhythm_mask * master_fade * 0.25

# --- MULTI-THREADED AUDIO PLAYER ---
def play_audio_layer(waveform):
    """
    Spins up a separate channel thread so sounds can overlay on top
    of each other instead of cutting each other off.
    """
    sd.play(waveform, SAMPLE_RATE, blocking=False)

def trigger_layer(style_type):
    p = pitch_slider.get()
    s = speed_slider.get()
    c = croak_slider.get()
    
    # 1. Generate the audio array calculation
    if style_type == "background_drone":
        # Make the background forest loop longer (4 seconds)
        sound_data = create_chirp_waveform(p, s, c, "drone", duration=4.0)
    else:
        sound_data = create_chirp_waveform(p, s, c, style_type, duration=1.5)
        
    # 2. Fire the sound on an independent background track layer!
    audio_thread = threading.Thread(target=play_audio_layer, args=(sound_data,))
    audio_thread.start()

def panic_stop():
    sd.stop()

# --- INTERFACE LAYOUT ---
root = tk.Tk()
root.title("Multi-Track Layering Bird Synth v8.0")
root.geometry("520x620")

header = tk.Label(root, text="Multi-Track Layering Synth", font=("Arial", 16, "bold"))
header.pack(pady=15)

# Sliders
pitch_frame = tk.Frame(root)
pitch_frame.pack(pady=5)
tk.Label(pitch_frame, text="Voice Pitch: ", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky="w")
pitch_slider = ttk.Scale(pitch_frame, from_=80, to=800, orient="horizontal", length=360)
pitch_slider.set(450)
pitch_slider.grid(row=1, column=0, pady=2)

speed_frame = tk.Frame(root)
speed_frame.pack(pady=5)
tk.Label(speed_frame, text="Vibration Speed (Odd Ratio): ", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky="w")
speed_slider = ttk.Scale(speed_frame, from_=1, to=150, orient="horizontal", length=360)
speed_slider.set(40)
speed_slider.grid(row=1, column=0, pady=2)

croak_frame = tk.Frame(root)
croak_frame.pack(pady=5)
tk.Label(croak_frame, text="FM/AM Throat Texture (Croak): ", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky="w")
croak_slider = ttk.Scale(croak_frame, from_=0, to=120, orient="horizontal", length=360)
croak_slider.set(30)
croak_slider.grid(row=1, column=0, pady=2)

ttk.Separator(root, orient='horizontal').pack(fill='x', padx=50, pady=15)

# Performance Console Frame
console_frame = tk.LabelFrame(root, text=" Performance Keyboard (Layering Enabled) ", font=("Arial", 10, "bold"), padx=15, pady=12)
console_frame.pack(pady=5)

tk.Label(console_frame, text="Press [ A ]  -->  Layer a Single Clear Chirp", font=("Arial", 10, "bold"), fg="#2196F3").pack(anchor="w", pady=3)
tk.Label(console_frame, text="Press [ S ]  -->  Layer a Rapid Canary Trill", font=("Arial", 10, "bold"), fg="#4CAF50").pack(anchor="w", pady=3)
tk.Label(console_frame, text="Press [ D ]  -->  Layer a Slow Hawk/Crow Call", font=("Arial", 10, "bold"), fg="#FF9800").pack(anchor="w", pady=3)
tk.Label(console_frame, text="Press [ F ]  -->  Layer a 4-Sec Background Ambient Drone", font=("Arial", 10, "bold"), fg="#9C27B0").pack(anchor="w", pady=3)

tk.Label(root, text="Press [ SPACEBAR ] to instantly mute all running layers", font=("Arial", 9, "italic"), fg="red").pack(pady=15)

# Bind keyboard commands
root.bind('<a>', lambda event: trigger_layer("chirp"))
root.bind('<s>', lambda event: trigger_layer("trill"))
root.bind('<d>', lambda event: trigger_layer("pulse"))
root.bind('<f>', lambda event: trigger_layer("background_drone"))
root.bind('<space>', lambda event: panic_stop())

root.mainloop()