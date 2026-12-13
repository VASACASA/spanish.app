from flask import Flask, render_template, request, jsonify
import json, os, random, csv
from datetime import datetime, timedelta

app = Flask(__name__)

# ---------- загрузка слов ----------
def load_words_db():
    words = []
    if os.path.exists("words.csv"):
        with open("words.csv", "r", encoding="utf-8") as f:
            for row in csv.reader(f):
                if len(row) >= 3:
                    words.append({"es": row[0].strip(), "ru": row[1].strip(), "cat": row[2].strip()})
    return words

WORDS_DB = load_words_db()
DATA_FILE = "progress.json"

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {"learned": {}}

def save_data(d):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

# ---------- страницы ----------
@app.route("/")
def index():
    return render_template("index.html")

# ---------- API ----------
@app.route("/api/stats")
def stats():
    data = load_data()
    today = datetime.now().strftime("%Y-%m-%d")
    new_today = sum(1 for w in data["learned"].values() if w["date_learned"] == today)
    due = sum(1 for w in data["learned"].values()
              if datetime.strptime(w["next_review"], "%Y-%m-%d").date() <= datetime.now().date())
    return jsonify({"total": len(data["learned"]), "new_today": new_today, "due": due})

@app.route("/api/learn", methods=["POST"])
def learn():
    n = int(request.json.get("count", 10))
    data = load_data()
    already = set(data["learned"].keys())
    pool = [w for w in WORDS_DB if w["es"] not in already]
    random.shuffle(pool)
    new_words = pool[:n]
    today = datetime.now().strftime("%Y-%m-%d")
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    for w in new_words:
        data["learned"][w["es"]] = {
            "translation": w["ru"], "category": w["cat"],
            "date_learned": today, "next_review": tomorrow,
            "interval": 1, "correct": 0, "wrong": 0
        }
    save_data(data)
    return jsonify(new_words)

@app.route("/api/review", methods=["POST"])
def review():
    data = load_data()
    due = []
    today = datetime.now().date()
    for word, info in data["learned"].items():
        if datetime.strptime(info["next_review"], "%Y-%m-%d").date() <= today:
            due.append({"es": word, "ru": info["translation"]})
    random.shuffle(due)
    return jsonify(due)

@app.route("/api/answer", methods=["POST"])
def answer():
    word = request.json["word"]
    correct = request.json["correct"]
    data = load_data()
    if word in data["learned"]:
        info = data["learned"][word]
        if correct:
            info["correct"] += 1
            info["interval"] = min(info["interval"] * 2, 30)
        else:
            info["wrong"] += 1
            info["interval"] = 1
        info["next_review"] = (datetime.now() + timedelta(days=info["interval"])).strftime("%Y-%m-%d")
        save_data(data)
    return jsonify({"ok": True})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)