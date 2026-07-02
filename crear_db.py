import sqlite3

conn = sqlite3.connect("usuarios.db")
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario TEXT UNIQUE,
    password BLOB,
    rol TEXT
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario TEXT,
    accion TEXT,
    fecha INTEGER
)
""")

conn.commit()
conn.close()

print("Base de datos creada correctamente.")
