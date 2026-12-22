"""BI factory, step 1: write each semantic model in models.py as a PBIP folder (TMDL, Direct Lake on OneLake over lh_gold)
under framework/bi_factory/items/<workspace folder>/. Reports are added by report.py. Deploy with deploy.py."""
import json, os, shutil, uuid
from pathlib import Path
from dotenv import load_dotenv
from models import MODELS

ROOT = Path(__file__).parent
load_dotenv(ROOT.parents[1] / ".env")
ITEMS = ROOT / "items"
ONELAKE = f"https://onelake.dfs.fabric.microsoft.com/{os.environ['FABRIC_WS_ID']}/{os.environ['FABRIC_LH_GOLD_ID']}"
q = lambda name: "'" + name.replace("'", "''") + "'"  # TMDL / DAX identifier quoting


def indent(expression, tabs):
    lines = expression.splitlines()
    return lines[0] if len(lines) == 1 else "\n" + "\n".join("\t" * tabs + line for line in lines)


def table_tmdl(name, schema, entity, description, columns, measures):
    out = [f"/// {description}", f"table {q(name)}"]
    if entity == "dim_date":
        out.append("\tdataCategory: Time")
    out.append("")
    for m_name, dax, fmt, folder, m_description in measures:
        out += [f"\t/// {m_description}", f"\tmeasure {q(m_name)} = {indent(dax, 3)}"] + ([f"\t\tformatString: {fmt}"] if fmt else []) + [
                f"\t\tdisplayFolder: {folder}", ""]
    for c_name, source, dtype, options in columns:
        opts = options.split()
        out.append(f"\tcolumn {q(c_name)}")
        out.append(f"\t\tdataType: {dtype}")
        if "key" in opts or "hidden" in opts:
            out.append("\t\tisHidden")
        if entity == "dim_date" and source == "date":
            out.append("\t\tisKey")
        out += [f"\t\tdataCategory: {o[4:]}" for o in opts if o.startswith("cat=")]
        out += [f"\t\tformatString: {o[4:]}" for o in opts if o.startswith("fmt=")]
        if "key" in opts and dtype == "int64" and not any(o.startswith("fmt=") for o in opts):
            out.append("\t\tformatString: 0")
        out.append("\t\tsummarizeBy: none")
        out.append(f"\t\tsourceColumn: {source}")
        if "sort=" in options:  # always the last option; the column name may contain spaces
            out.append(f"\t\tsortByColumn: {q(options.split('sort=', 1)[1])}")
        out.append("")
    out += [f"\tpartition {q(name)} = entity", "\t\tmode: directLake", "\t\tsource", f"\t\t\tentityName: {entity}",
            f"\t\t\tschemaName: {schema}", "\t\t\texpressionSource: 'DirectLake - lh_gold'", ""]
    return "\n".join(out)


for model_name, spec in MODELS.items():
    folder = ITEMS / spec["folder"] / f"{model_name}.SemanticModel"
    shutil.rmtree(folder, ignore_errors=True)
    (folder / "definition" / "tables").mkdir(parents=True)
    (folder / "definition.pbism").write_text(json.dumps({"version": "4.0", "settings": {}}), encoding="utf-8")
    (folder / "definition" / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1604\n", encoding="utf-8")
    (folder / "definition" / "model.tmdl").write_text("\n".join([
        "model Model", "\tculture: en-US", "\tdefaultPowerBIDataSourceVersion: powerBI_V3", "\tdiscourageImplicitMeasures", "",
        *[f"ref table {q(t[0])}" for t in spec["tables"]], ""]), encoding="utf-8")
    (folder / "definition" / "expressions.tmdl").write_text("\n".join([
        "/// Direct Lake on OneLake: the Gold lakehouse of the portfolio workspace",
        "expression 'DirectLake - lh_gold' =", "\t\tlet", f'\t\t\tSource = AzureStorage.DataLake("{ONELAKE}", [HierarchicalNavigation = true])',
        "\t\tin", "\t\t\tSource", ""]), encoding="utf-8")
    sources = {t[0]: {c[1]: c[0] for c in t[4]} for t in spec["tables"]}  # gold column -> model column per table
    relationships = []
    for fact, fact_column, dim, dim_column, active in spec["relationships"]:
        rid = uuid.uuid5(uuid.NAMESPACE_URL, f"{model_name}/{fact}/{fact_column}/{dim}")
        relationships += [f"relationship {rid}", f"\tfromColumn: {q(fact)}.{q(sources[fact][fact_column])}",
                          f"\ttoColumn: {q(dim)}.{q(sources[dim][dim_column])}"] + ([] if active else ["\tisActive: false"]) + [""]
    (folder / "definition" / "relationships.tmdl").write_text("\n".join(relationships), encoding="utf-8")
    for name, schema, entity, description, columns in spec["tables"]:
        measures = spec["measures"] if name == spec.get("measures_table", "Sales") else []
        (folder / "definition" / "tables" / f"{name}.tmdl").write_text(table_tmdl(name, schema, entity, description, columns, measures), encoding="utf-8")
    print("model", folder.relative_to(ROOT), len(spec["tables"]), "tables", len(spec["measures"]), "measures")
