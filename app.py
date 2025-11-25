from flask import Flask, render_template, request, redirect, url_for
import sqlite3
from datetime import datetime, date
import calendar

app = Flask(__name__)

# ===== Função para conectar ao banco de dados =====
def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn

# ===== Criação das tabelas =====
def init_db():
    conn = get_db_connection()
    conn.execute('''CREATE TABLE IF NOT EXISTS entradas (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        descricao TEXT NOT NULL,
                        valor REAL NOT NULL,
                        data TEXT NOT NULL
                    )''')
    conn.execute('''CREATE TABLE IF NOT EXISTS saidas (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        descricao TEXT NOT NULL,
                        valor REAL NOT NULL,
                        data TEXT NOT NULL
                    )''')
    conn.commit()
    conn.close()

# ===== Página inicial (Design Eletrolight) =====
@app.route('/')
def index():
    return render_template('index.html')

# ===== Registrar entrada =====
@app.route("/entrada", methods=["GET", "POST"])
def entrada():
    # 🚨 CORREÇÃO 1: Usando a função get_db_connection() em vez de sqlite3.connect diretamente
    conn = get_db_connection() 
    cursor = conn.cursor()

    if request.method == "POST":
        descricao = request.form["descricao"]
        # 🚨 CORREÇÃO 2: Conversão de valor para float, assim como na rota 'saida'
        try:
            valor = float(request.form["valor"])
        except ValueError:
            # Lidar com erro se o valor não for um número (opcional, mas recomendado)
            valor = 0.0
            
        data = request.form["data"]

        cursor.execute(
            "INSERT INTO entradas (descricao, valor, data) VALUES (?, ?, ?)",
            (descricao, valor, data)
        )
        conn.commit()
        conn.close()
        return redirect(url_for("entrada")) # Redirecionar após o POST
    
    # Se não for POST, busca e lista os dados
    cursor.execute("SELECT * FROM entradas ORDER BY data DESC")
    entradas = cursor.fetchall()
    conn.close()

    return render_template("entrada.html", entradas=entradas)

@app.route("/delete_entrada/<int:id>")
def delete_entrada(id):
    conn = get_db_connection() # Usando a função
    cursor = conn.cursor()

    cursor.execute("DELETE FROM entradas WHERE id = ?", (id,))
    conn.commit()
    conn.close()

    return redirect(url_for("entrada"))


# ===== Registrar saída (Código já estava correto) =====
@app.route('/saida', methods=['GET', 'POST'])
def saida():
    conn = get_db_connection()
    
    if request.method == 'POST':
        descricao = request.form['descricao']
        valor = float(request.form['valor'])
        data = request.form['data'] 
        
        conn.execute('INSERT INTO saidas (descricao, valor, data) VALUES (?, ?, ?)', 
                      (descricao, valor, data))
        conn.commit()
        conn.close()
        return redirect(url_for('saida'))

    saidas = conn.execute('SELECT * FROM saidas ORDER BY data DESC').fetchall()
    conn.close()
    
    return render_template('saida.html', saidas=saidas)

# ===== Deletar saída (Código já estava correto) =====
@app.route("/delete_saida/<int:id>")
def delete_saida(id):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM saidas WHERE id = ?", (id,))
    conn.commit()
    conn.close()

    return redirect(url_for("saida"))

# ===== Dashboard geral com filtro por dia com cards e gráficos (CORRIGIDO) =====
@app.route('/dashboard', methods=['GET']) 
# 🚨 CORREÇÃO 3: A função 'dashboard' estava sem a definição 'def' e indentada incorretamente
def dashboard(): 
    conn = get_db_connection()
    current_year = date.today().year
    
    # --- 1. CÁLCULO DE DADOS DO DIA  ---
    hoje = date.today().strftime('%Y-%m-%d')
    
    # Busca Entradas de Hoje
    entradas_hoje_db = conn.execute(
        "SELECT SUM(valor) FROM entradas WHERE data = ?", (hoje,)
    ).fetchone()[0]
    entradas_hoje = entradas_hoje_db if entradas_hoje_db is not None else 0.0

    # Busca Saídas de Hoje
    saidas_hoje_db = conn.execute(
        "SELECT SUM(valor) FROM saidas WHERE data = ?", (hoje,)
    ).fetchone()[0]
    saidas_hoje = saidas_hoje_db if saidas_hoje_db is not None else 0.0

    # Estrutura 'totais_hoje' formatada
    totais_hoje = {
        'entradas': f"{entradas_hoje:.2f}".replace('.', ','),
        'saidas': f"{saidas_hoje:.2f}".replace('.', ',')
    }

    # --- 2. CÁLCULO DE BALANÇO GERAL ---
    
    # Balanço Geral (Total)
    total_entradas_geral_db = conn.execute("SELECT SUM(valor) FROM entradas").fetchone()[0]
    total_saidas_geral_db = conn.execute("SELECT SUM(valor) FROM saidas").fetchone()[0]
    
    total_entradas_geral = total_entradas_geral_db if total_entradas_geral_db is not None else 0.0
    total_saidas_geral = total_saidas_geral_db if total_saidas_geral_db is not None else 0.0
    
    # Variáveis para os Cards (Lucro/Balanço Total)
    lucro_mensal = f"{(total_entradas_geral - total_saidas_geral):.2f}".replace('.', ',')
    balanco_anual = lucro_mensal 


    # --- 3. DADOS AGREGADOS PARA GRÁFICOS (Mensal - Entradas vs Saídas) ---
    
    # Prepara um dicionário para armazenar os totais mensais (de 1 a 12)
    monthly_totals = {i: {'entradas': 0.0, 'saidas': 0.0} for i in range(1, 13)}
    
    # Query SQL para Entradas no ano atual, agrupadas por mês
    entradas_mensais_db = conn.execute("""
        SELECT 
            STRFTIME('%m', data) as month, 
            SUM(valor) as total
        FROM entradas 
        WHERE STRFTIME('%Y', data) = ?
        GROUP BY month
    """, (str(current_year),)).fetchall()

    # Query SQL para Saídas no ano atual, agrupadas por mês
    saidas_mensais_db = conn.execute("""
        SELECT 
            STRFTIME('%m', data) as month, 
            SUM(valor) as total
        FROM saidas 
        WHERE STRFTIME('%Y', data) = ?
        GROUP BY month
    """, (str(current_year),)).fetchall()
    
    # Preenche o dicionário com os valores reais
    for row in entradas_mensais_db:
        # STRFTIME('%m', data) retorna o mês como '01', '02', etc.
        month_index = int(row['month'])
        monthly_totals[month_index]['entradas'] = row['total']

    for row in saidas_mensais_db:
        month_index = int(row['month'])
        monthly_totals[month_index]['saidas'] = row['total']
        
    # Gera as listas finais para o Chart.js
    labels_mensais = [calendar.month_abbr[i] for i in range(1, 13)]
    entradas_mensais = [monthly_totals[i]['entradas'] for i in range(1, 13)]
    saidas_mensais = [monthly_totals[i]['saidas'] for i in range(1, 13)]

    conn.close()

    # --- 4. VARIÁVEIS PARA O TEMPLATE ---
    return render_template(
        'dashboard.html',
        totais_hoje=totais_hoje,
        lucro_mensal=lucro_mensal,
        balanco_anual=balanco_anual,
        labels_mensais=labels_mensais,
        entradas_mensais=entradas_mensais,
        saidas_mensais=saidas_mensais
    )

# ===== Apagar registros de um dia (CORRIGIDO) =====
@app.route('/apagar/<data>', methods=['POST'])
def apagar(data):
    conn = get_db_connection()
    conn.execute('DELETE FROM entradas WHERE data = ?', (data,))
    conn.execute('DELETE FROM saidas WHERE data = ?', (data,))
    conn.commit()
    conn.close()
    return redirect(url_for('dashboard'))

# ===== Executar o app (CORRIGIDO) =====
if __name__ == '__main__':
    init_db()
    # 🚨 CORREÇÃO 4: Removida a redefinição de código desnecessária no final do arquivo
    app.run(debug=True)