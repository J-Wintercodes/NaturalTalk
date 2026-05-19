from ui import Basisanzeige
from logic import PresentationLogic
from recorder import AudioRecorder
import threading
import os
import time
import flet as ft

ffmpeg_dir = os.path.join(os.path.dirname(__file__), "venv", "Scripts")
if ffmpeg_dir not in os.environ["PATH"]:
    os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ["PATH"]

logic = PresentationLogic()
ui = Basisanzeige(logic)
recorder = AudioRecorder()

slide_start_time = 0
model = None

if not os.path.exists("audio_logs"):
    os.makedirs("audio_logs")

def background_initialization(page):
    global model
    try:
        ui.set_loading_status("Lade KI-Modell (Whisper)...")
        import whisper
        model = whisper.load_model("tiny")
        
        ui.set_loading_status("Prüfe Audio-Schnittstellen...")
        time.sleep(0.5)
        
        # Signalisiere der UI, dass sie den Bereit-Bildschirm anzeigen kann
        ui.initialization_done()
    except Exception as e:
        print(f"Fehler im Init: {e}")

def analyze_speech(file_path, index_to_update, duration_seconds):
    try:
        if model is None or not os.path.exists(file_path):
            return
        result = model.transcribe(file_path, language="de")
        text = result["text"].strip()
        
        block = logic.blocks[index_to_update]
        from logic import check_speech_tempo
        analysis = check_speech_tempo(
            text, duration_seconds, 
            min_wpm=block.get("min_wpm", 100), max_wpm=block.get("max_wpm", 150)
        )
        logic.blocks[index_to_update]["hint"] = analysis["hinweis"]
        
        if logic.index == index_to_update:
            ft_current = logic.get_current_block()
            ft_next = logic.get_next_block()
            ui.update_ui(
                current=ft_current["title"],
                next_text=ft_next["title"] if ft_next else "--",
                hint=analysis["hinweis"]
            )
    except Exception as e:
        print(f"Fehler Analyse: {e}")

def next_slide():
    global slide_start_time
    if logic.index >= len(logic.blocks) - 1:
        return

    duration_seconds = time.time() - slide_start_time
    current_idx = logic.index
    logic.next_block()
    
    current_block = logic.get_current_block()
    next_block = logic.get_next_block()
    
    ui.update_ui(
        current=current_block["title"],
        next_text=next_block["title"] if next_block else "--",
        hint="⏳ Letzte Folie wird analysiert..."
    )
    
    slide_start_time = time.time()
    
    def _hardware():
        filename = f"audio_logs/folie_{current_idx}.wav"
        saved_file = recorder.stop_and_save(filename)
        time.sleep(0.05)
        recorder.start()
        if saved_file:
            analyze_speech(saved_file, current_idx, duration_seconds)

    threading.Thread(target=_hardware, daemon=True).start()

def prev_slide():
    global slide_start_time
    if logic.index <= 0:
        return

    logic.prev_block()
    current_block = logic.get_current_block()
    next_block = logic.get_next_block()
    
    ui.update_ui(
        current=current_block["title"],
        next_text=next_block["title"] if next_block else "--",
        hint="🔄 Wechsel zur vorherigen Folie..."
    )
    
    slide_start_time = time.time()
    
    def _hardware():
        recorder.stop_and_save("audio_logs/temp_back.wav")
        time.sleep(0.05)
        recorder.start()

    threading.Thread(target=_hardware, daemon=True).start()

ui.set_next_callback(next_slide)
ui.set_prev_callback(prev_slide)

def start_first_slide():
    global slide_start_time
    slide_start_time = time.time()
    recorder.start()

ui.refresh_trigger = start_first_slide

if __name__ == "__main__":
    ui.preload_callback = background_initialization
    # Wir nutzen wieder die Standard-Desktop-Ansicht, da das Thread-Problem jetzt gelöst ist!
    ft.app(target=ui.main)