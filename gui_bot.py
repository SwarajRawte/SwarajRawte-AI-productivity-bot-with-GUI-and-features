import tkinter as tk
from tkinter import Canvas, PhotoImage, Listbox, Toplevel, ttk, filedialog
import threading
import os
from dotenv import load_dotenv
import requests
from PIL import Image, ImageTk
import time
import json
import datetime

# Load .env file
load_dotenv()
API_KEY = os.getenv("OPENAI_API_KEY")
API_URL = "https://aicafe.hcl.com/AICafeService/api/v1/subscription/openai/deployments/gpt-4.1/chat/completions?api-version=2024-12-01-preview"

todos = []
reminders = []
notes = []  # List of dicts: {"title": str, "content": str, "tags": [str]}
habits = []  # List of dicts: {"name": str, "streak": int, "history": [date str]}

# Persistent storage file
DATA_FILE = "assistant_data.json"
# Chat log file for training
CHAT_LOG_FILE = "chat_log.jsonl"

def load_data():
    global todos, reminders
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            todos = data.get("todos", [])
            reminders = data.get("reminders", [])
    except Exception:
        todos = []
        reminders = []

def save_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump({"todos": todos, "reminders": reminders}, f, indent=2)

def ask_openai(prompt):
    headers = {
        "api-key": API_KEY,
        "Content-Type": "application/json"
    }
    data = {
        "model": "gpt-4.1",
        "messages": [
            {"role": "user", "content": prompt}
        ]
    }
    proxies = {}
    http_proxy = os.getenv("HTTP_PROXY")
    https_proxy = os.getenv("HTTPS_PROXY")
    if http_proxy:
        proxies["http"] = http_proxy
    if https_proxy:
        proxies["https"] = https_proxy
    try:
        resp = requests.post(
            API_URL,
            headers=headers,
            json=data,
            timeout=30,
            proxies=proxies if proxies else None,
            verify=False
        )
        resp.raise_for_status()
        result = resp.json()
        return result["choices"][0]["message"]["content"].strip()
    except Exception as e:
        return f"[Error communicating with AI API: {e}]"

def log_message(role, message):
    entry = {
        "timestamp": datetime.datetime.now().isoformat(),
        "role": role,
        "message": message
    }
    with open(CHAT_LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")

# --- ChatBotGUI class definition starts here ---
class ChatBotGUI:

    def __init__(self, root):
        self.root = root
        self.root.title("AI Personal Assistant")
        self.root.geometry("600x720")
        self.root.minsize(420, 480)
        # STYLE: Set neutral background
        self.root.configure(bg="#F8FAFC")

        # STYLE: AppBar with title, divider
        self.header = tk.Frame(root, bg="#FFFFFF", height=56, highlightthickness=0)
        self.header.pack(fill=tk.X, side=tk.TOP)
        self.header.pack_propagate(False)
        # STYLE: Minimal monochrome glyph (24x24) for assistant
        self.avatar_glyph = Canvas(self.header, width=28, height=28, bg="#FFFFFF", highlightthickness=0, bd=0)
        self.avatar_glyph.create_oval(4, 4, 24, 24, outline="#4F46E5", width=2, fill="#EEF2FF")
        self.avatar_glyph.create_oval(10, 10, 18, 18, outline="#4F46E5", width=1, fill="#FFFFFF")
        self.avatar_glyph.pack(side=tk.LEFT, padx=(18, 8), pady=12)
        self.title_label = tk.Label(self.header, text="AI Personal Assistant", font=("Segoe UI", 17, "bold"), bg="#FFFFFF", fg="#111827")
        self.title_label.pack(side=tk.LEFT, padx=2)
        # STYLE: Subtle divider
        self.divider = tk.Frame(root, bg="#E5E7EB", height=1)
        self.divider.pack(fill=tk.X, side=tk.TOP)

        # STYLE: Main panel with shadow
        self.main_panel = tk.Frame(root, bg="#FFFFFF", highlightbackground="#E5E7EB", highlightthickness=1)
        self.main_panel.pack(fill=tk.BOTH, expand=True, padx=24, pady=(18, 12))
        self.main_panel.grid_rowconfigure(0, weight=1)
        self.main_panel.grid_columnconfigure(0, weight=1)

        # STYLE: Scrollable transcript area
        self.transcript_frame = tk.Frame(self.main_panel, bg="#FFFFFF")
        self.transcript_frame.grid(row=0, column=0, sticky="nsew")
        self.transcript_canvas = Canvas(self.transcript_frame, bg="#FFFFFF", highlightthickness=0)
        self.transcript_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.transcript_scroll = ttk.Scrollbar(self.transcript_frame, orient="vertical", command=self.transcript_canvas.yview)
        self.transcript_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.transcript_canvas.configure(yscrollcommand=self.transcript_scroll.set)
        self.transcript_inner = tk.Frame(self.transcript_canvas, bg="#FFFFFF")
        self.transcript_canvas.create_window((0, 0), window=self.transcript_inner, anchor="nw")
        self.transcript_inner.bind("<Configure>", lambda e: self.transcript_canvas.configure(scrollregion=self.transcript_canvas.bbox("all")))
        self.transcript_canvas.bind_all("<MouseWheel>", lambda e: self.transcript_canvas.yview_scroll(int(-1*(e.delta/120)), "units"))
        self.chat_y = 0

        # STYLE: Typing indicator (hidden by default)
        self.typing_indicator = None

        # STYLE: Input area pinned to bottom
        self.input_frame = tk.Frame(self.main_panel, bg="#FFFFFF")
        self.input_frame.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        self.input_frame.grid_columnconfigure(0, weight=1)
        # STYLE: Rounded text field
        self.entry_var = tk.StringVar()
        self.entry = tk.Entry(self.input_frame, textvariable=self.entry_var, font=("Segoe UI", 13), bg="#FFFFFF", fg="#111827", relief=tk.FLAT, bd=0, highlightthickness=1, highlightbackground="#E5E7EB", highlightcolor="#4F46E5")
        self.entry.grid(row=0, column=0, sticky="ew", padx=(0, 10), pady=0, ipady=10)
        self.entry.bind('<Return>', self.send_message)
        self.entry.bind('<KeyRelease>', self.check_slash)
        # STYLE: Prominent, rounded Send button
        self.send_button = tk.Button(self.input_frame, text="Send", command=self.send_message, font=("Segoe UI", 13, "bold"), bg="#4F46E5", fg="#fff", activebackground="#3730A3", activeforeground="#fff", relief=tk.FLAT, bd=0, padx=22, pady=8, cursor="hand2")
        self.send_button.grid(row=0, column=1, sticky="e")
        self.send_button.bind('<Enter>', lambda e: self.send_button.config(bg="#3730A3"))
        self.send_button.bind('<Leave>', lambda e: self.send_button.config(bg="#4F46E5"))
        self.send_button.config(borderwidth=0, highlightthickness=0)

        self.suggestion_box = None
        self.show_welcome()

    def show_welcome(self):
        # STYLE: Command list as a neat card
        card = tk.Frame(self.transcript_inner, bg="#FFFFFF", highlightbackground="#E5E7EB", highlightthickness=1, bd=0)
        card.pack(fill=tk.X, padx=24, pady=(18, 10), anchor="n")
        title = tk.Label(card, text="Commands", font=("Segoe UI", 13, "bold"), bg="#FFFFFF", fg="#4F46E5", anchor="w")
        title.pack(anchor="w", padx=16, pady=(12, 2))
        commands = [
            ("/addtodo <task>", "Add a to-do item"),
            ("/todos", "Show all to-dos"),
            ("/deltodo <num>", "Delete a to-do by number"),
            ("/remind <reminder>", "Add a reminder"),
            ("/reminders", "Show all reminders"),
            ("/delreminder <num>", "Delete a reminder by number"),
            ("/addnote <title>;<tags>;<content>", "Add a smart note"),
            ("/notes", "Show all notes"),
            ("/addhabit <name>", "Add a habit to track"),
            ("/habits", "Show habit tracker"),
            ("/report", "Show productivity report"),
            ("/attach", "Attach a file"),
            ("/theme", "Toggle theme"),
            ("/suggest", "Get AI productivity suggestion"),
            ("/export", "Export all data"),
            ("exit or quit", "Exit the assistant"),
            ("/sports <league>", "Get real-time sports scores (e.g., /sports EPL)")
        ]
        for cmd, desc in commands:
            row = tk.Frame(card, bg="#FFFFFF")
            row.pack(fill=tk.X, padx=16, pady=2)
            cmd_lbl = tk.Label(row, text=cmd, font=("Segoe UI", 12), bg="#FFFFFF", fg="#0EA5E9", width=18, anchor="w")
            cmd_lbl.pack(side=tk.LEFT)
            desc_lbl = tk.Label(row, text=desc, font=("Segoe UI", 12), bg="#FFFFFF", fg="#6B7280", anchor="w")
            desc_lbl.pack(side=tk.LEFT, padx=(8,0))

    def append_chat(self, sender, message, is_ai=False, is_welcome=False):
        # STYLE: Minimal, professional message bubble
        max_width = 380
        font = ("Segoe UI", 13)
        temp = tk.Label(self.transcript_inner, text=message, font=font, wraplength=max_width, justify="left", bg="#FFFFFF")
        temp.update_idletasks()
        text_height = temp.winfo_reqheight()
        text_width = min(temp.winfo_reqwidth(), max_width)
        temp.destroy()
        bubble_height = text_height + 20
        bubble_width = text_width + 24
        # Bubble frame
        bubble_frame = tk.Frame(self.transcript_inner, bg="#FFFFFF")
        # Bubble color and border
        if is_ai or is_welcome:
            bubble_bg = "#EEF2FF"
            bubble_border = "#C7D2FE"
            anchor = "w"
        else:
            bubble_bg = "#E0F2FE"
            bubble_border = "#BAE6FD"
            anchor = "e"
        # Bubble widget
        bubble = tk.Label(
            bubble_frame,
            text=message,
            font=font,
            wraplength=max_width,
            justify="left" if is_ai or is_welcome else "right",
            bg=bubble_bg,
            fg="#111827",
            bd=0,
            padx=14,
            pady=10,
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=bubble_border,
            highlightcolor=bubble_border
        )
        # STYLE: Rounded corners (simulate with padding and border)
        bubble.config(borderwidth=0)
        # Sender label (optional, subtle)
        if is_ai or is_welcome:
            sender_lbl = tk.Label(bubble_frame, text=sender, font=("Segoe UI", 10), bg="#FFFFFF", fg="#4F46E5")
            sender_lbl.pack(anchor="w", padx=(2,0), pady=(0,0))
        else:
            sender_lbl = tk.Label(bubble_frame, text=sender, font=("Segoe UI", 10), bg="#FFFFFF", fg="#0EA5E9")
            sender_lbl.pack(anchor="e", padx=(0,2), pady=(0,0))
        bubble.pack(anchor=anchor, padx=2, pady=(2,2))
        # Place bubble in transcript
        bubble_frame.pack(fill=tk.X, padx=24, pady=(10,2), anchor=anchor)
        self.transcript_inner.update_idletasks()
        self.transcript_canvas.yview_moveto(1.0)
        # STYLE: Fade-in animation (subtle)
        bubble_frame.after(0, lambda: bubble_frame.config(bg="#FFFFFF"))

    def send_message(self, event=None):
        user_input = self.entry.get().strip()
        if not user_input:
            return
        self.append_chat("You", user_input, is_ai=False)
        log_message("user", user_input)
        self.entry_var.set("")
        if self.suggestion_box:
            self.suggestion_box.destroy()
            self.suggestion_box = None
        if user_input.lower() in ["exit", "quit"]:
            self.root.quit()
            return
        self.show_typing_indicator()
        threading.Thread(target=self.handle_command, args=(user_input,)).start()

    def check_slash(self, event=None):
        value = self.entry.get()
        if value.startswith("/"):
            if not self.suggestion_box:
                self.suggestion_box = Toplevel(self.root)
                self.suggestion_box.wm_overrideredirect(True)
                self.suggestion_box.geometry(f"300x180+{self.entry.winfo_rootx()}+{self.entry.winfo_rooty()-180}")
                lb = Listbox(self.suggestion_box, font=("Segoe UI", 11), bg="#eaf0fa")
                lb.pack(fill=tk.BOTH, expand=True)
                for cmd in self.COMMANDS:
                    lb.insert(tk.END, cmd)
                lb.bind("<Double-Button-1>", lambda e: self.select_command(lb))
                lb.bind("<Return>", lambda e: self.select_command(lb))
                lb.focus_set()
                self.suggestion_box.lift()
            else:
                lb = self.suggestion_box.winfo_children()[0]
                lb.delete(0, tk.END)
                for cmd in self.COMMANDS:
                    if cmd.startswith(value):
                        lb.insert(tk.END, cmd)
        elif self.suggestion_box:
            self.suggestion_box.destroy()
            self.suggestion_box = None

    def select_command(self, lb):
        selection = lb.curselection()
        if selection:
            cmd = lb.get(selection[0])
            self.entry.delete(0, tk.END)
            self.entry.insert(0, cmd)
        if self.suggestion_box:
            self.suggestion_box.destroy()
            self.suggestion_box = None

    def handle_command(self, user_input):
        global todos, reminders, notes, habits
        time.sleep(0.5)  # Simulate typing delay
        self.hide_typing_indicator()
        if user_input.startswith("/addtodo "):
            todo = user_input[len("/addtodo "):].strip()
            if todo:
                todos.append(todo)
                save_data()
                self.append_chat("AI", "To-do added.", is_ai=True)
                log_message("ai", "To-do added.")
            else:
                self.append_chat("AI", "Please provide a to-do item.", is_ai=True)
                log_message("ai", "Please provide a to-do item.")
        elif user_input.startswith("/addnote "):
            try:
                parts = user_input[len("/addnote "):].split(";")
                title = parts[0].strip()
                tags = [t.strip() for t in parts[1].split(",")] if len(parts) > 1 else []
                content = parts[2].strip() if len(parts) > 2 else ""
                notes.append({"title": title, "tags": tags, "content": content})
                self.append_chat("AI", f"Note '{title}' added.", is_ai=True)
                log_message("ai", f"Note '{title}' added.")
            except Exception:
                self.append_chat("AI", "Format: /addnote title;tag1,tag2;content", is_ai=True)
                log_message("ai", "Format: /addnote title;tag1,tag2;content")
        elif user_input == "/notes":
            if not notes:
                self.append_chat("AI", "No notes yet.", is_ai=True)
                log_message("ai", "No notes yet.")
            else:
                msg = "\n\n".join([f"{n['title']} [{', '.join(n['tags'])}]:\n{n['content']}" for n in notes])
                self.append_chat("AI", f"Your Notes:\n{msg}", is_ai=True)
                log_message("ai", f"Your Notes:\n{msg}")
        elif user_input.startswith("/addhabit "):
            name = user_input[len("/addhabit "):].strip()
            if name:
                habits.append({"name": name, "streak": 0, "history": []})
                self.append_chat("AI", f"Habit '{name}' added.", is_ai=True)
                log_message("ai", f"Habit '{name}' added.")
            else:
                self.append_chat("AI", "Please provide a habit name.", is_ai=True)
                log_message("ai", "Please provide a habit name.")
        elif user_input == "/habits":
            if not habits:
                self.append_chat("AI", "No habits yet.", is_ai=True)
                log_message("ai", "No habits yet.")
            else:
                msg = "\n".join([f"{h['name']}: {h['streak']} day streak" for h in habits])
                self.append_chat("AI", f"Your Habits:\n{msg}", is_ai=True)
                log_message("ai", f"Your Habits:\n{msg}")
        elif user_input == "/report":
            self.show_report()
        elif user_input == "/attach":
            self.attach_file()
        elif user_input == "/theme":
            self.toggle_theme()
            self.append_chat("AI", "Theme toggled.", is_ai=True)
            log_message("ai", "Theme toggled.")
        elif user_input == "/suggest":
            suggestion = self.get_ai_suggestion()
            self.append_chat("AI", suggestion, is_ai=True)
            log_message("ai", suggestion)
        elif user_input == "/export":
            self.export_data()
            self.append_chat("AI", "Data exported.", is_ai=True)
            log_message("ai", "Data exported.")
        elif user_input.startswith("/sports "):
            league = user_input[len("/sports "):].strip()
            self.get_sports_scores(league)
        else:
            answer = ask_openai(user_input)
            self.append_chat("AI", answer, is_ai=True)
            log_message("ai", answer)
    # STYLE: Typing indicator as animated dots in assistant bubble
    def show_typing_indicator(self):
        if self.typing_indicator:
            self.hide_typing_indicator()
        self.typing_indicator = tk.Label(self.transcript_inner, text="AI is typing", font=("Segoe UI", 12), bg="#EEF2FF", fg="#6B7280", padx=14, pady=10, relief=tk.FLAT, bd=0, highlightthickness=1, highlightbackground="#C7D2FE")
        self.typing_indicator.pack(anchor="w", padx=26, pady=(8,2))
        self.animate_dots(0)

    def animate_dots(self, count):
        if not self.typing_indicator:
            return
        dots = "." * ((count % 3) + 1)
        self.typing_indicator.config(text=f"AI is typing{dots}")
        self.typing_indicator.after(350, lambda: self.animate_dots(count+1))

    def hide_typing_indicator(self):
        if self.typing_indicator:
            self.typing_indicator.destroy()
            self.typing_indicator = None

if __name__ == "__main__":
    load_data()
    root = tk.Tk()
    app = ChatBotGUI(root)
    root.mainloop()
