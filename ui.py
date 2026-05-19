import flet as ft
import time
import threading

class Basisanzeige:
    def __init__(self, logic):
        self.logic = logic
        self.page = None
        self.entries = []
        self.on_next = None
        self.on_prev = None
        self.refresh_trigger = None
        self.preload_callback = None
        
        # Die beiden Haupt-Container der App
        self.editor_view = None
        self.live_view = None

    def main(self, page: ft.Page):
        self.page = page
        self.page.title = "Natural Talk - Lädt..."
        self.page.window.width = 650
        self.page.window.height = 700
        self.page.theme_mode = ft.ThemeMode.DARK
        
        self.loading_ring = ft.ProgressRing(width=50, height=50, color=ft.Colors.BLUE)
        self.loading_text = ft.Text("Verbinde mit System...", size=16, weight=ft.FontWeight.BOLD)
        
        self.page.add(
            ft.Container(
                content=ft.Column([
                    self.loading_ring,
                    ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                    self.loading_text
                ], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                expand=True,
                alignment=ft.Alignment(0, 0)
            )
        )
        self.page.update()
        
        if self.preload_callback:
            threading.Thread(target=self.preload_callback, args=(self.page,), daemon=True).start()

    def set_loading_status(self, text: str):
        self.loading_text.value = text
        self.page.update()

    def initialization_done(self):
        self.page.clean()
        self.page.title = "Natural Talk Live-Modus"
        
        # 1. LIVE BILDCHIRM BAUEN (initial unsichtbar)
        self.live_heartbeat = ft.Text("● LIVE-MODUS AKTIV", size=14, color=ft.Colors.GREEN_ACCENT, weight=ft.FontWeight.BOLD)
        self.current_label = ft.Text("", size=28, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER)
        self.next_label = ft.Text("", size=18, color=ft.Colors.BLUE_GREY_200)
        self.hint_label = ft.Text("-", size=18, color=ft.Colors.RED_ACCENT, weight=ft.FontWeight.W_500)

        btn_zurueck = ft.Container(
            content=ft.Text("ZURÜCK", color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
            bgcolor=ft.Colors.GREY_800, padding=12, border_radius=8,
            on_click=lambda e: self.on_prev() if self.on_prev else None, ink=True
        )

        btn_weiter = ft.Container(
            content=ft.Text("WEITER", color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
            bgcolor=ft.Colors.GREEN, padding=15, border_radius=8,
            on_click=lambda e: self.on_next() if self.on_next else None, ink=True
        )

        self.live_view = ft.Container(
            content=ft.Column([
                self.live_heartbeat,
                ft.Divider(height=10, color=ft.Colors.GREY_800),
                ft.Text("AKTUELL", size=12, weight=ft.FontWeight.W_300, color=ft.Colors.BLUE_200),
                self.current_label,
                ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
                ft.Text("Nächster Punkt", size=12, weight=ft.FontWeight.W_300),
                self.next_label,
                ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
                ft.Text("Hinweis (Live)", size=12, weight=ft.FontWeight.W_300),
                self.hint_label,
                ft.Divider(height=30, color=ft.Colors.TRANSPARENT),
                ft.Row([btn_zurueck, btn_weiter], alignment=ft.MainAxisAlignment.CENTER, spacing=20)
            ], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20, 
            alignment=ft.Alignment(0, 0),
            visible=False, # ZUERST UNSICHTBAR!
            expand=True
        )

        # 2. EDITOR BILDCHIRM BAUEN (initial sichtbar)
        self.slide_list_container = ft.ListView(expand=1, spacing=15, padding=10)
        
        btn_neue_folie = ft.Container(
            content=ft.Row([ft.Icon(ft.Icons.ADD, color=ft.Colors.BLACK), ft.Text("+ Neue Folie", color=ft.Colors.BLACK, weight=ft.FontWeight.BOLD)], alignment=ft.MainAxisAlignment.CENTER),
            bgcolor=ft.Colors.ORANGE, padding=12, border_radius=8, on_click=lambda e: self.add_slide_ui(), ink=True
        )

        btn_starten = ft.Container(
            content=ft.Row([ft.Icon(ft.Icons.PLAY_ARROW_ROUNDED, color=ft.Colors.WHITE), ft.Text("Speichern & Starten →", color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD)], alignment=ft.MainAxisAlignment.CENTER),
            bgcolor=ft.Colors.BLUE, padding=12, border_radius=8, on_click=lambda e: self.start_presentation(), ink=True
        )

        self.editor_view = ft.Container(
            content=ft.Column([
                ft.Text("Präsentation Bearbeiten", size=24, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                ft.Divider(),
                self.slide_list_container,
                ft.Divider(),
                ft.Row([btn_neue_folie, btn_starten], alignment=ft.MainAxisAlignment.CENTER, spacing=20)
            ]),
            visible=True, # ZUERST SICHTBAR!
            expand=True
        )

        # Tastatur-Event registrieren
        def on_keyboard(e: ft.KeyboardEvent):
            if e.key == " " and self.on_next and self.live_view.visible:
                self.on_next()
        self.page.on_keyboard_event = on_keyboard

        # Beide direkt der Seite hinzufügen! Kein page.clean() mehr nötig!
        self.page.add(self.editor_view, self.live_view)
        
        # Homescreen-Daten befüllen
        self.show_homescreen()

    def show_homescreen(self):
        self.slide_list_container.controls.clear()
        self.entries.clear()

        for i, block in enumerate(self.logic.blocks):
            t_entry = ft.TextField(label="Titel", value=block.get("title", ""), expand=True)
            b_entry = ft.TextField(label="Belege (mit Komma trennen)", value=", ".join(block.get("belege", [])), expand=True)
            min_entry = ft.TextField(label="Min WPM", value=str(block.get("min_wpm", 100)), width=100)
            max_entry = ft.TextField(label="Max WPM", value=str(block.get("max_wpm", 150)), width=100)

            self.entries.append((t_entry, b_entry, min_entry, max_entry))

            slide_card = ft.Card(
                content=ft.Container(
                    content=ft.Column([
                        ft.Row([
                            ft.Text(f"Folie {i+1}", weight=ft.FontWeight.BOLD, size=16),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_ROUNDED, 
                                icon_color=ft.Colors.RED_ACCENT,
                                on_click=lambda e, idx=i: self.delete_slide_ui(idx)
                            )
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                        t_entry,
                        b_entry,
                        ft.Row([min_entry, max_entry], spacing=10)
                    ]),
                    padding=15
                )
            )
            self.slide_list_container.controls.append(slide_card)
        
        self.page.update()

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
        for t_e, b_e, min_e, max_e in self.entries:
            try:
                min_val = int(min_e.value)
                max_val = int(max_e.value)
            except ValueError:
                min_val, max_val = 100, 150

            new_data.append({
                "title": t_e.value,
                "belege": [x.strip() for x in b_e.value.split(",") if x.strip()],
                "min_wpm": min_val, "max_wpm": max_val, "hint": "Warte auf Analyse..."
            })
        self.logic.blocks = new_data

    def start_presentation(self):
        self.save_current_entries_to_logic()
        self.logic.save_data(self.logic.blocks)
        
        # Daten in die Live-Labels einspeisen
        current_block = self.logic.get_current_block()
        next_block = self.logic.get_next_block()
        self.current_label.value = current_block["title"]
        self.next_label.value = next_block["title"] if next_block else "--"
        self.hint_label.value = current_block.get("hint", "Bereit?")
        
        # DER MAGISCHE WECHSEL OHNE GRAPHIC-RESET:
        # Wir blenden den Editor aus und die Live-Ansicht ein!
        self.editor_view.visible = False
        self.live_view.visible = True
        self.page.update()
        
        # Audio im Hintergrund starten
        def delayed_audio_start():
            time.sleep(0.2)
            if self.refresh_trigger:
                self.refresh_trigger()
        threading.Thread(target=delayed_audio_start, daemon=True).start()

        # Herzschlag-Loop starten
        def heartbeat_loop():
            state = True
            while True:
                time.sleep(1.0)
                if hasattr(self, 'live_heartbeat') and self.page and self.live_view.visible:
                    state = not state
                    self.live_heartbeat.value = "● LIVE-MODUS AKTIV" if state else "○ LIVE-MODUS AKTIV"
                    try:
                        self.page.update()
                    except:
                        break
        threading.Thread(target=heartbeat_loop, daemon=True).start()

    def update_ui(self, current, next_text, hint):
        if hasattr(self, 'current_label') and self.page:
            self.current_label.value = current
            self.next_label.value = next_text
            self.hint_label.value = hint
            self.page.update()

    def set_next_callback(self, callback):
        self.on_next = callback

    def set_prev_callback(self, callback):
        self.on_prev = callback