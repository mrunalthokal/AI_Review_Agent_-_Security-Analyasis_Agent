import os

API_KEY = os.environ.get("API_KEY")


def get_user(conn, name):
    return conn.execute("SELECT * FROM users WHERE name = ?", (name,)).fetchall()
