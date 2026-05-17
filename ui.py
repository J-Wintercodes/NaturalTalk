
import flet as ft

class Basisanzeige:
    def __init__(self, logic):
        self.logic = logic
        self.page = None
        self.entries = []
        self.on_next = None
        self.on_prev = None
        self.refresh_trigger = None

    def main(self, page: ft.Page):
        self.page = page
        self.page.title = "Natural Talk - Setup"
        self.page.window.width = 650
        self.page.window.height = 700
        self.page.theme_mode = ft.ThemeMode.DARK
        
        self.show_homescreen()

    def show_homescreen(self):
        self.page.clean()
        self.entries.clear()

        # Überschrift
        self.page.add(
            ft.Text("Präsentation Bearbeiten", size=24, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
            ft.Divider()
        )

        # Container für die Folien-Karten
        slide_list_container = ft.ListView(expand=1, spacing=15, padding=10)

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
            slide_list_container.controls.append(slide_card)

        self.page.add(slide_list_container)

        # HIER DIE NEUEN, STABILEN BUTTONS ALS CONTAINER:
        btn_neue_folie = ft.Container(
            content=ft.Row([ft.Icon(ft.Icons.ADD, color=ft.Colors.BLACK), ft.Text("+ Neue Folie", color=ft.Colors.BLACK, weight=ft.FontWeight.BOLD)], alignment=ft.MainAxisAlignment.CENTER),
            bgcolor=ft.Colors.ORANGE,
            padding=12,
            border_radius=8,
            on_click=lambda e: self.add_slide_ui(),
            ink=True # Erzeugt einen schicken Klick-Effekt
        )

        btn_starten = ft.Container(
            content=ft.Row([ft.Icon(ft.Icons.PLAY_ARROW_ROUNDED, color=ft.Colors.WHITE), ft.Text("Speichern & Starten →", color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD)], alignment=ft.MainAxisAlignment.CENTER),
            bgcolor=ft.Colors.BLUE,
            padding=12,
            border_radius=8,
            on_click=lambda e: self.start_presentation(),
            ink=True
        )

        self.page.add(
            ft.Divider(),
            ft.Row([btn_neue_folie, btn_starten], alignment=ft.MainAxisAlignment.CENTER, spacing=20)
        )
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
                "min_wpm": min_val,
                "max_wpm": max_val,
                "hint": "Warte auf Analyse..."
            })
        self.logic.blocks = new_data

    def start_presentation(self):
        self.save_current_entries_to_logic()
        self.logic.save_data(self.logic.blocks)
        self.setup_presentation_ui()

    def setup_presentation_ui(self):
        self.page.clean()
        self.page.window.width = 500
        self.page.window.height = 450
        
        self.current_label = ft.Text("", size=28, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER)
        self.next_label = ft.Text("", size=18, color=ft.Colors.BLUE_GREY_200)
        self.hint_label = ft.Text("-", size=18, color=ft.Colors.RED_ACCENT, weight=ft.FontWeight.W_500)

        # Steuerungs-Buttons für den Live-Screen ebenfalls als Container
        # Steuerungs-Buttons für den Live-Screen
        # Steuerungs-Buttons für den Live-Screen
        btn_zurueck = ft.Container(
            content=ft.Text("ZURÜCK", color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
            bgcolor=ft.Colors.GREY_800,
            padding=12,  # Setzt einfach 12px zu allen Seiten – absolut fehlerfrei!
            border_radius=8,
            on_click=lambda e: self.on_prev() if self.on_prev else None,
            ink=True
        )

        btn_weiter = ft.Container(
            content=ft.Text("WEITER", color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
            bgcolor=ft.Colors.GREEN,
            padding=15,  # Setzt 15px zu allen Seiten
            border_radius=8,
            on_click=lambda e: self.on_next() if self.on_next else None,
            ink=True
        )

        self.page.add(
            ft.Container(
                content=ft.Column([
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
                alignment="center"
            )
        )
        
        def on_keyboard(e: ft.KeyboardEvent):
            
            if e.key == " " and self.on_next:
                self.on_next()
        self.page.on_keyboard_event = on_keyboard
        
        self.page.update()
        if self.refresh_trigger:
            self.refresh_trigger()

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