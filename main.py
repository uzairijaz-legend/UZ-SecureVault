import shutil, tempfile, threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog as fd, messagebox as mb, simpledialog as sd
import customtkinter as ctk
from vault import crypto, db
from vault.fx import Hud, Morph, Title, Banner
from vault import theme

def load_palette(name):
    global NAVY, CARD, BLUE
    theme.use(name)
    NAVY, CARD, BLUE = ("#eef2f8", theme.C["bg"]), ("#ffffff", theme.C["card"]), theme.C["accent"]

load_palette(db.get("palette", "violet"))

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("UZ SecureVault"); self.geometry("1050x720"); self.minsize(820, 600)
        self.configure(fg_color=NAVY)
        self.key_path, self.key, self.src, self.busy = None, None, None, False
        self.page = "Dashboard"
        self.build()

    def set_palette(self, name):
        if self.busy: return
        db.put("palette", name); load_palette(name)
        for w in self.winfo_children(): w.destroy()
        self.build()

    def build(self):
        self.configure(fg_color=NAVY)
        side = ctk.CTkFrame(self, width=230, fg_color=CARD, corner_radius=0); side.pack(side="left", fill="y")
        ctk.CTkLabel(side, text="🛡 UZ SECUREVAULT", text_color=("#1d4ed8", theme.C["hi"]), font=("Bahnschrift", 21, "bold")).pack(padx=16, pady=20)
        dots = ctk.CTkFrame(side, fg_color="transparent"); dots.pack(side="bottom", pady=16)
        for name, colors in theme.PALETTES.items():
            ctk.CTkButton(dots, text="", width=28, height=28, corner_radius=14, fg_color=colors[2], hover_color=colors[4],
                          border_width=3 if name == theme.C["name"] else 0, border_color="white",
                          command=lambda n=name: self.set_palette(n)).pack(side="left", padx=3)
        ctk.CTkLabel(side, text="PALETTE", font=("Consolas", 12)).pack(side="bottom")
        self.side, self.cover = side, None
        self.nav = {}
        for name, label in (("Dashboard", "🏠  HOME"), ("Keys", "🔑  MY KEY"), ("Encrypt", "🔒  ENCRYPTION"),
                            ("Decrypt", "🔓  DECRYPTION"), ("History", "📜  HISTORY"), ("Settings", "⚙  SETTINGS"), ("About", "ℹ  ABOUT")):
            self.nav[name] = ctk.CTkButton(side, text=label, anchor="w", command=lambda n=name: self.show(n), height=48, corner_radius=14,
                                           hover_color=theme.C["mid"], font=("Bahnschrift", 17, "bold"))
            self.nav[name].pack(fill="x", padx=12, pady=4)
        self.body = ctk.CTkScrollableFrame(self, fg_color="transparent"); self.body.pack(fill="both", expand=True, padx=24, pady=16)
        self.show(self.page)

    def wipe(self):
        """Slide a coloured curtain away to reveal the new page."""
        if self.cover and self.cover.winfo_exists(): self.cover.destroy()
        left = self.side.winfo_width()
        width = self.winfo_width() - left
        if width <= 1: return
        cover = self.cover = tk.Frame(self, bg=theme.C["bg"] if ctk.get_appearance_mode() == "Dark" else "#eef2f8")
        tk.Frame(cover, bg=theme.C["hi"], width=6).pack(side="left", fill="y")
        def step(i=0):
            if not cover.winfo_exists(): return
            if i > 18: return cover.destroy()
            p = 1 - (1 - i / 18) ** 3
            cover.place(x=left + int(width * p), y=0, width=width, relheight=1)
            cover.lift()
            self.after(16, step, i + 1)
        step()

    def text(self, t, size=14):
        if t.startswith("Step "):  # numbered step banner
            num, rest = t[5:].split(":", 1)
            bar = ctk.CTkFrame(self.body, fg_color=CARD, corner_radius=14, border_width=1, border_color=theme.C["hi"])
            bar.pack(fill="x", pady=(14, 6))
            ctk.CTkLabel(bar, text=num, width=34, height=34, corner_radius=17, fg_color=theme.C["mid"], text_color="white",
                         font=("Bahnschrift", 18, "bold")).pack(side="left", padx=10, pady=8)
            ctk.CTkLabel(bar, text=rest.strip().capitalize().replace("same", "SAME"), font=("Bahnschrift", 18, "bold")).pack(side="left")
            return
        ctk.CTkLabel(self.body, text=t, font=("Bahnschrift", size + 3), justify="left", wraplength=620).pack(anchor="w", pady=6)

    def button(self, t, cmd):
        ctk.CTkButton(self.body, text=t, fg_color=BLUE, hover_color=theme.C["mid"], command=cmd, width=240, height=42,
                      corner_radius=21, border_width=2, border_color=theme.C["hi"], text_color="white",
                      font=("Bahnschrift", 15, "bold")).pack(anchor="w", pady=6)

    def show(self, page):
        if self.busy: return
        if page != self.page: self.wipe()
        self.body._parent_canvas.yview_moveto(0)
        for w in self.body.winfo_children(): w.destroy()
        self.page, self.src = page, None
        for name, b in self.nav.items():
            b.configure(fg_color=BLUE if name == page else "transparent", text_color="white" if name == page else ("black", "white"))
        titles = {"Dashboard": "Home", "Keys": "My Key", "Encrypt": "Encryption", "Decrypt": "Decryption"}
        Title(self.body, titles.get(page, page).split(" (")[0]).pack(fill="x", pady=(0, 8))
        if page != "Dashboard": Banner(self.body, page).pack(fill="x")
        getattr(self, page.lower())()

    def count_up(self, label, target, i=0):
        if not label.winfo_exists(): return
        label.configure(text=str(target * i // 20))
        if i < 20: self.after(35, self.count_up, label, target, i + 1)

    def dashboard(self):
        Hud(self.body).pack(fill="x")
        row = ctk.CTkFrame(self.body, fg_color="transparent"); row.pack(fill="x", pady=8)
        for title, n, color in (("🔒 Files encrypted", db.count("Encrypt"), theme.C["hi"]), ("🔓 Files decrypted", db.count("Decrypt"), "#a78bfa"),
                                ("🛡 Protection", "AES-256", "#34d399")):
            card = ctk.CTkFrame(row, fg_color=CARD, corner_radius=16, border_width=2, border_color=color)
            card.pack(side="left", expand=True, fill="x", padx=6)
            ctk.CTkLabel(card, text=title, font=("Bahnschrift", 14)).pack(pady=(12, 0))
            num = ctk.CTkLabel(card, text=str(n), text_color=color, font=("Bahnschrift", 30, "bold")); num.pack(pady=(0, 12))
            if isinstance(n, int): self.count_up(num, n)
        Morph(self.body).pack(fill="x")
        self.text("1. Create a key.   2. Encryption: lock a file.   3. Decryption: unlock it with the SAME key.")
        self.button("Start: set up my key", lambda: self.show("Keys"))
        self.text("Recent activity", 16)
        if not db.history(1): self.text("Nothing yet.")
        for row in db.history(5): self.text("  ·  ".join(row))

    def key_status(self):
        self.text(f"✔ Key ready: {Path(self.key_path).name}" if self.key_path else "✖ No key selected yet")

    def keys(self):
        self.text("⚠ Back up your key on a separate drive. If you lose it, your files cannot be recovered. "
                  "Never store or send the key together with the encrypted files.")
        self.button("Create a new key (first time)", lambda: self.pick_key(True))
        self.button("Use a key I already have", lambda: self.pick_key(False))
        self.key_status()
        if self.key_path: self.button("Next: Encryption", lambda: self.show("Encrypt"))

    def pick_key(self, new):
        opts = dict(filetypes=[("Key file", "*.key")], defaultextension=".key")
        path = fd.asksaveasfilename(**opts) if new else fd.askopenfilename(**opts)
        if not path: return
        try:
            if new:
                pw = sd.askstring("New password", "Set a password for this key (8+ characters):", show="•", parent=self)
                if pw is None: return
                if len(pw) < 8 or pw != sd.askstring("Confirm", "Type the password again:", show="•", parent=self):
                    return mb.showerror("Password", "Passwords must match and have 8+ characters.")
                crypto.save_new_key(path, pw)
                self.key, self.key_path = crypto.load_key(path, pw), path
            elif not self.unlock(path): return
            self.show("Keys")
        except (crypto.VaultError, OSError) as e:
            mb.showerror("Key error", str(e))

    def encrypt(self): self.file_page(True)
    def decrypt(self): self.file_page(False)

    def file_page(self, enc):
        self.text("Lock a file: make a protected copy of it." if enc else "Unlock a file: get the original back.")
        self.text("Step 1: choose your key" if enc else "Step 1: choose the SAME key used to lock the file", 16)
        self.key_status()
        self.button("Choose key", self.load_here)
        self.text("Step 2: choose the file to lock" if enc else "Step 2: choose the locked file (.uzsv)", 16)
        self.button("Choose file", self.browse)
        if enc: self.button("Choose a whole folder", self.browse_folder)
        self.info = ctk.CTkLabel(self.body, text="No file selected", justify="left", wraplength=620); self.info.pack(anchor="w")
        self.text("Step 3: choose where to save the result", 16)
        self.button("Lock file" if enc else "Unlock file", lambda: self.run("Encrypt" if enc else "Decrypt"))
        if not enc: self.button("Check file only (saves nothing)", lambda: self.run("Verify"))

    def load_here(self):
        path = fd.askopenfilename(filetypes=[("Key file", "*.key")])
        if not path: return
        if not self.unlock(path): return
        src = self.src; self.show(self.page)
        if src: self.set_file(src)

    def unlock(self, path):
        try:
            try:
                key = crypto.load_key(path)
            except crypto.NeedPassword:
                pw = sd.askstring("Password", "Enter the key password:", show="•", parent=self)
                if not pw: return False
                key = crypto.load_key(path, pw)
        except crypto.VaultError as e:
            mb.showerror("Key error", str(e)); return False
        self.key, self.key_path = key, path
        return True

    def browse(self):
        path = fd.askopenfilename()
        if path: self.set_file(path)

    def browse_folder(self):
        path = fd.askdirectory()
        if path: self.set_file(path)

    def set_file(self, path):
        p = Path(path); self.src = p
        if p.is_dir():
            return self.info.configure(text=f"Folder: {p.name}\nIt will be zipped, then locked.\nPath: {p}")
        self.info.configure(text=f"Name: {p.name}\nType: {p.suffix or 'none'}\nSize: {p.stat().st_size:,} bytes\nPath: {p}")

    def run(self, op):
        if self.busy: return
        if not (self.src and self.key_path): return mb.showwarning("Missing", "Please choose your key (step 1)." if not self.key_path else "Please choose a file (step 2).")
        src, dst = self.src, None
        if op != "Verify":
            name = src.name + (".zip" if src.is_dir() else "") + crypto.EXT if op == "Encrypt" else src.name.removesuffix(crypto.EXT)
            if op == "Decrypt" and name == src.name: name = "recovered_" + name
            folder = db.get("folder")
            dst = fd.asksaveasfilename(initialfile=name, initialdir=folder or src.parent, confirmoverwrite=False)
            if not dst: return
        key = self.key
        self.busy, result = True, []
        def work():
            try:
                if op == "Encrypt" and src.is_dir():
                    with tempfile.TemporaryDirectory() as t:  # temporary plain zip, removed afterwards
                        crypto.encrypt_file(shutil.make_archive(str(Path(t) / "folder"), "zip", src), dst, key)
                elif op == "Encrypt": crypto.encrypt_file(src, dst, key)
                else: crypto.decrypt_file(src, dst, key)
                result.append(None)
            except Exception as e:
                result.append(str(e))
        def poll():
            if not result: return self.after(100, poll)
            self.busy = False
            bar.destroy()
            self.info.configure(text="Ready")
            if result[0]: return mb.showerror(op + " failed", result[0])
            db.log(op, src.name)
            done = {"Encrypt": f"Locked copy saved:\n{dst}\n\nYour original file is still there, unprotected.",
                    "Decrypt": f"Unlocked file saved:\n{dst}",
                    "Verify": "The file is genuine and this key is correct."}
            mb.showinfo("Success", done[op])
        self.info.configure(text="Working…")
        bar = ctk.CTkProgressBar(self.body, mode="indeterminate", width=400, height=14, progress_color=theme.C["hi"])
        bar.pack(anchor="w", pady=10); bar.start()
        threading.Thread(target=work).start(); poll()

    def history(self):
        box = ctk.CTkTextbox(self.body, height=350, fg_color=CARD, corner_radius=14, font=("Consolas", 15)); box.pack(fill="x")
        box.insert("end", "\n".join("  ·  ".join(r) for r in db.history()) or "No activity yet")
        box.configure(state="disabled")
        self.button("Clear history", lambda: mb.askyesno("Clear", "Delete all history?") and (db.clear(), self.show("History")))

    def settings(self):
        self.text("Theme")
        ctk.CTkSegmentedButton(self.body, values=["Dark", "Light"],
            command=lambda m: (ctk.set_appearance_mode(m), db.put("theme", m), self.after(50, self.set_palette, theme.C["name"]))).pack(anchor="w")
        self.text("Default output folder: " + (db.get("folder") or "same as source file"))
        def choose():
            d = fd.askdirectory()
            if d: db.put("folder", d); self.show("Settings")
        self.button("Choose folder", choose)

    def about(self):
        card = ctk.CTkFrame(self.body, fg_color=CARD, corner_radius=20, border_width=2, border_color=theme.C["hi"])
        card.pack(fill="x", padx=40, pady=10)
        ctk.CTkLabel(card, text="UZ SecureVault", font=("Bahnschrift", 30, "bold"), text_color=("#111827", theme.C["hi"])).pack(pady=(18, 0))
        ctk.CTkLabel(card, text="Secure file encryption and decryption using AES-256-GCM", font=("Segoe UI", 15)).pack(pady=(0, 10))
        grid = ctk.CTkFrame(card, fg_color="transparent"); grid.pack(pady=(0, 6))
        for i, (k, v) in enumerate((("Developed by", "Uzair Ijaz"), ("Roll No", "UL-BSITM-23-18"), ("Program", "BSIT, 7th Semester"),
                                    ("Subject", "Cyber Security"), ("Teacher", "Sir M Shakeel"), ("University", "University of Layyah"))):
            ctk.CTkLabel(grid, text=k, font=("Segoe UI", 15)).grid(row=i, column=0, sticky="e", padx=10, pady=2)
            ctk.CTkLabel(grid, text=v, font=("Bahnschrift", 18, "bold")).grid(row=i, column=1, sticky="w", padx=10, pady=2)
        ctk.CTkLabel(card, text="Version 1.0", font=("Consolas", 13)).pack(pady=(4, 14))


def splash(app):
    app.withdraw()
    s = ctk.CTkToplevel(app); s.overrideredirect(True)
    s.geometry(f"560x440+{(s.winfo_screenwidth()-560)//2}+{(s.winfo_screenheight()-440)//2}")
    s.configure(fg_color=NAVY); Hud(s, 560, 260, False).pack()
    ctk.CTkLabel(s, text="UZ SecureVault\nProfessional File Encryption System", font=("Bahnschrift", 22, "bold")).pack(expand=True)
    bar = ctk.CTkProgressBar(s, width=420, progress_color=theme.C["hi"]); bar.pack(pady=20); bar.set(0)
    def fill(i=0):
        if bar.winfo_exists() and i <= 60: bar.set(i / 60); app.after(45, fill, i + 1)
    fill()
    app.after(3200, lambda: (s.destroy(), app.deiconify()))

if __name__ == "__main__":
    ctk.set_appearance_mode(db.get("theme", "Dark"))
    app = App(); splash(app); app.mainloop()
