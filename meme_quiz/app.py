import os
import sqlite3
from contextlib import closing

from flask import Flask, abort, g, jsonify, render_template, request

from quiz_data import MEMES, QUESTIONS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def calculate_result(answers):
    """Рахує бали за обраними варіантами й повертає ключ мема-переможця."""
    totals = {key: 0 for key in MEMES}
    for question, index in zip(QUESTIONS, answers):
        for meme, points in question["options"][index]["points"].items():
            totals[meme] += points
    # при однакових балах перемагає мем, що стоїть першим у списку
    return max(MEMES, key=lambda key: totals[key])


def validate_answers(answers):
    if not isinstance(answers, list) or len(answers) != len(QUESTIONS):
        return False
    for question, index in zip(QUESTIONS, answers):
        if not isinstance(index, int) or isinstance(index, bool):
            return False
        if not 0 <= index < len(question["options"]):
            return False
    return True


def create_app(db_path=None):
    app = Flask(__name__)
    app.config["DB_PATH"] = db_path or os.path.join(BASE_DIR, "results.db")

    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DB_PATH"])
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close_db(_):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    with closing(sqlite3.connect(app.config["DB_PATH"])) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS results ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, meme TEXT NOT NULL, "
            "created_at TEXT DEFAULT CURRENT_TIMESTAMP)"
        )
        conn.commit()

    @app.route("/")
    def index():
        return render_template("index.html", total=len(QUESTIONS))

    @app.route("/api/questions")
    def api_questions():
        # бали не віддаємо клієнту, щоб відповіді не можна було підігнати
        data = [
            {"text": q["text"], "options": [o["text"] for o in q["options"]]}
            for q in QUESTIONS
        ]
        return jsonify(data)

    @app.route("/api/result", methods=["POST"])
    def api_result():
        payload = request.get_json(silent=True) or {}
        answers = payload.get("answers")
        if not validate_answers(answers):
            return jsonify({"error": "Некоректні відповіді"}), 400
        key = calculate_result(answers)
        db = get_db()
        db.execute("INSERT INTO results (meme) VALUES (?)", (key,))
        db.commit()
        meme = MEMES[key]
        return jsonify({
            "key": key,
            "name": meme["name"],
            "description": meme["description"],
            "image": "/static/img/" + meme["image"],
        })

    @app.route("/stats")
    def stats():
        rows = get_db().execute(
            "SELECT meme, COUNT(*) AS cnt FROM results GROUP BY meme"
        ).fetchall()
        counts = {row["meme"]: row["cnt"] for row in rows}
        items = [
            {"name": m["name"], "image": m["image"], "count": counts.get(key, 0)}
            for key, m in MEMES.items()
        ]
        items.sort(key=lambda item: item["count"], reverse=True)
        return render_template("stats.html", items=items, total=sum(counts.values()))

    @app.route("/meme/<key>")
    def meme_page(key):
        meme = MEMES.get(key)
        if meme is None:
            abort(404)
        return render_template("meme.html", meme=meme)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
