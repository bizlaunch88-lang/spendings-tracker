"""
Database helper functions for the spending tracker app.

This file handles all SQLite operations so the GUI code in main.py
can stay focused on user interface logic.
"""

import sqlite3

# SQLite file created in the same project folder.
DB_NAME = "spending_tracker.db"


def get_connection():
    """Create and return a new SQLite connection."""
    return sqlite3.connect(DB_NAME)


def init_db():
    """Create required tables if they do not already exist."""
    conn = get_connection()
    cursor = conn.cursor()

    # Table for expense records.
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            date TEXT NOT NULL,
            note TEXT
        )
        """
    )

    # Table for one budget limit per category.
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS budgets (
            category TEXT PRIMARY KEY,
            limit_amount REAL NOT NULL
        )
        """
    )

    conn.commit()
    conn.close()


def add_expense(amount, category, date, note):
    """Insert a new expense row."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO expenses (amount, category, date, note)
        VALUES (?, ?, ?, ?)
        """,
        (amount, category, date, note),
    )
    conn.commit()
    conn.close()


def get_all_expenses():
    """
    Return all expense rows for the "Ausgaben" list.
    Order: newest first by date, then newest id first.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id, amount, category, date, note
        FROM expenses
        ORDER BY date DESC, id DESC
        """
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


def update_expense(expense_id, amount, category, date, note):
    """Update an existing expense row by id."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE expenses
        SET amount = ?, category = ?, date = ?, note = ?
        WHERE id = ?
        """,
        (amount, category, date, note, expense_id),
    )
    conn.commit()
    conn.close()


def delete_expense(expense_id):
    """Delete an expense row by id."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    conn.close()


def set_budget(category, limit_amount):
    """
    Insert or update a budget for a category.
    If category already exists, update its limit.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO budgets (category, limit_amount)
        VALUES (?, ?)
        ON CONFLICT(category) DO UPDATE SET
            limit_amount = excluded.limit_amount
        """,
        (category, limit_amount),
    )
    conn.commit()
    conn.close()


def get_budgets():
    """Return all budgets as a dictionary: {category: limit_amount}."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT category, limit_amount FROM budgets ORDER BY category")
    rows = cursor.fetchall()
    conn.close()
    return {category: limit_amount for category, limit_amount in rows}


def get_total_for_category_in_month(category, year_month):
    """
    Return total expense for category in a month.
    year_month format: YYYY-MM (for example: 2026-04)
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT COALESCE(SUM(amount), 0)
        FROM expenses
        WHERE category = ? AND substr(date, 1, 7) = ?
        """,
        (category, year_month),
    )
    total = cursor.fetchone()[0]
    conn.close()
    return float(total)


def get_spending_by_category():
    """Return list of (category, total_amount) for bar chart."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT category, SUM(amount) AS total
        FROM expenses
        GROUP BY category
        ORDER BY total DESC
        """
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_daily_spending():
    """Return list of (date, total_amount) for line chart."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT date, SUM(amount) AS total
        FROM expenses
        GROUP BY date
        ORDER BY date
        """
    )
    rows = cursor.fetchall()
    conn.close()
    return rows
