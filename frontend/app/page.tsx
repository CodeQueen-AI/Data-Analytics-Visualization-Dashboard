"use client"
import { useState } from "react"

export default function Home() {
  const [file, setFile] = useState<File | null>(null)
  const [target, setTarget] = useState("")
  const [data, setData] = useState<any>(null)

  async function runEDA() {
    if (!file) return

    const formData = new FormData()
    formData.append("file", file)
    formData.append("target", target)

    const res = await fetch("http://localhost:5000/eda", {
      method: "POST",
      body: formData
    })

    const json = await res.json()
    setData(json)
  }

  return (
    <main className="p-10 max-w-5xl mx-auto">
      <h1 className="text-3xl font-bold text-center mb-6">
        CSV Exploratory Data Analysis
      </h1>

      {/* Upload Card */}
      <div className="bg-white p-6 rounded-xl shadow">
        <input
          type="file"
          onChange={e => setFile(e.target.files?.[0] || null)}
          className="mb-4"
        />

        <input
          type="text"
          placeholder="Target variable"
          value={target}
          onChange={e => setTarget(e.target.value)}
          className="border p-2 w-full mb-4"
        />

        <button
          onClick={runEDA}
          className="bg-blue-600 text-white px-6 py-2 rounded hover:bg-blue-700"
        >
          Run EDA
        </button>
      </div>

      {/* Results */}
      {data && (
        <>
          <div className="mt-8 bg-white p-6 rounded shadow">
            <p>Rows × Columns: <b>{data.shape[0]} × {data.shape[1]}</b></p>
            <p>Numerical: <b>{data.num_count}</b></p>
            <p>Categorical: <b>{data.cat_count}</b></p>
          </div>

          <div className="mt-8 bg-white p-6 rounded shadow">
            <h2 className="text-xl font-semibold mb-3">Target Distribution</h2>
            <img src={`http://localhost:5000/${data.target_plot}`} />
          </div>

          <div className="mt-8 bg-white p-6 rounded shadow">
            <h2 className="text-xl font-semibold mb-3">Top Features</h2>
            <table className="w-full border">
              <thead className="bg-blue-600 text-white">
                <tr>
                  <th className="p-2">Feature</th>
                  <th className="p-2">Correlation</th>
                </tr>
              </thead>
              <tbody>
                {data.top_features.map((f:any,i:number)=>(
                  <tr key={i} className="text-center border">
                    <td className="p-2">{f.feature}</td>
                    <td className="p-2">{f.corr.toFixed(3)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </main>
  )
}
