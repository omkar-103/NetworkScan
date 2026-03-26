import socket
import threading
import time
import queue
import sys
import math
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

# ---------------------------
# Service Map
# ---------------------------
COMMON_PORTS = {
    21: 'FTP', 22: 'SSH', 23: 'Telnet', 25: 'SMTP', 53: 'DNS',
    80: 'HTTP', 110: 'POP3', 143: 'IMAP', 443: 'HTTPS',
    3306: 'MySQL', 3389: 'RDP', 5900: 'VNC', 8080: 'HTTP-Alt'
}

# ---------------------------
# Colors / Theme
# ---------------------------
BG           = "#0A0E1A"
BG2          = "#0D1220"
PANEL        = "#111827"
BORDER       = "#1E2D45"
ACCENT       = "#00D4FF"
ACCENT2      = "#00FF88"
ACCENT3      = "#FF3366"
TEXT         = "#C8D8E8"
TEXT_DIM     = "#4A6080"
TEXT_BRIGHT  = "#E8F4FF"
FONT_MONO    = ("Courier New", 10)
FONT_MONO_SM = ("Courier New", 9)
FONT_MONO_LG = ("Courier New", 12, "bold")
FONT_TITLE   = ("Courier New", 18, "bold")

# ---------------------------
# Scanner Worker (unchanged logic)
# ---------------------------
class PortScanner:
    def __init__(self, target, start_port, end_port, timeout=0.5, max_workers=500):
        self.target       = target
        self.start_port   = start_port
        self.end_port     = end_port
        self.timeout      = timeout
        self.max_workers  = max_workers
        self._stop_event  = threading.Event()
        self.total_ports  = max(0, end_port - start_port + 1)
        self.scanned_count = 0
        self.open_ports   = []
        self._lock        = threading.Lock()
        self.result_queue = queue.Queue()

    def stop(self):
        self._stop_event.set()

    def _scan_port(self, port):
        if self._stop_event.is_set():
            return
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(self.timeout)
            result = s.connect_ex((self.target, port))
            if result == 0:
                service = COMMON_PORTS.get(port, 'Unknown')
                with self._lock:
                    self.open_ports.append((port, service))
                self.result_queue.put(('open', port, service))
            s.close()
        except Exception as e:
            self.result_queue.put(('error', port, str(e)))
        finally:
            with self._lock:
                self.scanned_count += 1
            self.result_queue.put(('progress', self.scanned_count, self.total_ports))

    def resolve_target(self):
        return socket.gethostbyname(self.target)

    def run(self):
        sem     = threading.Semaphore(self.max_workers)
        threads = []
        for port in range(self.start_port, self.end_port + 1):
            if self._stop_event.is_set():
                break
            sem.acquire()
            t = threading.Thread(target=self._worker_wrapper, args=(sem, port), daemon=True)
            threads.append(t)
            t.start()
        for t in threads:
            t.join()
        self.result_queue.put(('done', None, None))

    def _worker_wrapper(self, sem, port):
        try:
            self._scan_port(port)
        finally:
            sem.release()

# ---------------------------
# Radar Canvas Widget
# ---------------------------
class RadarWidget(tk.Canvas):
    """Animated radar sweep that glows when open ports are found."""

    def __init__(self, master, size=160, **kw):
        super().__init__(master, width=size, height=size,
                         bg=BG, highlightthickness=0, **kw)
        self.size   = size
        self.cx     = size // 2
        self.cy     = size // 2
        self.radius = size // 2 - 10
        self.angle  = 0
        self.hits   = []          # list of (angle, decay) for blips
        self.scanning = False
        self._draw_static()
        self._animate()

    def _draw_static(self):
        cx, cy, r = self.cx, self.cy, self.radius
        # Rings
        for i in range(1, 5):
            rr = r * i // 4
            col = "#0E2030" if i < 4 else "#1A3050"
            self.create_oval(cx-rr, cy-rr, cx+rr, cy+rr,
                             outline=col, width=1, tags="static")
        # Cross-hairs
        self.create_line(cx-r, cy, cx+r, cy, fill="#0E2030", width=1, tags="static")
        self.create_line(cx, cy-r, cx, cy+r, fill="#0E2030", width=1, tags="static")
        # Outer ring
        self.create_oval(cx-r, cy-r, cx+r, cy+r,
                         outline=ACCENT, width=1, tags="static")

    def _animate(self):
        self.delete("dynamic")
        cx, cy, r = self.cx, self.cy, self.radius

        if self.scanning:
            # Sweep trail (fading arc sectors behind sweep line)
            trail_steps = 30
            for i in range(trail_steps):
                trail_angle = self.angle - i * 2
                alpha_ratio = 1 - (i / trail_steps)
                green_val   = int(0xD4 * alpha_ratio * 0.6)
                blue_val    = int(0xFF * alpha_ratio * 0.3)
                col = f"#00{green_val:02X}{blue_val:02X}"
                rad = math.radians(trail_angle)
                x2  = cx + r * math.cos(rad)
                y2  = cy - r * math.sin(rad)
                self.create_line(cx, cy, x2, y2,
                                 fill=col, width=1, tags="dynamic")

            # Sweep line
            rad = math.radians(self.angle)
            x2  = cx + r * math.cos(rad)
            y2  = cy - r * math.sin(rad)
            self.create_line(cx, cy, x2, y2,
                             fill=ACCENT2, width=2, tags="dynamic")

            # Advance
            self.angle = (self.angle - 3) % 360

        # Blips
        alive = []
        for (ba, decay) in self.hits:
            if decay > 0:
                brad = math.radians(ba)
                dist = r * 0.55
                bx   = cx + dist * math.cos(brad)
                by   = cy - dist * math.sin(brad)
                sz   = max(2, int(5 * decay))
                col  = ACCENT2 if decay > 0.5 else "#005530"
                self.create_oval(bx-sz, by-sz, bx+sz, by+sz,
                                 fill=col, outline="", tags="dynamic")
                alive.append((ba, decay - 0.01))
        self.hits = alive

        self.after(40, self._animate)

    def start(self):
        self.scanning = True

    def stop(self):
        self.scanning = False

    def register_hit(self):
        self.hits.append((self.angle, 1.0))

# ---------------------------
# Styled Entry helper
# ---------------------------
def make_entry(parent, width=28, default=""):
    e = tk.Entry(parent, width=width,
                 bg="#0D1828", fg=ACCENT, insertbackground=ACCENT,
                 relief="flat", font=FONT_MONO,
                 highlightthickness=1, highlightbackground=BORDER,
                 highlightcolor=ACCENT)
    if default:
        e.insert(0, default)
    return e

def make_label(parent, text, color=TEXT_DIM, font=None):
    return tk.Label(parent, text=text, bg=BG, fg=color,
                    font=font or FONT_MONO_SM)

# ---------------------------
# Main GUI
# ---------------------------
class ScannerGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("PORTSCAN//ZERO")
        self.geometry("860x640")
        self.minsize(800, 580)
        self.configure(bg=BG)
        self.resizable(True, True)

        self.scanner_thread = None
        self.scanner        = None
        self.start_time     = None
        self.poll_after_ms  = 40
        self._blink_state   = True

        self._build_ui()
        self._blink_cursor()

    # ──────────────────────────────────────────────
    # UI Construction
    # ──────────────────────────────────────────────
    def _build_ui(self):
        # ── Title bar ──────────────────────────────
        title_row = tk.Frame(self, bg=BG)
        title_row.pack(fill="x", padx=16, pady=(14, 0))

        tk.Label(title_row, text="◈ PORTSCAN//ZERO",
                 bg=BG, fg=ACCENT, font=FONT_TITLE).pack(side="left")

        self.lbl_clock = tk.Label(title_row, text="", bg=BG, fg=TEXT_DIM, font=FONT_MONO_SM)
        self.lbl_clock.pack(side="right", padx=4)
        self._tick_clock()

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=16, pady=8)

        # ── Main body ──────────────────────────────
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=16)

        # Left column
        left_col = tk.Frame(body, bg=BG)
        left_col.pack(side="left", fill="y", padx=(0, 14))

        # ── Radar widget ───────────────────────────
        radar_frame = tk.Frame(left_col, bg=PANEL,
                               highlightbackground=BORDER, highlightthickness=1)
        radar_frame.pack(pady=(0, 10))

        tk.Label(radar_frame, text=" RADAR ", bg=PANEL, fg=TEXT_DIM,
                 font=FONT_MONO_SM).pack(pady=(6, 0))
        self.radar = RadarWidget(radar_frame, size=160)
        self.radar.pack(padx=10, pady=(2, 10))

        # ── Stats panel ────────────────────────────
        stats_frame = tk.Frame(left_col, bg=PANEL,
                               highlightbackground=BORDER, highlightthickness=1)
        stats_frame.pack(fill="x", pady=(0, 10))

        tk.Label(stats_frame, text=" STATISTICS ", bg=PANEL, fg=TEXT_DIM,
                 font=FONT_MONO_SM).pack(anchor="w", padx=8, pady=(6, 2))
        tk.Frame(stats_frame, bg=BORDER, height=1).pack(fill="x", padx=8)

        self.stat_vars = {}
        for key, label in [("scanned", "SCANNED"), ("open", "OPEN"),
                            ("elapsed", "ELAPSED"), ("speed", "PORTS/S")]:
            row = tk.Frame(stats_frame, bg=PANEL)
            row.pack(fill="x", padx=8, pady=2)
            tk.Label(row, text=label, bg=PANEL, fg=TEXT_DIM,
                     font=FONT_MONO_SM, width=9, anchor="w").pack(side="left")
            v = tk.StringVar(value="—")
            self.stat_vars[key] = v
            tk.Label(row, textvariable=v, bg=PANEL, fg=ACCENT,
                     font=FONT_MONO_SM).pack(side="right", padx=4)

        tk.Frame(stats_frame, bg=BG, height=6).pack()

        # ── Input panel ────────────────────────────
        inp_frame = tk.Frame(left_col, bg=PANEL,
                             highlightbackground=BORDER, highlightthickness=1)
        inp_frame.pack(fill="x")

        tk.Label(inp_frame, text=" TARGET CONFIG ", bg=PANEL, fg=TEXT_DIM,
                 font=FONT_MONO_SM).pack(anchor="w", padx=8, pady=(6, 2))
        tk.Frame(inp_frame, bg=BORDER, height=1).pack(fill="x", padx=8)

        tf = tk.Frame(inp_frame, bg=PANEL)
        tf.pack(padx=8, pady=6, fill="x")
        make_label(tf, "HOST").pack(anchor="w")
        self.ent_target = make_entry(tf, width=22)
        self.ent_target.pack(fill="x", pady=(2, 6))

        pr = tk.Frame(tf, bg=PANEL)
        pr.pack(fill="x")
        pf = tk.Frame(pr, bg=PANEL)
        pf.pack(side="left", padx=(0, 6))
        make_label(pf, "START").pack(anchor="w")
        self.ent_start = make_entry(pf, width=8, default="1")
        self.ent_start.pack()

        pe = tk.Frame(pr, bg=PANEL)
        pe.pack(side="left")
        make_label(pe, "END").pack(anchor="w")
        self.ent_end = make_entry(pe, width=8, default="1024")
        self.ent_end.pack()

        tk.Frame(inp_frame, bg=BG, height=4).pack()

        # Buttons
        btn_row = tk.Frame(inp_frame, bg=PANEL)
        btn_row.pack(padx=8, pady=(0, 8), fill="x")

        self.btn_start = self._make_btn(btn_row, "▶  SCAN", self.start_scan, ACCENT2, "#003322")
        self.btn_start.pack(side="left", padx=(0, 6))

        self.btn_stop = self._make_btn(btn_row, "■  STOP", self.stop_scan, ACCENT3, "#2A0010")
        self.btn_stop.pack(side="left")
        self.btn_stop.configure(state="disabled")

        # Right column
        right_col = tk.Frame(body, bg=BG)
        right_col.pack(side="left", fill="both", expand=True)

        # ── Terminal output ─────────────────────────
        term_header = tk.Frame(right_col, bg=PANEL,
                               highlightbackground=BORDER, highlightthickness=1)
        term_header.pack(fill="x", pady=(0, 1))

        hrow = tk.Frame(term_header, bg=PANEL)
        hrow.pack(fill="x", padx=10, pady=6)
        tk.Label(hrow, text="● TERMINAL OUTPUT", bg=PANEL, fg=ACCENT,
                 font=FONT_MONO_SM).pack(side="left")
        self.lbl_status = tk.Label(hrow, text="IDLE", bg=PANEL, fg=TEXT_DIM,
                                   font=FONT_MONO_SM)
        self.lbl_status.pack(side="right")

        term_body = tk.Frame(right_col, bg=PANEL,
                             highlightbackground=BORDER, highlightthickness=1)
        term_body.pack(fill="both", expand=True)

        self.txt_results = tk.Text(
            term_body, bg="#060C14", fg=TEXT,
            font=FONT_MONO_SM, wrap="none", relief="flat",
            insertbackground=ACCENT, padx=10, pady=8,
            selectbackground=ACCENT, selectforeground=BG,
            cursor="xterm"
        )
        self.txt_results.pack(fill="both", expand=True, side="left")
        ys = tk.Scrollbar(term_body, orient="vertical",
                          command=self.txt_results.yview, bg=PANEL,
                          troughcolor=BG, activebackground=ACCENT)
        ys.pack(side="right", fill="y")
        self.txt_results.configure(yscrollcommand=ys.set)

        # Colour tags
        self.txt_results.tag_configure("accent",  foreground=ACCENT)
        self.txt_results.tag_configure("green",   foreground=ACCENT2)
        self.txt_results.tag_configure("red",     foreground=ACCENT3)
        self.txt_results.tag_configure("dim",     foreground=TEXT_DIM)
        self.txt_results.tag_configure("bright",  foreground=TEXT_BRIGHT)
        self.txt_results.tag_configure("header",  foreground=ACCENT,  font=FONT_MONO_LG)

        # Progress bar (custom drawn)
        self.progress_canvas = tk.Canvas(right_col, height=6, bg=BG,
                                         highlightthickness=0)
        self.progress_canvas.pack(fill="x", pady=(2, 0))
        self._progress_pct = 0.0

        # Bottom action row
        bot = tk.Frame(right_col, bg=BG)
        bot.pack(fill="x", pady=(6, 0))
        self.btn_clear = self._make_btn(bot, "CLR", self.clear_results, TEXT_DIM, BG2)
        self.btn_clear.pack(side="left")
        self.btn_save  = self._make_btn(bot, "EXPORT .TXT", self.save_results, ACCENT, "#001830")
        self.btn_save.pack(side="right")
        self.btn_save.configure(state="disabled")

        # Boot message
        self._boot_sequence()

    def _make_btn(self, parent, text, cmd, fg, bg):
        b = tk.Button(parent, text=text, command=cmd,
                      bg=bg, fg=fg, activebackground=fg,
                      activeforeground=BG, relief="flat",
                      font=FONT_MONO_SM, padx=10, pady=4,
                      cursor="hand2", bd=0,
                      highlightthickness=1, highlightbackground=BORDER,
                      highlightcolor=fg)
        return b

    # ──────────────────────────────────────────────
    # Animations / Ticks
    # ──────────────────────────────────────────────
    def _tick_clock(self):
        self.lbl_clock.configure(
            text=time.strftime("SYS // %H:%M:%S"))
        self.after(1000, self._tick_clock)

    def _blink_cursor(self):
        # Pulse the title accent colour
        self._blink_state = not self._blink_state
        self.after(600, self._blink_cursor)

    def _draw_progress(self, pct):
        self.progress_canvas.delete("all")
        w = self.progress_canvas.winfo_width()
        if w < 2:
            return
        # Background
        self.progress_canvas.create_rectangle(0, 0, w, 6, fill=PANEL, outline="")
        # Fill
        fill_w = int(w * pct)
        if fill_w > 0:
            self.progress_canvas.create_rectangle(0, 0, fill_w, 6, fill=ACCENT2, outline="")
        # Glow edge
        if 2 < fill_w < w:
            self.progress_canvas.create_rectangle(fill_w-2, 0, fill_w+2, 6,
                                                   fill="white", outline="")

    def _boot_sequence(self):
        lines = [
            ("PORTSCAN//ZERO  v2.0.0\n",     "header"),
            ("───────────────────────────────────────\n", "dim"),
            ("SYSTEM READY\n",               "green"),
            ("Enter target host and port range.\n", "dim"),
            ("Press ▶ SCAN to begin.\n\n",   "dim"),
        ]
        def write_next(idx=0):
            if idx < len(lines):
                text, tag = lines[idx]
                self.append_text(text, tag)
                self.after(90, lambda: write_next(idx+1))
        write_next()

    # ──────────────────────────────────────────────
    # Control Handlers
    # ──────────────────────────────────────────────
    def start_scan(self):
        if self.scanner_thread and self.scanner_thread.is_alive():
            messagebox.showinfo("Scanner", "A scan is already running.")
            return

        target = self.ent_target.get().strip()
        if not target:
            messagebox.showerror("Input Error", "Please enter a target IP or hostname.")
            return

        try:
            start_port = int(self.ent_start.get().strip())
            end_port   = int(self.ent_end.get().strip())
        except ValueError:
            messagebox.showerror("Input Error", "Ports must be integers.")
            return

        if not (0 <= start_port <= 65535 and 0 <= end_port <= 65535
                and start_port <= end_port):
            messagebox.showerror("Input Error",
                                 "Port range must be within 0–65535 and start ≤ end.")
            return

        self.scanner = PortScanner(target, start_port, end_port,
                                   timeout=0.5, max_workers=500)
        try:
            resolved_ip = self.scanner.resolve_target()
        except Exception as e:
            messagebox.showerror("Resolution Error",
                                 f"Failed to resolve '{target}'.\n{e}")
            self.scanner = None
            return

        self.append_text("───────────────────────────────────────\n", "dim")
        self.append_text(f"TARGET  : {target} ({resolved_ip})\n", "accent")
        self.append_text(f"RANGE   : {start_port}–{end_port}\n",  "accent")
        self.append_text(f"PORTS   : {end_port - start_port + 1}\n", "dim")
        self.append_text("STATUS  : ", "dim")
        self.append_text("SCANNING\n\n", "green")

        self.btn_start.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        self.btn_save.configure(state="disabled")
        self._progress_pct = 0.0
        self._draw_progress(0)

        for k in self.stat_vars:
            self.stat_vars[k].set("—")

        self.lbl_status.configure(text="SCANNING", fg=ACCENT2)
        self.start_time = time.time()
        self.radar.start()
        self._update_stats_loop()

        self.scanner_thread = threading.Thread(target=self.scanner.run, daemon=True)
        self.scanner_thread.start()
        self.after(self.poll_after_ms, self.poll_results)

    def stop_scan(self):
        if self.scanner:
            self.scanner.stop()
        self.lbl_status.configure(text="STOPPING", fg=ACCENT3)

    def clear_results(self):
        self.txt_results.delete("1.0", tk.END)
        self._draw_progress(0)
        self.lbl_status.configure(text="IDLE", fg=TEXT_DIM)
        for k in self.stat_vars:
            self.stat_vars[k].set("—")
        self.btn_save.configure(state="disabled")
        self._boot_sequence()

    def save_results(self):
        if not self.scanner or not self.scanner.open_ports:
            messagebox.showinfo("Save Results", "No open ports to save.")
            return
        default_name = f"scan_{int(time.time())}.txt"
        file_path = filedialog.asksaveasfilename(
            title="Export results",
            defaultextension=".txt",
            initialfile=default_name,
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")]
        )
        if not file_path:
            return
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write("PORTSCAN//ZERO — Export\n")
                f.write("=" * 40 + "\n")
                for port, service in sorted(self.scanner.open_ports, key=lambda x: x[0]):
                    f.write(f"Port {port:<6} ({service})\n")
            messagebox.showinfo("Exported", f"Saved to:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Save Error", str(e))

    # ──────────────────────────────────────────────
    # UI Helpers
    # ──────────────────────────────────────────────
    def append_text(self, text, tag=None):
        self.txt_results.configure(state="normal")
        if tag:
            self.txt_results.insert(tk.END, text, tag)
        else:
            self.txt_results.insert(tk.END, text)
        self.txt_results.see(tk.END)

    def _update_stats_loop(self):
        if not self.scanner or not self.start_time:
            return
        elapsed = time.time() - self.start_time
        scanned = self.scanner.scanned_count
        speed   = scanned / elapsed if elapsed > 0 else 0
        self.stat_vars["scanned"].set(f"{scanned}")
        self.stat_vars["open"].set(f"{len(self.scanner.open_ports)}")
        self.stat_vars["elapsed"].set(f"{elapsed:.1f}s")
        self.stat_vars["speed"].set(f"{speed:.0f}")
        if self.lbl_status.cget("text") == "SCANNING":
            self.after(250, self._update_stats_loop)

    # ──────────────────────────────────────────────
    # Result Polling
    # ──────────────────────────────────────────────
    def poll_results(self):
        if not self.scanner:
            return
        try:
            while True:
                msg_type, a, b = self.scanner.result_queue.get_nowait()
                if msg_type == 'open':
                    port, service = a, b
                    self.append_text(f"  [OPEN]  ", "green")
                    self.append_text(f"Port {port:<6}", "bright")
                    self.append_text(f"  {service}\n", "accent")
                    self.radar.register_hit()
                elif msg_type == 'progress':
                    scanned, total = a, b
                    pct = scanned / total if total else 0
                    self._progress_pct = pct
                    self._draw_progress(pct)
                    self.stat_vars["scanned"].set(str(scanned))
                elif msg_type == 'done':
                    total_open = len(self.scanner.open_ports)
                    elapsed    = time.time() - self.start_time if self.start_time else 0
                    self.append_text("\n───────────────────────────────────────\n", "dim")
                    self.append_text("SCAN COMPLETE\n", "green")
                    self.append_text(f"OPEN PORTS : {total_open}\n", "bright")
                    self.append_text(f"ELAPSED    : {elapsed:.2f}s\n\n", "dim")
                    self.lbl_status.configure(text="COMPLETE", fg=ACCENT2)
                    self.radar.stop()
                    self.btn_start.configure(state="normal")
                    self.btn_stop.configure(state="disabled")
                    self.btn_save.configure(state="normal" if total_open else "disabled")
                    self.start_time = None
                    self._draw_progress(1.0)
                    return
        except queue.Empty:
            pass

        if self.scanner_thread and self.scanner_thread.is_alive():
            self.after(self.poll_after_ms, self.poll_results)
        else:
            if self.lbl_status.cget("text") in ("SCANNING", "STOPPING"):
                self.lbl_status.configure(text="COMPLETE", fg=ACCENT2)
            self.radar.stop()
            self.btn_start.configure(state="normal")
            self.btn_stop.configure(state="disabled")
            if self.scanner and self.scanner.open_ports:
                self.btn_save.configure(state="normal")

# ---------------------------
# Entry Point
# ---------------------------
def main():
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.kernel32.SetConsoleMode(
                ctypes.windll.kernel32.GetStdHandle(-10), 7)
        except Exception:
            pass

    app = ScannerGUI()
    app.mainloop()

if __name__ == "__main__":
    main()