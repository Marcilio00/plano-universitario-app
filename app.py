"""
Plano Universitario - protótipo integrado (TCC II)
Servidor Flask que entrega a interface (HTML) e a API REST no mesmo endereço.

Como rodar:
    pip install flask
    python app.py
    Abra http://127.0.0.1:5000 no navegador.

Rotas da API:
    GET  /api/planos
    POST /api/estudantes/cadastro
    POST /api/estudantes/<id>/verificar     (RF02, RF03, RF04)
    GET  /api/estudantes/<id>/status        (RF06, RF07)
    POST /api/viagens                       (RF05: desconto na tarifa)
"""
from flask import Flask, jsonify, request, send_from_directory
from datetime import datetime, timedelta
import sqlite3
import uuid
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "plano_universitario.db")
app = Flask(__name__, static_folder=os.path.join(BASE_DIR, "static"), static_url_path="/static")

# Instituições conveniadas (simulação). Em produção, seria uma integração
# real com o sistema acadêmico da instituição.
INSTITUICOES_CONVENIADAS = {"UEMG — Universidade do Estado de Minas Gerais"}
# Percentual ilustrativo, definido apenas para demonstrar o cálculo.
# Não foi derivado de estudo de custos da plataforma.
DESCONTO_PERCENTUAL = 0.30
VALIDADE_DIAS = 180  # revalidação semestral


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS estudante (
            id TEXT PRIMARY KEY, nome TEXT NOT NULL, instituicao TEXT NOT NULL,
            curso TEXT, status_vinculo TEXT DEFAULT 'pendente',
            data_cadastro TEXT, data_revalidacao TEXT
        );
        CREATE TABLE IF NOT EXISTS plano (
            id TEXT PRIMARY KEY, nome TEXT NOT NULL, descricao TEXT, cobertura_turnos TEXT
        );
        CREATE TABLE IF NOT EXISTS contratacao (
            id TEXT PRIMARY KEY, estudante_id TEXT NOT NULL, plano_id TEXT NOT NULL,
            data_inicio TEXT, plano_ativo INTEGER DEFAULT 0,
            FOREIGN KEY (estudante_id) REFERENCES estudante(id),
            FOREIGN KEY (plano_id) REFERENCES plano(id)
        );
        CREATE TABLE IF NOT EXISTS viagem (
            id TEXT PRIMARY KEY, estudante_id TEXT NOT NULL, data TEXT,
            valor_tarifa REAL, desconto_aplicado REAL,
            FOREIGN KEY (estudante_id) REFERENCES estudante(id)
        );
    """)
    conn.executemany("INSERT OR IGNORE INTO plano VALUES (?,?,?,?)", [
        ("diario", "Plano Diário", "Tarifa padrão por corrida", "todos"),
        ("semanal", "Plano Semanal", "Pacote de corridas com desconto progressivo", "todos"),
        ("universitario", "Plano Universitário", "Tarifa reduzida mediante vínculo acadêmico", "matutino,vespertino,noturno"),
    ])
    conn.commit()
    conn.close()


def validar_vinculo_academico(instituicao, comprovante_recebido):
    """Regra de negócio central (simulada)."""
    return comprovante_recebido and instituicao in INSTITUICOES_CONVENIADAS


def plano_vigente(conn, est):
    """RF07: bloqueia o plano se o vínculo não foi revalidado a tempo."""
    if est["status_vinculo"] != "ativo":
        return False
    if est["data_revalidacao"] and datetime.fromisoformat(est["data_revalidacao"]) < datetime.now():
        conn.execute("UPDATE estudante SET status_vinculo='expirado' WHERE id=?", (est["id"],))
        conn.execute("UPDATE contratacao SET plano_ativo=0 WHERE estudante_id=?", (est["id"],))
        conn.commit()
        return False
    return True


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/planos")
def listar_planos():
    conn = get_db()
    rows = [dict(r) for r in conn.execute("SELECT * FROM plano")]
    conn.close()
    return jsonify(rows)


@app.post("/api/estudantes/cadastro")
def cadastrar_estudante():
    dados = request.get_json(force=True)
    nome, instituicao, curso = dados.get("nome"), dados.get("instituicao"), dados.get("curso")
    if not nome or not instituicao:
        return jsonify({"erro": "nome e instituicao são obrigatórios"}), 400
    estudante_id = str(uuid.uuid4())
    conn = get_db()
    conn.execute(
        "INSERT INTO estudante (id, nome, instituicao, curso, data_cadastro) VALUES (?,?,?,?,?)",
        (estudante_id, nome, instituicao, curso, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()
    return jsonify({"id": estudante_id, "status_vinculo": "pendente"}), 201


@app.post("/api/estudantes/<estudante_id>/verificar")
def verificar_vinculo(estudante_id):
    conn = get_db()
    est = conn.execute("SELECT * FROM estudante WHERE id = ?", (estudante_id,)).fetchone()
    if not est:
        conn.close()
        return jsonify({"erro": "estudante não encontrado"}), 404

    aprovado = validar_vinculo_academico(est["instituicao"], "comprovante" in request.files)
    status = "ativo" if aprovado else "recusado"
    revalidacao = (datetime.now() + timedelta(days=VALIDADE_DIAS)).isoformat() if aprovado else None
    conn.execute("UPDATE estudante SET status_vinculo=?, data_revalidacao=? WHERE id=?",
                 (status, revalidacao, estudante_id))
    if aprovado:
        conn.execute(
            "INSERT INTO contratacao (id, estudante_id, plano_id, data_inicio, plano_ativo) VALUES (?,?,?,?,1)",
            (str(uuid.uuid4()), estudante_id, "universitario", datetime.now().isoformat()),
        )
    conn.commit()
    conn.close()
    return jsonify({"id": estudante_id, "status_vinculo": status,
                    "plano_ativo": aprovado, "revalidar_em": revalidacao})


@app.get("/api/estudantes/<estudante_id>/status")
def status_estudante(estudante_id):
    conn = get_db()
    est = conn.execute("SELECT * FROM estudante WHERE id = ?", (estudante_id,)).fetchone()
    if not est:
        conn.close()
        return jsonify({"erro": "estudante não encontrado"}), 404
    vigente = plano_vigente(conn, est)
    est = conn.execute("SELECT * FROM estudante WHERE id = ?", (estudante_id,)).fetchone()
    conn.close()
    resp = dict(est)
    resp["plano_ativo"] = vigente
    return jsonify(resp)


@app.post("/api/viagens")
def registrar_viagem():
    """RF05: aplica o desconto na tarifa. O motorista recebe o valor integral."""
    dados = request.get_json(force=True)
    estudante_id, valor = dados.get("estudante_id"), dados.get("valor_tarifa")
    if not estudante_id or not isinstance(valor, (int, float)) or valor <= 0:
        return jsonify({"erro": "estudante_id e valor_tarifa (> 0) são obrigatórios"}), 400
    conn = get_db()
    est = conn.execute("SELECT * FROM estudante WHERE id = ?", (estudante_id,)).fetchone()
    if not est:
        conn.close()
        return jsonify({"erro": "estudante não encontrado"}), 404

    desconto = round(valor * DESCONTO_PERCENTUAL, 2) if plano_vigente(conn, est) else 0.0
    conn.execute("INSERT INTO viagem VALUES (?,?,?,?,?)",
                 (str(uuid.uuid4()), estudante_id, datetime.now().isoformat(), valor, desconto))
    conn.commit()
    conn.close()
    return jsonify({
        "valor_tarifa": valor,
        "desconto_aplicado": desconto,
        "valor_pago_pelo_estudante": round(valor - desconto, 2),
        "repasse_ao_motorista": valor,          # integral
        "custo_absorvido_pela_plataforma": desconto,
    })


init_db()

if __name__ == "__main__":
    app.run(debug=True)
