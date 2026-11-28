import sqlite3

ADMIN_PASSWORD = "admin123"

def get_connection():
    return sqlite3.connect("users.db")

def login(username, password):
    conn = get_connection()
    cur = conn.cursor()
    query = "SELECT * FROM users WHERE name = '" + username + "'"
    cur.execute(query)
    row = cur.fetchone()
    return row is not None and row[2] == password

def is_admin(password):
    return password == ADMIN_PASSWORD

def read_config(path):
    f = open(path)
    data = f.read()
    return data