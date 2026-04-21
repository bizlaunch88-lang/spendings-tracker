"""
Simple Spending Tracker desktop app.

Features:
- Add expenses (amount, category, date, note)
- Set category budgets
- Warning popup when monthly category budget is exceeded
- Dashboard charts:
  - Bar chart: spending by category
  - Line chart: daily spending over time
"""

from datetime import datetime
import tkinter.messagebox as messagebox

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from tkcalendar import Calendar

import database


class SpendingTrackerApp(ctk.CTk):
    """Main application window and UI logic."""

    def __init__(self):
        super().__init__()

        self.title("Spending Tracker")
        self.geometry("1100x700")

        # Choose a default theme for a modern look.
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")

        # Ensure database tables are ready before interacting with data.
        database.init_db()

        # Preset expense categories and currently selected value.
        self.categories = ["Essen", "Vergnügung", "Subscriptions"]
        self.selected_category = None
        self.selected_budget_category = None

        # Default selected date for new expenses.
        self.selected_date = datetime.today().strftime("%Y-%m-%d")

        self._build_ui()
        self.refresh_charts()

    def _build_ui(self):
        """Create and place all UI widgets."""
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Left panel: forms.
        form_panel = ctk.CTkFrame(self, corner_radius=12)
        form_panel.grid(row=0, column=0, sticky="nsw", padx=12, pady=12)

        # Right panel: charts.
        chart_panel = ctk.CTkFrame(self, corner_radius=12)
        chart_panel.grid(row=0, column=1, sticky="nsew", padx=(0, 12), pady=12)
        chart_panel.grid_rowconfigure(0, weight=1)
        chart_panel.grid_columnconfigure(0, weight=1)

        # ---------- Expense Form ----------
        expense_title = ctk.CTkLabel(form_panel, text="Add Expense", font=("Arial", 18, "bold"))
        expense_title.pack(padx=12, pady=(14, 8), anchor="w")

        self.amount_entry = self._labeled_entry(form_panel, "Amount")
        self._build_category_selector(form_panel)
        self._build_date_picker(form_panel)
        self.note_entry = self._labeled_entry(form_panel, "Note")

        add_expense_btn = ctk.CTkButton(
            form_panel,
            text="Save Expense",
            command=self.add_expense,
        )
        add_expense_btn.pack(fill="x", padx=12, pady=(8, 14))

        # ---------- Budget Form ----------
        budget_title = ctk.CTkLabel(form_panel, text="Set Category Budget", font=("Arial", 18, "bold"))
        budget_title.pack(padx=12, pady=(8, 8), anchor="w")

        self._build_budget_category_selector(form_panel)
        self.budget_limit_entry = self._labeled_entry(form_panel, "Budget Limit")

        set_budget_btn = ctk.CTkButton(
            form_panel,
            text="Save Budget",
            command=self.save_budget,
        )
        set_budget_btn.pack(fill="x", padx=12, pady=(8, 14))

        self.budget_info_label = ctk.CTkLabel(
            form_panel,
            text="Current budgets: none",
            justify="left",
            wraplength=280,
        )
        self.budget_info_label.pack(fill="x", padx=12, pady=(0, 14))

        # ---------- Charts ----------
        self.figure = Figure(figsize=(8, 5), dpi=100)
        self.ax_bar = self.figure.add_subplot(211)
        self.ax_line = self.figure.add_subplot(212)
        self.figure.tight_layout(pad=3.0)

        self.canvas = FigureCanvasTkAgg(self.figure, master=chart_panel)
        self.canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

        self.refresh_budget_label()

    def _build_category_selector(self, parent):
        """Create clickable preset category buttons for expense input."""
        label = ctk.CTkLabel(parent, text="Category")
        label.pack(fill="x", padx=12, pady=(4, 2))

        button_row = ctk.CTkFrame(parent, fg_color="transparent")
        button_row.pack(fill="x", padx=12, pady=(0, 6))
        button_row.grid_columnconfigure((0, 1, 2), weight=1)

        self.category_buttons = {}
        for index, category in enumerate(self.categories):
            button = ctk.CTkButton(
                button_row,
                text=category,
                command=lambda c=category: self._select_category(c),
            )
            button.grid(row=0, column=index, padx=4, sticky="ew")
            self.category_buttons[category] = button

        # Set a default selected category on app start.
        self._select_category(self.categories[0])

    def _select_category(self, category):
        """Store selected category and visually highlight the chosen button."""
        self.selected_category = category
        for name, button in self.category_buttons.items():
            if name == category:
                button.configure(fg_color=("green", "green4"), hover_color=("green3", "green3"))
            else:
                button.configure(fg_color=("gray75", "gray28"), hover_color=("gray65", "gray35"))

    def _build_budget_category_selector(self, parent):
        """Create preset budget category buttons plus an optional custom input."""
        label = ctk.CTkLabel(parent, text="Category")
        label.pack(fill="x", padx=12, pady=(4, 2))

        button_row = ctk.CTkFrame(parent, fg_color="transparent")
        button_row.pack(fill="x", padx=12, pady=(0, 6))
        button_row.grid_columnconfigure((0, 1, 2), weight=1)

        self.budget_category_buttons = {}
        for index, category in enumerate(self.categories):
            button = ctk.CTkButton(
                button_row,
                text=category,
                command=lambda c=category: self._select_budget_category(c),
            )
            button.grid(row=0, column=index, padx=4, sticky="ew")
            self.budget_category_buttons[category] = button

        # Budget can use preset category by default.
        self._select_budget_category(self.categories[0])

        custom_label = ctk.CTkLabel(parent, text="Or custom category (optional)")
        custom_label.pack(fill="x", padx=12, pady=(4, 2))
        self.budget_custom_category_entry = ctk.CTkEntry(parent)
        self.budget_custom_category_entry.pack(fill="x", padx=12, pady=(0, 6))

    def _select_budget_category(self, category):
        """Store selected budget category and highlight the chosen button."""
        self.selected_budget_category = category
        for name, button in self.budget_category_buttons.items():
            if name == category:
                button.configure(fg_color=("green", "green4"), hover_color=("green3", "green3"))
            else:
                button.configure(fg_color=("gray75", "gray28"), hover_color=("gray65", "gray35"))

    def _build_date_picker(self, parent):
        """Create date picker section with a button that opens calendar popup."""
        label = ctk.CTkLabel(parent, text="Date")
        label.pack(fill="x", padx=12, pady=(4, 2))

        date_row = ctk.CTkFrame(parent, fg_color="transparent")
        date_row.pack(fill="x", padx=12, pady=(0, 6))
        date_row.grid_columnconfigure(0, weight=1)

        self.date_display_label = ctk.CTkLabel(
            date_row,
            text=f"Selected: {self.selected_date}",
            anchor="w",
        )
        self.date_display_label.grid(row=0, column=0, sticky="w")

        pick_date_btn = ctk.CTkButton(
            date_row,
            text="Pick Date",
            width=110,
            command=self.open_date_picker,
        )
        pick_date_btn.grid(row=0, column=1, padx=(8, 0))

    def open_date_picker(self):
        """Open monthly calendar popup and update selected date on confirmation."""
        popup = ctk.CTkToplevel(self)
        popup.title("Select Date")
        popup.geometry("320x330")
        popup.grab_set()

        # tkcalendar calendar widget showing month view and date selection.
        calendar = Calendar(
            popup,
            selectmode="day",
            date_pattern="yyyy-mm-dd",
            year=int(self.selected_date.split("-")[0]),
            month=int(self.selected_date.split("-")[1]),
            day=int(self.selected_date.split("-")[2]),
        )
        calendar.pack(padx=10, pady=10, fill="both", expand=True)

        button_row = ctk.CTkFrame(popup, fg_color="transparent")
        button_row.pack(fill="x", padx=10, pady=(0, 10))
        button_row.grid_columnconfigure((0, 1), weight=1)

        def confirm_date():
            self.selected_date = calendar.get_date()
            self.date_display_label.configure(text=f"Selected: {self.selected_date}")
            popup.destroy()

        ctk.CTkButton(button_row, text="Confirm", command=confirm_date).grid(
            row=0, column=0, padx=(0, 6), sticky="ew"
        )
        ctk.CTkButton(button_row, text="Cancel", command=popup.destroy).grid(
            row=0, column=1, padx=(6, 0), sticky="ew"
        )

    def _labeled_entry(self, parent, label_text):
        """Helper to create a label + entry pair and return the entry widget."""
        label = ctk.CTkLabel(parent, text=label_text)
        label.pack(fill="x", padx=12, pady=(4, 2))

        entry = ctk.CTkEntry(parent)
        entry.pack(fill="x", padx=12, pady=(0, 6))
        return entry

    def add_expense(self):
        """Validate input, save expense, then update charts and budget warnings."""
        amount_text = self.amount_entry.get().strip()
        category = self.selected_category
        date_text = self.selected_date
        note = self.note_entry.get().strip()

        # Basic validation for beginner-friendly safety.
        if not amount_text or not category or not date_text:
            messagebox.showerror("Missing Data", "Please fill amount, category, and date.")
            return

        try:
            amount = float(amount_text)
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Amount", "Amount must be a positive number.")
            return

        try:
            parsed_date = datetime.strptime(date_text, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Invalid Date", "Date must follow YYYY-MM-DD format.")
            return

        database.add_expense(amount, category, date_text, note)
        self._warn_if_budget_exceeded(category, parsed_date.strftime("%Y-%m"))

        # Reset only fields users often change quickly.
        self.amount_entry.delete(0, "end")
        self.note_entry.delete(0, "end")
        self.amount_entry.focus()

        self.refresh_charts()

    def save_budget(self):
        """Validate and save category budget."""
        custom_category = self.budget_custom_category_entry.get().strip()
        category = custom_category if custom_category else self.selected_budget_category
        limit_text = self.budget_limit_entry.get().strip()

        if not category or not limit_text:
            messagebox.showerror("Missing Data", "Please fill category and budget limit.")
            return

        try:
            limit_amount = float(limit_text)
            if limit_amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Budget", "Budget limit must be a positive number.")
            return

        database.set_budget(category, limit_amount)
        messagebox.showinfo("Budget Saved", f"Budget for '{category}' set to {limit_amount:.2f}")

        self.budget_custom_category_entry.delete(0, "end")
        self.budget_limit_entry.delete(0, "end")
        self.refresh_budget_label()

    def _warn_if_budget_exceeded(self, category, year_month):
        """Show warning popup if monthly total is above category budget."""
        budgets = database.get_budgets()
        if category not in budgets:
            return

        limit_amount = budgets[category]
        total = database.get_total_for_category_in_month(category, year_month)

        if total > limit_amount:
            messagebox.showwarning(
                "Budget Exceeded",
                (
                    f"Budget exceeded for '{category}' in {year_month}\n"
                    f"Spent: {total:.2f}\n"
                    f"Limit: {limit_amount:.2f}"
                ),
            )

    def refresh_budget_label(self):
        """Display all budget limits on the left panel."""
        budgets = database.get_budgets()
        if not budgets:
            self.budget_info_label.configure(text="Current budgets: none")
            return

        lines = [f"- {category}: {limit:.2f}" for category, limit in budgets.items()]
        text = "Current budgets:\n" + "\n".join(lines)
        self.budget_info_label.configure(text=text)

    def refresh_charts(self):
        """Rebuild chart data from database and redraw the dashboard."""
        self.ax_bar.clear()
        self.ax_line.clear()

        # ----- Bar chart: spending by category -----
        category_rows = database.get_spending_by_category()
        if category_rows:
            categories = [row[0] for row in category_rows]
            totals = [row[1] for row in category_rows]
            self.ax_bar.bar(categories, totals)
            self.ax_bar.set_title("Spending by Category")
            self.ax_bar.set_ylabel("Amount")
            self.ax_bar.tick_params(axis="x", rotation=25)
        else:
            self.ax_bar.set_title("Spending by Category")
            self.ax_bar.text(0.5, 0.5, "No expense data yet", ha="center", va="center")
            self.ax_bar.set_xticks([])
            self.ax_bar.set_yticks([])

        # ----- Line chart: daily spending over time -----
        daily_rows = database.get_daily_spending()
        if daily_rows:
            dates = [row[0] for row in daily_rows]
            totals = [row[1] for row in daily_rows]
            self.ax_line.plot(dates, totals, marker="o")
            self.ax_line.set_title("Daily Spending Over Time")
            self.ax_line.set_xlabel("Date")
            self.ax_line.set_ylabel("Amount")
            self.ax_line.tick_params(axis="x", rotation=25)
        else:
            self.ax_line.set_title("Daily Spending Over Time")
            self.ax_line.text(0.5, 0.5, "No expense data yet", ha="center", va="center")
            self.ax_line.set_xticks([])
            self.ax_line.set_yticks([])

        self.figure.tight_layout(pad=2.0)
        self.canvas.draw()
        self.refresh_budget_label()


if __name__ == "__main__":
    app = SpendingTrackerApp()
    app.mainloop()
