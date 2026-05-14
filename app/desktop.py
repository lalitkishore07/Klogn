from __future__ import annotations

import json
import queue
import threading
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog, font as tkfont, messagebox, ttk
from urllib import error, request

import requests


DEFAULT_API_BASE_URL = "http://127.0.0.1:8000"


PALETTE = {
    "bg": "#0b1020",
    "panel": "#111827",
    "panel_alt": "#0f172a",
    "surface": "#182235",
    "surface_2": "#1e2a42",
    "border": "#26344d",
    "text": "#e5eef9",
    "muted": "#94a3b8",
    "accent": "#5eead4",
    "accent_2": "#8b5cf6",
    "user": "#173b5d",
    "assistant": "#111f35",
    "chip": "#1c2940",
    "danger": "#ff7a87",
    "success": "#22c55e",
}


@dataclass
class ChatMessage:
    role: str
    content: str


class PillButton(tk.Canvas):
    def __init__(
        self,
        master,
        text: str,
        command,
        width: int = 160,
        height: int = 42,
        bg: str = PALETTE["surface"],
        fg: str = PALETTE["text"],
        accent: str = PALETTE["accent"],
        hover_bg: str | None = None,
        hover_fg: str | None = None,
        radius: int = 18,
        font=("Segoe UI", 10, "bold"),
        **kwargs,
    ) -> None:
        super().__init__(
            master,
            width=width,
            height=height,
            highlightthickness=0,
            bd=0,
            bg=self._resolve_master_bg(master),
            relief="flat",
            cursor="hand2",
            **kwargs,
        )
        self._text = text
        self._command = command
        self._base_bg = bg
        self._base_fg = fg
        self._accent = accent
        self._hover_bg = hover_bg or self._mix(bg, accent, 0.18)
        self._hover_fg = hover_fg or fg
        self._radius = radius
        self._font = font
        self._width = width
        self._height = height
        self._active = False
        self._disabled = False
        self._draw(bg, fg)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)
        self.bind("<ButtonRelease-1>", self._on_release)

    def set_state(self, disabled: bool = False) -> None:
        self._disabled = disabled
        self._draw(self._base_bg if not disabled else PALETTE["panel_alt"], self._base_fg if not disabled else PALETTE["muted"])

    def _on_enter(self, _event) -> None:
        if not self._disabled:
            self._draw(self._hover_bg, self._hover_fg)

    def _on_leave(self, _event) -> None:
        if not self._disabled:
            self._draw(self._base_bg, self._base_fg)

    def _on_click(self, _event) -> None:
        if not self._disabled:
            self._active = True
            self._draw(self._mix(self._hover_bg, "#000000", 0.08), self._hover_fg)

    def _on_release(self, _event) -> None:
        if self._disabled:
            return
        was_active = self._active
        self._active = False
        self._draw(self._hover_bg, self._hover_fg)
        if was_active and callable(self._command):
            self._command()

    def _draw(self, bg: str, fg: str) -> None:
        self.delete("all")
        self.create_rounded_rect(3, 3, self._width - 3, self._height - 3, self._radius, fill=bg, outline=self._mix(bg, "#ffffff", 0.04))
        self.create_text(self._width / 2, self._height / 2, text=self._text, fill=fg, font=self._font)

    def create_rounded_rect(self, x1, y1, x2, y2, r, **kwargs):
        points = [
            x1 + r,
            y1,
            x2 - r,
            y1,
            x2,
            y1,
            x2,
            y1 + r,
            x2,
            y2 - r,
            x2,
            y2,
            x2 - r,
            y2,
            x1 + r,
            y2,
            x1,
            y2,
            x1,
            y2 - r,
            x1,
            y1 + r,
            x1,
            y1,
        ]
        return self.create_polygon(points, smooth=True, **kwargs)

    @staticmethod
    def _mix(a: str, b: str, ratio: float) -> str:
        def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
            hex_color = hex_color.lstrip("#")
            return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))

        def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
            return "#{:02x}{:02x}{:02x}".format(*rgb)

        ar, ag, ab = hex_to_rgb(a)
        br, bg, bb = hex_to_rgb(b)
        blended = (
            int(ar * (1 - ratio) + br * ratio),
            int(ag * (1 - ratio) + bg * ratio),
            int(ab * (1 - ratio) + bb * ratio),
        )
        return rgb_to_hex(blended)

    @staticmethod
    def _resolve_master_bg(master) -> str:
        try:
            return master.cget("background")
        except Exception:
            return PALETTE["bg"]


class DesktopAssistantApp:
    """Standalone desktop client for klogn."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("klogn")
        self.root.geometry("1580x980")
        self.root.minsize(1260, 840)
        self.root.configure(bg=PALETTE["bg"])

        self.api_base_url = tk.StringVar(value=DEFAULT_API_BASE_URL)
        self.repo_path = tk.StringVar(value=str(Path.cwd()))
        self.repo_id = tk.StringVar(value="assistant")
        self.github_url = tk.StringVar(value="")
        self.status = tk.StringVar(value="Booting...")
        self.model_status = tk.StringVar(value="Model: waiting")
        self.repo_status = tk.StringVar(value="Workspace: not indexed")
        self.message_count = tk.StringVar(value="0 messages")
        self.github_status = tk.StringVar(value="GitHub repo: idle")
        self.agent_status = tk.StringVar(value="Agent: idle")
        self.chat_mode = tk.StringVar(value="Explain")
        self.messages: list[ChatMessage] = []
        self.worker_queue: "queue.Queue[tuple[str, object]]" = queue.Queue()
        self.mode_buttons: dict[str, PillButton] = {}
        self.message_font = tkfont.Font(family="Segoe UI", size=11)
        self.code_font = tkfont.Font(family="Consolas", size=10)
        self.streaming_active = False
        self.streaming_body: tk.Widget | None = None
        self.streaming_message_index: int | None = None
        self.streaming_citations: list[dict] = []
        self.streaming_model: str = ""
        self.streaming_start_ms: float = 0.0

        self._build_ui()
        self._poll_queue()
        self._append_message(
            "assistant",
            "klogn is ready. Ingest a workspace, pick a mode, and ask a repo question.",
        )
        self._check_backend_async()

    def _build_ui(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background=PALETTE["bg"])
        style.configure("Card.TFrame", background=PALETTE["panel"], relief="flat")
        style.configure("AltCard.TFrame", background=PALETTE["panel_alt"], relief="flat")
        style.configure("TLabel", background=PALETTE["bg"], foreground=PALETTE["text"])
        style.configure("Card.TLabel", background=PALETTE["panel"], foreground=PALETTE["text"])
        style.configure("Muted.TLabel", background=PALETTE["bg"], foreground=PALETTE["muted"])
        style.configure("CardMuted.TLabel", background=PALETTE["panel"], foreground=PALETTE["muted"])
        style.configure("Entry.TEntry", fieldbackground=PALETTE["panel_alt"], foreground=PALETTE["text"], insertcolor=PALETTE["text"])
        style.configure(
            "Dark.TCombobox",
            fieldbackground=PALETTE["panel_alt"],
            foreground=PALETTE["text"],
            background=PALETTE["panel_alt"],
            selectbackground=PALETTE["surface"],
            arrowcolor=PALETTE["text"],
            bordercolor=PALETTE["border"],
            lightcolor=PALETTE["border"],
            darkcolor=PALETTE["border"],
        )
        style.configure("Header.TLabel", background=PALETTE["bg"], foreground=PALETTE["text"], font=("Segoe UI Semibold", 26))
        style.configure("Subheader.TLabel", background=PALETTE["bg"], foreground=PALETTE["muted"], font=("Segoe UI", 10))
        style.configure("Section.TLabel", background=PALETTE["panel"], foreground=PALETTE["text"], font=("Segoe UI Semibold", 12))
        style.configure("Pill.TLabel", background=PALETTE["chip"], foreground=PALETTE["text"], font=("Segoe UI", 9))
        style.configure("Side.TButton", padding=(10, 8), background=PALETTE["panel_alt"], foreground=PALETTE["text"])
        style.map("Side.TButton", background=[("active", PALETTE["surface"]), ("pressed", PALETTE["surface_2"])])
        style.configure("Accent.TButton", padding=(10, 8), background=PALETTE["accent"], foreground="#07111b")
        style.map("Accent.TButton", background=[("active", "#7ee9d6"), ("pressed", "#4cbfa9")])

        outer = ttk.Frame(self.root, padding=18)
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(1, weight=1)
        outer.rowconfigure(1, weight=1)

        header = ttk.Frame(outer)
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 16))
        header.columnconfigure(1, weight=1)
        ttk.Label(header, text="klogn", style="Header.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            header,
            text="Local repo intelligence, RAG answers, and code review in one place.",
            style="Subheader.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

        status_box = ttk.Frame(header)
        status_box.grid(row=0, column=2, rowspan=2, sticky="e")
        ttk.Label(status_box, textvariable=self.status, style="Pill.TLabel", padding=(12, 7)).grid(row=0, column=0, sticky="e")
        ttk.Label(status_box, text="Local-first. Fast. Private.", style="Subheader.TLabel").grid(row=1, column=0, sticky="e", pady=(4, 0))

        sidebar = ttk.Frame(outer, style="Card.TFrame", padding=0)
        sidebar.grid(row=1, column=0, sticky="nsew", padx=(0, 16))
        sidebar.columnconfigure(0, weight=1)
        sidebar.rowconfigure(0, weight=1)
        sidebar.grid_propagate(False)
        sidebar.configure(width=460)

        sidebar_canvas = tk.Canvas(
            sidebar,
            bg=PALETTE["panel"],
            highlightthickness=0,
            bd=0,
        )
        sidebar_canvas.grid(row=0, column=0, sticky="nsew")
        sidebar_scroll = ttk.Scrollbar(sidebar, command=sidebar_canvas.yview)
        sidebar_scroll.grid(row=0, column=1, sticky="ns")
        sidebar_canvas.configure(yscrollcommand=sidebar_scroll.set)
        sidebar_canvas.bind("<MouseWheel>", lambda event: sidebar_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units"))
        sidebar_canvas.bind("<Button-4>", lambda _event: sidebar_canvas.yview_scroll(-1, "units"))
        sidebar_canvas.bind("<Button-5>", lambda _event: sidebar_canvas.yview_scroll(1, "units"))

        sidebar_body = ttk.Frame(sidebar_canvas, style="Card.TFrame", padding=18)
        sidebar_body.columnconfigure(0, weight=1)
        self.sidebar_body_id = sidebar_canvas.create_window((0, 0), window=sidebar_body, anchor="nw")
        sidebar_body.bind("<Configure>", lambda _event: self._sync_sidebar_region(sidebar_canvas))
        sidebar_canvas.bind("<Configure>", lambda event: self._resize_sidebar_body(sidebar_canvas, event))

        self._build_sidebar(sidebar_body)

        workspace = ttk.Frame(outer)
        workspace.grid(row=1, column=1, sticky="nsew")
        workspace.rowconfigure(1, weight=1)
        workspace.columnconfigure(0, weight=1)

        overview = ttk.Frame(workspace, style="Card.TFrame", padding=16)
        overview.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        overview.columnconfigure(1, weight=1)
        ttk.Label(overview, text="Workspace", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(overview, textvariable=self.repo_status, style="CardMuted.TLabel").grid(row=1, column=0, sticky="w", pady=(4, 0))
        ttk.Label(overview, textvariable=self.message_count, style="CardMuted.TLabel").grid(row=0, column=1, sticky="e")
        ttk.Label(overview, textvariable=self.model_status, style="CardMuted.TLabel").grid(row=1, column=1, sticky="e", pady=(4, 0))
        ttk.Label(overview, textvariable=self.github_status, style="CardMuted.TLabel").grid(row=0, column=2, sticky="e", padx=(16, 0))
        ttk.Label(overview, textvariable=self.agent_status, style="CardMuted.TLabel").grid(row=1, column=2, sticky="e", padx=(16, 0), pady=(4, 0))

        chat_shell = ttk.Frame(workspace, style="Card.TFrame", padding=14)
        chat_shell.grid(row=1, column=0, sticky="nsew")
        chat_shell.rowconfigure(0, weight=1)
        chat_shell.columnconfigure(0, weight=1)

        self.chat_canvas = tk.Canvas(chat_shell, bg=PALETTE["panel"], highlightthickness=0, bd=0)
        self.chat_canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(chat_shell, command=self.chat_canvas.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.chat_canvas.configure(yscrollcommand=scrollbar.set)
        self.chat_feed = ttk.Frame(self.chat_canvas, style="Card.TFrame")
        self.chat_feed_id = self.chat_canvas.create_window((0, 0), window=self.chat_feed, anchor="nw")
        self.chat_feed.columnconfigure(0, weight=1)
        self.chat_feed.bind("<Configure>", lambda _event: self._sync_chat_region())
        self.chat_canvas.bind("<Configure>", self._resize_chat_feed)

        composer = ttk.Frame(workspace, style="AltCard.TFrame", padding=14)
        composer.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        composer.columnconfigure(0, weight=1)

        top_row = ttk.Frame(composer, style="AltCard.TFrame")
        top_row.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        top_row.columnconfigure(0, weight=1)
        ttk.Label(top_row, text="Ask the repo", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(top_row, text="Ctrl+Enter to send", style="CardMuted.TLabel").grid(row=0, column=1, sticky="e")

        self.prompt = tk.Text(
            composer,
            height=5,
            wrap="word",
            bg=PALETTE["panel_alt"],
            fg=PALETTE["text"],
            insertbackground=PALETTE["text"],
            relief="flat",
            padx=14,
            pady=12,
            font=("Segoe UI", 11),
        )
        self.prompt.grid(row=1, column=0, sticky="ew")

        action_row = ttk.Frame(composer, style="AltCard.TFrame")
        action_row.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        action_row.columnconfigure(6, weight=1)

        self.ask_button = PillButton(action_row, "Ask", self._ask_async, width=136, bg=PALETTE["accent"], fg="#07111b", accent=PALETTE["accent"], hover_bg="#7ee9d6", radius=20)
        self.ask_button.grid(row=0, column=0, sticky="w")
        self.clear_button = PillButton(action_row, "Clear", self._clear_chat, width=136, bg=PALETTE["panel_alt"], fg=PALETTE["text"], accent=PALETTE["accent_2"], hover_bg=PALETTE["surface"], radius=20)
        self.clear_button.grid(row=0, column=1, sticky="w", padx=(10, 0))
        self.copy_button = PillButton(action_row, "Copy last", self._copy_last_answer, width=136, bg=PALETTE["panel_alt"], fg=PALETTE["text"], accent=PALETTE["accent_2"], hover_bg=PALETTE["surface"], radius=20)
        self.copy_button.grid(row=0, column=2, sticky="w", padx=(10, 0))
        self.summarize_button = PillButton(
            action_row,
            "Summarize",
            lambda: self._prefill("Summarize this repository and its main modules."),
            width=150,
            bg=PALETTE["panel_alt"],
            fg=PALETTE["text"],
            accent=PALETTE["accent_2"],
            hover_bg=PALETTE["surface"],
            radius=20,
        )
        self.summarize_button.grid(row=0, column=3, sticky="w", padx=(10, 0))

        self.root.bind("<Control-Return>", lambda _event: self._ask_async())
        self.root.bind("<Control-l>", lambda _event: self._clear_chat())
        self.root.bind("<Control-o>", lambda _event: self._browse_repo())
        self.root.bind("<Control-i>", lambda _event: self._ingest_async())
        self.root.bind("<Control-g>", lambda _event: self._ingest_github_async())
        self.root.bind("<Control-e>", lambda _event: self._open_dashboard())

    def _build_sidebar(self, parent: ttk.Frame) -> None:
        connection = self._section(parent, "Backend", 0)
        connection.columnconfigure(0, weight=1)
        header = ttk.Frame(connection, style="Card.TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="Backend", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(header, text="Local FastAPI endpoint", style="CardMuted.TLabel").grid(row=1, column=0, sticky="w", pady=(3, 0))
        self.api_entry = self._entry_shell(connection, self.api_base_url)
        self.api_entry.grid(row=1, column=0, sticky="ew")
        ttk.Label(
            connection,
            text="The local FastAPI service powers chat, ingest, and code retrieval.",
            style="CardMuted.TLabel",
            wraplength=350,
            justify="left",
        ).grid(row=2, column=0, sticky="w", pady=(10, 12))
        self.backend_button = ttk.Button(connection, text="Check backend", style="Accent.TButton", command=self._check_backend_async)
        self.backend_button.grid(row=3, column=0, sticky="ew")

        repo = self._section(parent, "Workspace", 1)
        ttk.Label(repo, text="Repository path", style="CardMuted.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 6))
        self.repo_entry = self._entry_shell(repo, self.repo_path)
        self.repo_entry.grid(row=1, column=0, sticky="ew")
        browse_row = ttk.Frame(repo, style="Card.TFrame")
        browse_row.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        browse_row.columnconfigure(0, weight=1)
        self.browse_button = ttk.Button(browse_row, text="Browse", style="Side.TButton", command=self._browse_repo)
        self.browse_button.grid(row=0, column=0, sticky="ew")
        self.ingest_button = ttk.Button(browse_row, text="Ingest", style="Accent.TButton", command=self._ingest_async)
        self.ingest_button.grid(row=0, column=1, sticky="ew", padx=(10, 0))
        ttk.Label(repo, text="Repo ID", style="CardMuted.TLabel").grid(row=3, column=0, sticky="w", pady=(12, 6))
        self.repo_id_entry = self._entry_shell(repo, self.repo_id)
        self.repo_id_entry.grid(row=4, column=0, sticky="ew")

        github = self._section(parent, "GitHub repo posting", 2)
        ttk.Label(github, text="Paste a GitHub URL and clone it locally.", style="CardMuted.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 8))
        self.github_entry = self._entry_shell(github, self.github_url)
        self.github_entry.grid(row=1, column=0, sticky="ew")
        github_row = ttk.Frame(github, style="Card.TFrame")
        github_row.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        github_row.columnconfigure(0, weight=1)
        self.github_button = ttk.Button(github_row, text="Clone repo", style="Accent.TButton", command=self._ingest_github_async)
        self.github_button.grid(row=0, column=0, sticky="ew")
        ttk.Label(github, textvariable=self.github_status, style="CardMuted.TLabel").grid(row=3, column=0, sticky="w", pady=(10, 0))

        mode = self._section(parent, "Mode", 3)
        ttk.Label(mode, text="Active mode", style="CardMuted.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 10))
        mode_grid = ttk.Frame(mode, style="Card.TFrame")
        mode_grid.grid(row=1, column=0, sticky="ew")
        for col in range(2):
            mode_grid.columnconfigure(col, weight=1)
        for idx, value in enumerate(("Explain", "Trace", "Debug", "Summarize")):
            button = PillButton(
                mode_grid,
                value,
                lambda v=value: self._set_mode(v),
                width=168,
                height=44,
                bg=PALETTE["panel_alt"],
                fg=PALETTE["text"],
                accent=PALETTE["accent_2"],
                hover_bg=PALETTE["surface"],
                radius=20,
                font=("Segoe UI", 10, "bold"),
            )
            button.grid(row=idx // 2, column=idx % 2, sticky="ew", padx=(0 if idx % 2 == 0 else 10, 0), pady=(0 if idx < 2 else 10, 0))
            self.mode_buttons[value] = button
        self._refresh_mode_buttons()
        ttk.Label(
            mode,
            text="The prompt is shaped by the selected mode before it reaches the local model.",
            style="CardMuted.TLabel",
            wraplength=320,
            justify="left",
        ).grid(row=2, column=0, sticky="w", pady=(10, 14))

        prompt_row = ttk.Frame(mode, style="Card.TFrame")
        prompt_row.grid(row=3, column=0, sticky="ew", pady=(0, 6))
        for col in range(2):
            prompt_row.columnconfigure(col, weight=1)
        prompt_shortcuts = [
            ("Explain this repo", "Explain the architecture and main responsibilities of this repository."),
            ("Trace API flow", "Trace the API request flow from entrypoint to response."),
            ("Find bugs", "Find suspicious code, edge cases, and failure points."),
            ("Summarize modules", "Summarize the architecture, modules, and key paths."),
        ]
        for idx, (label, prompt) in enumerate(prompt_shortcuts):
            ttk.Button(
                prompt_row,
                text=label,
                style="Side.TButton",
                command=lambda p=prompt: self._prefill(p),
            ).grid(row=idx // 2, column=idx % 2, sticky="ew", padx=(0 if idx % 2 == 0 else 10, 0), pady=(0 if idx < 2 else 10, 0))

        agent = self._section(parent, "Agent status", 4)
        agent.columnconfigure(0, weight=1)
        ttk.Label(agent, textvariable=self.agent_status, style="CardMuted.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 6))
        ttk.Label(
            agent,
            text="Retrieval, explanation, debug, and review agents update this badge when active.",
            style="CardMuted.TLabel",
            wraplength=350,
            justify="left",
        ).grid(row=1, column=0, sticky="w", pady=(0, 0))

        tips = self._section(parent, "Shortcuts", 5)
        tips.columnconfigure(0, weight=1)
        for idx, line in enumerate(
            [
                "Ctrl+Enter  Send question",
                "Ctrl+O      Browse repo",
                "Ctrl+I      Ingest workspace",
                "Ctrl+G      Clone GitHub repo",
                "Ctrl+E      Open dashboard",
                "Ctrl+L      Clear chat",
            ]
        ):
            ttk.Label(tips, text=line, style="CardMuted.TLabel", justify="left").grid(row=idx, column=0, sticky="w", pady=(0 if idx == 0 else 6, 0))

    def _section(self, parent: ttk.Frame, title: str, row: int) -> ttk.Frame:
        frame = ttk.Frame(parent, style="Card.TFrame", padding=16)
        frame.grid(row=row, column=0, sticky="ew", pady=(0, 16))
        frame.columnconfigure(0, weight=1)
        ttk.Label(frame, text=title, style="Section.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 14))
        return frame

    def _entry_shell(self, parent: ttk.Frame, text_var: tk.StringVar) -> tk.Frame:
        shell = tk.Frame(parent, bg=PALETTE["panel_alt"], highlightthickness=1, highlightbackground=PALETTE["border"])
        shell.columnconfigure(0, weight=1)
        entry = tk.Entry(
            shell,
            textvariable=text_var,
            bg=PALETTE["panel_alt"],
            fg=PALETTE["text"],
            insertbackground=PALETTE["text"],
            relief="flat",
            borderwidth=0,
            highlightthickness=0,
            font=("Segoe UI", 10),
        )
        entry.grid(row=0, column=0, sticky="ew", padx=12, pady=11)
        return shell

    def _browse_repo(self) -> None:
        folder = filedialog.askdirectory(initialdir=self.repo_path.get() or str(Path.cwd()))
        if folder:
            self.repo_path.set(folder)
            guessed = Path(folder).name or "assistant"
            if not self.repo_id.get().strip() or self.repo_id.get() == "assistant":
                self.repo_id.set(guessed)
            self.repo_status.set(f"Workspace: {guessed}")
            self._set_status(f"Workspace selected: {guessed}")

    def _extract_repo_url(self, value: str) -> str | None:
        cleaned = value.strip()
        if not cleaned:
            return None
        for token in cleaned.split():
            if token.lower().startswith(("http://", "https://", "git@")):
                return token
        return None

    def _ingest_github_async(self) -> None:
        raw_url = self.github_url.get()
        url = self._extract_repo_url(raw_url)
        if not url:
            messagebox.showwarning(
                "Invalid repository",
                "Paste a valid GitHub repository URL only, for example: https://github.com/owner/repo.git",
            )
            return
        if not self.repo_id.get().strip() or self.repo_id.get().strip() == "assistant":
            guessed = Path(url).name
            if guessed.endswith(".git"):
                guessed = guessed[: -len(".git")]
            self.repo_id.set(guessed)
        self.github_status.set("GitHub repo: cloning...")
        self._set_status("Cloning GitHub repository...")
        self._append_message("system", f"Cloning and indexing {url} locally...")
        if url != raw_url.strip():
            self._append_message("system", f"Detected repository URL: {url}")
        threading.Thread(target=self._ingest_github, args=(url,), daemon=True).start()

    def _ingest_github(self, url: str) -> None:
        try:
            payload = self._post_json(
                "/ingest",
                {
                    "repo_path": url,
                    "repo_id": self.repo_id.get().strip() or "assistant",
                    "clone": True,
                },
            )
            self.worker_queue.put(("ingest", payload))
            self.worker_queue.put(("status", f"GitHub repo indexed: {payload.get('repo_id', 'assistant')}"))
        except error.HTTPError as exc:
            message = str(exc)
            try:
                body = exc.read().decode("utf-8", errors="ignore")
                if body:
                    message = f"{message}: {body}"
            except Exception:
                pass
            self.worker_queue.put(("error", f"GitHub clone failed: {message}"))
        except Exception as exc:
            self.worker_queue.put(("error", f"GitHub clone failed: {exc}"))

    def _open_dashboard(self) -> None:
        import webbrowser

        webbrowser.open_new(self._normalize_url("/evaluation/dashboard"))

    def _clear_chat(self) -> None:
        self.messages.clear()
        self._render_chat()
        self.message_count.set("0 messages")

    def _copy_last_answer(self) -> None:
        for message in reversed(self.messages):
            if message.role == "assistant":
                self.root.clipboard_clear()
                self.root.clipboard_append(message.content)
                self._set_status("Copied last assistant answer.")
                return
        messagebox.showinfo("Copy last", "No assistant answer available yet.")

    def _prefill(self, text: str) -> None:
        self.prompt.delete("1.0", "end")
        self.prompt.insert("1.0", text)
        self.prompt.focus_set()

    def _append_message(self, role: str, content: str) -> None:
        self.messages.append(ChatMessage(role=role, content=content))
        self.message_count.set(f"{len(self.messages)} messages")
        self._render_chat()

    def _render_chat(self) -> None:
        for child in self.chat_feed.winfo_children():
            child.destroy()
        self.streaming_body = None
        for row, message in enumerate(self.messages):
            body = self._add_message_bubble(row, message)
            if self.streaming_active and row == len(self.messages) - 1 and message.role == "assistant":
                self.streaming_body = body
        self.root.after(20, self._scroll_chat_to_bottom)

    def _add_message_bubble(self, row: int, message: ChatMessage) -> tk.Widget:
        align_right = message.role == "user"
        bg = PALETTE["user"] if message.role == "user" else PALETTE["assistant"] if message.role == "assistant" else PALETTE["panel_alt"]
        accent = PALETTE["accent_2"] if message.role == "user" else PALETTE["accent"] if message.role == "assistant" else PALETTE["muted"]
        container = ttk.Frame(self.chat_feed, style="Card.TFrame")
        container.grid(row=row, column=0, sticky="ew", pady=12, padx=6)
        container.columnconfigure(0, weight=1)

        inner = tk.Frame(container, bg=PALETTE["panel"])
        inner.grid(row=0, column=0, sticky="ew")
        inner.columnconfigure(0, weight=1)

        bubble = tk.Frame(
            inner,
            bg=bg,
            highlightthickness=1,
            highlightbackground=self._tint(bg, 0.34),
            padx=18,
            pady=14,
        )
        bubble.grid(
            row=0,
            column=0,
            sticky="e" if align_right else "w",
            padx=(64 if not align_right else 128, 64 if align_right else 128),
        )

        prefix = "You" if message.role == "user" else "klogn" if message.role == "assistant" else "System"
        tk.Label(bubble, text=prefix, bg=bg, fg=accent, font=("Segoe UI Semibold", 10)).pack(anchor="w")

        body = tk.Label(
            bubble,
            text=message.content,
            bg=bg,
            fg=PALETTE["text"] if message.role != "system" else PALETTE["muted"],
            relief="flat",
            borderwidth=0,
            highlightthickness=0,
            font=self.message_font,
            justify="left",
            anchor="w",
            wraplength=self._message_wrap_length(),
            padx=0,
            pady=10,
        )
        body.pack(anchor="w", fill="x")
        self._fit_message_body(body)
        return body

    def _fit_message_body(self, widget: tk.Widget) -> None:
        widget.update_idletasks()
        content = str(widget.cget("text")).strip()
        if not content:
            return
        widget.configure(wraplength=self._message_wrap_length(content))

    def _message_wrap_length(self, content: str | None = None) -> int:
        available = self.chat_canvas.winfo_width() or self.root.winfo_width()
        if content:
            if len(content) < 120:
                return min(max(available * 0.42, 360), 640)
            if len(content) < 260:
                return min(max(available * 0.50, 420), 700)
        return min(max(available * 0.56, 460), 760)

    def _scroll_chat_to_bottom(self) -> None:
        self.chat_canvas.update_idletasks()
        self.chat_canvas.yview_moveto(1.0)

    def _resize_chat_feed(self, event) -> None:
        self.chat_canvas.itemconfigure(self.chat_feed_id, width=event.width)
        self._sync_chat_region()

    def _sync_chat_region(self) -> None:
        self.chat_canvas.configure(scrollregion=self.chat_canvas.bbox("all"))

    def _sync_sidebar_region(self, canvas: tk.Canvas) -> None:
        canvas.configure(scrollregion=canvas.bbox("all"))

    def _resize_sidebar_body(self, canvas: tk.Canvas, event) -> None:
        canvas.itemconfigure(self.sidebar_body_id, width=event.width)

    def _set_status(self, text: str) -> None:
        self.status.set(text)

    def _set_mode(self, mode: str) -> None:
        self.chat_mode.set(mode)
        self._refresh_mode_buttons()
        self._set_status(f"Mode set to {mode.lower()}.")

    def _refresh_mode_buttons(self) -> None:
        active = self.chat_mode.get()
        for mode, button in self.mode_buttons.items():
            if mode == active:
                button._base_bg = PALETTE["accent"]
                button._base_fg = "#07111b"
                button._hover_bg = "#7ee9d6"
                button._hover_fg = "#07111b"
            else:
                button._base_bg = PALETTE["panel_alt"]
                button._base_fg = PALETTE["text"]
                button._hover_bg = PALETTE["surface"]
                button._hover_fg = PALETTE["text"]
            button._draw(button._base_bg, button._base_fg)

    @staticmethod
    def _tint(hex_color: str, amount: float) -> str:
        hex_color = hex_color.lstrip("#")
        r, g, b = (int(hex_color[i : i + 2], 16) for i in (0, 2, 4))
        r = int(r + (255 - r) * amount)
        g = int(g + (255 - g) * amount)
        b = int(b + (255 - b) * amount)
        return f"#{r:02x}{g:02x}{b:02x}"

    def _check_backend_async(self) -> None:
        self._set_status("Checking backend...")
        threading.Thread(target=self._check_backend, daemon=True).start()

    def _check_backend(self) -> None:
        try:
            payload = self._get_json("/health")
            requests = payload.get("metrics", {}).get("requests", 0)
            self.worker_queue.put(("status", f"Backend ready. {requests} requests handled."))
            self.worker_queue.put(("model", "Model runtime reachable."))
            self._set_button_state(True)
        except Exception as exc:
            self.worker_queue.put(("status", f"Backend unavailable: {exc}"))
            self._set_button_state(False)

    def _ingest_async(self) -> None:
        repo = self.repo_path.get().strip()
        if not repo:
            messagebox.showwarning("Missing repository", "Choose a repository folder first.")
            return
        self._set_status("Indexing workspace...")
        self._append_message("system", f"Indexing {repo} locally...")
        threading.Thread(target=self._ingest, daemon=True).start()

    def _ingest(self) -> None:
        try:
            payload = self._post_json(
                "/ingest",
                {
                    "repo_path": self.repo_path.get().strip(),
                    "repo_id": self.repo_id.get().strip() or "assistant",
                    "clone": False,
                },
            )
            self.worker_queue.put(("ingest", payload))
        except Exception as exc:
            self.worker_queue.put(("error", f"Ingest failed: {exc}"))

    def _ask_async(self) -> None:
        question = self.prompt.get("1.0", "end").strip()
        if not question:
            return
        self.prompt.delete("1.0", "end")
        mode = self.chat_mode.get()
        if mode == "Explain":
            question = f"Explain this repository or selection in a clear, code-focused way.\n\n{question}"
        elif mode == "Trace":
            question = f"Trace the control flow and mention key files and functions.\n\n{question}"
        elif mode == "Debug":
            question = f"Find bugs, failure points, and risky code paths.\n\n{question}"
        elif mode == "Summarize":
            question = f"Summarize the repo architecture and major modules.\n\n{question}"
        self._append_message("user", question)
        self.streaming_active = True
        self._append_message("assistant", "Thinking...")
        self.streaming_message_index = len(self.messages) - 1
        self.agent_status.set(f"Agent: {self.chat_mode.get().lower()} in action")
        self._set_status("Thinking...")
        threading.Thread(target=self._ask_stream, args=(question,), daemon=True).start()

    def _ask_stream(self, question: str) -> None:
        try:
            response = requests.post(
                self._normalize_url("/ask/stream"),
                json={
                    "repo_id": self.repo_id.get().strip() or "assistant",
                    "question": question,
                    "top_k": 3,
                    "stream": True,
                },
                stream=True,
                timeout=(10, 1200),
            )
            response.raise_for_status()
            self._consume_sse_stream(response)
        except Exception as exc:
            self.worker_queue.put(("error", f"Ask failed: {exc}"))

    def _consume_sse_stream(self, response: requests.Response) -> None:
        event_name = "message"
        data_lines: list[str] = []
        for raw_line in response.iter_lines(decode_unicode=True):
            line = raw_line.strip() if isinstance(raw_line, str) else raw_line.decode("utf-8").strip()
            if not line:
                if data_lines:
                    payload_text = "\n".join(data_lines)
                    try:
                        payload = json.loads(payload_text)
                    except json.JSONDecodeError:
                        payload = {"raw": payload_text}
                    kind = {
                        "metadata": "stream_meta",
                        "token": "stream_token",
                        "done": "stream_done",
                        "error": "error",
                    }.get(event_name, event_name)
                    self.worker_queue.put((kind, payload))
                event_name = "message"
                data_lines = []
                continue
            if line.startswith("event:"):
                event_name = line.split(":", 1)[1].strip() or "message"
            elif line.startswith("data:"):
                data_lines.append(line.split(":", 1)[1].lstrip())
        if data_lines:
            payload_text = "\n".join(data_lines)
            try:
                payload = json.loads(payload_text)
            except json.JSONDecodeError:
                payload = {"raw": payload_text}
            kind = {
                "metadata": "stream_meta",
                "token": "stream_token",
                "done": "stream_done",
                "error": "error",
            }.get(event_name, event_name)
            self.worker_queue.put((kind, payload))

    def _append_stream_token(self, token: str) -> None:
        if not token or self.streaming_body is None:
            return
        body = self.streaming_body
        current = str(body.cget("text"))
        if current in {"", "Thinking...", "Generating..."}:
            body.configure(text=token)
        else:
            body.configure(text=current + token)
        if self.messages and self.messages[-1].role == "assistant":
            self.messages[-1].content = str(body.cget("text"))
        self._fit_message_body(body)
        self._scroll_chat_to_bottom()

    def _finish_stream(self, payload: dict) -> None:
        answer = str(payload.get("answer", "")).strip()
        metrics = payload.get("metrics", {})
        citations = payload.get("citations") or self.streaming_citations or []
        if citations:
            citation_lines = []
            for citation in citations:
                if isinstance(citation, dict):
                    citation_lines.append(
                        f"- {citation.get('path', 'unknown')}:{citation.get('start_line', '?')}-{citation.get('end_line', '?')}"
                    )
            if citation_lines:
                answer = f"{answer}\n\nSources:\n" + "\n".join(citation_lines)
        if self.streaming_body is not None:
            self.streaming_body.configure(text=answer or "Done.")
            self._fit_message_body(self.streaming_body)
        if self.messages and self.messages[-1].role == "assistant":
            self.messages[-1].content = answer or "Done."
        model_name = metrics.get("model") or self.streaming_model or "local"
        retrieval_ms = metrics.get("retrieval_ms")
        generation_ms = metrics.get("generation_ms")
        total_ms = metrics.get("total_ms")
        parts = [f"Model: {model_name}"]
        if retrieval_ms is not None:
            parts.append(f"retrieval {retrieval_ms} ms")
        if generation_ms is not None:
            parts.append(f"generation {generation_ms} ms")
        if total_ms is not None:
            parts.append(f"total {total_ms} ms")
        self.model_status.set(" | ".join(parts))
        self.streaming_active = False
        self.streaming_body = None
        self.streaming_message_index = None
        self.streaming_citations = []
        self.streaming_model = ""
        self._set_status("Ready.")

    def _poll_queue(self) -> None:
        try:
            while True:
                kind, payload = self.worker_queue.get_nowait()
                if kind == "status":
                    self._set_status(str(payload))
                elif kind == "model":
                    self.model_status.set(str(payload))
                elif kind == "ingest":
                    self.repo_status.set(
                        f"Indexed {payload['files_indexed']} files, {payload['chunks_indexed']} chunks"
                    )
                    self.github_status.set("GitHub repo: idle")
                    self._append_message(
                        "system",
                        f"Indexed {payload['files_indexed']} files and {payload['chunks_indexed']} chunks for repo_id={payload['repo_id']}.",
                    )
                elif kind == "stream_meta":
                    self.streaming_citations = payload.get("citations", [])
                    self.streaming_model = payload.get("model", "")
                    metrics = payload.get("metrics", {})
                    self.model_status.set(
                        f"Model: {self.streaming_model or 'local'} | retrieval {metrics.get('retrieval_ms', 0)} ms | chunks {metrics.get('chunks_used', 0)}"
                    )
                    self._set_status("Retrieving context...")
                    self.agent_status.set(f"Agent: {self.chat_mode.get().lower()} in action")
                elif kind == "stream_token":
                    self._append_stream_token(str(payload.get("text", "")))
                elif kind == "stream_done":
                    self._finish_stream(payload if isinstance(payload, dict) else {})
                elif kind == "answer":
                    if self.messages and self.messages[-1].role == "assistant" and self.messages[-1].content == "Thinking locally...":
                        self.messages.pop()
                    answer = payload["answer"]
                    citations = payload.get("citations", [])
                    citation_lines = [f"- {item['path']}:{item['start_line']}-{item['end_line']}" for item in citations]
                    if citation_lines:
                        answer = f"{answer}\n\nCitations:\n" + "\n".join(citation_lines)
                    self._append_message("assistant", answer)
                    metrics = payload.get("metrics", {})
                    self.model_status.set(
                        f"Model: {metrics.get('model', 'local')} | {metrics.get('total_ms', 0)} ms"
                    )
                    self._set_status("Ready.")
                    self.agent_status.set("Agent: idle")
                elif kind == "error":
                    error_text = payload.get("error") if isinstance(payload, dict) else str(payload)
                    self._append_message("system", str(error_text))
                    self._set_status(str(error_text))
                    self.streaming_active = False
                    self.streaming_body = None
                    self.streaming_message_index = None
                    self.streaming_citations = []
                    self.streaming_model = ""
                    self.agent_status.set("Agent: idle")
        except queue.Empty:
            pass
        self.root.after(120, self._poll_queue)

    def _set_button_state(self, enabled: bool) -> None:
        for name in ("backend_button", "browse_button", "ingest_button"):
            button = getattr(self, name, None)
            if button is not None:
                try:
                    button.configure(state="normal" if enabled else "disabled")
                except Exception:
                    pass

    def _get_json(self, path: str) -> dict:
        url = self._normalize_url(path)
        req = request.Request(url, method="GET")
        with request.urlopen(req, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))

    def _post_json(self, path: str, payload: dict) -> dict:
        url = self._normalize_url(path)
        data = json.dumps(payload).encode("utf-8")
        req = request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
        with request.urlopen(req, timeout=1200) as response:
            return json.loads(response.read().decode("utf-8"))

    def _normalize_url(self, path: str) -> str:
        base = self.api_base_url.get().rstrip("/")
        return f"{base}{path}"


def main() -> None:
    root = tk.Tk()
    DesktopAssistantApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
