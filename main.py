from ui import Basisanzeige
from logic import PresentationLogic
from recorder import AudioRecorder
import threading
import os
import sys
import whisper
import time
import flet as ft  # NEU: Flet importieren

# FFmpeg liegt jetzt direkt im lokalen Scripts-Ordner
ffmpeg_dir = os.path.join(os.path.dirname(__file__), "venv", "Scripts")
if ffmpeg_dir not in os.environ["PATH"]:
    os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ["PATH"]

print("FFmpeg-Suchpfad erweitert um:", ffmpeg_dir)

# 1. Instanzen initialisieren
logic = PresentationLogic()
ui = Basisanzeige(logic)
recorder = AudioRecorder()

# Variablen für die Zeitmessung pro Folie
slide_start_time = 0

# Ordner für Audio-Logs erstellen, falls nicht da
if not os.path.exists("audio_logs"):
    os.makedirs("audio_logs")

# 2. Whisper Modell beim Starten laden
print("Lade KI-Modell (Whisper tiny)... Bitte warten...")
model = whisper.load_model("tiny")
print("KI-Modell erfolgreich geladen!")

def analyze_speech(file_path, index_to_update, duration_seconds):
    """
    Diese Funktion läuft im Hintergrund. Sie übergibt die WAV an Whisper,
    berechnet die WPM basierend auf den Folien-Toleranzen und gibt Feedback.
    """
    try:
        print(f"KI analysiert jetzt: {file_path} ({round(duration_seconds, 1)}s)...")
        
        # Whisper transkribiert das Audio
        result = model.transcribe(file_path, fp16=False, language="de")
        text = result["text"].strip()
        
        print(f"Erkannter Text für Folie {index_to_update + 1}: '{text}'")
        
        wörter = text.split()
        anzahl_wörter = len(wörter)
        
        aktuelle_folie = logic.blocks[index_to_update]
        min_wpm = aktuelle_folie.get("min_wpm", 100)
        max_wpm = aktuelle_folie.get("max_wpm", 150)
        
        if anzahl_wörter == 0 or duration_seconds == 0:
            hint = "Du hast auf dieser Folie nichts gesagt."
        else:
            duration_minutes = duration_seconds / 60.0
            wpm = round(anzahl_wörter / duration_minutes)
            
            if wpm < min_wpm:
                hint = f"🐌 Langsamer! {wpm} WPM (Ziel: {min_wpm}-{max_wpm})"
            elif wpm > max_wpm:
                hint = f"🚀 Schneller! {wpm} WPM (Ziel: {min_wpm}-{max_wpm})"
            else:
                hint = f"✅ Perfektes Tempo! ({wpm} WPM)"
            
        logic.blocks[index_to_update]["hint"] = hint
        
    except Exception as e:
        print(f"Fehler bei der Whisper-Analyse: {e}")
        logic.blocks[index_to_update]["hint"] = "Fehler bei Analyse"
    
    refresh_ui()

def refresh_ui():
    if ui.page:
        current = logic.get_current_block()
        next_block = logic.get_next_block()
        next_title = next_block["title"] if next_block else "--"

        ui.update_ui(
            current=current["title"],
            next_text=next_title,
            hint=current["hint"]
        )

def _sync_hardware_next(current_idx, duration_seconds):
    """Verarbeitet Audio-Stopp, Speichern und Neustart sequentiell im Hintergrund"""
    try:
        filename = f"audio_logs/folie_{current_idx}.wav"
        saved_file = recorder.stop_and_save(filename)
        
        # Sofort weiter aufnehmen für die neue Folie
        recorder.start()
        
        # Erst danach die schwere KI-Analyse anwerfen
        if saved_file and os.path.exists(saved_file):
            analyze_speech(saved_file, current_idx, duration_seconds)
            
    except Exception as e:
        print(f"Fehler im Hardware-Thread (Next): {e}")

def next_slide():
    global slide_start_time
    
    if logic.index >= len(logic.blocks) - 1:
        print("Bereits auf der letzten Folie.")
        return

    duration_seconds = time.time() - slide_start_time
    current_idx = logic.index
    
    # 1. UI auf die nächste Folie setzen
    logic.next_block()
    
    # 2. Sofortiges visuelles Feedback auf dem Schirm anzeigen
    current_block = logic.get_current_block()
    next_block = logic.get_next_block()
    next_title = next_block["title"] if next_block else "--"
    
    ui.update_ui(
        current=current_block["title"],
        next_text=next_title,
        hint="⏳ KI analysiert die letzte Folie..."
    )
    
    slide_start_time = time.time()
    
    # 3. Den Hardware- und Whisper-Thread starten
    threading.Thread(
        target=_sync_hardware_next, 
        args=(current_idx, duration_seconds), 
        daemon=True
    ).start()


def _sync_hardware_prev():
    """Verarbeitet Audio-Stopp und Neustart beim Zurückgehen sequentiell"""
    try:
        recorder.stop_and_save("audio_logs/temp_back.wav")
        recorder.start()
    except Exception as e:
        print(f"Fehler im Hardware-Thread (Prev): {e}")

def prev_slide():
    global slide_start_time
    
    if logic.index <= 0:
        print("Bereits auf der ersten Folie.")
        return

    # 1. UI auf die vorherige Folie setzen
    logic.prev_block()
    
    # 2. Sofortiges Feedback auf dem Schirm anzeigen
    current_block = logic.get_current_block()
    next_block = logic.get_next_block()
    next_title = next_block["title"] if next_block else "--"
    
    ui.update_ui(
        current=current_block["title"],
        next_text=next_title,
        hint="🔄 Wechsel zur vorherigen Folie..."
    )
    
    slide_start_time = time.time()
    
    # 3. Audio-Hardware sicher im Hintergrund umschalten
    threading.Thread(
        target=_sync_hardware_prev, 
        daemon=True
    ).start()

# Callbacks an UI binden
ui.set_next_callback(next_slide)
ui.set_prev_callback(prev_slide)

def start_first_slide():
    global slide_start_time
    slide_start_time = time.time()
    refresh_ui()
    recorder.start()

ui.refresh_trigger = start_first_slide

# Flet App-Start
if __name__ == "__main__":
    ft.run(ui.main)
