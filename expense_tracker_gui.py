import csv
import os
import tkinter as tk
from tkinter import ttk, messagebox

FILENAME = "expenses.csv"
FIELDS = ["date", "amount", "category", "note"]


def load_expenses():
    expenses = []
    if os.path.exists(FILENAME):
        with open(FILENAME, "r") as f:
            reader = csv.DictReader(f)
            for row in reader:
                expenses.append({
                    "date": row["date"],
                    "amount": float(row["amount"]),
                    "category": row["category"],
                    "note": row["note"],
                })
    return expenses


def save_expenses(expenses):
    with open(FILENAME, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(expenses)


class ExpenseApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Expense Tracker")
        self.root.geometry("720x560")
        self.expenses = load_expenses()

        # ---- Form ----
        form = ttk.LabelFrame(root, text="Add expense", padding=10)
        form.pack(fill="x", padx=10, pady=10)

        ttk.Label(form, text="Date (YYYY-MM-DD)").grid(row=0, column=0, sticky="w")
        ttk.Label(form, text="Amount").grid(row=0, column=1, sticky="w")
        ttk.Label(form, text="Category").grid(row=0, column=2, sticky="w")
        ttk.Label(form, text="Note").grid(row=0, column=3, sticky="w")

        self.date_entry = ttk.Entry(form, width=16)
        self.amount_entry = ttk.Entry(form, width=10)
        self.category_entry = ttk.Entry(form, width=14)
        self.note_entry = ttk.Entry(form, width=22)

        self.date_entry.grid(row=1, column=0, padx=4)
        self.amount_entry.grid(row=1, column=1, padx=4)
        self.category_entry.grid(row=1, column=2, padx=4)
        self.note_entry.grid(row=1, column=3, padx=4)

        ttk.Button(form, text="Add", command=self.add_expense).grid(row=1, column=4, padx=8)

        # ---- Expense table ----
        table_frame = ttk.LabelFrame(root, text="All expenses", padding=10)
        table_frame.pack(fill="both", expand=True, padx=10)

        self.table = ttk.Treeview(table_frame, columns=FIELDS, show="headings", height=8)
        for field in FIELDS:
            self.table.heading(field, text=field.capitalize())
            self.table.column(field, width=120)
        self.table.pack(fill="both", expand=True)

        # ---- Monthly totals ----
        totals_frame = ttk.LabelFrame(root, text="Monthly totals by category", padding=10)
        totals_frame.pack(fill="x", padx=10, pady=10)

        ttk.Label(totals_frame, text="Month (YYYY-MM)").grid(row=0, column=0)
        self.month_entry = ttk.Entry(totals_frame, width=12)
        self.month_entry.grid(row=0, column=1, padx=6)
        ttk.Button(totals_frame, text="Show totals", command=self.show_totals).grid(row=0, column=2)

        self.totals_label = ttk.Label(totals_frame, text="", justify="left")
        self.totals_label.grid(row=1, column=0, columnspan=3, sticky="w", pady=6)

        self.refresh_table()

    def refresh_table(self):
        for item in self.table.get_children():
            self.table.delete(item)
        for e in self.expenses:
            self.table.insert("", "end", values=(e["date"], f"{e['amount']:.2f}", e["category"], e["note"]))

    def add_expense(self):
        date = self.date_entry.get().strip()
        category = self.category_entry.get().strip()
        note = self.note_entry.get().strip()
        try:
            amount = float(self.amount_entry.get())
        except ValueError:
            messagebox.showerror("Error", "Amount must be a number, like 500")
            return
        if not date or not category:
            messagebox.showerror("Error", "Date and category are required")
            return
        self.expenses.append({"date": date, "amount": amount, "category": category, "note": note})
        save_expenses(self.expenses)
        self.refresh_table()
        for box in (self.date_entry, self.amount_entry, self.category_entry, self.note_entry):
            box.delete(0, "end")

    def show_totals(self):
        month = self.month_entry.get().strip()
        totals = {}
        for e in self.expenses:
            if e["date"].startswith(month):
                totals[e["category"]] = totals.get(e["category"], 0) + e["amount"]
        if not totals:
            self.totals_label.config(text="No expenses for that month.")
            return
        lines = [f"{cat}: {amt:.2f}" for cat, amt in totals.items()]
        lines.append(f"Total: {sum(totals.values()):.2f}")
        self.totals_label.config(text="\n".join(lines))


root = tk.Tk()
app = ExpenseApp(root)
root.mainloop()