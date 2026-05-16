import json

class PresentationLogic:
    def __init__(self):
        try:
            with open("data.json", "r", encoding="utf-8") as f:
                self.blocks = json.load(f)
        except FileNotFoundError:
            self.blocks = [{"title": "Beispiel", "hint": "Bereit?", "belege": ["", "", ""]}]
        self.index = 0

    def save_data(self, new_blocks):
        self.blocks = new_blocks
        with open("data.json", "w", encoding="utf-8") as f:
            json.dump(self.blocks, f, indent=4)

    def get_current_block(self):
        if not self.blocks:
            return {"title": "Keine Daten", "hint": "-", "belege": []}
        return self.blocks[self.index]
    
    def get_next_block(self):
        if self.index + 1 < len(self.blocks):
            return self.blocks[self.index + 1]
        return None
    
    def next_block(self):
        if self.index + 1 < len(self.blocks):
            self.index += 1

    def prev_block(self):
        if self.index > 0:
            self.index -= 1

    def add_block(self):
        # Erstellt eine neue leere Folie am Ende
        new_block = {"title": "Neue Folie", "hint": "Bereit?", "belege": [""]}
        self.blocks.append(new_block)
        self.save_data(self.blocks)

    def delete_block(self, index):
        # Löscht die Folie an einem bestimmten Index, solange es nicht die letzte ist
        if len(self.blocks) > 1:
            self.blocks.pop(index)
            self.save_data(self.blocks)
            # Index korrigieren, falls wir am Ende waren
            if self.index >= len(self.blocks):
                self.index = len(self.blocks) - 1     
                
def check_speech_tempo(text, duration_seconds, min_wpm=100, max_wpm=150):
    """
    Berechnet die Sprechgeschwindigkeit (Wörter pro Minute) und prüft,
    ob sie innerhalb der erlaubten Toleranzgrenzen der Folie liegt.
    """
    # 1. Wörter zählen (wir trennen den Text an den Leerzeichen)
    words = text.split()
    word_count = len(words)
    
    # Sicherheitscheck: Falls gar nichts gesagt wurde
    if word_count == 0 or duration_seconds == 0:
        return {
            "wpm": 0,
            "status": "keine_sprache",
            "hinweis": "Du hast auf dieser Folie nichts gesagt."
        }
    
    # 2. Dauer von Sekunden in Minuten umrechnen
    duration_minutes = duration_seconds / 60.0
    
    # 3. Wörter pro Minute (WPM) berechnen
    wpm = round(word_count / duration_minutes)
    
    # 4. Toleranzgrenzen abgleichen
    if wpm < min_wpm:
        status = "zu_langsam"
        hinweis = f"🐌 Zu langsam! Du sprichst mit {wpm} WPM (Ziel: {min_wpm}-{max_wpm}). Versuche, etwas dynamischer zu werden."
    elif wpm > max_wpm:
        status = "zu_schnell"
        hinweis = f"🚀 Zu schnell! Du sprichst mit {wpm} WPM (Ziel: {min_wpm}-{max_wpm}). Mach bewusstere Pausen und sprich langsamer."
    else:
        status = "perfekt"
        hinweis = f"✅ Perfektes Tempo! Du sprichst mit {wpm} WPM genau im Zielbereich."
        
    return {
        "wpm": wpm,
        "status": status,
        "hinweis": hinweis
    }                   
