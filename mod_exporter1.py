import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import os
import shutil
import re
from datetime import datetime, timedelta

# ------------------------------
# Tooltip System (Fixed - Auto avoid screen edges)
# ------------------------------
class ToolTip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tip_window = None
        widget.bind("<Enter>", self.show_tip)
        widget.bind("<Leave>", self.hide_tip)

    def show_tip(self, event=None):
        if self.tip_window or not self.text:
            return

        # Default tooltip position (to the right)
        x = self.widget.winfo_rootx() + self.widget.winfo_width() + 10
        y = self.widget.winfo_rooty() + 5

        # Create window first
        self.tip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.attributes("-topmost", True)

        label = tk.Label(
            tw, text=self.text,
            background="#ffffe0", relief="solid", borderwidth=1,
            font=("Arial", 9)
        )
        label.pack(ipadx=4, ipady=2)
        tw.update_idletasks()

        # Screen size
        screen_w = tw.winfo_screenwidth()
        screen_h = tw.winfo_screenheight()

        # Tooltip size
        tip_w = tw.winfo_width()
        tip_h = tw.winfo_height()

        # Prevent overflow: move tooltip to the LEFT if needed
        if x + tip_w > screen_w:
            x = self.widget.winfo_rootx() - tip_w - 10

        # Prevent overflow bottom
        if y + tip_h > screen_h:
            y = screen_h - tip_h - 10

        tw.geometry(f"+{x}+{y}")

    def hide_tip(self, event=None):
        if self.tip_window:
            self.tip_window.destroy()
            self.tip_window = None

def create_tooltip(widget, text):
    ToolTip(widget, text)


# ------------------------------
# Mod Data Handling
# ------------------------------
class ModObject:
    def __init__(self, file_hash, display_name):
        self.FileHash = file_hash
        self.DisplayName = display_name
        self.FilePath = None
        self.Checked = tk.BooleanVar(value=False)

def parse_mod_list(mod_list_text):
    mods = []
    for line in mod_list_text.strip().splitlines():
        if not line.strip():
            continue
        parts = line.split(" ", 1)
        if len(parts) == 2:
            mods.append(ModObject(parts[0], parts[1].strip()))
    return mods

def find_mod_files(source_dir, mod_list):
    for mod in mod_list:
        for root, dirs, files in os.walk(source_dir):
            for f in files:
                if f.startswith(mod.FileHash):
                    mod.FilePath = os.path.join(root, f)
                    break
            if mod.FilePath:
                break
    return mod_list

def fuzzy_search(text, keyword, enabled=True):
    if not keyword:
        return True
    if not enabled:
        return keyword.lower() in text.lower()
    pattern = '.*'.join(re.escape(c) for c in keyword.lower())
    return re.search(pattern, text.lower()) is not None

def backup_and_copy(src_file, target_dir):
    subfolder = os.path.join(target_dir, os.path.basename(os.path.dirname(src_file)))
    os.makedirs(subfolder, exist_ok=True)
    shutil.copy2(src_file, os.path.join(subfolder, os.path.basename(src_file)))

def export_selected_mods(mod_list, output_dir, backup_dir=None, game_dir=None):
    selected_mods = [m for m in mod_list if m.Checked.get() and m.FilePath]
    if not selected_mods:
        messagebox.showwarning("Warning", "No mods selected for export!")
        return
    os.makedirs(output_dir, exist_ok=True)
    for mod in selected_mods:
        if backup_dir and game_dir:
            game_file = os.path.join(game_dir, mod.FileHash[:2], os.path.basename(mod.FilePath))
            if os.path.exists(game_file):
                backup_and_copy(game_file, backup_dir)
        export_subfolder = os.path.join(output_dir, mod.FileHash[:2])
        os.makedirs(export_subfolder, exist_ok=True)
        shutil.copy2(mod.FilePath, os.path.join(export_subfolder, os.path.basename(mod.FilePath)))
        if game_dir:
            game_subfolder = os.path.join(game_dir, mod.FileHash[:2])
            os.makedirs(game_subfolder, exist_ok=True)
            shutil.copy2(mod.FilePath, os.path.join(game_subfolder, os.path.basename(mod.FilePath)))
    messagebox.showinfo("Success", f"Export completed to {output_dir}")

# ------------------------------
# GUI
# ------------------------------
root = tk.Tk()
root.title("TranLinhVy")
root.geometry("1000x780")
root.configure(bg="#f0f0f0")

# Folder selectors
def create_folder_selector(parent, label_text):
    frame = tk.Frame(parent, bg="#f0f0f0")
    frame.pack(fill="x", padx=10, pady=2)
    tk.Label(frame, text=label_text, bg="#f0f0f0").pack(anchor="w")
    entry = tk.Entry(frame)
    entry.pack(side="left", fill="x", expand=True, pady=2)
    btn = tk.Button(frame, text="Browse", width=10,
              command=lambda e=entry: e.delete(0, tk.END) or e.insert(0, filedialog.askdirectory()))
    btn.pack(side="left", padx=5)
    return entry

txt_source = create_folder_selector(root, "Select mod folder:")
txt_game = create_folder_selector(root, "Select Master Duel folder (0000):")

# Mod list input
modlist_frame = tk.Frame(root, bg="#f0f0f0")
modlist_frame.pack(fill="both", expand=True, padx=10, pady=5)
tk.Label(modlist_frame, text="Paste your mod list here:", bg="#f0f0f0").pack(anchor="w")
txt_modlist = tk.Text(modlist_frame, height=10, wrap="none", relief="solid", borderwidth=1)
txt_modlist.pack(side='left', fill='both', expand=True)
scrollbar_modlist = ttk.Scrollbar(modlist_frame, orient="vertical", command=txt_modlist.yview)
scrollbar_modlist.pack(side='left', fill='y')
txt_modlist.configure(yscrollcommand=scrollbar_modlist.set)

# Check Updates
update_frame = tk.Frame(modlist_frame, bg="#e9ecef", relief="solid", borderwidth=1)
update_frame.pack(side="left", fill="both", expand=False, padx=5)

tk.Label(update_frame, text="Check Updates (0000 folder)", bg="#e9ecef",
         font=("Arial", 11, "bold")).pack(pady=2)

tk.Label(update_frame, text="Days to check (0=today):", bg="#e9ecef").pack(anchor="w", padx=5)
days_var = tk.IntVar(value=0)
txt_days = tk.Entry(update_frame, textvariable=days_var, width=5)
txt_days.pack(anchor="w", padx=5)

changed_count_var = tk.IntVar(value=0)
tk.Label(update_frame, text="Changed/new files:", bg="#e9ecef").pack(anchor="w", padx=5)
lbl_changed = tk.Label(update_frame, textvariable=changed_count_var, bg="#e9ecef")
lbl_changed.pack(anchor="w", padx=5)

changed_files = []

def perform_update_check():
    game_dir = txt_game.get().strip()
    if not game_dir:
        messagebox.showwarning("Warning", "Please select 0000 game folder first!")
        return
    cutoff = datetime.now() - timedelta(days=days_var.get())
    changed_files.clear()
    for root_dir, dirs, files in os.walk(game_dir):
        for f in files:
            fpath = os.path.join(root_dir, f)
            mtime = datetime.fromtimestamp(os.path.getmtime(fpath))
            if mtime >= cutoff:
                changed_files.append(fpath)
    changed_count_var.set(len(changed_files))

    if messagebox.askyesno("Export", f"Found {len(changed_files)} changed/new files.\nExport to TXT?"):
        export_path = filedialog.asksaveasfilename(defaultextension=".txt",
                                                   filetypes=[("Text files","*.txt")])
        if export_path:
            with open(export_path, "w", encoding="utf-8") as f:
                f.write("\n".join(os.path.basename(p) for p in changed_files))
            messagebox.showinfo("Exported", f"List saved to {export_path}")

    if messagebox.askyesno("Copy Files", "Copy changed files to custom folder?"):
        output_dir = filedialog.askdirectory(title="Select folder to copy changed files")
        if output_dir:
            for fpath in changed_files:
                subfolder = os.path.join(output_dir, os.path.basename(os.path.dirname(fpath)))
                os.makedirs(subfolder, exist_ok=True)
                shutil.copy2(fpath, os.path.join(subfolder, os.path.basename(fpath)))
            messagebox.showinfo("Copied", f"Changed files copied to {output_dir}")

btn_check_updates = tk.Button(update_frame, text="Check Updates",
                              command=perform_update_check, bg="#007bff", fg="white")
btn_check_updates.pack(pady=5, fill="x", padx=5)

# Search + Fuzzy
search_frame = tk.Frame(root, bg="#f0f0f0")
search_frame.pack(fill="x", padx=10, pady=5)

tk.Label(search_frame, text="Search:", bg="#f0f0f0").pack(side="left")
txt_search = tk.Entry(search_frame)
txt_search.pack(side="left", fill="x", expand=True, padx=5)

fuzzy_var = tk.BooleanVar(value=True)
chk_fuzzy = tk.Checkbutton(search_frame, text="Enable fuzzy search",
                           variable=fuzzy_var, bg="#f0f0f0")
chk_fuzzy.pack(side="left", padx=5)

# Buttons
buttons_frame = tk.Frame(root, bg="#f0f0f0")
buttons_frame.pack(fill="x", padx=10, pady=5)

btn_load_mods = tk.Button(buttons_frame, text="Load Mods",
                          command=lambda: load_mods(), width=12)
btn_export_custom = tk.Button(buttons_frame, text="Export Custom",
                              command=lambda: export_custom_mods(), width=14)
btn_backup = tk.Button(buttons_frame, text="Create Backup",
                       command=lambda: perform_backup(), width=14)
btn_auto_mod = tk.Button(buttons_frame, text="Auto Mod",
                         command=lambda: perform_auto_mod(), width=12)
btn_select_all = tk.Button(buttons_frame, text="Select All (Visible)",
                           command=lambda: select_all_visible(), width=14)
btn_deselect_all = tk.Button(buttons_frame, text="Deselect All (Visible)",
                             command=lambda: deselect_all_visible(), width=16)

btn_load_mods.pack(side="left", padx=5)
btn_export_custom.pack(side="left", padx=5)
btn_backup.pack(side="left", padx=5)
btn_auto_mod.pack(side="left", padx=5)
btn_select_all.pack(side="left", padx=5)
btn_deselect_all.pack(side="left", padx=5)

# Scrollable mod list
mods_frame = tk.Frame(root, bg="#f0f0f0")
mods_frame.pack(fill="both", expand=True, padx=10, pady=5)
canvas = tk.Canvas(mods_frame, bg="#ffffff", highlightthickness=0)
scrollbar = ttk.Scrollbar(mods_frame, orient="vertical", command=canvas.yview)
scrollable_frame = tk.Frame(canvas, bg="#ffffff")
scrollable_frame.bind("<Configure>",
                      lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
canvas.create_window((0,0), window=scrollable_frame, anchor="nw")
canvas.configure(yscrollcommand=scrollbar.set)
canvas.pack(side="left", fill="both", expand=True)
scrollbar.pack(side="right", fill="y")
canvas.bind("<Enter>", lambda e:
            canvas.bind_all("<MouseWheel>",
                            lambda ev: canvas.yview_scroll(int(-1*(ev.delta/120)), "units")))
canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))

mod_objects = []
last_index = None

# List Management
def refresh_listview(scroll_keep=False):
    keyword = txt_search.get()
    current_scroll = canvas.yview() if scroll_keep else (0, 1)
    for widget in scrollable_frame.winfo_children():
        widget.destroy()
    for idx, mod in enumerate(mod_objects):
        if fuzzy_search(mod.DisplayName, keyword, fuzzy_var.get()):
            tag_color = "#d4edda" if mod.FilePath else "#dc3545"
            cb = tk.Checkbutton(scrollable_frame,
                                text=f"{mod.FileHash} - {mod.DisplayName}",
                                variable=mod.Checked, bg=tag_color,
                                anchor='w', width=100)
            cb.pack(fill='x', padx=5, pady=2)
            cb.index = idx
            cb.bind("<Button-1>", lambda e, c=cb: click_item(e, c))
    update_mod_summary()
    canvas.yview_moveto(current_scroll[0])

def click_item(event, cb):
    global last_index
    idx = cb.index
    if event.state & 0x0001:  # shift-click
        if last_index is not None:
            start, end = sorted([last_index, idx])
            for i in range(start, end+1):
                mod_objects[i].Checked.set(True)
    else:
        mod_objects[idx].Checked.set(not mod_objects[idx].Checked.get())
    last_index = idx
    refresh_listview(scroll_keep=True)

def load_mods():
    global mod_objects
    source = txt_source.get().strip()
    mod_text = txt_modlist.get("1.0", tk.END).strip()
    if not source or not mod_text:
        messagebox.showerror("Error", "Please select source folder and paste mod list.")
        return
    mod_objects[:] = parse_mod_list(mod_text)
    find_mod_files(source, mod_objects)
    refresh_listview()

def select_all_visible():
    keyword = txt_search.get()
    for mod in mod_objects:
        if fuzzy_search(mod.DisplayName, keyword, fuzzy_var.get()):
            mod.Checked.set(True)
    refresh_listview(scroll_keep=True)

def deselect_all_visible():
    keyword = txt_search.get()
    for mod in mod_objects:
        if fuzzy_search(mod.DisplayName, keyword, fuzzy_var.get()):
            mod.Checked.set(False)
    refresh_listview(scroll_keep=True)

def perform_backup():
    game_dir = txt_game.get().strip()
    selected_mods = [m for m in mod_objects if m.Checked.get()]
    if not game_dir:
        messagebox.showwarning("Warning", "Please select 0000 game folder first!")
        return
    if not selected_mods:
        messagebox.showwarning("Warning", "No mods selected for backup!")
        return
    backup_dir = filedialog.askdirectory(title="Select folder to store backup")
    if not backup_dir:
        return
    for mod in selected_mods:
        game_file = os.path.join(game_dir, mod.FileHash[:2],
                                 os.path.basename(mod.FilePath))
        if os.path.exists(game_file):
            backup_and_copy(game_file, backup_dir)
    messagebox.showinfo("Backup", "Backup completed!")

def perform_auto_mod():
    game_dir = txt_game.get().strip()
    selected_mods = [m for m in mod_objects if m.Checked.get() and m.FilePath]
    if not game_dir:
        messagebox.showwarning("Warning", "Please select 0000 game folder first!")
        return
    if not selected_mods:
        messagebox.showwarning("Warning", "No mods selected for auto mod!")
        return
    for mod in selected_mods:
        game_subfolder = os.path.join(game_dir, mod.FileHash[:2])
        os.makedirs(game_subfolder, exist_ok=True)
        shutil.copy2(mod.FilePath,
                     os.path.join(game_subfolder, os.path.basename(mod.FilePath)))
    messagebox.showinfo("Auto Mod", "Auto mod completed!")

def export_custom_mods():
    selected_mods = [m for m in mod_objects if m.Checked.get() and m.FilePath]
    if not selected_mods:
        messagebox.showwarning("Warning", "No mods selected for export!")
        return
    output_dir = filedialog.askdirectory(title="Select folder to export custom mods")
    if not output_dir:
        return
    export_selected_mods(mod_objects, output_dir)

# Summary
summary_frame = tk.Frame(root, bg="#f0f0f0")
summary_frame.pack(fill="x", padx=10, pady=5)
total_var = tk.IntVar(value=0)
with_file_var = tk.IntVar(value=0)
without_file_var = tk.IntVar(value=0)

tk.Label(summary_frame, text="Total mods:").pack(side="left", padx=5)
tk.Label(summary_frame, textvariable=total_var).pack(side="left", padx=5)
tk.Label(summary_frame, text="Mods with file:").pack(side="left", padx=5)
tk.Label(summary_frame, textvariable=with_file_var).pack(side="left", padx=5)
tk.Label(summary_frame, text="Mods without file:").pack(side="left", padx=5)
tk.Label(summary_frame, textvariable=without_file_var).pack(side="left", padx=5)

def update_mod_summary():
    total = len(mod_objects)
    with_file = sum(1 for m in mod_objects if m.FilePath)
    without_file = total - with_file
    total_var.set(total)
    with_file_var.set(with_file)
    without_file_var.set(without_file)

# Bindings
def on_search(_=None):
    refresh_listview(scroll_keep=False)

txt_search.bind("<KeyRelease>", on_search)
fuzzy_var.trace_add("write", lambda *args: refresh_listview(scroll_keep=True))

# Tooltips
create_tooltip(chk_fuzzy, "Enable fuzzy search: matches characters in sequence, not exact string.")
create_tooltip(btn_load_mods, "Load mod list and auto-detect mod files.")
create_tooltip(btn_export_custom, "Export selected mods to a custom folder.")
create_tooltip(btn_backup, "Backup game files before applying mods.")
create_tooltip(btn_auto_mod, "Automatically copy selected mods into the 0000 folder.")
create_tooltip(btn_select_all, "Select all visible mods based on your current search.")
create_tooltip(btn_deselect_all, "Deselect all visible mods.")
create_tooltip(btn_check_updates, "Scan the 0000 folder for files changed recently.")

root.mainloop()
