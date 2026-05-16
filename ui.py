import tkinter as tk
from tkinter import ttk

class Basisanzeige:
    def __init__(self, logic):
        self.logic = logic
        self.root = tk.Tk()
        self.root.title("Natural Talk")
        self.root.geometry("600x500")
        
        self.main_container = tk.Frame(self.root)
        self.main_container.pack(fill="both", expand=True)
        
        self.show_homescreen()

    def show_homescreen(self):
        # Lösche alten Inhalt, um das Fenster neu zu zeichnen
        for widget in self.main_container.winfo_children():
            widget.destroy()

        tk.Label(self.main_container, text="Folien Bearbeiten", font=("Arial", 16, "bold")).pack(pady=10)
        
        # Scrollbereich für die Blöcke
        canvas = tk.Canvas(self.main_container)
        scrollbar = ttk.Scrollbar(self.main_container, orient="vertical", command=canvas.yview)
        scroll_frame = tk.Frame(canvas)

        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # Mausrad-Unterstützung für Windows
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        self.entries = []
        for i, block in enumerate(self.logic.blocks):
            frame = tk.LabelFrame(scroll_frame, text=f"Folie {i+1}", padx=10, pady=5)
            frame.pack(fill="x", padx=20, pady=5)

            # Reihe 0: Titel
            tk.Label(frame, text="Titel:").grid(row=0, column=0, sticky="w")
            t_entry = tk.Entry(frame, width=30)
            t_entry.insert(0, block.get("title", ""))
            t_entry.grid(row=0, column=1, padx=5, pady=2)
            
            # Reihe 1: Belege
            tk.Label(frame, text="Belege:").grid(row=1, column=0, sticky="w")
            b_entry = tk.Entry(frame, width=30)
            b_entry.insert(0, ", ".join(block.get("belege", [])))
            b_entry.grid(row=1, column=1, padx=5, pady=2)
            
            # NEU: Reihe 2 - Die WPM-Toleranzen nebeneinander platziert
            wpm_frame = tk.Frame(frame)
            wpm_frame.grid(row=2, column=1, sticky="w", pady=2)
            
            tk.Label(wpm_frame, text="Min WPM:").pack(side="left")
            min_entry = tk.Entry(wpm_frame, width=5)
            # Standardwert 100 einsetzen, wenn in Logik noch nichts existiert
            min_entry.insert(0, str(block.get("min_wpm", 100)))
            min_entry.pack(side="left", padx=5)
            
            tk.Label(wpm_frame, text="Max WPM:").pack(side="left", padx=(10, 0))
            max_entry = tk.Entry(wpm_frame, width=5)
            # Standardwert 150 einsetzen, wenn in Logik noch nichts existiert
            max_entry.insert(0, str(block.get("max_wpm", 150)))
            max_entry.pack(side="left", padx=5)
            
            # Löschen Button für diese spezifische Folie
            del_btn = tk.Button(frame, text="X", bg="red", fg="white", 
                                command=lambda idx=i: self.delete_slide_ui(idx))
            del_btn.grid(row=0, column=2, rowspan=3, padx=10) # rowspan erhöht auf 3 wegen dem neuen Feld
            
            # NEU: Wir packen die beiden neuen Entry-Objekte mit in die Liste
            self.entries.append((t_entry, b_entry, min_entry, max_entry))

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Aktions-Buttons ganz unten
        btn_frame = tk.Frame(self.main_container)
        btn_frame.pack(pady=10)
        
        tk.Button(btn_frame, text="+ Neue Folie", bg="orange", fg="black", font=("Arial", 10, "bold"),
                  command=self.add_slide_ui).pack(side="left", padx=10)
                  
        tk.Button(btn_frame, text="Speichern & Starten →", bg="blue", fg="white", font=("Arial", 10, "bold"),
                  command=self.start_presentation).pack(side="left", padx=10)

    def add_slide_ui(self):
        self.save_current_entries_to_logic()
        self.logic.add_block()
        self.show_homescreen()

    def delete_slide_ui(self, index):
        self.save_current_entries_to_logic()
        self.logic.delete_block(index)
        self.show_homescreen()

    def save_current_entries_to_logic(self):
        new_data = []
        # NEU: min_e und max_e beim Auslesen entpacken
        for t_e, b_e, min_e, max_e in self.entries:
            # Falls jemand Buchstaben statt Zahlen eintippt, sichern wir uns ab:
            try:
                min_val = int(min_e.get())
                max_val = int(max_e.get())
            except ValueError:
                min_val, max_val = 100, 150 # Fallback auf Standardwerte

            new_data.append({
                "title": t_e.get(),
                "belege": [x.strip() for x in b_e.get().split(",") if x.strip()],
                "min_wpm": min_val, # NEU
                "max_wpm": max_val, # NEU
                "hint": "Warte auf Analyse..."
            })
        self.logic.blocks = new_data

    def start_presentation(self):
        new_data = []
        # NEU: min_e und max_e beim Auslesen entpacken
        for t_e, b_e, min_e, max_e in self.entries:
            try:
                min_val = int(min_e.get())
                max_val = int(max_e.get())
            except ValueError:
                min_val, max_val = 100, 150

            new_data.append({
                "title": t_e.get(),
                "belege": [x.strip() for x in b_e.get().split(",")],
                "min_wpm": min_val, # NEU
                "max_wpm": max_val, # NEU
                "hint": "Warte auf Analyse..."
            })
        self.logic.save_data(new_data)
        self.setup_presentation_ui()

    def setup_presentation_ui(self):
        for widget in self.main_container.winfo_children():
            widget.destroy()
        
        self.root.geometry("500x400")
        
        tk.Label(self.main_container, text="AKTUELL", font=("Arial", 14, "bold")).pack(pady=5)
        self.current_label = tk.Label(self.main_container, text="", font=("Arial", 20))
        self.current_label.pack(pady=10)

        tk.Label(self.main_container, text="Nächster Punkt", font=("Arial", 12, "bold")).pack()
        self.next_label = tk.Label(self.main_container, text="", font=("Arial", 16))
        self.next_label.pack(pady=5)

        tk.Label(self.main_container, text="Hinweis (Live)", font=("Arial", 12, "bold")).pack()
        self.hint_label = tk.Label(self.main_container, text="-", font=("Arial", 16), fg="red")
        self.hint_label.pack(pady=10)

        self.next_button = tk.Button(self.main_container, text="WEITER", bg="green", fg="white", height=2, width=15)
        self.next_button.pack(pady=20)
        
        self.prev_button = tk.Button(self.main_container, text="zurück", bg="grey", fg="white")
        self.prev_button.pack()

        if hasattr(self, 'on_next'): self.set_next_callback(self.on_next)
        if hasattr(self, 'on_prev'): self.set_prev_callback(self.on_prev)
        self.refresh_trigger()

    def update_ui(self, current, next_text, hint):
        self.current_label.config(text=current)
        self.next_label.config(text=next_text)
        self.hint_label.config(text=hint)

    def set_next_callback(self, callback):
        self.on_next = callback
        if hasattr(self, 'next_button'):
            self.next_button.config(command=callback)
            self.root.bind("<space>", lambda e: callback())

    def set_prev_callback(self, callback):
        self.on_prev = callback
        if hasattr(self, 'prev_button'):
            self.prev_button.config(command=callback)

    def run(self):
        self.root.mainloop()

    def refresh_trigger(self):
        pass