import csv
import os
import tkinter as tk
from tkinter import ttk
import customtkinter as ctk

FILENAME = "expenses.csv"
FIELDS = ["date", "amount", "category", "note"]

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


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


class ExpenseApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Expense Tracker")
        self.geometry("860x640")
        self.expenses = load_expenses()

        # ---- Header ----
        ctk.CTkLabel(
            self, text="Expense Tracker", font=ctk.CTkFont(size=26, weight="bold")
        ).pack(pady=(18, 4))
        self.summary_label = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=14))
        self.summary_label.pack(pady=(0, 10))

        # ---- Form card ----
        form = ctk.CTkFrame(self, corner_radius=12)
        form.pack(fill="x", padx=20, pady=8)

        self.date_entry = ctk.CTkEntry(form, placeholder_text="Date (YYYY-MM-DD)", width=160)
        self.amount_entry = ctk.CTkEntry(form, placeholder_text="Amount", width=110)
        self.category_entry = ctk.CTkEntry(form, placeholder_text="Category", width=140)
        self.note_entry = ctk.CTkEntry(form, placeholder_text="Note", width=200)

        self.date_entry.grid(row=0, column=0, padx=8, pady=14)
        self.amount_entry.grid(row=0, column=1, padx=8, pady=14)
        self.category_entry.grid(row=0, column=2, padx=8, pady=14)
        self.note_entry.grid(row=0, column=3, padx=8, pady=14)
        ctk.CTkButton(form, text="Add", width=80, command=self.add_expense).grid(
            row=0, column=4, padx=8, pady=14
        )

        self.error_label = ctk.CTkLabel(self, text="", text_color="#ff6b6b")
        self.error_label.pack()

        # ---- Table card ----
        table_card = ctk.CTkFrame(self, corner_radius=12)
        table_card.pack(fill="both", expand=True, padx=20, pady=8)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Treeview",
            background="#2b2b2b",
            foreground="white",
            fieldbackground="#2b2b2b",
            rowheight=28,
            borderwidth=0,
        )
        style.configure(
            "Treeview.Heading", background="#1f6aa5", foreground="white", relief="flat"
        )
        style.map("Treeview", background=[("selected", "#1f6aa5")])

        self.table = ttk.Treeview(table_card, columns=FIELDS, show="headings", height=8)
        for field in FIELDS:
            self.table.heading(field, text=field.capitalize())
            self.table.column(field, width=150)
        self.table.pack(fill="both", expand=True, padx=10, pady=10)

        # ---- Monthly totals card ----
        totals = ctk.CTkFrame(self, corner_radius=12)
        totals.pack(fill="x", padx=20, pady=(8, 20))

        ctk.CTkLabel(totals, text="Monthly totals", font=ctk.CTkFont(weight="bold")).grid(
            row=0, column=0, padx=12, pady=10
        )
        self.month_entry = ctk.CTkEntry(totals, placeholder_text="YYYY-MM", width=110)
        self.month_entry.grid(row=0, column=1, padx=8)
        ctk.CTkButton(totals, text="Show", width=80, command=self.show_totals).grid(
            row=0, column=2, padx=8
        )
        self.totals_label = ctk.CTkLabel(totals, text="", justify="left")
        self.totals_label.grid(row=1, column=0, columnspan=4, sticky="w", padx=12, pady=(0, 10))

        self.refresh_table()

    def refresh_table(self):
        for item in self.table.get_children():
            self.table.delete(item)
        for e in self.expenses:
            self.table.insert(
                "", "end",
                values=(e["date"], f"{e['amount']:.2f}", e["category"], e["note"]),
            )
        grand = sum(e["amount"] for e in self.expenses)
        self.summary_label.configure(
            text=f"{len(self.expenses)} expenses  |  Total spent: {grand:.2f}"
        )

    def add_expense(self):
        date = self.date_entry.get().strip()
        category = self.category_entry.get().strip()
        note = self.note_entry.get().strip()
        try:
            amount = float(self.amount_entry.get())
        except ValueError:
            self.error_label.configure(text="Amount must be a number, like 500")
            return
        if not date or not category:
            self.error_label.configure(text="Date and category are required")
            return
        self.error_label.configure(text="")
        self.expenses.append(
            {"date": date, "amount": amount, "category": category, "note": note}
        )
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
            self.totals_label.configure(text="No expenses for that month.")
            return
        lines = [f"{cat}: {amt:.2f}" for cat, amt in totals.items()]
        lines.append(f"Total: {sum(totals.values()):.2f}")
        self.totals_label.configure(text="\n".join(lines))


if __name__ == "__main__":
    app = ExpenseApp()
    app.mainloop()