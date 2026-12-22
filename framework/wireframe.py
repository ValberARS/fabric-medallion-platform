"""Render docs/wireframe/medallion-wireframe.html: a reading of the whole platform (sources, domains, layers, tables, lineage,
semantic layer, quality) from what is versioned in this repo: the source catalog, metadata.load_control, sql/<layer>/<domain>/*.sql,
the semantic model specs (bi_factory/models.py) and the last quality runs (experiments/*/result.json). Regenerate, do not edit the HTML.

python framework/wireframe.py
"""
import csv
import json
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "framework" / "bi_factory"))
import models  # noqa: E402

META = ROOT / "framework" / "metadata"
EXP = ROOT / "framework" / "experiments"
REF = re.compile(r"\b(?:FROM|JOIN)\s+(lh_(bronze|silver|gold))\.(\w+)\.(\w+)", re.I)


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def select_columns(sql):
    """Output columns of the main SELECT (first top-level SELECT up to its top-level FROM)."""
    lines = sql.splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip().upper() == "SELECT" and not line.startswith(" "))
    columns = []
    for line in lines[start + 1:]:
        if re.match(r"^(FROM|UNION)\b", line):
            break
        text = line.split("--")[0].strip().rstrip(",").strip()
        if not text:
            continue
        alias = re.search(r"\bAS\s+(\w+)$", text, re.I) or re.search(r"(?:\w+\.)?(\w+)$", text)
        if alias:
            columns.append(alias.group(1))
    return columns


def sql_objects(layer):
    objects = []
    for path in sorted((ROOT / "sql" / layer).rglob("*.sql")):
        sql = path.read_text(encoding="utf-8")
        header = [line[2:].strip() for line in sql.splitlines() if line.startswith("--")]
        domain = path.parent.name
        name = path.stem.replace("-", "_")
        key = next((h.split(":", 1)[1].strip() for h in header if h.startswith("key:")), "")
        description = [h for h in header if not h.startswith("key:")]
        objects.append({
            "layer": layer, "domain": domain, "table": name, "full_name": f"{domain}.{name}",
            "grain": description[0].split(":", 1)[-1].strip() if description else "",
            "notes": " ".join(description[1:]), "key": key, "columns": select_columns(sql),
            "reads": sorted({f"{m.group(2).lower()}.{m.group(3)}.{m.group(4)}" for m in REF.finditer(sql)}),
            "file": path.relative_to(ROOT).as_posix(), "sql": sql,
        })
    return objects


def main():
    catalog = read_csv(META / "source_catalog.csv")
    load_control = read_csv(META / "load_control.csv")
    bronze_run = {r["load_id"]: r for r in load_json(EXP / "bronze_full_load" / "result.json") or []}
    silver_q = load_json(EXP / "silver_quality" / "result.json") or {}
    gold_q = load_json(EXP / "gold_quality" / "result.json") or {}
    silver_rows = {r["load_id"]: r["silver_rows"] for r in silver_q.get("row_counts", [])}
    gold_rows = {r["dimension"]: r["rows"] for r in gold_q.get("dimensions", [])}
    for r in gold_q.get("fact_foreign_keys", []):
        gold_rows.setdefault(r["foreign_key"].split(".")[0] + "." + r["foreign_key"].split(".")[1], r["rows"])

    # source tables (catalog) joined to their bronze row
    bronze_by_source = {r["source_object"]: r for r in load_control if r["target_layer"] == "bronze"}
    tables = defaultdict(lambda: {"columns": []})
    for c in catalog:
        key = f'{c["source_database"]}.{c["source_schema"]}.{c["source_table"]}'
        t = tables[key]
        t.update(source_system=c["source_system"], database=c["source_database"], schema=c["source_schema"], table=c["source_table"],
                 row_count=int(float(c["row_count"] or 0)))
        t["columns"].append({"name": c["column_name"], "type": c["data_type"], "length": c["max_length"],
                             "nullable": c["is_nullable"] == "1", "pk": c["is_pk"] == "1"})
    silver = sql_objects("silver")
    gold = sql_objects("gold")
    downstream = defaultdict(list)
    for obj in silver + gold:
        for ref in obj["reads"]:
            downstream[ref].append(f'{obj["layer"]}.{obj["full_name"]}')
    source_tables = []
    for key, t in sorted(tables.items()):
        b = bronze_by_source.get(key, {})
        bronze_name = f'bronze.{b.get("target_schema")}.{b.get("target_table")}' if b else ""
        source_tables.append({**t, "source": key, "domain": b.get("domain", t["schema"].lower()),
                              "column_count": len(t["columns"]), "pk": ", ".join(c["name"] for c in t["columns"] if c["pk"]),
                              "bronze": bronze_name, "active": b.get("is_active") == "1", "notes": b.get("notes", ""),
                              "silver": downstream.get(bronze_name, []), "bronze_status": bronze_run.get(bronze_name, {}).get("status")})

    # load_control without connection ids, with the last measured row count per target
    rows = []
    for r in load_control:
        target = f'{r["target_layer"]}.{r["target_schema"]}.{r["target_table"]}'
        measured = (bronze_run.get(target, {}).get("bronze_rows") if r["target_layer"] == "bronze" else
                    silver_rows.get(target) if r["target_layer"] == "silver" else gold_rows.get(f'{r["target_schema"]}.{r["target_table"]}'))
        rows.append({k: r[k] for k in ("target_layer", "target_schema", "target_table", "domain", "source_system", "source_object",
                                       "load_method", "key_columns", "load_sequence", "load_weight", "is_active", "notes")} |
                    {"source_query": r["source_query"], "rows": measured})

    # semantic layer: Gold column -> business name, from the model specs
    semantic = []
    for name, m in models.MODELS.items():
        tables_ = [{"name": t[0], "schema": t[1], "gold_table": t[2], "description": t[3],
                    "columns": [{"business": c[0], "gold": c[1], "type": c[2], "options": c[3],
                                 "hidden": "key" in c[3].split() or "hidden" in c[3].split()} for c in t[4]]} for t in m["tables"]]
        semantic.append({"model": name, "folder": m["folder"], "description": m["description"], "tables": tables_,
                         "relationships": [dict(zip(("from_table", "from_column", "to_table", "to_column", "active"), r)) for r in m["relationships"]],
                         "measures": [dict(zip(("name", "dax", "format", "folder", "description"), x)) for x in m["measures"]]})
    exposed = {(t["schema"], t["gold_table"]): {c["gold"] for c in t["columns"]} for s in semantic for t in s["tables"]}
    views = {v["table"]: v for v in load_json(EXP / "business_views" / "result.json") or []}
    for g in gold:
        g["view"] = views.get(g["full_name"])
        cols = exposed.get((g["domain"], g["table"]))
        g["not_in_model"] = [c for c in g["columns"] if cols is not None and c not in cols]
        g["model_tables"] = [f'{s["model"]} · {t["name"]}' for s in semantic for t in s["tables"] if (t["schema"], t["gold_table"]) == (g["domain"], g["table"])]
        g["type"] = g["table"].split("_")[0]
        g["rows"] = gold_rows.get(g["full_name"])
    for s in silver:
        s["rows"] = silver_rows.get(f'silver.{s["full_name"]}')
        s["gold"] = downstream.get(f'silver.{s["full_name"]}', [])

    data = {"generated": date.today().isoformat(), "source_tables": source_tables, "load_control": rows, "silver": silver, "gold": gold,
            "semantic": semantic, "quality": {"bronze": list(bronze_run.values()), "silver": silver_q, "gold": gold_q}}
    # the template is a page fragment (head part, <!--BODY-->, body part): the repo copy gets a full document around it,
    # the artifact copy (--artifact <path>) is the fragment itself, wrapped by the Artifact host at publish time
    template = (ROOT / "framework" / "wireframe.html").read_text(encoding="utf-8")
    payload = json.dumps(data, default=str)
    head, body = template.replace("__DATA__", payload.replace("</", "<\\/")).split("<!--BODY-->", 1)
    out = ROOT / "docs" / "wireframe" / "medallion-wireframe.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
                   '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
                   f"{head}</head>\n<body>\n{body}</body>\n</html>\n", encoding="utf-8")
    print(out.relative_to(ROOT), round(out.stat().st_size / 1024), "KB")
    if "--artifact" in sys.argv:
        # the data ships beside the page as wireframe-data.json (fetched at load), keeping the published page small
        artifact = Path(sys.argv[sys.argv.index("--artifact") + 1])
        page = template.replace("__DATA__", 'await fetch("wireframe-data.json").then(r => r.json())').replace("<!--BODY-->\n", "")
        artifact.parent.mkdir(parents=True, exist_ok=True)
        artifact.write_text(page, encoding="utf-8")
        (artifact.parent / "wireframe-data.json").write_text(payload, encoding="utf-8")
        print(artifact, round(artifact.stat().st_size / 1024), "KB + wireframe-data.json", round(len(payload) / 1024), "KB")


if __name__ == "__main__":
    main()
