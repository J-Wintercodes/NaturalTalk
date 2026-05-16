from ui import Basisanzeige
from logic import PresentationLogic
from recorder import AudioRecorder
import threading
import os
import whisper
import sys
import time  

# FFmpeg liegt jetzt direkt im lokalen Scripts-Ordner
ffmpeg_dir = os.path.join(os.path.dirname(__file__), "venv", "Scripts")
if ffmpeg_dir not in os.environ["PATH"]:
    os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ["PATH"]

print("FFmpeg manuell aus VENV-Scripts geladen!")
print("FFmpeg-Suchpfad erweitert um:", ffmpeg_dir)

# 1. Instanzen initialisieren
logic = PresentationLogic()
ui = Basisanzeige(logic)
recorder = AudioRecorder()

# Variablen für die Zeitmessung pro Folie
slide_start_time = 0  # NEU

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
        
        # Wörter zählen
        wörter = text.split()
        anzahl_wörter = len(wörter)
        
        # NEU: Toleranzgrenzen dynamisch aus der aktuellen Folie holen
        aktuelle_folie = logic.blocks[index_to_update]
        min_wpm = aktuelle_folie.get("min_wpm", 100)
        max_wpm = aktuelle_folie.get("max_wpm", 150)
        
        # --- NEUE FLEXIBLE WPM-LOGIK ---
        if anzahl_wörter == 0 or duration_seconds == 0:
            hint = "Du hast auf dieser Folie nichts gesagt."
        else:
            # Dauer von Sekunden in Minuten umrechnen
            duration_minutes = duration_seconds / 60.0
            # Wörter pro Minute berechnen
            wpm = round(anzahl_wörter / duration_minutes)
            
            # Abgleich mit den individuellen Grenzen der Folie
            if wpm < min_wpm:
                hint = f"🐌 Langsamer! {wpm} WPM (Ziel: {min_wpm}-{max_wpm})"
            elif wpm > max_wpm:
                hint = f"🚀 Schneller! {wpm} WPM (Ziel: {min_wpm}-{max_wpm})"
            else:
                hint = f"✅ Perfektes Tempo! ({wpm} WPM)"
            
        # Hinweis in der Logik speichern
        logic.blocks[index_to_update]["hint"] = hint
        
    except Exception as e:
        print(f"Fehler bei der Whisper-Analyse: {e}")
        logic.blocks[index_to_update]["hint"] = "Fehler bei Analyse"
    
    # UI-Update sicher im Hauptthread ausführen
    try:
        if ui.root.winfo_exists():  # Verhindert den Absturz-Fehler beim Schließen!
            ui.root.after(0, refresh_ui)
    except Exception:
        pass

def refresh_ui():
    try:
        if not ui.root.winfo_exists():
            return
        current = logic.get_current_block()
        next_block = logic.get_next_block()
        next_title = next_block["title"] if next_block else "--"

        ui.update_ui(
            current=current["title"],
            next_text=next_title,
            hint=current["hint"]
        )
    except Exception:
        pass  # Ignoriert Fehler falls das Fenster während des Updates geschlossen wird

def handle_transition():
    global slide_start_time
    
    # 1. Berechne wie lange auf der Folie gesprochen wurde
    duration_seconds = time.time() - slide_start_time
    
    # 2. Laufende Aufnahme der beendeten Folie stoppen und speichern
    current_idx = logic.index
    filename = f"audio_logs/folie_{current_idx}.wav"
    saved_file = recorder.stop_and_save(filename)
    
    # 3. Analyse-Thread starten und gemessene Sekunden übergeben
    if saved_file and os.path.exists(saved_file):
        threading.Thread(
            target=analyze_speech, 
            args=(saved_file, current_idx, duration_seconds), 
            daemon=True
        ).start()
    
    # 4. Sofort neue Aufnahme für die jetzt aktive Folie starten & Zeit zurücksetzen
    slide_start_time = time.time()
    recorder.start()

def next_slide():
    handle_transition()  # Audio der alten Folie wegschicken & neu starten
    logic.next_block()
    refresh_ui()

def prev_slide():
    global slide_start_time
    # Beim Zurückgehen verwerfen wir die aktuelle Aufnahme kurz, um sauber zu bleiben
    recorder.stop_and_save("audio_logs/temp_back.wav")
    logic.prev_block()
    slide_start_time = time.time()  # Zeit für die vorherige Folie neu starten
    recorder.start()
    refresh_ui()

# Callbacks an UI binden
ui.set_next_callback(next_slide)
ui.set_prev_callback(prev_slide)

# Start-Trigger: Sobald das Präsentationsfenster öffnet, startet die erste Aufnahme & die Stoppuhr
def start_first_slide():
    global slide_start_time
    slide_start_time = time.time()  # Startzeit für Folie 1 festlegen
    refresh_ui()
    recorder.start()

ui.refresh_trigger = start_first_slide

ui.run()