from flask import Flask, render_template
import sqlite3

app = Flask(__name__)

# Path to database (confirm with Person 4)
DB_PATH = "../server/database.db"

def get_logs():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM audit_logs ORDER BY timestamp DESC")
    logs = cursor.fetchall()
    conn.close()
    return logs

@app.route("/")
def home():
    logs = get_logs()
    return render_template("index.html", logs=logs)

if __name__ == "__main__":
    app.run(port=5001, debug=True)
