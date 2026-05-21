from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from pathlib import Path
import duckdb
from deltalake import DeltaTable

app = Flask(
    __name__,
    static_folder="../ui/dist",
    static_url_path=""
)

CORS(app)

DATA_DIR = Path("data/lakehouse")
VALID_TABLES = {"bronze", "silver", "silver_corrected"}


def get_table_path(table_name):
    if table_name not in VALID_TABLES:
        raise ValueError("Invalid table name")
    return DATA_DIR / table_name


@app.route("/api/health")
def health():
    return jsonify({"status": "healthy"})


@app.route("/api/tables/<table_name>/versions", methods=["GET"])
def table_versions(table_name):
    try:
        table_path = get_table_path(table_name)
        dt = DeltaTable(str(table_path))

        history = dt.history()

        result = [
            {
                "version": h["version"],
                "timestamp": h["timestamp"],
                "operation": h["operation"]
            }
            for h in history
        ]

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/tables/<table_name>/versions/<int:version_id>", methods=["GET"])
def table_metadata(table_name, version_id):
    try:
        table_path = get_table_path(table_name)

        con = duckdb.connect()
        con.execute("LOAD delta")
        con.execute(f"ATTACH '{table_path}' AS tbl (TYPE delta)")

        row_count = con.execute(
            f"SELECT COUNT(*) FROM tbl AT (VERSION => {version_id})"
        ).fetchone()[0]

        schema_rows = con.execute(
            f"DESCRIBE SELECT * FROM tbl AT (VERSION => {version_id})"
        ).fetchall()

        schema = {row[0]: row[1] for row in schema_rows}

        return jsonify({
            "rowCount": row_count,
            "schema": schema
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/tables/<table_name>/query", methods=["POST"])
def run_query(table_name):
    try:
        table_path = get_table_path(table_name)

        payload = request.get_json(force=True)

        if not payload or "query" not in payload:
            return jsonify({"error": "Missing query"}), 400

        query = payload["query"]
        version = payload.get("version")

        forbidden = [
            "drop",
            "delete",
            "update",
            "insert",
            "alter",
            "create",
            "truncate"
        ]

        query_lower = query.lower()

        if any(word in query_lower for word in forbidden):
            return jsonify({"error": "Only read-only queries allowed"}), 400

        con = duckdb.connect()
        con.execute("LOAD delta")

        if version is not None:
            con.execute(f"ATTACH '{table_path}' AS tbl (TYPE delta)")
            query = query.replace(
                "table",
                f"(SELECT * FROM tbl AT (VERSION => {version}))"
            )
        else:
            query = query.replace(
                "table",
                f"delta_scan('{table_path}')"
            )

        result = con.execute(query).fetchdf()

        return jsonify(result.to_dict(orient="records"))

    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/")
def serve_react():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/<path:path>")
def serve_static(path):
    static_file = Path(app.static_folder) / path

    if static_file.exists():
        return send_from_directory(app.static_folder, path)

    return send_from_directory(app.static_folder, "index.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)