import os
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")  # Use non-GUI backend
import matplotlib.pyplot as plt
import seaborn as sns
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from scipy.stats import skew
from sklearn.preprocessing import PowerTransformer

sns.set_theme(style="whitegrid")

app = Flask(__name__)
CORS(app)
UPLOAD_FOLDER = "uploads"
PLOT_FOLDER = "static/plots"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(PLOT_FOLDER, exist_ok=True)

# ---------------- Helper Functions ---------------- #

def save_plot(fig, name):
    path = os.path.join(PLOT_FOLDER, name)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return f"/plots/{name}"

def detect_missing(df):
    return df.isna().sum()

def handle_missing(df):
    missing_summary = []
    for col in df.columns:
        missing_before = df[col].isna().sum()
        method = "None"
        if missing_before > 0:
            if df[col].dtype in [np.float64, np.int64]:
                if abs(skew(df[col].dropna())) < 0.5:
                    df[col].fillna(df[col].mean(), inplace=True)
                    method = "Mean"
                else:
                    df[col].fillna(df[col].median(), inplace=True)
                    method = "Median"
            else:
                if df[col].nunique() / len(df[col]) < 0.05:
                    df[col].fillna(df[col].mode()[0], inplace=True)
                    method = "Mode"
                else:
                    df[col].fillna("Unknown", inplace=True)
                    method = "Unknown"
        missing_after = df[col].isna().sum()
        missing_summary.append({
            "feature": col,
            "missing_before": missing_before,
            "missing_after": missing_after,
            "method_used": method
        })
    return df, missing_summary

def detect_outliers(df):
    outlier_summary = []
    for col in df.select_dtypes(include=np.number).columns:
        Q1 = df[col].quantile(0.25)
        Q3 = df[col].quantile(0.75)
        IQR = Q3 - Q1
        lower = Q1 - 1.5 * IQR
        upper = Q3 + 1.5 * IQR
        outliers = df[(df[col] < lower) | (df[col] > upper)]
        pct = len(outliers) / len(df) * 100
        outlier_summary.append({
            "feature": col,
            "outlier_count": len(outliers),
            "outlier_pct": round(pct,2)
        })
    return outlier_summary

# ---------------- Routes ---------------- #

@app.route("/eda", methods=["POST"])
def run_eda():
    file = request.files.get("file")
    target = request.form.get("target")

    if not file:
        return jsonify({"error": "No file uploaded"}), 400

    df = pd.read_csv(file)
    
    if target not in df.columns:
        return jsonify({"error": f"Target '{target}' not in columns"}), 400

    # Dataset Overview
    num_cols = df.select_dtypes(include=np.number).columns.tolist()
    cat_cols = df.select_dtypes(exclude=np.number).columns.tolist()
    overview = {
        "shape": df.shape,
        "num_features": len(num_cols),
        "cat_features": len(cat_cols),
        "num_cols": num_cols,
        "cat_cols": cat_cols
    }

    # Target Analysis
    fig, ax = plt.subplots()
    sns.histplot(df[target], kde=True, color="purple", ax=ax)
    target_skew = skew(df[target].dropna())
    target_info = {"skew": float(target_skew)}

    if abs(target_skew) > 0.5:
        df[target+"_log"] = np.log1p(df[target])
        fig2, ax2 = plt.subplots()
        sns.histplot(df[target+"_log"], kde=True, color="green", ax=ax2)
        target_info["log_transformed_plot"] = save_plot(fig2, "target_log.png")
        target_info["transformation"] = "Log Applied"
    else:
        target_info["transformation"] = "No Transformation"

    target_info["plot"] = save_plot(fig, "target.png")

    # Missing Values
    missing_before = detect_missing(df)
    df, missing_summary = handle_missing(df)
    missing_after = detect_missing(df)
    
    # Plot missing values before
    fig, ax = plt.subplots(figsize=(8,4))
    missing_before[missing_before>0].plot(kind="bar", color="orange", ax=ax)
    ax.set_title("Missing Values Before")
    missing_plot_before = save_plot(fig, "missing_before.png")
    
    # Plot missing after
    fig, ax = plt.subplots(figsize=(8,4))
    if missing_after.sum() > 0:
        missing_after[missing_after>0].plot(kind="bar", color="green", ax=ax)
    else:
        ax.text(0.5, 0.5, "No Missing Values Remaining", ha='center', va='center', fontsize=14)
    ax.set_title("Missing Values After")
    missing_plot_after = save_plot(fig, "missing_after.png")

    # Outliers
    outlier_summary = detect_outliers(df)

    response = {
        "overview": overview,
        "target_info": target_info,
        "missing_summary": missing_summary,
        "missing_plot_before": missing_plot_before,
        "missing_plot_after": missing_plot_after,
        "outlier_summary": outlier_summary
    }

    return jsonify(response)

# Serve plots
@app.route("/plots/<path:filename>")
def serve_plot(filename):
    return send_from_directory(PLOT_FOLDER, filename)

if __name__ == "__main__":
    app.run(debug=True)
