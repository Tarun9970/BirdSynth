import tkinter as tk
from tkinter import ttk
import numpy as np
import sounddevice as sd

# --- GLOBAL CONFIGURATION ---
SAMPLE_RATE = 44100  

# --- THE DEFINITIVE BIOLOGICAL FM+AM ENGINE ---
def generate_bird_sound(pitch, speed, croak, rhythm_style):
    """
    Combines precise FM voice articulation, rapid AM volume flutter, 
    and subtle organic pitch glides [2.1]. Driven interactively by your keys.
    """
    duration = 1.5  # Comfortable phrase length for performance
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    
    # 1. STRUCTURAL RANDOMNESS (Subtle, natural muscle instability)
    # Adds a tiny, smooth pitch drift instead of harsh laser noise
    pitch_drift = np.cumsum(np.random.normal(0, 1.5, len(t))) 
    
    # Randomize individual chirp duration slightly so it's never identical
    random_speed_multiplier = np.random.uniform(0.85, 1.15)
    
    # 2. GENERATE THE INTERACTIVE RHYTHM MASK
    rhythm_mask = np.zeros_like(t)
    
    if rhythm_style == "chirp":
        # A single fast, expressive burst
        chirp_phase = np.clip(t / 0.25, 0, 1)
        rhythm_mask = np.sin(np.pi * chirp_phase) * np.exp(-3.0 * chirp_phase)
        
    elif rhythm_style == "trill":
        # Lightning fast continuous vibration (Canary/Sparrow style)
        trill_freq = (speed * 0.15) * random_speed_multiplier + 6.0
        rhythm_mask = (np.sin(2 * np.pi * trill_freq * t) + 1.0) * 0.5
        rhythm_mask = np.power(rhythm_mask, 2.5)  # Sharpen the pulses
        
    elif rhythm_style == "pulse":
        # Slower, repetitive rhythmic calls (Hawk/Falcon style)
        pulse_freq = 3.0 * random_speed_multiplier
        rhythm_mask = np.sin(2 * np.pi * pulse_freq * t)
        rhythm_mask = np.clip(rhythm_mask, 0, 1) ** 2
        
    else:  # "drone"
        rhythm_mask = np.ones_like(t)

    # 3. OSCILLATOR 1 & 2: THE FM THROAT CORE [2.1]
    # Smooth pitch slide mapped to the rhythm shape
    base_freq = pitch * 10
    pitch_slide = base_freq * np.exp(-2.5 * (t % 0.4)) # Quick downward sweeps
    
    mod_freq = speed * 8
    osc1_modulator = np.sin(2 * np.pi * mod_freq * t)
    
    # FM depth swells naturally right at the peak of the lung pressure
    fm_depth = (croak * 15) * rhythm_mask
    
    inst_freq = base_freq + (pitch_slide * 0.3) + (osc1_modulator * fm_depth) + pitch_drift
    inst_freq = np.maximum(inst_freq, 20)
    
    phase = 2 * np.pi * np.cumsum(inst_freq) / SAMPLE_RATE
    osc2_carrier = np.sin(phase)

    # 4. OSCILLATOR 3: THE AM FLUTTER LAYER [2.1]
    # Rapidly tremolo-shakes the volume to create the throat "purr" [2.1]
    osc3_freq = (speed * 5) + 40  
    osc3_wave = np.sin(2 * np.pi * osc3_freq * t)
    am_modulator = (osc3_wave + 1.0) * 0.5
    
    am_depth = (croak / 150.0) * 0.7
    volume_shaker = 1.0 - (am_depth * (1.0 - am_modulator))
    
    # Mix FM and AM layers [2.1]
    voice_signal = osc2_carrier * volume_shaker
    
    # Pass through soft syrinx throat clipping (tanh)
    warm_voice = np.tanh(voice_signal * 2.2)
    
    # Combine everything together
    master_fade = np.linspace(1.0, 0.0, len(t)) ** 3
    final_output = warm_voice * rhythm_mask * master_fade
    
    return final_output * 0.3

# --- INTERACTIVE KEYBOARD TRIGGER LOGIC ---
def trigger_action(rhythm_type):
    sd.stop()
    p = pitch_slider.get()
    s = speed_slider.get()
    c = croak_slider.get()
    
    sound_data = generate_bird_sound(p, s, c, rhythm_type)
    sd.play(sound_data, SAMPLE_RATE)

# --- GUI WINDOW LAYOUT ---
root = tk.Tk()
root.title("Interactive Wildlife Instrument v7.0")
root.geometry("500x570")

header = tk.Label(root, text="Live Performance Bird Synth", font=("Arial", 16, "bold"))
header.pack(pady=15)

# Slider 1: Pitch
pitch_frame = tk.Frame(root)
pitch_frame.pack(pady=8)
tk.Label(pitch_frame, text="Voice Pitch: ", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky="w")
pitch_slider = ttk.Scale(pitch_frame, from_=80, to=800, orient="horizontal", length=350)
pitch_slider.set(420)
pitch_slider.grid(row=1, column=0, pady=2)

# Slider 2: Speed
speed_frame = tk.Frame(root)
speed_frame.pack(pady=8)
tk.Label(speed_frame, text="Vibration Speed: ", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky="w")
speed_slider = ttk.Scale(speed_frame, from_=1, to=150, orient="horizontal", length=350)
speed_slider.set(35)
speed_slider.grid(row=1, column=0, pady=2)

# Slider 3: Croakiness
croak_frame = tk.Frame(root)
croak_frame.pack(pady=8)
tk.Label(croak_frame, text="FM/AM Texture (Croak): ", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky="w")
croak_slider = ttk.Scale(croak_frame, from_=0, to=120, orient="horizontal", length=350)
croak_slider.set(25)
croak_slider.grid(row=1, column=0, pady=2)

ttk.Separator(root, orient='horizontal').pack(fill='x', padx=50, pady=15)

# Keyboard Controller Instructions Dashboard
instr_frame = tk.LabelFrame(root, text=" Keyboard Performance Console ", font=("Arial", 10, "bold"), padx=15, pady=10)
instr_frame.pack(pady=10)

tk.Label(instr_frame, text="Press [ A ]  -->  Single Expressive Chirp", font=("Arial", 10, "italic"), fg="blue").pack(anchor="w", pady=2)
tk.Label(instr_frame, text="Press [ S ]  -->  Rapid Machine Trill (Canary)", font=("Arial", 10, "italic"), fg="blue").pack(anchor="w", pady=2)
tk.Label(instr_frame, text="Press [ D ]  -->  Slow Warning Pulses (Crow/Hawk)", font=("Arial", 10, "italic"), fg="blue").pack(anchor="w", pady=2)
tk.Label(instr_frame, text="Press [ F ]  -->  Continuous Audition Drone", font=("Arial", 10, "italic"), fg="blue").pack(anchor="w", pady=2)

# Bind the real physical keyboard keys to live synthesizer macros
root.bind('<a>', lambda event: trigger_action("chirp"))
root.bind('<s>', lambda event: trigger_action("trill"))
root.bind('<d>', lambda event: trigger_action("pulse"))
root.bind('<f>', lambda event: trigger_action("drone"))
root.bind('<space>', lambda event: sd.stop())  # Spacebar acts as a panic stop button

root.mainloop()