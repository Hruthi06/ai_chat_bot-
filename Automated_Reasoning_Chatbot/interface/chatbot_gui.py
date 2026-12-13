"""Tkinter Desktop GUI for Automated Reasoning Chatbot."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, scrolledtext, simpledialog

from modules.input_processor import process_input
from modules.knowledge_base import KnowledgeBase
from modules.reasoning_engine import ReasoningEngine
from modules.response_generator import BotReply, generate_response


class ChatbotGUI:
    """Clean, beginner-friendly Tkinter desktop interface for Rule-Based AI Reasoning."""

    def __init__(self, root: tk.Tk, kb: KnowledgeBase | None = None) -> None:
        self.root = root
        self.root.title("Automated Reasoning Chatbot — Rule-Based AI")
        self.root.geometry("860x640")
        self.root.minsize(700, 520)
        self.root.configure(bg="#F8FAFC")

        self.kb = kb or KnowledgeBase()
        self.engine = ReasoningEngine(self.kb)
        self.show_reasoning = tk.BooleanVar(value=True)
        self.last_reply: BotReply | None = None

        self._build_header()
        self._build_chat_area()
        self._build_quick_prompts()
        self._build_input_bar()
        self._load_initial_greeting()

    def _build_header(self) -> None:
        header = tk.Frame(self.root, bg="#FFFFFF", bd=0, highlightthickness=1, highlightbackground="#E2E8F0")
        header.pack(fill=tk.X, side=tk.TOP)

        left = tk.Frame(header, bg="#FFFFFF")
        left.pack(side=tk.LEFT, padx=16, pady=10)

        logo = tk.Label(
            left,
            text="ARC",
            bg="#4F46E5",
            fg="#FFFFFF",
            font=("Segoe UI", 11, "bold"),
            padx=10,
            pady=5,
        )
        logo.pack(side=tk.LEFT)

        title_box = tk.Frame(left, bg="#FFFFFF")
        title_box.pack(side=tk.LEFT, padx=(10, 0))
        tk.Label(
            title_box,
            text="Automated Reasoning Chatbot",
            bg="#FFFFFF",
            fg="#0F172A",
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor="w")
        tk.Label(
            title_box,
            text="Rule-Based AI · Forward Chaining · SQLite Knowledge Base",
            bg="#FFFFFF",
            fg="#64748B",
            font=("Segoe UI", 8),
        ).pack(anchor="w")

        actions = tk.Frame(header, bg="#FFFFFF")
        actions.pack(side=tk.RIGHT, padx=12, pady=10)

        tk.Checkbutton(
            actions,
            text="Explain Reasoning",
            variable=self.show_reasoning,
            bg="#FFFFFF",
            fg="#334155",
            activebackground="#FFFFFF",
            font=("Segoe UI", 9),
        ).pack(side=tk.LEFT, padx=(0, 8))

        tk.Button(
            actions,
            text="Knowledge Base",
            command=self._open_kb_window,
            bg="#EEF2FF",
            fg="#3730A3",
            relief=tk.FLAT,
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=4,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            actions,
            text="History",
            command=self._open_history_window,
            bg="#F1F5F9",
            fg="#334155",
            relief=tk.FLAT,
            font=("Segoe UI", 9),
            padx=10,
            pady=4,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            actions,
            text="Clear Chat",
            command=self._clear_chat,
            bg="#FEE2E2",
            fg="#B91C1C",
            relief=tk.FLAT,
            font=("Segoe UI", 9),
            padx=10,
            pady=4,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            actions,
            text="Help",
            command=self._show_help,
            bg="#F1F5F9",
            fg="#334155",
            relief=tk.FLAT,
            font=("Segoe UI", 9),
            padx=8,
            pady=4,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=3)

    def _build_chat_area(self) -> None:
        container = tk.Frame(self.root, bg="#F8FAFC")
        container.pack(fill=tk.BOTH, expand=True, padx=16, pady=(12, 6))

        self.canvas = tk.Canvas(container, bg="#F8FAFC", highlightthickness=0)
        scrollbar = tk.Scrollbar(container, orient="vertical", command=self.canvas.yview)
        self.messages_frame = tk.Frame(self.canvas, bg="#F8FAFC")

        self.messages_frame.bind(
            "<Configure>",
            lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )

        self.canvas_window = self.canvas.create_window((0, 0), window=self.messages_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width),
        )

        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def _build_quick_prompts(self) -> None:
        bar = tk.Frame(self.root, bg="#F8FAFC")
        bar.pack(fill=tk.X, padx=16, pady=(0, 6))

        tk.Label(
            bar,
            text="Try:",
            bg="#F8FAFC",
            fg="#64748B",
            font=("Segoe UI", 8, "bold"),
        ).pack(side=tk.LEFT, padx=(0, 6))

        examples = [
            "What is Python?",
            "What is forward chaining?",
            "Is a person eligible for a driving licence?",
            "Can Python knowledge help with Django?",
        ]
        for ex in examples:
            tk.Button(
                bar,
                text=ex,
                command=lambda q=ex: self._send_message(q),
                bg="#FFFFFF",
                fg="#475569",
                relief=tk.SOLID,
                bd=1,
                font=("Segoe UI", 8),
                padx=8,
                pady=2,
                cursor="hand2",
            ).pack(side=tk.LEFT, padx=3)

    def _build_input_bar(self) -> None:
        bottom = tk.Frame(self.root, bg="#FFFFFF", highlightthickness=1, highlightbackground="#E2E8F0")
        bottom.pack(fill=tk.X, side=tk.BOTTOM)

        inner = tk.Frame(bottom, bg="#FFFFFF")
        inner.pack(fill=tk.X, padx=16, pady=10)

        self.input_entry = tk.Entry(
            inner,
            font=("Segoe UI", 10),
            bg="#F8FAFC",
            fg="#0F172A",
            relief=tk.SOLID,
            bd=1,
        )
        self.input_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=7, padx=(0, 8))
        self.input_entry.bind("<Return>", lambda _e: self._send_message())
        self.input_entry.focus_set()

        tk.Button(
            inner,
            text="Explain Last",
            command=self._show_last_explanation,
            bg="#F1F5F9",
            fg="#334155",
            relief=tk.FLAT,
            font=("Segoe UI", 9),
            padx=10,
            pady=6,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=(0, 6))

        tk.Button(
            inner,
            text="Send",
            command=self._send_message,
            bg="#4F46E5",
            fg="#FFFFFF",
            relief=tk.FLAT,
            font=("Segoe UI", 9, "bold"),
            padx=16,
            pady=6,
            cursor="hand2",
        ).pack(side=tk.LEFT)

    def _add_bubble(self, sender: str, text: str, explanation: str = "") -> None:
        row = tk.Frame(self.messages_frame, bg="#F8FAFC")
        row.pack(fill=tk.X, pady=5, padx=6)

        is_user = sender == "user"
        bubble_bg = "#4F46E5" if is_user else "#FFFFFF"
        bubble_fg = "#FFFFFF" if is_user else "#0F172A"
        border = "#4F46E5" if is_user else "#E2E8F0"
        anchor = "e" if is_user else "w"

        card = tk.Frame(row, bg=bubble_bg, highlightthickness=1, highlightbackground=border)
        card.pack(anchor=anchor, padx=4)

        tk.Label(
            card,
            text=text,
            bg=bubble_bg,
            fg=bubble_fg,
            font=("Segoe UI", 10),
            justify=tk.LEFT,
            wraplength=560,
            padx=12,
            pady=8,
        ).pack(anchor="w")

        if not is_user and explanation and self.show_reasoning.get():
            tk.Label(
                card,
                text=explanation,
                bg="#F1F5F9",
                fg="#334155",
                font=("Consolas", 8),
                justify=tk.LEFT,
                wraplength=560,
                padx=12,
                pady=6,
            ).pack(fill=tk.X)

        self.root.update_idletasks()
        self.canvas.yview_moveto(1.0)

    def _load_initial_greeting(self) -> None:
        self._add_bubble(
            "bot",
            "Welcome to the Automated Reasoning Chatbot!\n"
            "Ask a question, test IF-THEN rules, or teach me new facts with 'Fact: <name>' or 'IF <cond> THEN <conclusion>'.",
        )

    def _send_message(self, preset_text: str | None = None) -> None:
        raw = preset_text if preset_text is not None else self.input_entry.get()
        text = raw.strip()
        if not text:
            return

        if preset_text is None:
            self.input_entry.delete(0, tk.END)

        self._add_bubble("user", text)

        processed = process_input(text)
        outcome = self.engine.reason(processed)
        reply = generate_response(outcome)
        self.last_reply = reply

        self.engine.session_memory.append((text, reply.answer))
        self.kb.save_chat_turn(text, reply.answer)

        self._add_bubble("bot", reply.answer, reply.explanation)

    def _clear_chat(self) -> None:
        for child in self.messages_frame.winfo_children():
            child.destroy()
        self.engine.clear_session()
        self.kb.clear_chat_history()
        self.last_reply = None
        self._load_initial_greeting()

    def _show_last_explanation(self) -> None:
        if not self.last_reply:
            messagebox.showinfo("Reasoning Explanation", "Ask a question first to inspect its reasoning trace.")
            return
        messagebox.showinfo("Step-by-Step Reasoning", self.last_reply.explanation)

    def _open_kb_window(self) -> None:
        win = tk.Toplevel(self.root)
        win.title("Knowledge Base (Facts & IF-THEN Rules)")
        win.geometry("640x480")

        txt = scrolledtext.ScrolledText(win, font=("Consolas", 9), wrap=tk.WORD)
        txt.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        def refresh() -> None:
            txt.delete("1.0", tk.END)
            txt.insert(tk.END, "=== FACTS ===\n")
            for f in self.kb.get_facts():
                txt.insert(tk.END, f"• [{f.category}] {f.fact}\n")
            txt.insert(tk.END, "\n=== IF-THEN RULES ===\n")
            for r in self.kb.get_rules():
                txt.insert(
                    tk.END,
                    f"• {r.rule_name}: IF {' AND '.join(r.conditions)} THEN {r.conclusion}\n  ({r.explanation})\n",
                )

        refresh()

        btn_bar = tk.Frame(win)
        btn_bar.pack(fill=tk.X, padx=12, pady=(0, 12))

        def add_fact_prompt() -> None:
            val = simpledialog.askstring("Add Fact", "Enter a fact (e.g. has_degree):", parent=win)
            if val:
                self.kb.add_fact(val)
                refresh()

        def add_rule_prompt() -> None:
            conds = simpledialog.askstring("Add Rule - Conditions", "Comma-separated conditions (e.g. has_degree, knows_python):", parent=win)
            if not conds:
                return
            conc = simpledialog.askstring("Add Rule - Conclusion", "Conclusion (e.g. eligible_for_interview):", parent=win)
            if not conc:
                return
            self.kb.add_rule("Custom Rule", [c.strip() for c in conds.split(",")], conc, f"IF {conds} THEN {conc}")
            refresh()

        tk.Button(btn_bar, text="+ Add Fact", command=add_fact_prompt).pack(side=tk.LEFT, padx=4)
        tk.Button(btn_bar, text="+ Add IF-THEN Rule", command=add_rule_prompt).pack(side=tk.LEFT, padx=4)

    def _open_history_window(self) -> None:
        win = tk.Toplevel(self.root)
        win.title("Saved Chat History (SQLite)")
        win.geometry("620x440")
        txt = scrolledtext.ScrolledText(win, font=("Segoe UI", 9), wrap=tk.WORD)
        txt.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        turns = self.kb.get_chat_history(limit=100)
        if not turns:
            txt.insert(tk.END, "No saved chat history yet.")
        else:
            for t in turns:
                txt.insert(tk.END, f"[{t.created_at}]\nYou: {t.user_message}\nBot: {t.bot_response}\n{'-'*50}\n")

    def _show_help(self) -> None:
        messagebox.showinfo(
            "About & Help — Automated Reasoning Chatbot",
            "Automated Reasoning Chatbot (Rule-Based AI)\n\n"
            "How to use:\n"
            "• Ask concept questions: 'What is Python?', 'What is AI?', 'What is forward chaining?'\n"
            "• Ask reasoning questions: 'Is a person eligible for a driving licence?', 'Can Python knowledge help with Django?'\n"
            "• Teach new facts: 'Fact: has_degree'\n"
            "• Teach new rules: 'IF has_degree THEN eligible_for_job'\n"
            "• Recall session turns: 'What did I ask earlier?'\n\n"
            "All facts, rules, and chat history are persisted locally in SQLite (database/chatbot.db).",
        )


def launch_gui() -> None:
    root = tk.Tk()
    ChatbotGUI(root)
    root.mainloop()
