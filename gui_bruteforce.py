"""
gui_bruteforce.py

Complete GUI:
- Welcome Page (full-window image stretched to fill, with Start the Tool button)
- Landing Page (dashboard + Project Info + Start Attack Interface)
- BruteForce Page (full crawl & brute-force UI — uses backend_bruteforce.py)

Place image.png and backend_bruteforce.py in the same folder.
"""
import threading
import time
import re
import os
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import ttkbootstrap as tb
from urllib.parse import urlparse
from PIL import Image, ImageTk

# backend functions (must exist in same folder)
from backend_bruteforce import crawl_for_login, extract_form_details, brute_force

# Pillow resampling compatibility
try:
    RESAMPLE_LANCZOS = Image.Resampling.LANCZOS
except AttributeError:
    RESAMPLE_LANCZOS = getattr(Image, "LANCZOS", Image.BICUBIC)

# ---------- Main application class ----------
class App(tb.Window):
    def __init__(self):
        super().__init__(themename="litera")
        self.title("Advanced Brute Forcer")
        # Optional: set a sensible default size; users can resize freely
        self.geometry("1200x800")

        # shared state
        self.global_log = []
        self.credential_count = 0
        self.last_target = "none"

        # page container
        container = tb.Frame(self)
        container.pack(fill="both", expand=True)
        self.frames = {}

        for Page in (WelcomePage, LandingPage, BruteForcePage):
            frame = Page(parent=container, controller=self)
            self.frames[Page.__name__] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        # start on welcome page
        self.show_frame("WelcomePage")

    def show_frame(self, name):
        frame = self.frames[name]
        frame.tkraise()
        # force immediate UI redraw
        self.update_idletasks()

    def append_global_log(self, line):
        self.global_log.append(line)
        if len(self.global_log) > 300:
            self.global_log = self.global_log[-300:]

# ---------- Welcome Page (full-window stretched image) ----------
class WelcomePage(tb.Frame):
    def __init__(self, parent, controller: App):
        super().__init__(parent)
        self.controller = controller
        img_path = "image.png"

        if not os.path.exists(img_path):
            # fallback UI if image missing
            tb.Label(self, text="Welcome Image not found!", font=("Helvetica", 18, "bold")).pack(pady=20)
            tb.Button(self, text="Start the Tool", bootstyle="success", width=20,
                      command=lambda: controller.show_frame("LandingPage")).pack(pady=30)
            return

        # Load original image once
        try:
            self.original_image = Image.open(img_path).convert("RGBA")
        except Exception as e:
            tb.Label(self, text=f"Could not open image: {e}", font=("Helvetica", 14, "bold")).pack(pady=20)
            tb.Button(self, text="Start the Tool", bootstyle="success", width=20,
                      command=lambda: controller.show_frame("LandingPage")).pack(pady=30)
            return

        # Label to host the image background
        self.bg_label = tk.Label(self)
        self.bg_label.place(x=0, y=0, relwidth=1, relheight=1)

        # Start button overlays on top of the image
        self.start_btn = tb.Button(self, text="Start the Tool", bootstyle="success", width=30,
                                   command=lambda: controller.show_frame("LandingPage"))
        self.start_btn.place(relx=0.5, rely=0.85, anchor="center")

        # Keep reference to current PhotoImage to avoid GC
        self._current_photo = None

        # Bind configure to resize the image to EXACTLY fill the frame (stretch)
        self.bind("<Configure>", self._on_configure)

        # Ensure an initial draw shortly after creation (fixes some platforms)
        self.after(50, lambda: self._on_configure(tk.Event(width=self.winfo_width(), height=self.winfo_height())))

    def _on_configure(self, event):
        # Using event.width/event.height when available; otherwise use widget size
        w = getattr(event, "width", None) or self.winfo_width() or 1
        h = getattr(event, "height", None) or self.winfo_height() or 1
        w = max(1, int(w)); h = max(1, int(h))
        # Stretch image to fill whole area (no aspect preservation)
        try:
            resized = self.original_image.resize((w, h), RESAMPLE_LANCZOS)
        except Exception:
            resized = self.original_image.resize((w, h))
        self._current_photo = ImageTk.PhotoImage(resized)
        self.bg_label.config(image=self._current_photo)

# ---------- Landing (main) page ----------
class LandingPage(tb.Frame):
    def __init__(self, parent, controller: App):
        super().__init__(parent)
        self.controller = controller
        TOOL_NAME = "Advanced Brute Forcer"
        TOOL_SUB = "Authorized penetration testing only — use responsibly"
        LOGO = "🔒"

        # Header: logo + title + subtitle
        header = tb.Frame(self)
        header.pack(fill="x", pady=(12,8), padx=12)
        tb.Label(header, text=LOGO, font=("Helvetica", 44)).pack(side="left", padx=(0,12))
        title_block = tb.Frame(header)
        title_block.pack(side="left")
        tb.Label(title_block, text=TOOL_NAME, font=("Helvetica", 22, "bold")).pack(anchor="w")
        tb.Label(title_block, text=TOOL_SUB, font=("Helvetica", 10, "italic")).pack(anchor="w", pady=(2,0))

        # Short summary card
        summary_card = tb.LabelFrame(self, text="Summary", padding=12)
        summary_card.pack(fill="x", padx=12, pady=(6, 12))
        summary = (
            "This tool helps authorized penetration testers discover and test web authentication "
            "forms by crawling a target site and attempting credentials. The attack workflow is:\n\n"
            "1) Crawl the target to find potential auth pages (login / signup / signin).\n"
            "2) Extract login form fields and hidden tokens.\n"
            "3) Attempt credentials (single-username or username-list with a password list),\n"
            "   checking for success via cookies, content changes, or protected-page access.\n\n"
            "Only use against systems you have explicit written permission to test."
        )
        tb.Label(summary_card, text=summary, justify="left", wraplength=920).pack(anchor="w")

        # Quick stats row (compact)
        stats_row = tb.Frame(self)
        stats_row.pack(fill="x", padx=12, pady=(6,12))
        self.lbl_last_target = tb.Label(stats_row, text=f"Last target: {controller.last_target}", bootstyle="secondary")
        self.lbl_last_target.pack(side="left", padx=(0,12))
        self.lbl_saved_creds = tb.Label(stats_row, text=f"Saved credentials: {controller.credential_count}", bootstyle="secondary")
        self.lbl_saved_creds.pack(side="left", padx=(0,12))

        # Buttons area: Project Info, Start Attack Interface, Exit
        buttons_frame = tb.Frame(self)
        buttons_frame.pack(pady=(8, 18))
        tb.Button(buttons_frame, text="Project Info", bootstyle="info", width=18, command=self.show_project_info).pack(side="left", padx=10)
        tb.Button(buttons_frame, text="Start Attack Interface", bootstyle="success", width=22,
                  command=self.start_attack_interface).pack(side="left", padx=10)
        tb.Button(buttons_frame, text="Exit", bootstyle="danger", width=12, command=controller.destroy).pack(side="left", padx=10)

        # Minor footer note
        tb.Label(self, text="Tip: Click Project Info to learn how the tool works (flow, components, safety).", font=("Helvetica", 9, "italic")).pack(pady=(0,6))

    def show_project_info(self):
        """Open a modal with detailed project information and usage instructions."""
        try:
            dlg = tk.Toplevel(self)
            dlg.title("Project Info — Advanced Brute Forcer")
            dlg.transient(self)
            dlg.grab_set()
            dlg.geometry("760x560")
            frm = tb.Frame(dlg, padding=12)
            frm.pack(fill="both", expand=True)

            tb.Label(frm, text="Project Info & How It Works", font=("Helvetica", 14, "bold")).pack(anchor="w", pady=(0,8))

            details = (
                "Overview\n"
                "--------\n"
                "This application is a tool for authorized security testers to discover authentication "
                "endpoints and perform controlled credential testing. It is **NOT** intended for any "
                "unauthorized activity.\n\n"

                "Workflow\n"
                "--------\n"
                "1. Crawl: The crawler starts at the provided base URL and follows same-host links to "
                "discover pages. It looks for pages and form elements that appear login-like (password "
                "inputs and username/email fields or auth-related keywords in links).\n\n"
                "2. Form Extraction: For each candidate page, the tool parses <form> tags and extracts "
                "input names (username, password, hidden tokens). It constructs POST payloads carefully, "
                "preserving hidden anti-CSRF tokens when present.\n\n"
                "3. Brute-force Attempts: The tool supports\n"
                "   - single username + password list (per-password checking)\n"
                "   - username list × password list combos (legacy mode)\n"
                "   Attempts happen in background threads; delays can be configured to avoid rate-limits.\n\n"
                "4. Success Heuristics: To avoid false positives, the tool requires stronger indicators for success:\n"
                "   - Set-Cookie header / session cookie presence OR\n"
                "   - Content change combined with presence of 'logout', 'dashboard', or username in returned page OR\n"
                "   - Optional: access a protected URL after login to confirm.\n\n"
                "Safety & Ethics\n"
                "--------------\n"
                "- Only use this tool on systems you are explicitly permitted to test.\n"
                "- Keep wordlists, credentials, and logs secure.\n"
                "- Respect rate limits and legal constraints; do not use on production systems without agreement.\n\n"
                "Notes for Developers\n"
                "--------------------\n"
                "- Backend functions are in backend_bruteforce.py: crawl_for_login, extract_form_details, brute_force.\n"
                "- UI runs long work in background threads and updates logs via thread-safe calls.\n"
                "- You can customize heuristics in the backend to be stricter or laxer depending on the target.\n"
            )

            # Use a scrolled text widget so the info is readable and selectable
            text = scrolledtext.ScrolledText(frm, wrap="word", height=26)
            text.insert("1.0", details)
            text.configure(state="disabled")
            text.pack(fill="both", expand=True, pady=(8, 8))

            tb.Button(frm, text="Close", bootstyle="secondary", command=lambda: (dlg.grab_release(), dlg.destroy())).pack(pady=(6,0))
            dlg.wait_window()
        except Exception as e:
            messagebox.showinfo("Project Info", f"Could not open info dialog: {e}")

    def start_attack_interface(self):
        # Update last target on controller and switch immediately
        self.controller.last_target = "none"
        self.lbl_last_target.config(text=f"Last target: {self.controller.last_target}")
        # raise attack page right away
        self.controller.show_frame("BruteForcePage")
        # small background warmup (non-blocking)
        def warmup():
            time.sleep(0.05)
            bf = self.controller.frames["BruteForcePage"]
            bf.append_log("UI warmed up. Ready.")
        threading.Thread(target=warmup, daemon=True).start()

# ---------- Brute Force page (attack UI) ----------
class BruteForcePage(tb.Frame):
    def __init__(self, parent, controller: App):
        super().__init__(parent)
        self.controller = controller

        header = tb.Label(self, text="Advanced Brute Forcer — Attack Interface", font=("Helvetica", 18, "bold"))
        header.pack(pady=(8,4))

        top = tb.Frame(self, padding=8)
        top.pack(fill="x")

        # Target URL
        tb.Label(top, text="Target base URL:").grid(row=0, column=0, sticky="w")
        self.url_entry = tb.Entry(top, width=70)
        self.url_entry.insert(0, "http://testphp.vulnweb.com")
        self.url_entry.grid(row=0, column=1, padx=6, sticky="w")

        # Usernames mode
        tb.Label(top, text="Usernames:").grid(row=1, column=0, sticky="w", pady=(6,0))
        self.uname_mode_var = tk.StringVar(value="single")
        umode_frame = tb.Frame(top); umode_frame.grid(row=1, column=1, sticky="w")
        tb.Radiobutton(umode_frame, text="Single", variable=self.uname_mode_var, value="single").pack(side="left", padx=(0,6))
        tb.Radiobutton(umode_frame, text="File", variable=self.uname_mode_var, value="file").pack(side="left")

        tb.Label(top, text="Single username (or choose file):").grid(row=2, column=0, sticky="w", pady=(6,0))
        self.username_entry = tb.Entry(top, width=40); self.username_entry.insert(0, "test")
        self.username_entry.grid(row=2, column=1, sticky="w", padx=6)

        self.uname_file_frame = tb.Frame(top)
        tb.Label(self.uname_file_frame, text="Username file:").grid(row=0, column=0, sticky="w")
        self.username_file_entry = tb.Entry(self.uname_file_frame, width=60)
        self.username_file_entry.grid(row=0, column=1, sticky="w", padx=6)
        tb.Button(self.uname_file_frame, text="Browse", bootstyle="secondary",
                  command=lambda: pick_file_to_entry(self.username_file_entry)).grid(row=0, column=2, padx=6)

        # Passwords mode
        tb.Label(top, text="Passwords:").grid(row=3, column=0, sticky="w", pady=(8,0))
        self.pwd_mode_var = tk.StringVar(value="paste")
        pmode_frame = tb.Frame(top); pmode_frame.grid(row=3, column=1, sticky="w")
        tb.Radiobutton(pmode_frame, text="Paste", variable=self.pwd_mode_var, value="paste").pack(side="left", padx=(0,6))
        tb.Radiobutton(pmode_frame, text="File", variable=self.pwd_mode_var, value="file").pack(side="left")

        # Paste frame
        self.paste_frame = tb.Frame(top)
        self.paste_frame.grid(row=4, column=0, columnspan=3, sticky="we", pady=(6,0))
        tb.Label(self.paste_frame, text="Paste passwords (one per line):").pack(anchor="w")
        self.wordlist_text = scrolledtext.ScrolledText(self.paste_frame, width=80, height=6)
        self.wordlist_text.pack(fill="x", pady=(4,0))

        # File frame
        self.file_frame = tb.Frame(top)
        tb.Label(self.file_frame, text="Password file:").grid(row=0, column=0, sticky="w")
        self.wordlist_file_entry = tb.Entry(self.file_frame, width=60)
        self.wordlist_file_entry.grid(row=0, column=1, sticky="w", padx=6)
        tb.Button(self.file_frame, text="Browse", bootstyle="secondary", command=lambda: pick_file_to_entry(self.wordlist_file_entry)).grid(row=0, column=2, padx=6)

        # Protected, verbose, delay
        tb.Label(top, text="Protected page URL (optional):").grid(row=5, column=0, sticky="w", pady=(8,0))
        self.protected_entry = tb.Entry(top, width=60); self.protected_entry.grid(row=5, column=1, padx=6, sticky="w")
        self.verbose_var = tk.IntVar(value=0)
        tb.Checkbutton(top, text="Verbose crawl output", variable=self.verbose_var).grid(row=5, column=2, padx=6)

        tb.Label(top, text="Delay (s):").grid(row=6, column=0, sticky="w", pady=(8,0))
        self.delay_entry = tb.Entry(top, width=12); self.delay_entry.insert(0, "1.0")
        self.delay_entry.grid(row=6, column=1, sticky="w", padx=(0,6))
        tb.Label(top, text="Max attempts (blank=unlimited):").grid(row=6, column=1, sticky="e")
        self.max_attempts_entry = tb.Entry(top, width=12); self.max_attempts_entry.grid(row=6, column=2, sticky="w")

        # Buttons
        btn_frame = tb.Frame(top); btn_frame.grid(row=0, column=3, rowspan=8, padx=(12,0), sticky="n")
        self.btn_crawl = tb.Button(btn_frame, text="🔎 Crawl", bootstyle="primary", command=self.on_crawl)
        self.btn_crawl.pack(padx=4, pady=(6,6), fill="x")
        self.start_btn = tb.Button(btn_frame, text="Start Attack", bootstyle="danger", command=self.on_start_attack)
        self.start_btn.pack(padx=4, pady=(0,6), fill="x")
        self.stop_btn = tb.Button(btn_frame, text="Stop", bootstyle="warning", command=self.on_stop)
        self.stop_btn.pack(padx=4, pady=(0,6), fill="x")
        tb.Button(btn_frame, text="⬅ Back to Dashboard", bootstyle="info", command=lambda: controller.show_frame("LandingPage")).pack(padx=4, pady=(10,0), fill="x")

        # Log area
        tb.Separator(self, orient="horizontal").pack(fill="x", pady=(8,0))
        tb.Label(self, text="Output Log:").pack(anchor="w", padx=12, pady=(6,0))
        self.logs = scrolledtext.ScrolledText(self, height=18, wrap="word", state="disabled")
        self.logs.pack(fill="both", expand=True, padx=12, pady=(6,12))

        # Traces for UI toggles
        self.pwd_mode_var.trace_add("write", lambda *a: self.refresh_password_input_view())
        self.uname_mode_var.trace_add("write", lambda *a: self.refresh_username_input_view())
        self.refresh_password_input_view()
        self.refresh_username_input_view()

        # state variables
        self.LAST_CANDIDATES = []
        self.stop_all_event = threading.Event()

    # ---------- utilities ----------
    def append_log(self, msg):
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{ts}] {msg}"
        # add to controller global log for dashboard stats if needed
        self.controller.append_global_log(line)
        # append to logs widget thread-safely
        def _insert():
            try:
                self.logs.configure(state="normal")
                self.logs.insert("end", line + "\n")
                self.logs.see("end")
                self.logs.configure(state="disabled")
            except Exception:
                print(line)
        if threading.current_thread() is threading.main_thread():
            _insert()
        else:
            self.after(0, _insert)

    def set_widget_state(self, widget, state):
        def _set():
            try:
                widget.config(state=state)
            except Exception:
                pass
        if threading.current_thread() is threading.main_thread():
            _set()
        else:
            self.after(0, _set)

    def refresh_password_input_view(self):
        if self.pwd_mode_var.get() == "file":
            self.paste_frame.grid_remove()
            self.file_frame.grid(row=4, column=0, columnspan=3, sticky="we", pady=(6,0))
        else:
            self.file_frame.grid_remove()
            self.paste_frame.grid(row=4, column=0, columnspan=3, sticky="we", pady=(6,0))

    def refresh_username_input_view(self):
        if self.uname_mode_var.get() == "file":
            self.username_entry.grid_remove()
            self.uname_file_frame.grid(row=2, column=0, columnspan=3, sticky="we", pady=(6,0))
        else:
            self.uname_file_frame.grid_remove()
            self.username_entry.grid(row=2, column=1, padx=6, sticky="w", pady=(6,0))

    def load_wordlist_from_inputs(self):
        mode = self.pwd_mode_var.get()
        passwords = []
        if mode == "file":
            path = self.wordlist_file_entry.get().strip()
            if not path:
                self.append_log("[-] No wordlist file selected."); return []
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    passwords = [l.strip() for l in f if l.strip()]
            except Exception as e:
                self.append_log(f"[File] Error reading wordlist: {e}"); return []
        else:
            pasted = self.wordlist_text.get("1.0", "end").strip()
            passwords = [l.strip() for l in pasted.splitlines() if l.strip()]
        seen = set(); out = []
        for p in passwords:
            if p not in seen:
                seen.add(p); out.append(p)
        return out

    def load_usernames_from_inputs(self):
        mode = self.uname_mode_var.get()
        users = []
        if mode == "file":
            path = self.username_file_entry.get().strip()
            if not path:
                self.append_log("[-] No username file selected."); return []
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    users = [l.strip() for l in f if l.strip()]
            except Exception as e:
                self.append_log(f"[File] Error reading username file: {e}"); return []
        else:
            u = self.username_entry.get().strip()
            if u: users=[u]
            else: self.append_log("[-] No username provided."); return []
        seen=set(); out=[]
        for u in users:
            if u not in seen:
                seen.add(u); out.append(u)
        return out

    # ---------- threaded crawl / attack ----------
    def worker_crawl(self, url, verbose=False):
        try:
            self.append_log(f"[*] Crawling {url} for auth pages...")
            candidates = crawl_for_login(url, max_depth=3, max_pages=500, logger=self.append_log if verbose else print, verbose=bool(verbose))
            if candidates:
                self.append_log(f"[+] Found {len(candidates)} candidate page(s).")
                for c in candidates: self.append_log(f"   - {c}")
                self.after(0, lambda: setattr(self, "LAST_CANDIDATES", candidates))
            else:
                self.append_log("[-] No candidate auth pages found.")
                self.after(0, lambda: setattr(self, "LAST_CANDIDATES", []))
        except Exception as e:
            self.append_log(f"[!] Crawl error: {e}")
        finally:
            self.set_widget_state(self.btn_crawl, "normal")

    def on_crawl(self):
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("Missing URL", "Enter a base URL"); return
        host = urlparse(url).hostname
        if not host:
            messagebox.showwarning("Invalid URL", "Could not parse hostname"); return
        if not messagebox.askyesno("Confirm", f"Do you have permission to scan {host}?"): return
        self.set_widget_state(self.btn_crawl, "disabled")
        threading.Thread(target=self.worker_crawl, args=(url, bool(self.verbose_var.get())), daemon=True).start()

    def worker_attack(self, candidates, usernames, passwords, delay, max_attempts, protected_url=None):
        try:
            self.append_log(f"[+] Starting attacks: {len(usernames)} username(s) × {len(passwords)} password(s) on {len(candidates)} page(s).")
            self.stop_all_event.clear()
            confirmed_re = re.compile(r"CONFIRMED(?:\s*\([^)]+\))?\s*SUCCESS:?\s*(?P<user>[^:\s]+):(?P<pw>\S+)", re.IGNORECASE)
            any_cred_re = re.compile(r"(?P<user>[^:\s]+):(?P<pw>[^:\s]+)")
            for username in usernames:
                if self.stop_all_event.is_set():
                    self.append_log("[*] Stopped (user requested or found credentials)."); break
                self.append_log(f"[*] Testing username: {username}")
                username_found = False
                for page in candidates:
                    if self.stop_all_event.is_set() or username_found: break
                    self.append_log(f"[+] Checking forms on {page} ...")
                    forms = extract_form_details(page)
                    if not forms:
                        self.append_log(f"[-] No usable form at {page}"); continue
                    for f in forms:
                        if self.stop_all_event.is_set() or username_found: break
                        action = f["action"]; uf = f["user_field"]; pf = f["pass_field"]
                        hidden = f.get("hidden", {}) if isinstance(f, dict) else {}
                        self.append_log(f"[+] Trying form -> action: {action} user_field:{uf} pass_field:{pf} hidden:{list(hidden.keys())}")
                        res = brute_force(action, username, passwords, uf, pf, hidden_fields=hidden, delay=delay, max_attempts=max_attempts, logger=self.append_log, stop_on_first_confirmed=True, protected_url=(protected_url or None))
                        if not res: continue
                        for line in res:
                            m = confirmed_re.search(line)
                            if m: found_user = m.group("user"); found_pass = m.group("pw")
                            else:
                                m2 = any_cred_re.search(line)
                                if m2: found_user = m2.group("user"); found_pass = m2.group("pw")
                                else: found_user, found_pass = username, "<unknown>"
                            if "CONFIRMED" in line.upper():
                                self.append_log(f"[+] CONFIRMED success detected for '{found_user}' with password '{found_pass}' on {action}")
                                self.after(0, lambda fu=found_user, fp=found_pass, a=action: self.show_credential_dialog(fu, fp, a))
                                self.stop_all_event.set()
                                username_found = True
                                break
                        if username_found: break
                if not username_found:
                    self.append_log(f"[-] No confirmed success for username '{username}'.")
            if self.stop_all_event.is_set(): self.append_log("[*] Attack stopped due to confirmed credentials or manual stop.")
            else: self.append_log("[-] Finished attacking all usernames.")
        except Exception as e:
            self.append_log(f"[!] Attack error: {e}")
        finally:
            self.set_widget_state(self.start_btn, "normal")

    def on_start_attack(self):
        candidates = self.LAST_CANDIDATES.copy() if isinstance(self.LAST_CANDIDATES, list) else []
        if not candidates:
            self.append_log("[-] No candidates. Run Crawl first."); return
        usernames = self.load_usernames_from_inputs()
        if not usernames:
            return
        passwords = self.load_wordlist_from_inputs()
        if not passwords:
            return
        try: delay = float(self.delay_entry.get().strip() or "1.0")
        except: delay = 1.0
        try: max_attempts = int(self.max_attempts_entry.get().strip()) if self.max_attempts_entry.get().strip() else None
        except: max_attempts = None
        protected = self.protected_entry.get().strip() or None
        if not messagebox.askyesno("Confirm", f"Confirm permission to run test against {self.url_entry.get().strip()}?"): return
        self.stop_all_event.clear()
        self.set_widget_state(self.start_btn, "disabled")
        threading.Thread(target=self.worker_attack, args=(candidates, usernames, passwords, delay, max_attempts, protected), daemon=True).start()

    def on_stop(self):
        self.stop_all_event.set()
        self.append_log("[*] Stop requested by user. Waiting for current attempt to finish...")
        self.set_widget_state(self.start_btn, "normal")

    def show_credential_dialog(self, username, password, url):
        try:
            dlg = tk.Toplevel(self)
            dlg.title("Credentials Found")
            dlg.transient(self)
            dlg.grab_set()
            dlg.geometry("520x260")

            frm = tb.Frame(dlg, padding=12); frm.pack(fill="both", expand=True)
            tb.Label(frm, text="Confirmed credentials found!", font=("Helvetica", 14, "bold")).pack(anchor="w", pady=(0,8))

            tb.Label(frm, text="Username:").pack(anchor="w")
            e_user = tb.Entry(frm, width=64); e_user.pack(anchor="w", pady=(0,4)); e_user.insert(0, username)
            tb.Label(frm, text="Password:").pack(anchor="w")
            e_pass = tb.Entry(frm, width=64); e_pass.pack(anchor="w", pady=(0,4)); e_pass.insert(0, password)
            tb.Label(frm, text="URL:").pack(anchor="w")
            e_url = tb.Entry(frm, width=64); e_url.pack(anchor="w", pady=(0,8)); e_url.insert(0, url)

            btns = tb.Frame(frm); btns.pack(fill="x", pady=(6,0))
            def do_copy():
                try:
                    combined = f"{username}:{password}"
                    self.clipboard_clear(); self.clipboard_append(combined)
                    self.append_log(f"[*] Credentials copied to clipboard: {combined}")
                    messagebox.showinfo("Copied", "Credentials copied to clipboard.")
                except Exception as e:
                    self.append_log(f"[!] Copy failed: {e}"); messagebox.showerror("Error", f"Could not copy: {e}")

            def do_save():
                try:
                    path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files", ".txt"), ("All files", ".*")])
                    if not path: return
                    with open(path, "a", encoding="utf-8", errors="ignore") as f:
                        f.write(f"URL: {url}\nUsername: {username}\nPassword: {password}\n\n")
                    self.append_log(f"[*] Credentials saved to {path}")
                    # increment controller saved count
                    self.controller.credential_count += 1
                    self.controller.frames["LandingPage"].lbl_saved_creds.config(text=f"Saved credentials: {self.controller.credential_count}")
                    messagebox.showinfo("Saved", f"Credentials appended to:\n{path}")
                except Exception as e:
                    self.append_log(f"[!] Save failed: {e}"); messagebox.showerror("Error", f"Could not save: {e}")

            tb.Button(btns, text="Copy", bootstyle="info", command=do_copy).pack(side="left", padx=6)
            tb.Button(btns, text="Save", bootstyle="secondary", command=do_save).pack(side="left", padx=6)
            tb.Button(btns, text="Close", bootstyle="danger", command=lambda: (dlg.grab_release(), dlg.destroy())).pack(side="right", padx=6)

            dlg.wait_window()
        except Exception:
            messagebox.showinfo("Credentials Found", f"Username: {username}\nPassword: {password}\nURL: {url}")

# ---------- small helper ----------
def pick_file_to_entry(entry):
    path = filedialog.askopenfilename(filetypes=[("Text files", ".txt"), ("All files", ".*")])
    if path:
        entry.delete(0, "end")
        entry.insert(0, path)

# ---------- main ----------
if __name__ == "__main__":
    app = App()
    app.mainloop()# backend_bruteforce.py
