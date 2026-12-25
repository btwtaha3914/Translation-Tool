"""
Translation Pro - Premium Modern UI
Redesigned with professional card-based layout
"""
import customtkinter as ctk
from tkinter import filedialog, messagebox
import threading

from core.translator import TranslationEngine
from core.database import Database
from core.speech_engine import SpeechEngine, stt_locale
from core.document_handler import DocumentHandler
import config

C = config.COLORS  # shortcut


class TranslationApp(ctk.CTk):
    """Main Application Window - Premium Design"""

    def __init__(self):
        super().__init__()

        ctk.set_appearance_mode("dark")

        self.title(f"{config.APP_NAME}  •  Premium Translator")
        self.geometry("1280x800")
        self.minsize(1000, 680)
        self.configure(fg_color=C["bg_dark"])

        # Engines
        self.translator = TranslationEngine()
        self.db = Database(config.DATABASE_PATH)
        try:
            self.speech = SpeechEngine()
        except Exception:
            self.speech = None
        self.current_translation_id = None

        # Fonts
        self.font_title  = ctk.CTkFont(family="Segoe UI", size=26, weight="bold")
        self.font_head   = ctk.CTkFont(family="Segoe UI", size=15, weight="bold")
        self.font_body   = ctk.CTkFont(family="Segoe UI", size=14)
        self.font_text   = ctk.CTkFont(family="Segoe UI", size=15)
        self.font_small  = ctk.CTkFont(family="Segoe UI", size=12)
        self.font_btn    = ctk.CTkFont(family="Segoe UI", size=14, weight="bold")

        self._build_ui()

    # ================================================================
    #  UI CONSTRUCTION
    # ================================================================
    def _build_ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main_area()

    # ---------------- SIDEBAR ----------------
    def _build_sidebar(self):
        self.sidebar = ctk.CTkFrame(
            self, width=240, corner_radius=0, fg_color=C["bg_card"]
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)
        self.sidebar.grid_rowconfigure(20, weight=1)

        # --- Logo area ---
        logo_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        logo_frame.grid(row=0, column=0, padx=20, pady=(30, 5), sticky="ew")

        ctk.CTkLabel(
            logo_frame, text="🌐", font=ctk.CTkFont(size=38)
        ).pack()
        ctk.CTkLabel(
            logo_frame, text="Translation Pro",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color=C["text_primary"]
        ).pack()
        ctk.CTkLabel(
            logo_frame, text="100+ Languages • Free Forever",
            font=self.font_small, text_color=C["text_secondary"]
        ).pack()

        # Divider
        ctk.CTkFrame(self.sidebar, height=2, fg_color=C["border"]).grid(
            row=1, column=0, sticky="ew", padx=20, pady=15
        )

        # --- Navigation buttons ---
        nav_items = [
            ("📝", "Translate",  self._nav_placeholder, True),
            ("🎤", "Voice Input", self.voice_translate, False),
            ("📄", "Documents",  self.document_translate, False),
            ("📚", "History",    self.show_history, False),
            ("⭐", "Favorites",  self.show_favorites, False),
            ("📊", "Analytics",  self.show_analytics, False),
        ]

        for i, (icon, text, cmd, active) in enumerate(nav_items, start=2):
            btn = ctk.CTkButton(
                self.sidebar,
                text=f"  {icon}   {text}",
                command=cmd,
                height=46,
                corner_radius=12,
                anchor="w",
                font=self.font_body,
                fg_color=C["accent"] if active else "transparent",
                hover_color=C["accent_dim"],
                text_color=C["text_primary"],
            )
            btn.grid(row=i, column=0, padx=15, pady=4, sticky="ew")

        # --- Bottom: theme + version ---
        bottom = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        bottom.grid(row=21, column=0, sticky="ew", padx=20, pady=20)

        ctk.CTkLabel(
            bottom, text="APPEARANCE", font=self.font_small,
            text_color=C["text_secondary"]
        ).pack(anchor="w")

        self.theme_menu = ctk.CTkSegmentedButton(
            bottom, values=["Dark", "Light"],
            command=self._change_theme,
            fg_color=C["bg_input"],
            selected_color=C["accent"],
            selected_hover_color=C["accent_hover"],
            font=self.font_small,
        )
        self.theme_menu.set("Dark")
        self.theme_menu.pack(fill="x", pady=(8, 12))

        ctk.CTkLabel(
            bottom, text=f"v{config.APP_VERSION}",
            font=self.font_small, text_color=C["text_secondary"]
        ).pack(anchor="w")

    # ---------------- MAIN AREA ----------------
    def _build_main_area(self):
        self.main = ctk.CTkFrame(self, fg_color="transparent")
        self.main.grid(row=0, column=1, sticky="nsew", padx=25, pady=20)
        self.main.grid_columnconfigure(0, weight=1)
        self.main.grid_rowconfigure(2, weight=1)

        # ===== Header row =====
        header = ctk.CTkFrame(self.main, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        header.grid_columnconfigure(0, weight=1)

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            title_box, text="Translate Anything ✨",
            font=self.font_title, text_color=C["text_primary"]
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_box, text="Instant, accurate translations powered by AI",
            font=self.font_body, text_color=C["text_secondary"]
        ).pack(anchor="w")

        # Status pill (top-right)
        self.status_pill = ctk.CTkLabel(
            header, text="  ● Ready  ",
            font=self.font_small,
            fg_color=C["bg_card"], corner_radius=20,
            text_color=C["success"], height=32, width=110,
        )
        self.status_pill.grid(row=0, column=1, sticky="e")

        # ===== Language selector card =====
        lang_card = ctk.CTkFrame(self.main, fg_color=C["bg_card"], corner_radius=16)
        lang_card.grid(row=1, column=0, sticky="ew", pady=(0, 15))
        lang_card.grid_columnconfigure(0, weight=1)
        lang_card.grid_columnconfigure(2, weight=1)

        lang_names = list(config.LANGUAGES.values())
        target_names = [v for k, v in config.LANGUAGES.items() if k != "auto"]

        # Source
        src_box = ctk.CTkFrame(lang_card, fg_color="transparent")
        src_box.grid(row=0, column=0, padx=20, pady=16, sticky="ew")
        ctk.CTkLabel(src_box, text="FROM", font=self.font_small,
                     text_color=C["text_secondary"]).pack(anchor="w")
        self.source_lang = ctk.CTkOptionMenu(
            src_box, values=lang_names, height=42, corner_radius=10,
            font=self.font_body, dropdown_font=self.font_body,
            fg_color=C["bg_input"], button_color=C["accent"],
            button_hover_color=C["accent_hover"],
            dropdown_fg_color=C["bg_card"],
        )
        self.source_lang.set("Auto Detect")
        self.source_lang.pack(fill="x", pady=(6, 0))

        # Swap
        self.swap_btn = ctk.CTkButton(
            lang_card, text="⇄", width=52, height=52, corner_radius=26,
            font=ctk.CTkFont(size=22, weight="bold"),
            fg_color=C["accent"], hover_color=C["accent_hover"],
            command=self.swap_languages,
        )
        self.swap_btn.grid(row=0, column=1, padx=8, pady=16)

        # Target
        tgt_box = ctk.CTkFrame(lang_card, fg_color="transparent")
        tgt_box.grid(row=0, column=2, padx=20, pady=16, sticky="ew")
        ctk.CTkLabel(tgt_box, text="TO", font=self.font_small,
                     text_color=C["text_secondary"]).pack(anchor="w")
        self.target_lang = ctk.CTkOptionMenu(
            tgt_box, values=target_names, height=42, corner_radius=10,
            font=self.font_body, dropdown_font=self.font_body,
            fg_color=C["bg_input"], button_color=C["accent"],
            button_hover_color=C["accent_hover"],
            dropdown_fg_color=C["bg_card"],
        )
        self.target_lang.set("Spanish")
        self.target_lang.pack(fill="x", pady=(6, 0))

        # ===== Text panels =====
        panels = ctk.CTkFrame(self.main, fg_color="transparent")
        panels.grid(row=2, column=0, sticky="nsew")
        panels.grid_columnconfigure(0, weight=1, uniform="col")
        panels.grid_columnconfigure(1, weight=1, uniform="col")
        panels.grid_rowconfigure(0, weight=1)

        # ---- Source panel ----
        src_card = ctk.CTkFrame(panels, fg_color=C["bg_card"], corner_radius=16)
        src_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        src_card.grid_columnconfigure(0, weight=1)
        src_card.grid_rowconfigure(1, weight=1)

        src_head = ctk.CTkFrame(src_card, fg_color="transparent")
        src_head.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 4))
        src_head.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(src_head, text="✏️  Original Text", font=self.font_head,
                     text_color=C["text_primary"]).grid(row=0, column=0, sticky="w")
        self.char_label = ctk.CTkLabel(
            src_head, text="0 / 5000", font=self.font_small,
            text_color=C["text_secondary"]
        )
        self.char_label.grid(row=0, column=1, sticky="e")

        self.source_text = ctk.CTkTextbox(
            src_card, font=self.font_text, wrap="word",
            fg_color=C["bg_input"], corner_radius=12,
            border_width=0, text_color=C["text_primary"],
        )
        self.source_text.grid(row=1, column=0, sticky="nsew", padx=16, pady=(4, 8))
        self.source_text.bind("<KeyRelease>", self._update_char_count)

        # Source toolbar
        src_bar = ctk.CTkFrame(src_card, fg_color="transparent")
        src_bar.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 14))

        self._tool_btn(src_bar, "🎤 Voice", self.voice_translate, C["info"], C["info_hover"]).pack(side="left", padx=(0, 8))
        self._tool_btn(src_bar, "📄 Open File", self.document_translate, C["bg_input"], C["border"]).pack(side="left", padx=(0, 8))
        self._tool_btn(src_bar, "🗑 Clear", self.clear_text, C["danger"], C["danger_hover"]).pack(side="right")

        # ---- Target panel ----
        tgt_card = ctk.CTkFrame(panels, fg_color=C["bg_card"], corner_radius=16)
        tgt_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        tgt_card.grid_columnconfigure(0, weight=1)
        tgt_card.grid_rowconfigure(1, weight=1)

        tgt_head = ctk.CTkFrame(tgt_card, fg_color="transparent")
        tgt_head.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 4))
        tgt_head.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(tgt_head, text="🌟  Translation", font=self.font_head,
                     text_color=C["text_primary"]).grid(row=0, column=0, sticky="w")
        self.provider_label = ctk.CTkLabel(
            tgt_head, text="", font=self.font_small,
            text_color=C["accent_hover"]
        )
        self.provider_label.grid(row=0, column=1, sticky="e")

        self.target_text = ctk.CTkTextbox(
            tgt_card, font=self.font_text, wrap="word",
            fg_color=C["bg_input"], corner_radius=12,
            border_width=0, text_color=C["text_primary"],
        )
        self.target_text.grid(row=1, column=0, sticky="nsew", padx=16, pady=(4, 8))

        # Target toolbar
        tgt_bar = ctk.CTkFrame(tgt_card, fg_color="transparent")
        tgt_bar.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 14))

        self._tool_btn(tgt_bar, "📋 Copy", self.copy_translation, C["bg_input"], C["border"]).pack(side="left", padx=(0, 8))
        self._tool_btn(tgt_bar, "🔊 Speak", self.speak_translation, C["success"], C["success_hover"]).pack(side="left", padx=(0, 8))
        self._tool_btn(tgt_bar, "⭐ Favorite", self.add_favorite, C["warning"], C["warning_hover"]).pack(side="left", padx=(0, 8))
        self._tool_btn(tgt_bar, "💾 Save", self.save_translation, C["bg_input"], C["border"]).pack(side="right")

        # ===== BIG translate button =====
        self.translate_btn = ctk.CTkButton(
            self.main,
            text="⚡  TRANSLATE NOW",
            command=self.translate_text,
            height=58, corner_radius=16,
            font=ctk.CTkFont(family="Segoe UI", size=17, weight="bold"),
            fg_color=C["accent"], hover_color=C["accent_hover"],
        )
        self.translate_btn.grid(row=3, column=0, sticky="ew", pady=(15, 5))

        # Keyboard shortcut hint
        ctk.CTkLabel(
            self.main, text="Tip: Press Ctrl+Enter to translate instantly",
            font=self.font_small, text_color=C["text_secondary"]
        ).grid(row=4, column=0)

        self.bind("<Control-Return>", lambda e: self.translate_text())
        self.source_text.bind("<Control-Return>", lambda e: (self.translate_text(), "break")[1])

    # Helper: small toolbar button factory
    def _tool_btn(self, parent, text, cmd, color, hover):
        return ctk.CTkButton(
            parent, text=text, command=cmd,
            height=36, corner_radius=10, width=110,
            font=self.font_small, fg_color=color, hover_color=hover,
            text_color=C["text_primary"],
        )

    # ================================================================
    #  STATUS HELPERS
    # ================================================================
    def _set_status(self, text, color):
        self.status_pill.configure(text=f"  ● {text}  ", text_color=color)

    def _update_char_count(self, event=None):
        n = len(self.source_text.get("1.0", "end-1c"))
        color = C["danger"] if n > config.MAX_CHARS else C["text_secondary"]
        self.char_label.configure(text=f"{n} / {config.MAX_CHARS}", text_color=color)

    # ================================================================
    #  CORE ACTIONS
    # ================================================================
    def get_lang_code(self, lang_name):
        for code, name in config.LANGUAGES.items():
            if name == lang_name:
                return code
        return "en"

    def translate_text(self):
        text = self.source_text.get("1.0", "end-1c").strip()
        if not text:
            self._set_status("Enter text first!", C["warning"])
            return

        if len(text) > config.MAX_CHARS:
            messagebox.showinfo("Text too long",
                                f"Please keep the text under {config.MAX_CHARS:,} characters "
                                f"(you have {len(text):,}).\nTranslate it in parts.")
            return

        src = self.get_lang_code(self.source_lang.get())
        tgt = self.get_lang_code(self.target_lang.get())
        if self.translate_btn.cget("state") == "disabled":
            return  # already translating

        self.translate_btn.configure(text="⏳  Translating...", state="disabled",
                                     fg_color=C["accent_dim"])
        self._set_status("Working...", C["warning"])

        def worker():
            try:
                result = self.translator.translate(text, src, tgt)
            except Exception as e:
                result = {"success": False, "error": f"Unexpected error: {e}"}
            self.after(0, self._on_translated, result)

        threading.Thread(target=worker, daemon=True).start()

    def _on_translated(self, result):
        self.translate_btn.configure(text="⚡  TRANSLATE NOW", state="normal",
                                     fg_color=C["accent"])
        if result["success"]:
            self.target_text.delete("1.0", "end")
            self.target_text.insert("1.0", result["translated_text"])
            detected = ""
            if self.source_lang.get() == "Auto Detect" and result["source_lang"] not in ("auto", ""):
                name = config.LANGUAGES.get(result["source_lang"], result["source_lang"])
                detected = f"  •  detected: {name}"
            self.provider_label.configure(text=f"via {result['provider']}{detected}")
            self._set_status("Translated ✓", C["success"])

            self.current_translation_id = self.db.add_translation(
                result["original_text"], result["translated_text"],
                result["source_lang"], result["target_lang"], result["provider"],
            )
        else:
            self._set_status("Failed ✗", C["danger"])
            messagebox.showerror("Couldn't translate", result.get("error", "Unknown error"))

    def swap_languages(self):
        if self.source_lang.get() == "Auto Detect":
            self._set_status("Can't swap Auto", C["warning"])
            return
        s, t = self.source_lang.get(), self.target_lang.get()
        self.source_lang.set(t)
        self.target_lang.set(s)
        a = self.source_text.get("1.0", "end-1c")
        b = self.target_text.get("1.0", "end-1c")
        self.source_text.delete("1.0", "end"); self.source_text.insert("1.0", b)
        self.target_text.delete("1.0", "end"); self.target_text.insert("1.0", a)
        self._update_char_count()

    def copy_translation(self):
        text = self.target_text.get("1.0", "end-1c")
        if text.strip():
            self.clipboard_clear()
            self.clipboard_append(text)
            self._set_status("Copied ✓", C["success"])

    def speak_translation(self):
        text = self.target_text.get("1.0", "end-1c")
        if text.strip():
            if not self.speech:
                messagebox.showinfo("Speech unavailable", "Text-to-speech could not be started on this computer.")
                return
            self.speech.speak(text, self.get_lang_code(self.target_lang.get()))
            self._set_status("Speaking 🔊", C["info"])

    def add_favorite(self):
        if self.current_translation_id:
            self.db.toggle_favorite(self.current_translation_id)
            self._set_status("Favorited ⭐", C["warning"])
        else:
            self._set_status("Translate first", C["warning"])

    def save_translation(self):
        text = self.target_text.get("1.0", "end-1c")
        if not text.strip():
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text File", "*.txt"), ("Word Document", "*.docx")],
        )
        if path:
            if path.endswith(".docx"):
                DocumentHandler.save_translation_docx(text, path)
            else:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
            self._set_status("Saved ✓", C["success"])

    def clear_text(self):
        self.source_text.delete("1.0", "end")
        self.target_text.delete("1.0", "end")
        self.provider_label.configure(text="")
        self._update_char_count()
        self._set_status("Ready", C["success"])

    def voice_translate(self):
        if not self.speech:
            messagebox.showinfo("Voice unavailable", "Speech support could not be started on this computer.")
            return
        self._set_status("Listening 🎤 - speak now", C["info"])

        def worker():
            code = self.get_lang_code(self.source_lang.get())
            if code == "auto":
                code = "en"
            result = self.speech.listen(stt_locale(code))
            self.after(0, self._on_voice, result)

        threading.Thread(target=worker, daemon=True).start()

    def _on_voice(self, result):
        if result["success"]:
            self.source_text.delete("1.0", "end")
            self.source_text.insert("1.0", result["text"])
            self._update_char_count()
            self.translate_text()
        else:
            self._set_status("Voice failed", C["danger"])
            messagebox.showinfo("Voice input", result.get("error", "Voice input failed."))

    def document_translate(self):
        path = filedialog.askopenfilename(
            filetypes=[("Documents", "*.pdf *.docx *.txt"), ("All files", "*.*")]
        )
        if path:
            try:
                text = DocumentHandler.process_file(path)
                self.source_text.delete("1.0", "end")
                self.source_text.insert("1.0", text)
                self._update_char_count()
                self._set_status("File loaded ✓", C["success"])
            except Exception as e:
                self._set_status("File failed ✗", C["danger"])
                messagebox.showerror("Couldn't open file", str(e))

    # ================================================================
    #  SECONDARY WINDOWS
    # ================================================================
    def _nav_placeholder(self):
        pass

    def show_history(self):
        HistoryWindow(self, self.db.get_history(50), self.db, "📚 Translation History")

    def show_favorites(self):
        HistoryWindow(self, self.db.get_favorites(), self.db, "⭐ Favorites")

    def show_analytics(self):
        AnalyticsWindow(self, self.db.get_analytics())

    def _change_theme(self, choice):
        ctk.set_appearance_mode(choice.lower())


# ====================================================================
#  HISTORY WINDOW  (card-based design)
# ====================================================================
class HistoryWindow(ctk.CTkToplevel):
    def __init__(self, parent, records, db, title):
        super().__init__(parent)
        self.title(title)
        self.geometry("760x600")
        self.configure(fg_color=C["bg_dark"])
        self.db = db

        ctk.CTkLabel(
            self, text=title,
            font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            text_color=C["text_primary"],
        ).pack(pady=(20, 10))

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        if not records:
            ctk.CTkLabel(
                scroll, text="📭  Nothing here yet",
                font=ctk.CTkFont(size=16), text_color=C["text_secondary"],
            ).pack(pady=40)
            return

        for rec in records:
            # rec: (id, source, translated, src_lang, tgt_lang, provider, fav, created)
            card = ctk.CTkFrame(scroll, fg_color=C["bg_card"], corner_radius=14)
            card.pack(fill="x", pady=6)

            top = ctk.CTkFrame(card, fg_color="transparent")
            top.pack(fill="x", padx=15, pady=(12, 4))

            badge = ctk.CTkLabel(
                top, text=f"  {rec[3].upper()} → {rec[4].upper()}  ",
                fg_color=C["accent_dim"], corner_radius=8,
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=C["text_primary"], height=24,
            )
            badge.pack(side="left")

            star = "★" if rec[6] else "☆"
            ctk.CTkLabel(
                top, text=star, font=ctk.CTkFont(size=18),
                text_color=C["warning"] if rec[6] else C["text_secondary"],
            ).pack(side="right")

            ctk.CTkLabel(
                card, text=rec[1][:120] + ("..." if len(rec[1]) > 120 else ""),
                font=ctk.CTkFont(size=13), text_color=C["text_secondary"],
                anchor="w", justify="left", wraplength=650,
            ).pack(fill="x", padx=15, pady=(2, 0))

            ctk.CTkLabel(
                card, text=rec[2][:120] + ("..." if len(rec[2]) > 120 else ""),
                font=ctk.CTkFont(size=14, weight="bold"),
                text_color=C["text_primary"],
                anchor="w", justify="left", wraplength=650,
            ).pack(fill="x", padx=15, pady=(2, 12))


# ====================================================================
#  ANALYTICS WINDOW  (with progress bars)
# ====================================================================
class AnalyticsWindow(ctk.CTkToplevel):
    def __init__(self, parent, analytics):
        super().__init__(parent)
        self.title("📊 Analytics")
        self.geometry("560x520")
        self.configure(fg_color=C["bg_dark"])

        ctk.CTkLabel(
            self, text="📊 Your Statistics",
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
            text_color=C["text_primary"],
        ).pack(pady=(25, 15))

        # Stat cards row
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=25)
        row.grid_columnconfigure((0, 1), weight=1)

        self._stat_card(row, "🔤", str(analytics["total_translations"]),
                        "Total Translations", C["accent"]).grid(
            row=0, column=0, padx=8, sticky="ew")
        self._stat_card(row, "⭐", str(analytics["favorites_count"]),
                        "Favorites", C["warning"]).grid(
            row=0, column=1, padx=8, sticky="ew")

        # Top languages
        ctk.CTkLabel(
            self, text="🏆 Most Used Languages",
            font=ctk.CTkFont(size=17, weight="bold"),
            text_color=C["text_primary"],
        ).pack(pady=(25, 10))

        top = analytics["top_languages"]
        max_count = top[0][1] if top else 1

        for lang, count in top:
            item = ctk.CTkFrame(self, fg_color=C["bg_card"], corner_radius=12)
            item.pack(fill="x", padx=25, pady=5)

            head = ctk.CTkFrame(item, fg_color="transparent")
            head.pack(fill="x", padx=15, pady=(10, 2))
            ctk.CTkLabel(head, text=lang.upper(),
                         font=ctk.CTkFont(size=13, weight="bold"),
                         text_color=C["text_primary"]).pack(side="left")
            ctk.CTkLabel(head, text=f"{count}x",
                         font=ctk.CTkFont(size=12),
                         text_color=C["text_secondary"]).pack(side="right")

            bar = ctk.CTkProgressBar(
                item, height=8, corner_radius=4,
                progress_color=C["accent"], fg_color=C["bg_input"],
            )
            bar.set(count / max_count)
            bar.pack(fill="x", padx=15, pady=(0, 12))

    def _stat_card(self, parent, icon, value, label, color):
        card = ctk.CTkFrame(parent, fg_color=C["bg_card"], corner_radius=16)
        ctk.CTkLabel(card, text=icon, font=ctk.CTkFont(size=28)).pack(pady=(15, 0))
        ctk.CTkLabel(card, text=value,
                     font=ctk.CTkFont(size=28, weight="bold"),
                     text_color=color).pack()
        ctk.CTkLabel(card, text=label, font=ctk.CTkFont(size=12),
                     text_color=C["text_secondary"]).pack(pady=(0, 15))
        return card