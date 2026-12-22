"""Knowledge documents of the Sales Insights agent (uploaded to the agent as files): written as .docx into knowledge/.

- Sales Metrics Glossary: generated from the semantic model specs (bi_factory/models.py), so definitions never drift from the model.
- Dashboard FAQ: how the numbers behave (coverage, like-for-like previous year, country vs territory, refresh).
- Commercial Policy (sample): a fictitious policy for the AdventureWorks sample company, marked as such, so the agent has
  non-numeric knowledge to cite (discount approvals, territory ownership, data requests).

python power-platform/sales-insights-agent/knowledge.py
"""
import sys
from pathlib import Path

from docx import Document
from docx.shared import Pt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "framework" / "bi_factory"))
import models  # noqa: E402

OUT = HERE / "knowledge"
FOLDERS = {"01 Base": "Base measures", "02 Time": "Time comparisons", "04 Percentages": "Ratios and percentages"}


def new(title, subtitle):
    doc = Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)
    doc.add_heading(title, 0)
    doc.add_paragraph(subtitle).italic = True
    return doc


def glossary():
    model = models.MODELS["Commercial Sales"]
    doc = new("Sales Metrics Glossary", "Commercial Sales Power BI model (AdventureWorks). Generated from the model definition; "
              "each metric below is a measure of the model and has the same name in the dashboard and in the Sales Insights agent.")
    doc.add_paragraph(model["description"])
    for folder, heading in FOLDERS.items():
        doc.add_heading(heading, 1)
        for name, dax, _fmt, f, description in model["measures"]:
            if f != folder:
                continue
            p = doc.add_paragraph(style="List Bullet")
            p.add_run(name).bold = True
            p.add_run(f": {description}")
    doc.add_heading("Dimensions", 1)
    for name, _schema, _table, description, columns in model["tables"][1:]:
        visible = [c[0] for c in columns if "key" not in c[3].split() and "hidden" not in c[3].split()]
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(name).bold = True
        p.add_run(f": {description} Attributes: {', '.join(visible)}.")
    return doc


def faq():
    doc = new("Sales Dashboard FAQ", "How the Commercial Sales numbers behave. Applies to the Power BI dashboard, the Fabric app and the Sales Insights agent.")
    qa = [
        ("Which period does the data cover?", "Orders from May 2011 to June 2014. 2014 is a partial year (January to June). "
         "2013 is the latest complete year and the default when no year is given."),
        ("How is the comparison with the previous year calculated?", "Like for like: the previous-year figure covers the same months as the "
         "current selection. For a partial year such as 2014, January to June 2014 is compared with January to June 2013, never with the full 2013."),
        ("What is the difference between country and territory?", "Country is the ship-to country of the order (where the goods were delivered). "
         "Territory and territory group (North America, Europe, Pacific) are the sales territory that owns the order. They usually agree, "
         "but they answer different questions: where the goods went versus which sales team owns the order."),
        ("Why can the sum of the products differ from the total in a ranking?", "Rankings show the top N members. The share of each member is "
         "calculated over all members in the selection, so the top 10 shares add up to less than 100% when there are more than 10 members."),
        ("What is positivation?", "The share of the customer base (every customer who ordered at least once up to the end of the period) that "
         "ordered in the period. Over all years it is 100% by definition, so it is meaningful for one year or one month."),
        ("Are freight and taxes included in net sales?", "No. Net Sales is the sum of order line totals after line discounts, in USD. "
         "Freight and tax are recorded at order header level and are excluded."),
        ("How fresh are the numbers?", "The model reads the Gold layer of the Fabric lakehouse in Direct Lake mode, loaded by the "
         "metadata-driven medallion pipeline. The agent and the dashboard always read the same version of the data."),
        ("Where do the agent's numbers come from?", "Every number comes from a DAX query on the Commercial Sales Power BI model, the same model "
         "behind the dashboard. The agent does not estimate or calculate figures on its own; if a query fails it says so."),
    ]
    for q, a in qa:
        doc.add_heading(q, 2)
        doc.add_paragraph(a)
    return doc


def policy():
    doc = new("Commercial Policy (sample)", "Sample document for the AdventureWorks demo company, created for this portfolio. "
              "It is not a real company policy.")
    sections = [
        ("1. Discounts", ["Line discounts up to 5% may be granted by the sales person.",
                          "Discounts from 5% to 15% require approval by the territory sales manager.",
                          "Discounts above 15% require approval by the commercial director and are limited to volume promotions.",
                          "Discounts are always recorded on the order line so that Net Sales and % Discount stay accurate."]),
        ("2. Territories and accounts", ["Each reseller account belongs to one sales territory and one sales person.",
                                         "Online orders have no sales person and are reported as Online in rankings.",
                                         "Territory groups are North America, Europe and Pacific."]),
        ("3. Targets and reviews", ["Targets are set per sales person and territory for each calendar year.",
                                    "Monthly reviews use the Commercial Sales dashboard: net sales against the same months of the previous year, "
                                    "margin %, positivation and new customers."]),
        ("4. Data requests", ["Requests for new metrics, new reports or data corrections are opened through the Sales Insights agent "
                              "(\"open a data request\") or with the BI team.",
                              "The BI team answers within two business days and records the request number in the reply."]),
    ]
    for heading, items in sections:
        doc.add_heading(heading, 1)
        for item in items:
            doc.add_paragraph(item, style="List Bullet")
    return doc


def main():
    OUT.mkdir(exist_ok=True)
    for name, build in [("Sales Metrics Glossary.docx", glossary), ("Sales Dashboard FAQ.docx", faq), ("Commercial Policy (sample).docx", policy)]:
        build().save(OUT / name)
        print(OUT / name)


if __name__ == "__main__":
    main()
