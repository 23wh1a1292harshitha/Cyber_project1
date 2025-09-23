#!/usr/bin/env python3
"""
simulator_beauty.py
Polished GUI for the Advanced Brute-Force Simulator (SAFE)
- Uses ttkbootstrap for modern UI widgets
- Gradient background, centered card, improved spacing & typography
- Colorful, large buttons with icons, nice logs area (monospace)
- Keeps simulation logic simple & safe (no real networking)

Run:
    python simulator_beauty.py
"""

import tkinter as tk
from tkinter import scrolledtext, filedialog, messagebox
import ttkbootstrap as tb
from ttkbootstrap.constants import *
import threading
import time
import random
import platform

# ---------------------------
# Configuration / constants
# ---------------------------
APP_TITLE = "Advanced Brute-Force Simulator (SAFE)"
WINDOW_W = 1000
WINDOW_H = 720
CARD_W = 880
CARD_H = 620
BG_COLOR_START = "#0f172a"  # deep indigo
BG_COLOR_END = "#2a5298"    # soft blue

# ---------------------------
# Utility: gradient canvas
# ---------------------------
def draw_gradient(canvas, color1, color2):
    canvas.delete("gradient")
    width = canvas.winfo_width()
    height = canvas.winfo_height()
    if width <= 0 or height <= 0:
        return
    (r1, g1, b1) = canvas.winfo_rgb(color1)
    (r2, g2, b2) = canvas.winfo_rgb(color2)
    r_ratio = float(r2 - r1) / height
    g_ratio = float(g2 - g1) / height
    b_ratio = float(b2 - b1) / height
    for i in range(height):
        nr = int(r1 + (r_ratio * i)) >> 8
        ng = int(g1 + (g_ratio * i)) >> 8
        nb = int(b1 + (b_ratio * i)) >> 8
        color = f"#{nr:02x}{ng:02x}{nb:02x}"
        canvas.create_line(0, i, width, i, fill=color, tags=("gradient",))

# ---------------------------
# Simulation logic (safe)
# ---------------------------
def simulate_attack(protocol, target, username, delay, wordlist_lines, stop_event, log_func):
    """
    Runs a simple simulation loop (foreground or background thread).
    stop_event: threading.Event used to request stop.
    log_func: callable(level:str, message:str) -> None
    """
    # Deterministic correct passwords for testing convenience:
    correct_http = f"{username}_pass"
    correct_ftp = f"{username}123"
    correct_ssh = f"ssh_{username}"

    log_func("info", f"Started simulation → {protocol.upper()} on {target} as '{username}'. Candidates: {len(wordlist_lines)}")
    for i, pw in enumerate(wordlist_lines, start=1):
        if stop_event.is_set():
            log_func("warning", "Simulation stopped by user.")
            return False

        jitter = random.uniform(0.05, 0.5)
        time.sleep(max(0.0, delay + jitter))

        # simulate plugin behavior
        found = False
        reason = "invalid"
        if protocol == "http":
            if pw == correct_http:
                found = True
                reason = "HTTP login success"
        elif protocol == "ftp":
            if pw == correct_ftp:
                found = True
                reason = "FTP login success"
        elif protocol == "ssh":
            if pw == correct_ssh:
                found = True
                reason = "SSH login success"

        # Occasionally simulate server noise
        if random.random() < 0.01:
            log_func("warning", f"[{i}] {pw} → temporary server error (simulated)")
            continue

        if found:
            log_func("success", f"[{i}] {username}:{pw} → {reason}")
            return True
        else:
            log_func("info", f"[{i}] Tried {username}:{pw} → {reason}")

    log_func("info", "Simulation complete — no valid credentials found.")
    return False

# ---------------------------
# App: build UI
# ---------------------------
def build_app():
    # root window via ttkbootstrap
    app = tb.Window(themename="darkly")
    app.title(APP_TITLE)
    app.geometry(f"{WINDOW_W}x{WINDOW_H}")
    app.minsize(860, 600)

    # Use a Canvas as background so we can draw a gradient
    bg = tk.Canvas(app, highlightthickness=0)
    bg.pack(fill="both", expand=True)

    # Draw gradient initially
    def on_resize(event=None):
        draw_gradient(bg, BG_COLOR_START, BG_COLOR_END)
        # keep card centered
        w = event.width if event else bg.winfo_width()
        h = event.height if event else bg.winfo_height()
        bg.coords(card_win, w//2, h//2)

    bg.bind("<Configure>", on_resize)
    draw_gradient(bg, BG_COLOR_START, BG_COLOR_END)

    # Create the central card frame
    card = tb.Frame(bg, bootstyle="secondary", padding=(18, 18), width=CARD_W, height=CARD_H)
    card_win = bg.create_window(WINDOW_W//2, WINDOW_H//2, window=card)

    # Title row
    top_row = tb.Frame(card)
    top_row.pack(fill="x", pady=(2, 8))
    title_lbl = tb.Label(top_row, text="🔐 Advanced Brute-Force Simulator (SAFE)", font=("Inter", 18, "bold"))
    title_lbl.pack(anchor="w")
    subtitle = tb.Label(top_row, text="Educational simulation only — safe local simulator", font=("Inter", 10), foreground="#bfc7d6")
    subtitle.pack(anchor="w", pady=(2,8))

    # Fields frame (two columns)
    fields = tb.Frame(card)
    fields.pack(fill="x", pady=(6, 12))

    # Left column
    left = tb.Frame(fields)
    left.grid(row=0, column=0, sticky="nw", padx=(0,14))

    tb.Label(left, text="🌐 Protocol", bootstyle="info").grid(row=0, column=0, sticky="w")
    proto_var = tb.StringVar(value="http")
    proto_menu = tb.OptionMenu(left, proto_var, "http", "ftp", "ssh", bootstyle="primary")
    proto_menu.grid(row=1, column=0, sticky="w", pady=(6,12))

    tb.Label(left, text="🎯 Target", bootstyle="info").grid(row=2, column=0, sticky="w")
    target_entry = tb.Entry(left, width=36)
    target_entry.insert(0, "example.com")
    target_entry.grid(row=3, column=0, pady=(6,12), sticky="w")

    tb.Label(left, text="📂 Wordlist (one per line)", bootstyle="info").grid(row=4, column=0, sticky="w")
    wordlist = scrolledtext.ScrolledText(left, width=52, height=8, wrap=tk.WORD, font=("Consolas", 10))
    wordlist.grid(row=5, column=0, pady=(6,0))
    # sample content to help user
    wordlist.insert(tk.END, "123456\nadmin\nuser_pass\nuser123\nssh_user\n")

    # Right column
    right = tb.Frame(fields)
    right.grid(row=0, column=1, sticky="ne")

    tb.Label(right, text="👤 Username", bootstyle="info").grid(row=0, column=0, sticky="w")
    username_entry = tb.Entry(right, width=28)
    username_entry.insert(0, "user")
    username_entry.grid(row=1, column=0, pady=(6,12), sticky="w")

    tb.Label(right, text="⏱ Delay (sec)", bootstyle="info").grid(row=2, column=0, sticky="w")
    delay_entry = tb.Entry(right, width=10)
    delay_entry.insert(0, "0.50")
    delay_entry.grid(row=3, column=0, pady=(6,12), sticky="w")

    stealth_var = tb.BooleanVar(value=True)
    stealth_chk = tb.Checkbutton(right, text="🕵️ Stealth Mode (jitter)", variable=stealth_var, bootstyle="light")
    stealth_chk.grid(row=4, column=0, pady=(6,6), sticky="w")

    show_all_var = tb.BooleanVar(value=True)
    show_all_chk = tb.Checkbutton(right, text="📜 Show every attempt", variable=show_all_var, bootstyle="light")
    show_all_chk.grid(row=5, column=0, pady=(2,6), sticky="w")

    # Buttons row (big, colorful)
    buttons = tb.Frame(card)
    buttons.pack(fill="x", pady=(12, 8))

    # We'll use custom large buttons with descriptive icon text
    start_btn = tb.Button(buttons, text="🚀 Start Simulation", bootstyle="success", width=20)
    start_btn.grid(row=0, column=0, padx=(6,12))
    stop_btn = tb.Button(buttons, text="⏹ Stop", bootstyle="danger", width=12)
    stop_btn.grid(row=0, column=1, padx=(6,12))
    reset_btn = tb.Button(buttons, text="🔁 Reset", bootstyle="warning", width=12)
    reset_btn.grid(row=0, column=2, padx=(6,12))
    save_btn = tb.Button(buttons, text="💾 Save Logs", bootstyle="primary", width=14)
    save_btn.grid(row=0, column=3, padx=(6,6))

    # Horizontal separator
    sep = tb.Separator(card, orient="horizontal")
    sep.pack(fill="x", pady=(8,12))

    # Logs area with a header
    log_header = tb.Frame(card)
    log_header.pack(fill="x")
    tb.Label(log_header, text="📜 Live Logs", font=("Inter", 11, "bold")).pack(anchor="w")
    log_box = scrolledtext.ScrolledText(card, width=110, height=18, wrap=tk.WORD, font=("Consolas", 11))
    log_box.pack(pady=(8,4))
    log_box.configure(background="#0b0b0b", foreground="#dbe7ff", insertbackground="white")
    # tag colors
    log_box.tag_config("info", foreground="#a6c8ff")
    log_box.tag_config("success", foreground="#a8f0b3", font=("Consolas", 11, "bold"))
    log_box.tag_config("warning", foreground="#ffd08a")
    log_box.tag_config("error", foreground="#ff9aa2", font=("Consolas", 11, "bold"))

    # status bar
    status_bar = tb.Label(card, text="Ready", bootstyle="secondary")
    status_bar.pack(fill="x", pady=(8,0))

    # ---------------------------
    # Behavior: wiring buttons
    # ---------------------------
    stop_event = threading.Event()
    worker_thread = None
    

    def append_log(level, message):
        """Append a colored message to the log box and scroll to end."""
        ts = time.strftime("%H:%M:%S")
        log_box.insert(tk.END, f"[{ts}] {message}\n", level)
        log_box.see(tk.END)

    def on_start():
        nonlocal stop_event, worker_thread
        if worker_thread and worker_thread.is_alive():
            messagebox.showinfo("Already running", "Simulation is already running.")
            return

        # prepare inputs
        protocol = proto_var.get()
        target = target_entry.get().strip()
        username = username_entry.get().strip()
        try:
            delay = float(delay_entry.get().strip())
        except Exception:
            messagebox.showerror("Invalid delay", "Delay must be a number (e.g., 0.5)")
            return

        lines = [s.strip() for s in wordlist.get("1.0", tk.END).splitlines() if s.strip()]
        if not lines:
            messagebox.showerror("Wordlist empty", "Please paste some password candidates into the wordlist.")
            return

        stop_event = threading.Event()
        log_box.configure(state="normal")
        log_box.delete("1.0", tk.END)
        append_log("info", f"Starting simulation: {protocol.upper()} {target} as '{username}' — {len(lines)} candidates")
        status_bar.config(text="Running...")

        def worker():
            # run simulation (in thread)
            found = simulate_attack(protocol, target, username, delay, lines, stop_event, append_log)
            if found:
                append_log("success", f"Done — credentials found.")
                status_bar.config(text="Finished (found)")
            elif stop_event.is_set():
                append_log("warning", "Stopped by user.")
                status_bar.config(text="Stopped")
            else:
                append_log("info", "Finished — no credentials found.")
                status_bar.config(text="Finished (no result)")
            log_box.configure(state="disabled")

        worker_thread = threading.Thread(target=worker, daemon=True)
        worker_thread.start()

    def on_stop():
        nonlocal stop_event
        if not stop_event.is_set():
            stop_event.set()
            append_log("warning", "Stop requested — waiting for worker to stop...")
            status_bar.config(text="Stopping...")
        else:
            append_log("info", "Stop already requested.")

    def on_reset():
        nonlocal stop_event
        if messagebox.askyesno("Reset", "Clear logs and reset fields?"):
            stop_event.set()
            # reset fields to defaults
            proto_var.set("http")
            target_entry.delete(0, tk.END)
            target_entry.insert(0, "example.com")
            username_entry.delete(0, tk.END)
            username_entry.insert(0, "user")
            delay_entry.delete(0, tk.END)
            delay_entry.insert(0, "0.50")
            wordlist.delete("1.0", tk.END)
            wordlist.insert(tk.END, "123456\nadmin\nuser_pass\nuser123\nssh_user\n")
            log_box.configure(state="normal")
            log_box.delete("1.0", tk.END)
            log_box.configure(state="disabled")
            status_bar.config(text="Ready")
            stop_event = threading.Event()

    def on_save():
        if not log_box.get("1.0", tk.END).strip():
            messagebox.showinfo("No logs", "There are no logs to save.")
            return
        fname = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files","*.txt")])
        if fname:
            with open(fname, "w", encoding="utf-8") as fh:
                fh.write(log_box.get("1.0", tk.END))
            messagebox.showinfo("Saved", f"Logs saved to: {fname}")

    # attach callbacks
    start_btn.config(command=on_start)
    stop_btn.config(command=on_stop)
    reset_btn.config(command=on_reset)
    save_btn.config(command=on_save)

    # improve fonts / spacing for accessibility
    def improve_font_sizes():
        # platform-specific tweaks for crisp fonts
        if platform.system() == "Windows":
            title_lbl.config(font=("Segoe UI", 17, "bold"))
            subtitle.config(font=("Segoe UI", 9))
            log_box.config(font=("Consolas", 11))
        else:
            title_lbl.config(font=("Helvetica", 18, "bold"))
            log_box.config(font=("Courier New", 11))

    improve_font_sizes()

    return app

# ---------------------------
# Launch
# ---------------------------
if __name__ == "__main__":
    app = build_app()
    app.mainloop()
