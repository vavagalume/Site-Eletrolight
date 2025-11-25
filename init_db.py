import sqlite3
from datetime import datetime

# Cria ou conecta ao banco de dados
conn = sqlite3.connect('database.db')

# Criação das tabelas com campo de data
conn.execute('''
CREATE TABLE IF NOT EXISTS entradas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    descricao TEXT NOT NULL,
    valor REAL NOT NULL,
    data TEXT DEFAULT (date('now'))
)
''')

conn.execute('''
CREATE TABLE IF NOT EXISTS saidas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    descricao TEXT NOT NULL,
    valor REAL NOT NULL,
    data TEXT DEFAULT (date('now'))
)
''')

conn.commit()
conn.close()
print("✅ Banco de dados atualizado com campo de data!")
