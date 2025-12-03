from flask import Flask, render_template, request, redirect, url_for
import requests
import sqlite3
from datetime import datetime
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "vehicles.db")

app = Flask(__name__)


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS vehicles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vin TEXT,
            make TEXT,
            model TEXT,
            model_year INTEGER,
            age INTEGER,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    conn.commit()
    conn.close()


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        vin = request.form.get("vin", "").strip()

        if vin:
            api_url = f"https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVINValuesExtended/{vin}?format=json"
            resp = requests.get(api_url)
            data = resp.json()

            results = data.get("Results", [])
            if results:
                r = results[0]
                make = r.get("Make", "")
                model = r.get("Model", "")
                model_year_str = r.get("ModelYear", "")

                try:
                    model_year = int(model_year_str)
                    current_year = datetime.now().year
                    age = current_year - model_year
                except ValueError:
                    model_year = None
                    age = None

                conn = get_db_connection()
                cur = conn.cursor()
                cur.execute(
                    """
                    INSERT INTO vehicles (vin, make, model, model_year, age)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (vin, make, model, model_year, age),
                )
                conn.commit()
                conn.close()

        return redirect(url_for("index"))

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT vin, make, model, age, model_year, created_at
        FROM vehicles
        ORDER BY id DESC
        """
    )
    vehicles = cur.fetchall()
    conn.close()

    return render_template("index.html", vehicles=vehicles)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
