from datetime import datetime

from flask import Flask, render_template, request, redirect, url_for, flash

from database import get_conn, init_db, seed_if_empty, EQUIPAMENTOS_PADRAO

app = Flask(__name__)
app.secret_key = "viatura-checklist-secret"

init_db()
seed_if_empty()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def checklist_resumo(checklist_id):
    """Retorna dict com o checklist, seus itens e o status geral."""
    conn = get_conn()
    checklist = conn.execute(
        "SELECT * FROM checklists WHERE id = ?", (checklist_id,)
    ).fetchone()
    if checklist is None:
        conn.close()
        return None

    itens = conn.execute(
        "SELECT * FROM checklist_itens WHERE checklist_id = ? ORDER BY id",
        (checklist_id,),
    ).fetchall()

    faltantes = [i for i in itens if i["status"] == "faltante"]

    movimentacoes = {}
    for item in faltantes:
        movs = conn.execute("""
            SELECT * FROM movimentacoes
            WHERE checklist_id = ? AND equipamento = ?
            ORDER BY data_retirada DESC
        """, (checklist_id, item["equipamento"])).fetchall()
        movimentacoes[item["equipamento"]] = movs

    conn.close()
    return {
        "checklist": checklist,
        "itens": itens,
        "faltantes": faltantes,
        "completo": len(faltantes) == 0,
        "movimentacoes": movimentacoes,
    }


# ---------------------------------------------------------------------------
# Rotas
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    conn = get_conn()
    checklists = conn.execute(
        "SELECT * FROM checklists ORDER BY data DESC, id DESC"
    ).fetchall()

    resumo = []
    for c in checklists:
        n_faltantes = conn.execute(
            "SELECT COUNT(*) AS n FROM checklist_itens WHERE checklist_id = ? AND status = 'faltante'",
            (c["id"],),
        ).fetchone()["n"]
        resumo.append({"checklist": c, "n_faltantes": n_faltantes})
    conn.close()

    return render_template("index.html", resumo=resumo)


@app.route("/novo", methods=["GET", "POST"])
def novo_checklist():
    if request.method == "POST":
        form = request.form
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO checklists
                (data, frota, calendario, ct_medidores, turno, hora_apresentacao,
                 responsavel_nome, responsavel_matricula)
            VALUES (?,?,?,?,?,?,?,?)
        """, (
            form.get("data"), form.get("frota"), form.get("calendario"),
            form.get("ct_medidores"), form.get("turno"), form.get("hora_apresentacao"),
            form.get("responsavel_nome"), form.get("responsavel_matricula"),
        ))
        checklist_id = cur.lastrowid

        for eq in EQUIPAMENTOS_PADRAO:
            key = f"status__{eq}"
            status = "completo" if form.get(key) == "on" else "faltante"
            cur.execute("""
                INSERT INTO checklist_itens (checklist_id, equipamento, status)
                VALUES (?,?,?)
            """, (checklist_id, eq, status))

        conn.commit()
        conn.close()
        flash("Checklist criado com sucesso.", "success")
        return redirect(url_for("checklist_detail", checklist_id=checklist_id))

    return render_template(
        "novo_checklist.html",
        equipamentos=EQUIPAMENTOS_PADRAO,
        hoje=datetime.now().strftime("%Y-%m-%d"),
    )


@app.route("/checklist/<int:checklist_id>")
def checklist_detail(checklist_id):
    dados = checklist_resumo(checklist_id)
    if dados is None:
        flash("Checklist não encontrado.", "danger")
        return redirect(url_for("index"))
    return render_template("checklist_detail.html", **dados)


@app.route("/checklist/<int:checklist_id>/movimentacao", methods=["POST"])
def registrar_movimentacao(checklist_id):
    form = request.form
    conn = get_conn()
    conn.execute("""
        INSERT INTO movimentacoes
            (checklist_id, equipamento, retirado_por_nome, retirado_por_matricula,
             com_quem_esta_nome, com_quem_esta_matricula, observacao)
        VALUES (?,?,?,?,?,?,?)
    """, (
        checklist_id, form.get("equipamento"),
        form.get("retirado_por_nome"), form.get("retirado_por_matricula"),
        form.get("com_quem_esta_nome"), form.get("com_quem_esta_matricula"),
        form.get("observacao"),
    ))
    conn.commit()
    conn.close()
    flash("Movimentação registrada.", "success")
    return redirect(url_for("checklist_detail", checklist_id=checklist_id))


@app.route("/movimentacao/<int:mov_id>/devolver", methods=["POST"])
def devolver_material(mov_id):
    conn = get_conn()
    mov = conn.execute("SELECT * FROM movimentacoes WHERE id = ?", (mov_id,)).fetchone()
    if mov is None:
        conn.close()
        flash("Movimentação não encontrada.", "danger")
        return redirect(url_for("index"))

    conn.execute("""
        UPDATE movimentacoes
        SET devolvido = 1, data_devolucao = ?
        WHERE id = ?
    """, (datetime.now().strftime("%Y-%m-%d %H:%M"), mov_id))
    conn.commit()
    checklist_id = mov["checklist_id"]
    conn.close()
    flash("Material marcado como devolvido.", "success")
    return redirect(url_for("checklist_detail", checklist_id=checklist_id))


@app.route("/materiais")
def materiais_em_aberto():
    conn = get_conn()
    movs = conn.execute("""
        SELECT m.*, c.frota, c.data AS data_checklist
        FROM movimentacoes m
        JOIN checklists c ON c.id = m.checklist_id
        WHERE m.devolvido = 0
        ORDER BY m.data_retirada DESC
    """).fetchall()
    conn.close()
    return render_template("materiais_status.html", movs=movs)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
