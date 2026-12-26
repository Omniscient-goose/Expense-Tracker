import csv
import json
import os
import shutil
from datetime import date, datetime
from tkinter import ttk, filedialog

import customtkinter as ctk
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

DATA_FILE = "ultimate_data.json"
OLD_CSV = "expenses.csv"
COLUMNS = ["date", "type", "amount", "account", "category", "tags", "payment", "note", "recurring"]
TYPES = ["expense", "income", "transfer"]
PAYMENTS = ["cash", "card", "eft", "mobile", "other"]
CURRENCIES = ["R", "$", "EUR", "GBP", "KES", "NGN"]


def default_data():
    return {
        "entries": [],
        "budgets": {},
        "goals": [],
        "accounts": ["Main", "Savings", "Cash"],
        "settings": {"currency": "R", "theme": "dark"},
        "last_recurring_month": "",
    }


def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
        base = default_data()
        for k, v in base.items():
            data.setdefault(k, v)
        return data
    data = default_data()
    if os.path.exists(OLD_CSV):
        with open(OLD_CSV, "r") as f:
            for row in csv.DictReader(f):
                data["entries"].append({
                    "date": row["date"], "type": "expense",
                    "amount": float(row["amount"]), "account": "Main",
                    "category": row["category"], "tags": "", "payment": "other",
                    "note": row["note"], "recurring": False,
                })
    return data


def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.data = load_data()
        ctk.set_appearance_mode(self.data["settings"]["theme"])
        ctk.set_default_color_theme("blue")
        self.title("Expense Tracker Ultimate")
        self.geometry("1240x820")
        self.editing_index = None
        self.undo_stack = []
        self.sort_col = "date"
        self.sort_rev = True
        self.apply_recurring()
        self.build_ui()
        self.refresh_all()

    @property
    def cur(self):
        return self.data["settings"]["currency"]

    def money(self, x):
        return f"{self.cur}{x:,.2f}"

    def push_undo(self):
        self.undo_stack.append(json.dumps(self.data))
        if len(self.undo_stack) > 30:
            self.undo_stack.pop(0)

    def undo(self):
        if not self.undo_stack:
            self.say("Nothing to undo")
            return
        self.data = json.loads(self.undo_stack.pop())
        save_data(self.data)
        self.say("Undone", ok=True)
        self.refresh_all()

    def say(self, text, ok=False):
        self.msg.configure(text=text, text_color="#5cd68a" if ok else "#ff6b6b")

    def apply_recurring(self):
        this_month = date.today().strftime("%Y-%m")
        if self.data["last_recurring_month"] == this_month:
            return
        seen = set()
        for t in list(self.data["entries"]):
            if not t.get("recurring"):
                continue
            key = (t["category"], t["note"], t["amount"], t["type"], t["account"])
            if key in seen:
                continue
            seen.add(key)
            if not t["date"].startswith(this_month):
                new = dict(t)
                new["date"] = this_month + t["date"][7:]
                self.data["entries"].append(new)
        self.data["last_recurring_month"] = this_month
        save_data(self.data)

    def build_ui(self):
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=20, pady=(12, 4))
        ctk.CTkLabel(top, text="Expense Tracker Ultimate",
                     font=ctk.CTkFont(size=24, weight="bold")).pack(side="left")
        self.theme_sw = ctk.CTkSwitch(top, text="Dark mode", command=self.toggle_theme)
        if self.data["settings"]["theme"] == "dark":
            self.theme_sw.select()
        self.theme_sw.pack(side="right", padx=8)
        self.cur_m = ctk.CTkOptionMenu(top, values=CURRENCIES, width=80, command=self.set_currency)
        self.cur_m.set(self.cur)
        self.cur_m.pack(side="right", padx=8)

        dash = ctk.CTkFrame(self, fg_color="transparent")
        dash.pack(fill="x", padx=20)
        self.income_lbl = self.card(dash, "Income")
        self.spent_lbl = self.card(dash, "Spent")
        self.balance_lbl = self.card(dash, "Balance")
        self.count_lbl = self.card(dash, "Entries")
        self.avg_lbl = self.card(dash, "Avg expense")

        form = ctk.CTkFrame(self, corner_radius=12)
        form.pack(fill="x", padx=20, pady=8)
        self.date_e = ctk.CTkEntry(form, placeholder_text="YYYY-MM-DD", width=110)
        self.type_m = ctk.CTkOptionMenu(form, values=TYPES, width=90)
        self.amount_e = ctk.CTkEntry(form, placeholder_text="Amount", width=90)
        self.acct_m = ctk.CTkOptionMenu(form, values=self.data["accounts"], width=100)
        self.cat_e = ctk.CTkEntry(form, placeholder_text="Category", width=110)
        self.tags_e = ctk.CTkEntry(form, placeholder_text="tags, comma", width=110)
        self.pay_m = ctk.CTkOptionMenu(form, values=PAYMENTS, width=90)
        self.note_e = ctk.CTkEntry(form, placeholder_text="Note", width=150)
        self.rec_var = ctk.BooleanVar(value=False)
        self.rec_c = ctk.CTkCheckBox(form, text="Repeat", variable=self.rec_var, width=70)
        widgets = [self.date_e, self.type_m, self.amount_e, self.acct_m, self.cat_e,
                   self.tags_e, self.pay_m, self.note_e, self.rec_c]
        for i, w in enumerate(widgets):
            w.grid(row=0, column=i, padx=4, pady=12)
        self.save_btn = ctk.CTkButton(form, text="Add", width=70, command=self.save_entry)
        self.save_btn.grid(row=0, column=len(widgets), padx=6)

        self.msg = ctk.CTkLabel(self, text="")
        self.msg.pack()

        self.build_table_area()
        self.build_side_panel()
        self.build_goals_panel()

    def card(self, parent, title):
        f = ctk.CTkFrame(parent, corner_radius=12)
        f.pack(side="left", expand=True, fill="x", padx=4)
        ctk.CTkLabel(f, text=title).pack(pady=(8, 0))
        lbl = ctk.CTkLabel(f, text="0", font=ctk.CTkFont(size=20, weight="bold"))
        lbl.pack(pady=(0, 8))
        return lbl

    def toggle_theme(self):
        mode = "dark" if self.theme_sw.get() else "light"
        self.data["settings"]["theme"] = mode
        ctk.set_appearance_mode(mode)
        save_data(self.data)
        self.refresh_all()

    def set_currency(self, value):
        self.data["settings"]["currency"] = value
        save_data(self.data)
        self.refresh_all()

    def build_table_area(self):
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=20)
        self.search_e = ctk.CTkEntry(bar, placeholder_text="Search note, category or tag", width=220)
        self.month_e = ctk.CTkEntry(bar, placeholder_text="Month YYYY-MM", width=120)
        self.catf_e = ctk.CTkEntry(bar, placeholder_text="Category", width=110)
        self.tagf_e = ctk.CTkEntry(bar, placeholder_text="Tag", width=90)
        self.acctf_m = ctk.CTkOptionMenu(bar, values=["All accounts"] + self.data["accounts"], width=120)
        self.typef_m = ctk.CTkOptionMenu(bar, values=["All types"] + TYPES, width=100)
        for i, w in enumerate([self.search_e, self.month_e, self.catf_e, self.tagf_e, self.acctf_m, self.typef_m]):
            w.grid(row=0, column=i, padx=3)
        ctk.CTkButton(bar, text="Apply", width=60, command=self.refresh_all).grid(row=0, column=6, padx=3)
        ctk.CTkButton(bar, text="Clear", width=60, fg_color="gray30", command=self.clear_filters).grid(row=0, column=7, padx=3)

        mid = ctk.CTkFrame(self, fg_color="transparent")
        mid.pack(fill="both", expand=True, padx=20, pady=8)
        left = ctk.CTkFrame(mid, corner_radius=12)
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))

        style = ttk.Style()
        style.theme_use("clam")
        dark = self.data["settings"]["theme"] == "dark"
        bg = "#2b2b2b" if dark else "#f2f2f2"
        fg = "white" if dark else "black"
        style.configure("Treeview", background=bg, foreground=fg, fieldbackground=bg, rowheight=26, borderwidth=0)
        style.configure("Treeview.Heading", background="#1f6aa5", foreground="white", relief="flat")
        style.map("Treeview", background=[("selected", "#1f6aa5")])

        self.table = ttk.Treeview(left, columns=COLUMNS, show="headings", height=11)
        widths = {"date": 90, "type": 70, "amount": 80, "account": 80, "category": 90,
                  "tags": 90, "payment": 70, "note": 140, "recurring": 70}
        for c in COLUMNS:
            self.table.heading(c, text=c.capitalize(), command=lambda col=c: self.sort_by(col))
            self.table.column(c, width=widths[c])
        self.table.pack(fill="both", expand=True, padx=8, pady=8)

        btns = ctk.CTkFrame(left, fg_color="transparent")
        btns.pack(pady=(0, 8))
        actions = [
            ("Edit", self.edit_selected, None),
            ("Delete", self.delete_selected, "#b03a3a"),
            ("Duplicate", self.duplicate_selected, None),
            ("Undo", self.undo, "gray30"),
            ("Export CSV", self.export_csv, "gray30"),
            ("Export JSON", self.export_json, "gray30"),
            ("Backup", self.backup, "gray30"),
            ("Restore", self.restore, "gray30"),
        ]
        for i, (label, cmd, colour) in enumerate(actions):
            kw = {"fg_color": colour} if colour else {}
            ctk.CTkButton(btns, text=label, width=84, command=cmd, **kw).grid(row=0, column=i, padx=3)

        self.right = ctk.CTkFrame(mid, corner_radius=12, width=400)
        self.right.pack(side="right", fill="y")

    def filtered(self):
        q = self.search_e.get().strip().lower()
        m = self.month_e.get().strip()
        c = self.catf_e.get().strip().lower()
        tg = self.tagf_e.get().strip().lower()
        ac = self.acctf_m.get()
        ty = self.typef_m.get()
        out = []
        for i, e in enumerate(self.data["entries"]):
            if m and not e["date"].startswith(m):
                continue
            if c and e["category"].lower() != c:
                continue
            if tg and tg not in e.get("tags", "").lower():
                continue
            if ac != "All accounts" and e["account"] != ac:
                continue
            if ty != "All types" and e["type"] != ty:
                continue
            blob = (e["note"] + " " + e["category"] + " " + e.get("tags", "")).lower()
            if q and q not in blob:
                continue
            out.append((i, e))
        out.sort(key=lambda p: p[1].get(self.sort_col, ""), reverse=self.sort_rev)
        return out

    def sort_by(self, col):
        if self.sort_col == col:
            self.sort_rev = not self.sort_rev
        else:
            self.sort_col, self.sort_rev = col, False
        self.refresh_all()

    def clear_filters(self):
        for w in (self.search_e, self.month_e, self.catf_e, self.tagf_e):
            w.delete(0, "end")
        self.acctf_m.set("All accounts")
        self.typef_m.set("All types")
        self.refresh_all()

    def save_entry(self):
        d = self.date_e.get().strip() or date.today().isoformat()
        cat = self.cat_e.get().strip()
        try:
            amt = float(self.amount_e.get())
        except ValueError:
            self.say("Amount must be a number, like 500")
            return
        try:
            datetime.strptime(d, "%Y-%m-%d")
        except ValueError:
            self.say("Date must look like 2026-12-25")
            return
        if not cat:
            self.say("Category is required")
            return
        entry = {"date": d, "type": self.type_m.get(), "amount": amt,
                 "account": self.acct_m.get(), "category": cat,
                 "tags": self.tags_e.get().strip(), "payment": self.pay_m.get(),
                 "note": self.note_e.get().strip(), "recurring": self.rec_var.get()}
        self.push_undo()
        if self.editing_index is None:
            self.data["entries"].append(entry)
        else:
            self.data["entries"][self.editing_index] = entry
            self.editing_index = None
            self.save_btn.configure(text="Add")
        save_data(self.data)
        for w in (self.date_e, self.amount_e, self.cat_e, self.tags_e, self.note_e):
            w.delete(0, "end")
        self.rec_var.set(False)
        self.say("Saved", ok=True)
        self.refresh_all()

    def selected_index(self):
        sel = self.table.selection()
        if not sel:
            self.say("Click a row first")
            return None
        return int(sel[0])

    def delete_selected(self):
        i = self.selected_index()
        if i is None:
            return
        self.push_undo()
        del self.data["entries"][i]
        save_data(self.data)
        self.say("Deleted. Press Undo to bring it back", ok=True)
        self.refresh_all()

    def duplicate_selected(self):
        i = self.selected_index()
        if i is None:
            return
        self.push_undo()
        copy = dict(self.data["entries"][i])
        copy["date"] = date.today().isoformat()
        self.data["entries"].append(copy)
        save_data(self.data)
        self.refresh_all()

    def edit_selected(self):
        i = self.selected_index()
        if i is None:
            return
        e = self.data["entries"][i]
        for w, v in ((self.date_e, e["date"]), (self.amount_e, str(e["amount"])),
                     (self.cat_e, e["category"]), (self.tags_e, e.get("tags", "")),
                     (self.note_e, e["note"])):
            w.delete(0, "end")
            w.insert(0, v)
        self.type_m.set(e["type"])
        self.acct_m.set(e["account"])
        self.pay_m.set(e.get("payment", "other"))
        self.rec_var.set(e.get("recurring", False))
        self.editing_index = i
        self.save_btn.configure(text="Save")
        self.say("Editing: change the fields, then press Save", ok=True)

    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="expenses_export.csv")
        if not path:
            return
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS)
            w.writeheader()
            for _, e in self.filtered():
                w.writerow({k: e.get(k, "") for k in COLUMNS})
        self.say("CSV exported", ok=True)

    def export_json(self):
        path = filedialog.asksaveasfilename(defaultextension=".json", initialfile="expenses_export.json")
        if not path:
            return
        with open(path, "w") as f:
            json.dump([e for _, e in self.filtered()], f, indent=2)
        self.say("JSON exported", ok=True)

    def backup(self):
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = filedialog.asksaveasfilename(defaultextension=".json", initialfile=f"backup_{stamp}.json")
        if not path:
            return
        shutil.copy(DATA_FILE, path)
        self.say("Backup saved", ok=True)

    def restore(self):
        path = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if not path:
            return
        try:
            with open(path, "r") as f:
                restored = json.load(f)
            if "entries" not in restored:
                raise ValueError
        except Exception:
            self.say("That file is not a valid backup")
            return
        self.push_undo()
        base = default_data()
        for k, v in base.items():
            restored.setdefault(k, v)
        self.data = restored
        save_data(self.data)
        self.say("Backup restored", ok=True)
        self.refresh_all()

    def build_side_panel(self):
        self.chart_kind = ctk.CTkSegmentedButton(
            self.right, values=["Pie", "Bar", "Line"], command=lambda _: self.draw_chart())
        self.chart_kind.set("Pie")
        self.chart_kind.pack(pady=(8, 2))
        dark = self.data["settings"]["theme"] == "dark"
        self.fig = Figure(figsize=(3.9, 3.0), dpi=100, facecolor="#2b2b2b" if dark else "#f2f2f2")
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.right)
        self.canvas.get_tk_widget().pack(padx=6, pady=4)

        ctk.CTkLabel(self.right, text="Budgets", font=ctk.CTkFont(weight="bold")).pack(pady=(6, 0))
        row = ctk.CTkFrame(self.right, fg_color="transparent")
        row.pack()
        self.bcat_e = ctk.CTkEntry(row, placeholder_text="Category", width=110)
        self.blim_e = ctk.CTkEntry(row, placeholder_text="Limit", width=80)
        self.bcat_e.grid(row=0, column=0, padx=3)
        self.blim_e.grid(row=0, column=1, padx=3)
        ctk.CTkButton(row, text="Set", width=50, command=self.set_budget).grid(row=0, column=2, padx=3)
        self.bud_lbl = ctk.CTkLabel(self.right, text="", justify="left")
        self.bud_lbl.pack(pady=4, padx=8, anchor="w")

    def build_goals_panel(self):
        ctk.CTkLabel(self.right, text="Savings goals", font=ctk.CTkFont(weight="bold")).pack(pady=(6, 0))
        row = ctk.CTkFrame(self.right, fg_color="transparent")
        row.pack()
        self.gname_e = ctk.CTkEntry(row, placeholder_text="Goal", width=110)
        self.gtarget_e = ctk.CTkEntry(row, placeholder_text="Target", width=80)
        self.gname_e.grid(row=0, column=0, padx=3)
        self.gtarget_e.grid(row=0, column=1, padx=3)
        ctk.CTkButton(row, text="Add", width=50, command=self.add_goal).grid(row=0, column=2, padx=3)
        self.goals_box = ctk.CTkFrame(self.right, fg_color="transparent")
        self.goals_box.pack(fill="x", padx=8, pady=4)

    def set_budget(self):
        cat = self.bcat_e.get().strip()
        try:
            lim = float(self.blim_e.get())
        except ValueError:
            self.say("Limit must be a number")
            return
        if not cat:
            return
        self.push_undo()
        self.data["budgets"][cat] = lim
        save_data(self.data)
        self.bcat_e.delete(0, "end")
        self.blim_e.delete(0, "end")
        self.refresh_all()

    def add_goal(self):
        name = self.gname_e.get().strip()
        try:
            target = float(self.gtarget_e.get())
        except ValueError:
            self.say("Target must be a number")
            return
        if not name:
            return
        self.push_undo()
        self.data["goals"].append({"name": name, "target": target})
        save_data(self.data)
        self.gname_e.delete(0, "end")
        self.gtarget_e.delete(0, "end")
        self.refresh_all()

    def draw_chart(self):
        rows = [e for _, e in self.filtered()]
        dark = self.data["settings"]["theme"] == "dark"
        fg = "white" if dark else "black"
        face = "#2b2b2b" if dark else "#f2f2f2"
        self.fig.set_facecolor(face)
        self.ax.clear()
        self.ax.set_facecolor(face)
        kind = self.chart_kind.get()

        if kind == "Pie":
            by_cat = {}
            for e in rows:
                if e["type"] == "expense":
                    by_cat[e["category"]] = by_cat.get(e["category"], 0) + e["amount"]
            if by_cat:
                self.ax.pie(list(by_cat.values()), labels=list(by_cat.keys()),
                            autopct="%1.0f%%", textprops={"color": fg})
            else:
                self.ax.text(0.5, 0.5, "No expenses yet", color=fg, ha="center", va="center")
                self.ax.axis("off")
        else:
            by_month = {}
            for e in rows:
                m = e["date"][:7]
                inc, exp = by_month.get(m, (0, 0))
                if e["type"] == "income":
                    inc += e["amount"]
                elif e["type"] == "expense":
                    exp += e["amount"]
                by_month[m] = (inc, exp)
            months = sorted(by_month)
            if months:
                inc = [by_month[m][0] for m in months]
                exp = [by_month[m][1] for m in months]
                if kind == "Bar":
                    x = range(len(months))
                    self.ax.bar([i - 0.2 for i in x], inc, width=0.4, label="Income", color="#5cd68a")
                    self.ax.bar([i + 0.2 for i in x], exp, width=0.4, label="Spent", color="#ff6b6b")
                    self.ax.set_xticks(list(x))
                    self.ax.set_xticklabels(months, rotation=45, color=fg, fontsize=8)
                else:
                    self.ax.plot(months, inc, label="Income", color="#5cd68a", marker="o")
                    self.ax.plot(months, exp, label="Spent", color="#ff6b6b", marker="o")
                    self.ax.tick_params(axis="x", rotation=45, labelsize=8)
                self.ax.tick_params(colors=fg)
                self.ax.legend(facecolor=face, labelcolor=fg)
            else:
                self.ax.text(0.5, 0.5, "No data yet", color=fg, ha="center", va="center")
                self.ax.axis("off")
        self.fig.tight_layout()
        self.canvas.draw()

    def refresh_all(self):
        rows = self.filtered()
        for item in self.table.get_children():
            self.table.delete(item)
        for i, e in rows:
            self.table.insert("", "end", iid=str(i), values=(
                e["date"], e["type"], f"{e['amount']:.2f}", e["account"], e["category"],
                e.get("tags", ""), e.get("payment", ""), e["note"],
                "yes" if e.get("recurring") else ""))

        income = sum(e["amount"] for _, e in rows if e["type"] == "income")
        expenses = [e["amount"] for _, e in rows if e["type"] == "expense"]
        spent = sum(expenses)
        self.income_lbl.configure(text=self.money(income))
        self.spent_lbl.configure(text=self.money(spent))
        self.balance_lbl.configure(text=self.money(income - spent),
                                   text_color="#5cd68a" if income - spent >= 0 else "#ff6b6b")
        self.count_lbl.configure(text=str(len(rows)))
        self.avg_lbl.configure(text=self.money(spent / len(expenses)) if expenses else self.money(0))

        month = self.month_e.get().strip() or date.today().strftime("%Y-%m")
        month_spend = {}
        for e in self.data["entries"]:
            if e["type"] == "expense" and e["date"].startswith(month):
                month_spend[e["category"]] = month_spend.get(e["category"], 0) + e["amount"]
        lines = []
        for cat, lim in self.data["budgets"].items():
            used = month_spend.get(cat, 0)
            flag = "  OVER BUDGET" if used > lim else ""
            lines.append(f"{cat}: {self.money(used)} / {self.money(lim)}{flag}")
        self.bud_lbl.configure(text=(f"For {month}\n" + "\n".join(lines)) if lines else "No budgets set yet.")

        for w in self.goals_box.winfo_children():
            w.destroy()
        savings = sum(e["amount"] for e in self.data["entries"]
                      if e["type"] == "income") - sum(e["amount"] for e in self.data["entries"]
                                                      if e["type"] == "expense")
        for g in self.data["goals"]:
            pct = max(0.0, min(1.0, savings / g["target"])) if g["target"] else 0
            ctk.CTkLabel(self.goals_box, text=f"{g['name']}: {self.money(max(savings, 0))} / {self.money(g['target'])}").pack(anchor="w")
            bar = ctk.CTkProgressBar(self.goals_box)
            bar.set(pct)
            bar.pack(fill="x", pady=(0, 4))

        self.draw_chart()


if __name__ == "__main__":
    App().mainloop()