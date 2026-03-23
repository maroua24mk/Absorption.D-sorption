from flask import Flask, render_template, request
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os
import time
import tracemalloc

app = Flask(__name__)

os.makedirs("static", exist_ok=True)

# ─── ACCUEIL ───────────────────────────────────────────────
@app.route("/")
def home():
    return render_template("home.html")


# ─── ABSORPTION ────────────────────────────────────────────
@app.route("/absorption", methods=["GET", "POST"])
def absorption():
    results = None

    if request.method == "POST":
        G    = float(request.form["G"])
        L    = float(request.form["L"])
        y0   = float(request.form["y0"])
        x0   = float(request.form["x0"])
        m    = float(request.form["m"])
        exercise     = request.form.get("exercise", "1")
        y_obj_input  = request.form.get("y_obj", "").strip()

        y_obj = float(y_obj_input) if y_obj_input else 0.1 * y0

        # Mesure temps + mémoire
        tracemalloc.start()
        t_start = time.perf_counter()

        Y0 = y0 / (1 - y0)
        A  = L / (m * G)

        stages = []
        Y = Y0
        n = 0
        while True:
            n += 1
            X     = Y / (m + L / G)
            Y_new = m * X
            x     = X / (1 + X)
            y     = Y_new / (1 + Y_new)
            stages.append({
                "stage": n,
                "X": round(X, 5),
                "Y": round(Y_new, 5),
                "x": round(x, 5),
                "y": round(y, 5)
            })
            Y = Y_new
            if (n >= 3 and y <= y_obj) or n >= 20:
                break

        n_stages = n
        taux     = round((Y0 - Y) / Y0 * 100, 2)

        t_end    = time.perf_counter()
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        exec_time = round((t_end - t_start) * 1000, 3)   # ms
        mem_kb    = round(peak / 1024, 2)                 # KB

        # Graphique
        X_list = [x0] + [r["X"] for r in stages]
        Y_list = [Y0]  + [r["Y"] for r in stages]

        Xeq = np.linspace(0, max(X_list) * 1.5, 200)
        Yeq = m * Xeq

        plt.figure(figsize=(6, 6))
        plt.plot(Xeq, Yeq, label="Droite d'équilibre", color="#534AB7", linewidth=2)

        slope = -L / G
        Yprev = Y0
        for s in stages:
            Xi   = s["X"]
            Yi   = s["Y"]
            Xline = np.linspace(0, Xi, 100)
            Yline = Yprev + slope * Xline
            plt.plot(Xline, Yline, color="#E9A84C", linewidth=1.5)
            plt.scatter(Xi, Yi, color="#1D9E75", zorder=5)
            Yprev = Yi

        plt.scatter(0, Y0, color="#1D9E75", zorder=5, label="Points d'équilibre")
        plt.xlabel("X")
        plt.ylabel("Y")
        plt.title("Diagramme absorption – courant croisé")
        plt.grid(alpha=0.3)
        plt.legend()
        plt.tight_layout()
        path = "static/absorption.png"
        plt.savefig(path, dpi=120)
        plt.close()

        results = {
            "exercise":     exercise,
            "A":            round(A, 4),
            "tau":          taux,
            "stage":        n_stages,
            "y_obj":        round(y_obj, 5),
            "compositions": stages,
            "graph":        path,
            "time_ms":      exec_time,
            "mem_kb":       mem_kb,
        }

    return render_template("absorption.html", results=results)


# ─── DÉSORPTION ────────────────────────────────────────────
@app.route("/desorption", methods=["GET", "POST"])
def desorption():
    x_values = []
    image    = None
    S        = None
    n        = 0

    if request.method == "POST":
        L   = float(request.form["L"])
        G   = float(request.form["G"])
        x0  = float(request.form["x0"])
        yn  = float(request.form["yn"])
        m   = float(request.form["m"])
        n   = int(request.form["n"])

        S        = round(m * G / L, 4)
        x_values = [x0]

        for i in range(1, n + 1):
            xn = x_values[i - 1] / (1 + S)
            x_values.append(round(xn, 6))

        stages = list(range(1, n + 1))

        plt.figure(figsize=(6, 4))
        plt.plot(stages, x_values[1:], marker="o", color="#534AB7", linewidth=2, markersize=6)
        plt.xlabel("Étages")
        plt.ylabel("Composition x")
        plt.title("Évolution de la composition – Désorption")
        plt.grid(alpha=0.3)
        plt.tight_layout()

        path = "static/desorption.png"
        plt.savefig(path, dpi=120)
        plt.close()

        image = path

    return render_template("desorption.html",
                           x_values=x_values, image=image, S=S, n=n)


if __name__ == "__main__":
    app.run(debug=True)