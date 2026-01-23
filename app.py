import matplotlib
matplotlib.use("Agg")

import os, re
import pandas as pd
import numpy as np
import seaborn as sns
import matplotlib.pyplot as plt
from flask import Flask, render_template, request

# -----------------------------
# App setup
# -----------------------------
app = Flask(__name__)
PLOT_DIR = os.path.join("static", "plots")
os.makedirs(PLOT_DIR, exist_ok=True)

# -----------------------------
# Helper functions
# -----------------------------
def safe_filename(name):
    return re.sub(r"[^a-zA-Z0-9_]", "_", name)

def save_plot(filename):
    path = os.path.join(PLOT_DIR, filename)
    plt.savefig(path, bbox_inches="tight")
    plt.close("all")
    return path

def detect_outliers_iqr(series):
    Q1, Q3 = series.quantile([0.25, 0.75])
    IQR = Q3 - Q1
    return Q1 - 1.5 * IQR, Q3 + 1.5 * IQR

# -----------------------------
# Route
# -----------------------------
@app.route("/", methods=["GET", "POST"])
def index():
    ctx = {}

    if request.method == "POST":
        df = pd.read_csv(request.files["file"])
        target = request.form["target"]

        if target not in df.columns:
            ctx["error"] = "Target variable not found in dataset."
            return render_template("index.html", **ctx)

        num_cols = df.select_dtypes(include="number").columns.tolist()
        cat_cols = df.select_dtypes(exclude="number").columns.tolist()

        ctx["shape"] = df.shape
        ctx["num_count"] = len(num_cols)
        ctx["cat_count"] = len(cat_cols)
        ctx["target"] = target

        # =====================================================
        # TARGET DISTRIBUTION + INTERPRETATION
        # =====================================================
        skewness = df[target].skew()

        if abs(skewness) < 0.5:
            ctx["target_text"] = "The target variable is approximately symmetric."
        elif skewness > 0:
            ctx["target_text"] = "The target variable is right-skewed. Log transformation is applied."
        else:
            ctx["target_text"] = "The target variable is left-skewed. Transformation may help."

        plt.figure(figsize=(6,4))
        sns.histplot(
            df[target],
            bins=30,
            kde=True,
            color="#9b59b6",      # purple
            edgecolor="white",
            alpha=0.8
        )
        plt.title("Target Distribution")
        ctx["target_plot"] = save_plot("target_dist.png")

        if abs(skewness) >= 0.5:
            df[target + "_log"] = np.log1p(df[target])
            plt.figure(figsize=(6,4))
            sns.histplot(df[target + "_log"], kde=True)
            plt.title("Log Transformed Target")
            ctx["target_log"] = save_plot("target_log.png")

        # =====================================================
        # MISSING VALUE HANDLING
        # =====================================================
        # -----------------------------
        # Missing values AFTER handling (proof)
        # -----------------------------
        # =====================================================
        # MISSING VALUE HANDLING (FIXED ORDER)
        # =====================================================

        # ---- BEFORE ----
        missing_before = df.isna().sum()
        missing_before = missing_before[missing_before > 0]

        if not missing_before.empty:
            plt.figure(figsize=(8,4))
            missing_before.sort_values().plot(kind="barh", color="#e74c3c")
            plt.title("Missing Values Before Handling")
            ctx["missing_plot"] = save_plot("missing_before.png")

        # ---- HANDLE MISSING VALUES ----
        missing_rows = []

        for col in missing_before.index:
            if col in num_cols:
                if abs(df[col].skew()) < 1:
                    method = "Mean"
                    df[col] = df[col].fillna(df[col].mean())
                else:
                    method = "Median"
                    df[col] = df[col].fillna(df[col].median())
            else:
                if df[col].nunique() <= 10:
                    method = "Mode"
                    df[col] = df[col].fillna(df[col].mode()[0])
                else:
                    method = "Unknown"
                    df[col] = df[col].fillna("Unknown")

            missing_rows.append({
                "Feature": col,
                "Method Used": method
            })

        ctx["missing_table"] = missing_rows

        # ---- AFTER ----
        missing_after = df.isna().sum()
        missing_after = missing_after[missing_after > 0]

        if missing_after.empty:
            plt.figure(figsize=(6,2))
            plt.text(0.5, 0.5, "No Missing Values Remaining",
                    ha="center", va="center", fontsize=12, color="green")
            plt.axis("off")
            ctx["missing_after_plot"] = save_plot("missing_after.png")
        else:
            plt.figure(figsize=(8,4))
            missing_after.sort_values().plot(kind="barh", color="#27ae60")
            plt.title("Missing Values After Handling")
            ctx["missing_after_plot"] = save_plot("missing_after.png")

        # ---- PROOF TABLE ----
        missing_proof_rows = []

        for col in missing_before.index:
            missing_proof_rows.append({
                "Feature": col,
                "Before": int(missing_before[col]),
                "After": int(df[col].isna().sum())
            })

        ctx["missing_proof_table"] = missing_proof_rows



        # =====================================================
        # OUTLIER HANDLING + BEFORE / AFTER VISUAL PROOF
        # =====================================================
        outlier_rows = []
        outlier_plots = []

        for col in num_cols:
            lower, upper = detect_outliers_iqr(df[col])

            # ---- BEFORE PLOT ----
            plt.figure(figsize=(5,3))
            sns.boxplot(
                x=df[col],
                color="#f39c12",        # orange
                width=0.4,
                fliersize=4,
                linewidth=1.2
            )
            plt.title(f"{col} (Before Outlier Handling)")
            before_plot = save_plot(f"outlier_before_{safe_filename(col)}.png")

            count = ((df[col] < lower) | (df[col] > upper)).sum()
            percent = round((count / len(df)) * 100, 2)

            # ---- DECISION ----
            if percent < 1:
                decision = "Drop"
                df = df[(df[col] >= lower) & (df[col] <= upper)]
            elif percent <= 5:
                decision = "Cap (Winsorize)"
                df[col] = df[col].clip(lower, upper)
            elif percent <= 15:
                decision = "Keep / Log Transform"
            else:
                decision = "Keep (Natural Skew)"

            # ---- AFTER PLOT ----
            plt.figure(figsize=(5,3))
            sns.boxplot(
                x=df[col],
                color="#2ecc71",        # green
                width=0.4,
                fliersize=4,
                linewidth=1.2
            )
            plt.title(f"{col} (After Outlier Handling)")
            after_plot = save_plot(f"outlier_after_{safe_filename(col)}.png")

            outlier_rows.append({
                "Feature": col,
                "Outlier Count": int(count),
                "Outlier %": percent,
                "Decision": decision
            })

            outlier_plots.append({
                "feature": col,
                "before": before_plot,
                "after": after_plot,
                "decision": decision
            })

        ctx["outlier_table"] = outlier_rows
        ctx["outlier_plots"] = outlier_plots

        # =====================================================
        # NUMERICAL vs TARGET PLOTS
        # =====================================================
        num_target_plots = []

        for col in num_cols:
            if col != target:
                plt.figure(figsize=(5,3))

                sns.scatterplot(
                    x=df[col],
                    y=df[target],
                    alpha=0.6,
                    color="#c97bc5",        # blue points
                    edgecolor="white",
                    s=45
                )

                sns.regplot(
                    x=df[col],
                    y=df[target],
                    scatter=False,
                    color="#e74c3c"
                )

                plt.title(f"{col} vs {target}", fontsize=11, fontweight="bold")
                plt.xlabel(col)
                plt.ylabel(target)

                num_target_plots.append(
                    save_plot(f"num_vs_target_{safe_filename(col)}.png")
                )


        ctx["num_target_plots"] = num_target_plots

        # =====================================================
        # CATEGORICAL vs TARGET (VIOLIN)
        # =====================================================
        violins = []

        for col in cat_cols[:5]:
            plt.figure(figsize=(6,4))
            sns.violinplot(x=df[col], y=df[target], palette="Set2")
            plt.xticks(rotation=45)
            plt.title(f"{col} vs {target}")
            violins.append(save_plot(f"violin_{safe_filename(col)}.png"))

        ctx["violins"] = violins

        # =====================================================
        # TOP 10 IMPORTANT FEATURES
        # =====================================================
        corr = df[num_cols].corr()[target].abs().sort_values(ascending=False)[1:11]

        ctx["top_features"] = (
            corr.reset_index()
                .rename(columns={"index":"Feature", target:"Correlation"})
                .to_dict(orient="records")
        )

    return render_template("index.html", **ctx)

# -----------------------------
# Run app
# -----------------------------
if __name__ == "__main__":
    app.run(debug=False, threaded=False)













