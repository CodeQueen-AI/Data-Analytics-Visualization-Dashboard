'use client'
import { useState } from "react";

export default function Home() {
  const [file, setFile] = useState(null);
  const [columns, setColumns] = useState([]);
  const [target, setTarget] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  // Read CSV headers only (frontend side)
  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0];
    setFile(selectedFile);
    setResult(null);
    setTarget("");

    if (!selectedFile) return;

    const reader = new FileReader();
    reader.onload = (event) => {
      const text = event.target.result;
      const firstLine = text.split("\n")[0];
      const headers = firstLine.split(",").map(h => h.trim());
      setColumns(headers);
    };
    reader.readAsText(selectedFile);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!file || !target) {
      alert("Please upload CSV and select target variable");
      return;
    }

    setLoading(true);

    const formData = new FormData();
    formData.append("file", file);
    formData.append("target", target);

    try {
      const res = await fetch("http://localhost:5000/eda", {
        method: "POST",
        body: formData,
      });

      const data = await res.json();

      if (!res.ok) {
        alert(data.error || "EDA failed");
        setLoading(false);
        return;
      }

      setResult(data);
    } catch (err) {
      alert("Backend not running");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-100 p-8">
      <h1 className="text-3xl font-bold text-center mb-8">
        Complete EDA Dashboard
      </h1>

      {/* Upload Form */}
      <form
        onSubmit={handleSubmit}
        className="flex flex-col items-center gap-4 mb-10"
      >
        <input
          type="file"
          accept=".csv"
          onChange={handleFileChange}
          className="border p-2 rounded bg-white"
        />

        {/* Target Dropdown */}
        {columns.length > 0 && (
          <select
            value={target}
            onChange={(e) => setTarget(e.target.value)}
            className="border p-2 rounded w-64"
          >
            <option value="">Select Target Variable</option>
            {columns.map((col, index) => (
              <option key={index} value={col}>
                {col}
              </option>
            ))}
          </select>
        )}

        <button
          type="submit"
          className="bg-purple-600 text-white px-6 py-2 rounded"
        >
          {loading ? "Running EDA..." : "Run Complete EDA"}
        </button>
      </form>

      {/* Results */}
      {result ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">

          {/* Dataset Overview */}
          <div className="bg-white p-4 rounded shadow">
            <h2 className="text-xl font-bold text-center mb-2">
              Dataset Overview
            </h2>
            <p>
              Shape: {result.overview.shape[0]} × {result.overview.shape[1]}
            </p>
            <p>Numerical Features: {result.overview.num_features}</p>
            <p>Categorical Features: {result.overview.cat_features}</p>
          </div>

          {/* Target Distribution */}
          <div className="bg-white p-4 rounded shadow">
            <h2 className="text-xl font-bold text-center mb-2">
              Target Distribution
            </h2>
            <img
              src={`http://localhost:5000${result.target_info.plot}`}
              className="mx-auto mb-2"
            />
            {result.target_info.log_transformed_plot && (
              <img
                src={`http://localhost:5000${result.target_info.log_transformed_plot}`}
                className="mx-auto"
              />
            )}
            <p className="text-center">
              Skewness: {result.target_info.skew.toFixed(2)}
            </p>
            <p className="text-center font-semibold">
              {result.target_info.transformation}
            </p>
          </div>

          {/* Missing Values */}
          <div className="bg-white p-4 rounded shadow">
            <h2 className="text-xl font-bold text-center mb-2">
              Missing Values (Before / After)
            </h2>
            <img
              src={`http://localhost:5000${result.missing_plot_before}`}
              className="mx-auto mb-3"
            />
            <img
              src={`http://localhost:5000${result.missing_plot_after}`}
              className="mx-auto"
            />
          </div>

          {/* Outliers */}
          <div className="bg-white p-4 rounded shadow">
            <h2 className="text-xl font-bold text-center mb-2">
              Outlier Summary
            </h2>
            <table className="table-auto w-full border">
              <thead>
                <tr className="bg-gray-200">
                  <th className="border px-2 py-1">Feature</th>
                  <th className="border px-2 py-1">Count</th>
                  <th className="border px-2 py-1">%</th>
                </tr>
              </thead>
              <tbody>
                {result.outlier_summary.map((o, i) => (
                  <tr key={i}>
                    <td className="border px-2 py-1">{o.feature}</td>
                    <td className="border px-2 py-1">{o.outlier_count}</td>
                    <td className="border px-2 py-1">{o.outlier_pct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

        </div>
      ) : (
        <p className="text-center text-gray-500">
          Upload CSV → Select Target → Run EDA
        </p>
      )}
    </div>
  );
}
