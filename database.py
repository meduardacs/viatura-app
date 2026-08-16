import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "viatura.db"

# Lista padrão de equipamentos da viatura (baseada no checklist diário)
EQUIPAMENTOS_PADRAO = [
    "Câmera", "PDA", "VHF rádio", "Alicate Amperímetro", "Lanterna",
    "Detector Tensão MT", "Detector Tensão BT", "Serra de mão", "Bypass",
    "Aterramento", "Vara de Manobra", "DAQC", "Pega Tudo", "LaudBuster",
    "Calços Pneus", "Calços das sapatas", "Medidor 1F bidirecional 1",
    "Medidor 3F bidirecional 1", "Chave segurança", "Cadeados",
    "Suporte Câm Cone", "Tesourão", "Guilhotina", "Bomba d'água",
    "Chave catraca 13", "Bateria 9V", "Moitão", "Chave Regulagem", "Clips",
    "Agulhão", "Abs", "Disp aterram chave", "Cabo 35mm", "Cabo IP 25mm",
    "Cabo 16mm Multi", "Cabo 10mm Multi", "Cabo concêntrico",
]


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS checklists (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL,
            frota TEXT NOT NULL,
            calendario TEXT,
            ct_medidores TEXT,
            turno TEXT,
            hora_apresentacao TEXT,
            responsavel_nome TEXT NOT NULL,
            responsavel_matricula TEXT NOT NULL,
            criado_em TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS checklist_itens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            checklist_id INTEGER NOT NULL,
            equipamento TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('completo','faltante')),
            FOREIGN KEY (checklist_id) REFERENCES checklists(id) ON DELETE CASCADE
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS movimentacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            checklist_id INTEGER NOT NULL,
            equipamento TEXT NOT NULL,
            retirado_por_nome TEXT NOT NULL,
            retirado_por_matricula TEXT NOT NULL,
            com_quem_esta_nome TEXT NOT NULL,
            com_quem_esta_matricula TEXT NOT NULL,
            data_retirada TEXT DEFAULT CURRENT_TIMESTAMP,
            devolvido INTEGER DEFAULT 0,
            data_devolucao TEXT,
            observacao TEXT,
            FOREIGN KEY (checklist_id) REFERENCES checklists(id) ON DELETE CASCADE
        )
    """)

    conn.commit()
    conn.close()


def seed_if_empty():
    """Cria um checklist de exemplo (o informado pelo usuário) se o banco estiver vazio."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) AS c FROM checklists")
    if cur.fetchone()["c"] == 0:
        cur.execute("""
            INSERT INTO checklists
                (data, frota, calendario, ct_medidores, turno, hora_apresentacao,
                 responsavel_nome, responsavel_matricula)
            VALUES (?,?,?,?,?,?,?,?)
        """, ("2026-08-15", "3313", "14bv0013", "2B440K", "14h às 22h", "14:03",
              "Responsável do turno", "0000000"))
        checklist_id = cur.lastrowid

        faltantes = {"Cabo 16mm Multi"}
        for eq in EQUIPAMENTOS_PADRAO:
            status = "faltante" if eq in faltantes else "completo"
            cur.execute("""
                INSERT INTO checklist_itens (checklist_id, equipamento, status)
                VALUES (?,?,?)
            """, (checklist_id, eq, status))
        conn.commit()
    conn.close()
