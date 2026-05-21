import { useEffect, useState } from "react";
import axios from "axios";
import "./App.css";

const API = "http://localhost:5000/api";

function App() {
  const [table, setTable] = useState("silver");
  const [versions, setVersions] = useState([]);
  const [selectedVersion, setSelectedVersion] = useState(null);
  const [metadata, setMetadata] = useState(null);
  const [query, setQuery] = useState(
    "SELECT type, COUNT(*) AS event_count FROM table GROUP BY type ORDER BY event_count DESC LIMIT 5"
  );
  const [results, setResults] = useState([]);

  useEffect(() => {
    loadVersions();
  }, [table]);

  useEffect(() => {
    if (selectedVersion !== null) {
      loadMetadata();
    }
  }, [selectedVersion]);

  async function loadVersions() {
    const res = await axios.get(`${API}/tables/${table}/versions`);
    setVersions(res.data);

    if (res.data.length > 0) {
      setSelectedVersion(res.data[0].version);
    }
  }

  async function loadMetadata() {
    const res = await axios.get(
      `${API}/tables/${table}/versions/${selectedVersion}`
    );
    setMetadata(res.data);
  }

  async function runQuery() {
    const res = await axios.post(`${API}/tables/${table}/query`, {
      query,
      version: selectedVersion,
    });

    setResults(res.data);
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <h2>Tables</h2>

        <select value={table} onChange={(e) => setTable(e.target.value)}>
          <option value="bronze">Bronze</option>
          <option value="silver">Silver</option>
          <option value="silver_corrected">Silver Corrected</option>
        </select>

        <h3>Versions</h3>

        {versions.map((v) => (
          <button
            key={v.version}
            onClick={() => setSelectedVersion(v.version)}
            className={selectedVersion === v.version ? "active" : ""}
          >
            Version {v.version}
          </button>
        ))}
      </aside>

      <main className="content">
        <h1>Lakehouse Explorer</h1>

        {metadata && (
          <div className="metadata">
            <h2>Metadata</h2>
            <p>Rows: {metadata.rowCount}</p>

            <pre>{JSON.stringify(metadata.schema, null, 2)}</pre>
          </div>
        )}

        <div className="query">
          <h2>SQL Query</h2>

          <textarea
            rows="6"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />

          <button onClick={runQuery}>Run Query</button>
        </div>

        <div className="results">
          <h2>Results</h2>

          {results.length > 0 && (
            <table>
              <thead>
                <tr>
                  {Object.keys(results[0]).map((col) => (
                    <th key={col}>{col}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {results.map((row, idx) => (
                  <tr key={idx}>
                    {Object.values(row).map((val, i) => (
                      <td key={i}>{String(val)}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </main>
    </div>
  );
}

export default App;