"""BI factory, step 2: write one PBIR report per semantic model next to it in items/, plus a .pbip to open both in Desktop.

Presentation follows the Start BIAI samples (harness samples/ibcs-closing-en, skill report-executive-theme, native visuals only):
cover with a dark panel and clickable page cards, header card with a three-line title, tab navigation and a synced year
slicer, a multi-value new card for the KPIs, a dynamic DAX message per page (storytelling), actual vs previous year by month
with the variance coloured in the labels, variance bars coloured by impact and matrices with data bars.
Colours come from .dp/client-identity.md. Deterministic output (fixed names). Deploy with deploy.py.
"""
import hashlib, json, re, shutil
from pathlib import Path

ROOT = Path(__file__).parent
ITEMS = ROOT / "items"
identity = dict(re.findall(r"^\| ([\w.]+) \| (.+?) \|$", (ROOT.parents[1] / ".dp/client-identity.md").read_text(encoding="utf-8"), re.M))
brand = {k.split(".")[1]: v for k, v in identity.items() if k.startswith("brand.")}
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
VERSIONS = {"visual": "2.11.0", "report": "3.4.0", "page": "2.3.1"}  # as in the harness samples (Fluent2-CY26SU10 base theme)
M = "Sales"  # table that holds the measures; set per report from the model's measures_table (the helpers read it when called)
YEAR = ("Date", "Year")  # year slicer column; set per report

C = {"ac": brand["PRIMARY"], "py": "#A6A6A6", "good": brand["positive"], "bad": brand["negative"],
     "text": brand["neutral_dark"], "muted": brand["neutral_mid"], "accent": brand["SECONDARY"], "bar": "#BCD3E8"}
UI = {"page": "#F2F4F7", "card": "#FFFFFF", "border": "#E3E7ED", "shadow": "#1F2937", "tile": "#F6F7F9", "dark": "#14273D"}
FONT = brand["font"]

# ---------- PBIR encoding ----------
L = lambda v: {"expr": {"Literal": {"Value": v}}}
S = lambda s: L("'" + str(s).replace("'", "''") + "'")
B = lambda b: L("true" if b else "false")
D = lambda n: L(f"{n}D")
I = lambda n: L(f"{n}L")
fill = lambda hex_: {"solid": {"color": S(hex_)}}
mref = lambda name: {"Measure": {"Expression": {"SourceRef": {"Entity": M}}, "Property": name}}
cref = lambda t, c: {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}
fill_measure = lambda m: {"solid": {"color": {"expr": mref(m)}}}
pm = lambda name, display=None: {"field": mref(name), "queryRef": f"{M}.{name}", "nativeQueryRef": name} | ({"displayName": display} if display else {})
pc = lambda t, c, display=None: {"field": cref(t, c), "queryRef": f"{t}.{c}", "nativeQueryRef": c} | ({"displayName": display} if display else {})
q = lambda name: f"{M}.{name}"
wildcard = lambda metadata=None: {"data": [{"dataViewWildcard": {"matchingOption": 1}}]} | ({"metadata": metadata} if metadata else {})
sort_by = lambda field, direction="Ascending": {"sort": [{"field": field, "direction": direction}], "isDefaultSort": True}
st = lambda id_, properties: {"properties": properties, "selector": {"id": id_}}
fid = lambda tag: "Filter" + hashlib.md5(tag.encode()).hexdigest()[:24]


def in_filter(table, column, literals, tag):
    return {"name": fid(tag), "field": cref(table, column), "type": "Categorical", "howCreated": "User", "filter": {
        "Version": 2, "From": [{"Name": "f", "Entity": table, "Type": 0}],
        "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "f"}}, "Property": column}}],
                                        "Values": [[{"Literal": {"Value": v}}] for v in literals]}}}]}}


def top_n(table, column, measure, n, tag):
    return {"name": fid(tag), "field": cref(table, column), "type": "TopN", "filter": {"Version": 2, "From": [
        {"Name": "subquery", "Expression": {"Subquery": {"Query": {"Version": 2,
            "From": [{"Name": "d", "Entity": table, "Type": 0}, {"Name": "f", "Entity": M, "Type": 0}],
            "Select": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": column}, "Name": "field"}],
            "OrderBy": [{"Direction": 2, "Expression": {"Measure": {"Expression": {"SourceRef": {"Source": "f"}}, "Property": measure}}}],
            "Top": n}}}, "Type": 2},
        {"Name": "d", "Entity": table, "Type": 0}],
        "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": column}}],
                                        "Table": {"SourceRef": {"Source": "subquery"}}}}}]}}


# ---------- geometry (1920x1080, 12-column grid, content rows 2..12 between y=136 and y=1040) ----------
snap = lambda n: round(n / 8) * 8
X0, G, CW = 32, 24, (1856 - 11 * 24) / 12
Y0, RH = 136, (904 - 10 * 24) / 11


def region(c1, r1, c2, r2):
    x1, x2 = snap(X0 + (c1 - 1) * (CW + G)), snap(X0 + (c2 - 1) * (CW + G) - G)
    y1, y2 = snap(Y0 + (r1 - 2) * (RH + G)), snap(Y0 + (r2 - 2) * (RH + G) - G)
    return {"x": x1, "y": y1, "width": x2 - x1, "height": y2 - y1}


# ---------- common objects ----------
def card_style():
    return {"background": [{"properties": {"show": B(True), "color": fill(UI["card"]), "transparency": D(0)}}],
            "border": [{"properties": {"show": B(True), "color": fill(UI["border"]), "radius": D(10), "width": D(1)}}],
            "dropShadow": [{"properties": {"show": B(True), "preset": S("Custom"), "position": S("Outer"), "color": fill(UI["shadow"]),
                                           "transparency": D(90), "shadowBlur": D(14), "shadowDistance": D(3), "shadowSpread": D(0), "angle": D(90)}}]}


def flat_style():
    return {"background": [{"properties": {"show": B(False)}}], "border": [{"properties": {"show": B(False)}}],
            "dropShadow": [{"properties": {"show": B(False)}}]}


def chrome(title=None, alt=None, card=True, show_title=True):
    return {"title": [{"properties": {"show": B(show_title and bool(title)), **({"text": S(title)} if title else {}), "fontSize": D(12),
                                      "bold": B(True), "fontColor": fill(C["text"])}}],
            **(card_style() if card else flat_style()),
            "visualHeader": [{"properties": {"show": B(False)}}], "subTitle": [{"properties": {"show": B(False)}}],
            "padding": [{"properties": {k: D(v) for k, v in zip(("top", "bottom", "left", "right"), (12, 12, 16, 16) if card else (4, 4, 4, 4))}}],
            **({"general": [{"properties": {"altText": S(alt)}}]} if alt else {})}


def textbox(name, pos, lines):
    return {"name": name, "pos": pos, "visual": {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": [
        {"textRuns": [{"value": value, "textStyle": {"fontFamily": FONT, "fontSize": f"{size}px", **({"fontWeight": weight} if weight else {}),
                                                     "color": color or C["text"]}} for value, size, weight, color in runs],
         "horizontalTextAlignment": "left"} for runs in lines]}}]},
        "visualContainerObjects": {**flat_style(), "padding": [{"properties": {k: D(0) for k in ("top", "bottom", "left", "right")}}]}}}


def header_card():
    t = textbox("header", {"x": 32, "y": 16, "width": 1856, "height": 96}, [[(" ", 10, None, None)]])
    t["visual"]["visualContainerObjects"] = {**card_style(), "padding": [{"properties": {k: D(0) for k in ("top", "bottom", "left", "right")}}],
                                             "general": [{"properties": {"altText": S("Header background")}}]}
    return t


def page_title(who, what, unit):  # three lines: who / what + unit / when (dynamic period card below the second line)
    return [textbox("title", {"x": 56, "y": 22, "width": 456, "height": 56}, [[(who, 12, None, C["muted"])], [(what, 20, "bold", None), (f" {unit}", 20, None, None)]]),
            period_card("titlePeriod", {"x": 52, "y": 78, "width": 460, "height": 28}, 12, C["muted"])]


def period_card(name, pos, size, color, accent=False):
    return {"name": name, "pos": pos, "visual": {"visualType": "cardVisual",
        "query": {"queryState": {"Data": {"projections": [pm("UX Period", "Period")]}}},
        "objects": {"value": [{"properties": {"fontSize": D(size), "fontColor": fill(color), "horizontalAlignment": S("left")}, "selector": {"id": "default"}}],
                    "label": [{"properties": {"show": B(False)}, "selector": {"id": "default"}}],
                    "outline": [{"properties": {"show": B(False)}, "selector": {"id": "default"}}],
                    "accentBar": [{"properties": {"show": B(accent), "position": S("Left"), "width": D(4), "color": fill(C["good"])}, "selector": {"id": "default"}}],
                    "padding": [{"properties": {"paddingUniform": D(2)}, "selector": {"id": "default"}}],
                    "layout": [{"properties": {"paddingUniform": D(0)}, "selector": {"id": "default"}}],
                    "cardCalloutArea": [{"properties": {"show": B(True), "backgroundFillColor": fill(UI["dark"]), "backgroundTransparency": D(100)}}],
                    "fillCustom": [{"properties": {"show": B(True), "fillColor": fill(UI["dark"]), "transparency": D(100)}, "selector": {"id": "default"}}]},
        "visualContainerObjects": {**flat_style(), "title": [{"properties": {"show": B(False)}}], "visualHeader": [{"properties": {"show": B(False)}}],
                                   "padding": [{"properties": {k: D(0) for k in ("top", "bottom", "left", "right")}}],
                                   "general": [{"properties": {"altText": S("Period with sales in the selection")}}]}}}


def footer(text):
    return textbox("footer", {"x": 32, "y": 1048, "width": 1856, "height": 24}, [[(text, 10, None, C["muted"])]])


HEADER_Y, HEADER_H = 40, 48


def navigator():
    return {"name": "navigation", "pos": {"x": 560, "y": HEADER_Y, "width": 640, "height": HEADER_H}, "visual": {"visualType": "pageNavigator", "objects": {
        "shape": [{"properties": {"tileShape": S("rectangleRoundedByPixel"), "rectangleRoundedCurve": D(8)}}],
        "layout": [{"properties": {"cellPadding": D(4)}}],
        "fill": [st("default", {"show": B(True), "fillColor": fill(UI["card"]), "transparency": D(100)}),
                 st("hover", {"show": B(True), "fillColor": fill(UI["page"]), "transparency": D(0)}),
                 st("selected", {"show": B(True), "fillColor": fill(UI["card"]), "transparency": D(100)})],
        "outline": [st(i, {"show": B(False), "lineColor": fill(UI["card"]), "transparency": D(100), "weight": D(0)}) for i in ("default", "hover", "selected")],
        "text": [st("default", {"fontFamily": S(FONT), "fontSize": D(12), "fontColor": fill(C["muted"]), "bold": B(False), "leftMargin": D(2), "rightMargin": D(2)}),
                 st("hover", {"fontColor": fill(C["text"])}),
                 st("selected", {"fontFamily": S(f"{FONT} Semibold"), "fontColor": fill(C["text"]), "bold": B(True)})],
        "accentBar": [st("default", {"show": B(False)}), st("hover", {"show": B(True), "position": S("Bottom"), "width": D(2), "color": fill(UI["border"])}),
                      st("selected", {"show": B(True), "position": S("Bottom"), "width": D(3), "color": fill(C["ac"])})]},
        "visualContainerObjects": {**flat_style(), "general": [{"properties": {"altText": S("Page navigation")}}]}}}


def year_slicer(years, pos=None):  # dropdown list slicer, single year, latest first, synced across pages
    return {"name": "year", "pos": pos or {"x": 1536, "y": HEADER_Y, "width": 320, "height": HEADER_H},
            "filters": [in_filter(*YEAR, [f"{y}L" for y in years], "years")],
            "visual": {"visualType": "listSlicer", "syncGroup": {"groupName": "Year", "fieldChanges": True, "filterChanges": True},
                       "query": {"queryState": {"Values": {"projections": [pc(*YEAR)]}}, "sortDefinition": sort_by(cref(*YEAR), "Descending")},
                       "objects": {
                           "data": [{"properties": {"dropdownMode": B(True)}}],
                           "selection": [{"properties": {"singleSelect": B(True), "strictSingleSelect": B(True), "selectAllCheckboxEnabled": B(False)}}],
                           "selectionBox": [{"properties": {"cornerRadius": D(24), "borderShow": B(True), "borderColor": fill(UI["border"]), "borderWidth": D(1),
                                                            "backgroundShow": B(True), "backgroundColor": fill(UI["page"]), "backgroundTransparency": D(0),
                                                            "fontSize": D(12), "fontColor": fill(C["text"]), "placeholderText": S("Year")}}],
                           "pills": [{"properties": {"cornerRadius": D(12), "fontSize": D(12), "fontColor": fill(C["text"])}}],
                           "dropdownMenu": [{"properties": {"cornerRadius": D(10), "borderShow": B(True), "borderColor": fill(UI["border"]), "shadowShow": B(True),
                                                            "shadowColor": fill(UI["shadow"]), "shadowTransparency": D(88), "shadowBlur": D(12), "shadowPosition": S("bottom")}}]},
                       "visualContainerObjects": {**chrome("Year", "Dropdown list slicer: year (synced on every page)", card=False, show_title=False)}}}


def kpi_card(name, pos, items, title):  # items: (measure, label, colour measure or None)
    return {"name": name, "pos": pos, "visual": {"visualType": "cardVisual",
        "query": {"queryState": {"Data": {"projections": [pm(m, label) for m, label, _ in items]}}},
        "objects": {"value": [{"properties": {"fontSize": D(26), "fontColor": fill(C["text"]), "labelDisplayUnits": D(0)}, "selector": {"id": "default"}},
                              *[{"properties": {"fontColor": fill_measure(color)}, "selector": {"metadata": q(m)}} for m, _, color in items if color]],
                    "label": [{"properties": {"fontSize": D(12), "fontColor": fill(C["muted"])}, "selector": {"id": "default"}}],
                    "outline": [{"properties": {"show": B(False)}, "selector": {"id": "default"}}],
                    "padding": [{"properties": {"paddingUniform": D(8)}, "selector": {"id": "default"}}],
                    "layout": [{"properties": {"paddingUniform": D(0)}, "selector": {"id": "default"}}],
                    "cardCalloutArea": [{"properties": {"show": B(True), "paddingUniform": I(8), "rectangleRoundedCurve": I(8),
                                                        "backgroundFillColor": fill(UI["tile"]), "backgroundTransparency": D(0)}}]},
        "visualContainerObjects": chrome(title, "KPI card: " + ", ".join(label for _, label, _ in items))}}


def message_card(name, pos, measure, title="What the data says"):  # classic card: it wraps long text (the new card does not)
    return {"name": name, "pos": pos, "visual": {"visualType": "card",
        "query": {"queryState": {"Values": {"projections": [pm(measure, "Message")]}}},
        "objects": {"labels": [{"properties": {"fontSize": D(14), "color": fill(C["text"]), "fontFamily": S(FONT)}}],
                    "categoryLabels": [{"properties": {"show": B(False)}}],
                    "wordWrap": [{"properties": {"show": B(True)}}]},
        "visualContainerObjects": {**chrome(title, "Dynamic message written in DAX for the current selection", show_title=bool(title)),
                                   "border": [{"properties": {"show": B(True), "color": fill(C["ac"]), "radius": D(10), "width": D(1)}}]}}}


def axes(legend=False):
    return {"valueAxis": [{"properties": {"show": B(False), "gridlineShow": B(False)}}],
            "categoryAxis": [{"properties": {"show": B(True), "gridlineShow": B(False), "fontSize": D(11), "labelColor": fill(C["text"])}}],
            "labels": [{"properties": {"show": B(True), "fontSize": D(10), "color": fill(C["text"])}}],
            "legend": [{"properties": {"show": B(legend)}}]}


def actual_vs_py(name, pos, title, alt):  # signature chart: overlapping AC/PY columns by month, Δ% PY coloured in the AC label
    return {"name": name, "pos": pos, "visual": {"visualType": "clusteredColumnChart",
        "query": {"queryState": {"Category": {"projections": [pc("Date", "Month Short", "Month")]},
                                 "Y": {"projections": [pm("Net Sales PY", "Previous year"), pm("Net Sales", "Actual")]},
                                 "Tooltips": {"projections": [pm("Net Sales Δ PY", "Δ PY")]}},
                  "sortDefinition": sort_by(cref("Date", "Month Short"))},
        "objects": {**axes(True),
                    "labels": [{"properties": {"show": B(True), "fontSize": D(10), "color": fill(C["text"]), "labelPosition": S("OutsideEnd"),
                                               "labelContentLayout": S("MultiLine"), "enableBackground": B(True), "backgroundColor": fill(UI["card"]), "backgroundTransparency": D(0)}},
                               {"properties": {"showSeries": B(False)}, "selector": {"metadata": q("Net Sales PY")}},
                               {"properties": {"enableDetailDataLabel": B(True), "detailContentType": S("Custom"), "detailFontSize": D(10), "detailBold": B(True)},
                                "selector": {"metadata": q("Net Sales")}},
                               {"properties": {"dynamicLabelDetail": {"expr": mref("UX Label Net Sales Δ% PY")}, "detailColor": fill_measure("UX Color Net Sales Δ PY")},
                                "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}],
                    "legend": [{"properties": {"show": B(True), "position": S("Top"), "fontSize": D(11)}}],
                    "layout": [{"properties": {"clusteredGapOverlaps": B(True)}}],
                    "dataPoint": [{"properties": {"fill": fill(C["py"])}, "selector": {"metadata": q("Net Sales PY")}},
                                  {"properties": {"fill": fill(C["ac"])}, "selector": {"metadata": q("Net Sales")}}]},
        "visualContainerObjects": chrome(title, alt)}}


def bar(name, pos, title, alt, table, column, measure, n=None, color_measure=None, ascending=False):
    return {"name": name, "pos": pos, "filters": [top_n(table, column, measure, n, f"{name}{column}")] if n else None, "visual": {"visualType": "clusteredBarChart",
        "query": {"queryState": {"Category": {"projections": [pc(table, column)]}, "Y": {"projections": [pm(measure)]}},
                  "sortDefinition": sort_by(mref(measure), "Ascending" if ascending else "Descending")},
        "objects": {**axes(), "dataPoint": [{"properties": {"fill": fill_measure(color_measure)}, "selector": wildcard()}] if color_measure
                    else [{"properties": {"fill": fill(C["ac"])}}]},
        "visualContainerObjects": chrome(title, alt)}}


def combo(name, pos, title, alt, category, columns, lines):  # columns and a line on one value axis; category = (table, column)
    return {"name": name, "pos": pos, "visual": {"visualType": "lineClusteredColumnComboChart",
        "query": {"queryState": {"Category": {"projections": [pc(*category)]}, "Y": {"projections": [pm(m, d) for m, d in columns]},
                                 "Y2": {"projections": [pm(m, d) for m, d in lines]}},
                  "sortDefinition": sort_by(cref(*category))},
        "objects": {**axes(True), "legend": [{"properties": {"show": B(True), "position": S("Top"), "fontSize": D(11)}}],
                    "categoryAxis": [{"properties": {"show": B(True), "axisType": S("Categorical"), "gridlineShow": B(False), "fontSize": D(11),
                                                     "labelColor": fill(C["text"]), "showAxisTitle": B(True), "titleText": S("Fiscal month"),
                                                     "titleFontSize": D(11), "titleColor": fill(C["muted"])}}],
                    "valueAxis": [{"properties": {"show": B(False), "gridlineShow": B(False), "secShow": B(False), "alignZeros": B(True)}}],
                    "lineStyles": [{"properties": {"strokeWidth": D(3), "lineStyle": S("dashed"), "showMarker": B(True), "markerSize": D(5)}}],
                    "labels": [{"properties": {"show": B(True), "fontSize": D(10), "color": fill(C["text"]), "labelDisplayUnits": D(1000000), "labelPrecision": I(1)}},
                               *[{"properties": {"showSeries": B(False)}, "selector": {"metadata": q(m)}} for m, _ in lines]],
                    "dataPoint": [*[{"properties": {"fill": fill(C["ac"])}, "selector": {"metadata": q(m)}} for m, _ in columns],
                                  *[{"properties": {"fill": fill(C["accent"])}, "selector": {"metadata": q(m)}} for m, _ in lines]]},
        "visualContainerObjects": chrome(title, alt)}}


def table(name, pos, title, alt, columns, measures, sort_column=None, color_rules=()):  # flat table: columns (table, column, display) + measures (name, display)
    return {"name": name, "pos": pos, "visual": {"visualType": "tableEx",
        "query": {"queryState": {"Values": {"projections": [pc(t, c, d) for t, c, d in columns] + [pm(m, d) for m, d in measures]}},
                  **({"sortDefinition": sort_by(cref(*sort_column), "Descending")} if sort_column else {})},
        "objects": {"columnHeaders": [{"properties": {"fontSize": D(12), "bold": B(True), "fontColor": fill(C["text"]), "autoSizeColumnWidth": B(True)}}],
                    "values": [{"properties": {"fontSize": D(12), "fontColorPrimary": fill(C["text"]), "backColorPrimary": fill("#FFFFFF"), "backColorSecondary": fill("#FFFFFF")}},
                               *[{"properties": {"fontColor": fill_measure(color)}, "selector": {"metadata": f"{t}.{c}"}} for (t, c), color in color_rules]],
                    "total": [{"properties": {"totals": B(True), "fontSize": D(12)}}],
                    "grid": [{"properties": {"gridVertical": B(False), "gridHorizontal": B(True), "gridHorizontalColor": fill("#E6E6E6"), "rowPadding": D(6)}}]},
        "visualContainerObjects": {**chrome(title, alt), "stylePreset": [{"properties": {"name": S("None")}}]}}}


def matrix(name, pos, title, alt, rows, values, bars=(), n=None, sort_measure=None, color_rules=()):
    v = {"name": name, "pos": pos, "filters": [top_n(*rows[0], sort_measure, n, f"{name}top")] if n else None, "visual": {"visualType": "pivotTable",
        "query": {"queryState": {"Rows": {"projections": [pc(t, c) for t, c in rows]}, "Values": {"projections": [pm(m, d) for m, d in values]}},
                  **({"sortDefinition": sort_by(mref(sort_measure), "Descending")} if sort_measure else {})},
        "objects": {"columnHeaders": [{"properties": {"columnAdjustment": S("growToFit"), "autoSizeColumnWidth": B(True), "fontSize": D(12), "bold": B(True),
                                                      "fontColor": fill(C["text"]), "alignment": S("Right")}}],
                    "rowHeaders": [{"properties": {"fontSize": D(12), "fontColor": fill(C["text"])}}],
                    "values": [{"properties": {"fontSize": D(12), "fontColorPrimary": fill(C["text"]), "backColorPrimary": fill("#FFFFFF"), "backColorSecondary": fill("#FFFFFF")}},
                               *[{"properties": {"fontColor": fill_measure(color)}, "selector": wildcard(q(m))} for m, color in color_rules]],
                    "subTotals": [{"properties": {"rowSubtotals": B(True), "columnSubtotals": B(False)}}],
                    "grid": [{"properties": {"gridVertical": B(False), "gridHorizontal": B(True), "gridHorizontalColor": fill("#E6E6E6"), "rowPadding": D(6)}}],
                    "columnFormatting": [{"properties": {"dataBars": {"positiveColor": fill(color), "negativeColor": fill(C["bad"]), "axisColor": fill(C["text"]),
                                                                      "reverseDirection": B(False), "hideText": B(False)}}, "selector": {"metadata": q(m)}} for m, color in bars]},
        "visualContainerObjects": {**chrome(title, alt), "stylePreset": [{"properties": {"name": S("None")}}]}}}
    return v


NOTE = ["Sample data (Microsoft, SQLBI) loaded from SQL Server", "through a metadata-driven medallion on Microsoft Fabric.",
        "Amounts in USD. PY = same months of the previous year."]


def cover(company, title_lines, description, pages, about, years, note=NOTE):
    v = []
    panel = textbox("panel", {"x": 32, "y": 32, "width": 736, "height": 1016}, [
        [(company.upper(), 12, "bold", "#9CA3AF")], [(" ", 40, None, None)],
        *[[(line, 52, "bold" if i == 0 else None, "#FFFFFF")] for i, line in enumerate(title_lines)],
        [(" ", 16, None, None)], *[[(line, 17, None, "#E5E7EB")] for line in description]])
    panel["visual"]["visualContainerObjects"] = {
        "background": [{"properties": {"show": B(True), "color": fill(UI["dark"]), "transparency": D(0)}}],
        "border": [{"properties": {"show": B(True), "color": fill(UI["dark"]), "radius": D(16), "width": D(1)}}],
        "dropShadow": [{"properties": {"show": B(True), "preset": S("Custom"), "position": S("Outer"), "color": fill(UI["shadow"]), "transparency": D(80),
                                       "shadowBlur": D(24), "shadowDistance": D(6), "shadowSpread": D(0), "angle": D(90)}}],
        "padding": [{"properties": {"top": D(72), "bottom": D(48), "left": D(64), "right": D(48)}}],
        "general": [{"properties": {"altText": S("Cover: report title")}}]}
    v.append(panel)
    v.append(period_card("period", {"x": 96, "y": 600, "width": 608, "height": 72}, 24, "#FFFFFF", accent=True))
    v.append(textbox("note", {"x": 96, "y": 936, "width": 640, "height": 88}, [[(line, 12, None, "#9CA3AF")] for line in note]))
    v.append(textbox("intro", {"x": 832, "y": 72, "width": 640, "height": 88}, [[("CONTENTS", 12, "bold", C["muted"])], [("Choose a page", 28, "bold", None)]]))
    v.append(textbox("yearLabel", {"x": 1568, "y": 72, "width": 320, "height": 24}, [[("Year", 12, None, C["muted"])]]))
    v.append(year_slicer(years, {"x": 1568, "y": 104, "width": 320, "height": 48}))
    for i, (page, number, name, desc) in enumerate(pages):
        pos = {"x": 832, "y": 200 + i * 216, "width": 1056, "height": 192}
        tile = textbox(f"card{number}", pos, [[(number, 12, "bold", C["muted"])], [(name, 26, "bold", None)], [(desc, 15, None, C["muted"])]])
        tile["visual"]["visualContainerObjects"] = {**card_style(), "padding": [{"properties": {"top": D(28), "bottom": D(20), "left": D(40), "right": D(120)}}],
                                                    "general": [{"properties": {"altText": S(f"Card for the {name} page")}}]}
        v.append(tile)
        v.append({"name": f"go{number}", "pos": pos, "visual": {"visualType": "actionButton", "objects": {
            "text": [{"properties": {"show": B(False)}}],
            "icon": [{"properties": {"show": B(True)}},
                     st("default", {"shapeType": S("rightArrow"), "placement": S("right"), "horizontalAlignment": S("right"), "verticalAlignment": S("middle"),
                                    "lineColor": fill(C["muted"]), "lineWeight": I(2), "iconSize": D(28), "rightMargin": I(40)}),
                     st("hover", {"lineColor": fill(C["ac"])})],
            "fill": [{"properties": {"show": B(True)}}, st("default", {"fillColor": fill(UI["card"]), "transparency": D(100)}),
                     st("hover", {"fillColor": fill(UI["dark"]), "transparency": D(94)})],
            "outline": [{"properties": {"show": B(False)}}],
            "shape": [{"properties": {"tileShape": S("rectangleRoundedByPixel"), "rectangleRoundedCurve": D(10)}}]},
            "visualContainerObjects": {**flat_style(),
                                       "visualLink": [{"properties": {"show": B(True), "type": S("PageNavigation"), "navigationSection": S(page), "tooltip": S(f"Go to {name}")}}],
                                       "general": [{"properties": {"altText": S(f"Button: go to the {name} page")}}]}}})
    pos = {"x": 832, "y": 200 + len(pages) * 216, "width": 1056, "height": 1048 - 200 - len(pages) * 216}
    tile = textbox("about", pos, [[("HOW IT IS BUILT", 12, "bold", C["muted"])], *[[(line, 15, None, C["text"])] for line in about]])
    tile["visual"]["visualContainerObjects"] = {**card_style(), "background": [{"properties": {"show": B(True), "color": fill(UI["tile"]), "transparency": D(0)}}],
                                                "padding": [{"properties": {"top": D(24), "bottom": D(20), "left": D(40), "right": D(40)}}],
                                                "general": [{"properties": {"altText": S("How the report is built")}}]}
    v.append(tile)
    return v


ABOUT = ["SQL Server (on-premises) → gateway → Fabric lakehouses Bronze, Silver and Gold, loaded by a metadata-driven framework",
         "(load_control + generic notebooks and pipelines). Star schema in Gold, Direct Lake semantic model, report built by code.",
         "Every load checks keys and row counts; every deploy checks that DAX equals SQL on the Gold layer."]

REPORTS = {
    "Commercial Sales - Executive Overview": {
        "model": "Commercial Sales", "folder": "Data Products/Commercial", "years": range(2011, 2015),
        "company": "AdventureWorks · commercial sales", "title": ["Commercial", "sales"],
        "description": ["Bikes and accessories sold to individuals and resellers in", "six countries: where sales grow, which products and", "which sales team carry the result."],
        "footer": "Source: lh_gold (Direct Lake on OneLake), AdventureWorks sample data. USD. PY = same months of the previous year. Green = growth, red = decline.",
        "pages": [
            ("overview", "01", "Overview", "Net sales against the previous year, month by month, and where they come from: territories and countries."),
            ("products", "02", "Products & Sales Team", "Which subcategories and products sell most, the online share and the sales people."),
        ],
    },
    "Retail Sales - Executive Overview": {
        "model": "Retail Sales", "folder": "Data Products/Retail", "years": range(2015, 2025),
        "company": "Contoso · retail sales", "title": ["Retail", "sales"],
        "description": ["2.1 million order lines across stores and the online", "store, in five currencies: growth, mix and who buys."],
        "footer": "Source: lh_gold (Direct Lake on OneLake), Contoso sample data (SQLBI). USD unless stated. PY = same months of the previous year. Green = growth, red = decline.",
        "pages": [
            ("overview", "01", "Overview", "Net sales against the previous year, month by month, by continent, country and category."),
            ("stores", "02", "Stores & Customers", "Top stores, age bands and brands, and sales in each order currency."),
        ],
    },
    "Procurement - Budget vs Actual": {
        "model": "Procurement Budget", "folder": "Data Products/Procurement", "years": range(2025, 2027),
        "measures_table": "Purchase Orders", "year": ("Fiscal Year", "Fiscal Year"),
        "company": "AdventureWorks · procurement", "title": ["Budget", "vs actual"],
        "description": ["Cost center budgets against purchase orders and the", "requests waiting for approval: what is spent, what is",
                        "committed and what is still available."],
        "note": ["Budgets and requests from the Purchase Requests app (Dataverse,", "Link to Fabric); AdventureWorks purchase orders as actual spend,",
                 "replayed as fiscal year = order year + 12. Amounts in USD."],
        "about": ["Power App → Dataverse → Link to Fabric shortcuts in Bronze; SQL Server purchase orders → gateway → Bronze. Both go through",
                  "Silver and Gold with the same metadata-driven framework, into a Direct Lake model built by code.",
                  "The approval flow reads actual spend from this model, so the app, the flow and the report show the same number."],
        "footer": "Source: lh_gold procurement (Direct Lake on OneLake). USD. Committed = requests pending approval or approved. Green below 90% consumed, amber from 90%, red above 100%.",
        "pages": [
            ("overview", "01", "Budget vs Actual", "Budget, actual spend, committed and available by cost center, and the spending pace through the year."),
            ("requests", "02", "Requests & Vendors", "Purchase requests by status, approval level and budget check, and where the money goes by vendor."),
        ],
    },
}


def budget_overview(spec):
    v = [header_card(), *page_title("AdventureWorks · procurement", "Budget vs actual", "in USD"), navigator(), year_slicer(spec["years"])]
    v.append(kpi_card("kpis", region(1, 2, 8, 4), [("Budget", "Budget", None), ("Actual Spend", "Actual spend", None), ("Committed", "Committed", None),
                                                    ("Available", "Available", None), ("% Consumed", "Consumed", "UX Color Consumed")], "Selected fiscal year at a glance"))
    v.append(message_card("message", region(8, 2, 13, 4), "UX Message Budget"))
    v.append(combo("pace", region(1, 4, 8, 9), "Cumulative actual spend against the budget spread evenly over the year",
                   "Columns of cumulative actual spend by fiscal month with a dashed line of the pro-rata budget; columns above the line spend faster than the budget allows",
                   ("Purchase Orders", "Fiscal Month"), [("Actual Spend YTD", "Actual spend (cumulative)")], [("Budget Pro Rata", "Budget (pro rata)")]))
    v.append(bar("consumed", region(8, 4, 13, 9), "Budget consumed by cost center (actual + committed)",
                 "Bars of the share of the budget spent or committed by cost center, green below 90%, amber from 90%, red above 100%",
                 "Cost Center", "Cost Center", "% Consumed", color_measure="UX Color Consumed"))
    v.append(matrix("costCenters", region(1, 9, 13, 13), "Cost centers", "Table of budget, actual spend, committed, available and consumption by cost center",
                    [("Cost Center", "Cost Center")], [("Budget", "Budget"), ("Actual Spend", "Actual spend"), ("Committed", "Committed"), ("Available", "Available"),
                                                       ("% Consumed", "Consumed"), ("Actual Spend PY", "Actual spend PY")],
                    bars=[("Actual Spend", C["bar"])], sort_measure="Budget", color_rules=[("% Consumed", "UX Color Consumed")]))
    v.append(footer(spec["footer"]))
    return v


def requests_page(spec):
    v = [header_card(), *page_title("AdventureWorks · procurement", "Requests & vendors", "in USD"), navigator(), year_slicer(spec["years"])]
    v.append(kpi_card("kpis", region(1, 2, 8, 4), [("Requests", "Requests", None), ("Requested Amount", "Requested", None), ("Approved Amount", "Approved", None),
                                                    ("Pending Amount", "Pending", None), ("Over Budget Requests", "Over budget", None), ("% Approved", "Approval rate", None)],
                       "Purchase requests in the selected fiscal year"))
    v.append(message_card("message", region(8, 2, 13, 4), "UX Message Requests"))
    v.append(table("requests", region(1, 4, 9, 13), "Purchase requests from the app", "Table of purchase requests with cost center, status, approval level, budget check and amount",
                   [("Purchase Requests", "Request Number", "Request"), ("Purchase Requests", "Request", "Description"), ("Cost Center", "Cost Center Code", "Cost center"),
                    ("Purchase Requests", "Status", "Status"), ("Purchase Requests", "Approval Level", "Approval up to"), ("Purchase Requests", "Budget Check", "Budget check")],
                   [("Requested Amount", "Amount")], sort_column=("Purchase Requests", "Request Number")))
    v.append(bar("vendors", region(9, 4, 13, 9), "Top 10 vendors by actual spend", "Bars of actual spend by vendor, top 10", "Vendor", "Vendor", "Actual Spend", n=10))
    v.append(bar("rating", region(9, 9, 13, 13), "Actual spend by vendor credit rating", "Bars of actual spend by vendor credit rating", "Vendor", "Credit Rating", "Actual Spend"))
    v.append(footer(spec["footer"]))
    return v


def overview(spec, commercial):
    v = [header_card(), *page_title(spec["company"].split(" · ")[0], "Net sales", "in USD"), navigator(), year_slicer(spec["years"])]
    kpis = [("Net Sales", "Net sales", None), ("UX Label Net Sales Δ% PY", "vs previous year", "UX Color Net Sales Δ PY"),
            ("Orders", "Orders", None), ("UX Label Orders Δ% PY", "Orders vs PY", "UX Color Orders Δ PY"),
            ("Average Order Value", "Average order", None), ("% Margin", "Margin", None)]
    v.append(kpi_card("kpis", region(1, 2, 8, 4), kpis, "Selected year at a glance"))
    v.append(message_card("message", region(8, 2, 13, 4), "UX Message Overview"))
    v.append(actual_vs_py("trend", region(1, 4, 9, 9), "Net sales by month: actual vs previous year, with the change (green growth, red decline)",
                          "Columns of net sales for each month of the selected year over the previous year in grey; each label shows the value and the percent change"))
    geo_table, geo_col, geo_title = ("Territory", "Territory Group", "Net sales by territory group") if commercial else ("Customer", "Continent", "Net sales by customer continent")
    v.append(bar("geo", region(9, 4, 13, 9), geo_title, f"Bars of net sales by {geo_col.lower()}, largest first", geo_table, geo_col, "Net Sales"))
    country_table = "Territory" if commercial else "Customer"
    v.append(bar("change", region(1, 9, 7, 13), "Change against the previous year by country (USD)", "Bars of the net sales change to previous year by country, green growth and red decline",
                 country_table, "Country", "Net Sales Δ PY", n=10, color_measure="UX Color Net Sales Δ PY", ascending=True))
    v.append(matrix("categories", region(7, 9, 13, 13), "Product categories", "Table of net sales, change to previous year and margin by product category",
                    [("Product", "Category")], [("Net Sales", "Net sales"), ("Net Sales Δ PY", "Δ PY"), ("Net Sales Δ% PY", "Δ% PY"), ("% Margin", "Margin")],
                    bars=[("Net Sales", C["bar"])], sort_measure="Net Sales", color_rules=[("Net Sales Δ% PY", "UX Color Net Sales Δ PY")]))
    v.append(footer(spec["footer"]))
    return v


def detail(spec, commercial):
    v = [header_card(), *page_title(spec["company"].split(" · ")[0], "Products & sales team" if commercial else "Stores & customers", "in USD"),
         navigator(), year_slicer(spec["years"])]
    v.append(message_card("message", region(1, 2, 13, 3), "UX Message Products" if commercial else "UX Message Stores", title=None))
    if commercial:
        v.append(bar("subcategories", region(1, 3, 5, 13), "Top 15 subcategories by net sales", "Bars of net sales by product subcategory, top 15",
                     "Product", "Subcategory", "Net Sales", n=15))
        v.append(bar("people", region(5, 3, 9, 8), "Net sales by sales person (online orders have none)", "Bars of net sales by sales person, including online orders",
                     "Sales Person", "Sales Person", "Net Sales", n=12))
        v.append(bar("peopleChange", region(5, 8, 9, 13), "Change against the previous year by sales person", "Bars of net sales change to previous year by sales person",
                     "Sales Person", "Sales Person", "Net Sales Δ PY", n=12, color_measure="UX Color Net Sales Δ PY", ascending=True))
        v.append(matrix("products", region(9, 3, 13, 13), "Top 20 products", "Table of the 20 products with the highest net sales, with quantity and margin",
                        [("Product", "Product")], [("Net Sales", "Net sales"), ("Quantity", "Units"), ("% Margin", "Margin")],
                        bars=[("Net Sales", C["bar"])], n=20, sort_measure="Net Sales"))
    else:
        v.append(bar("stores", region(1, 3, 5, 13), "Top 15 stores by net sales", "Bars of net sales by store, top 15", "Store", "Store", "Net Sales", n=15))
        v.append(bar("age", region(5, 3, 9, 8), "Net sales by customer age band", "Bars of net sales by customer age band", "Customer", "Age Band", "Net Sales"))
        v.append(bar("brands", region(5, 8, 9, 13), "Top 10 brands by net sales", "Bars of net sales by brand, top 10", "Product", "Brand", "Net Sales", n=10))
        v.append(matrix("currencies", region(9, 3, 13, 13), "Sales by order currency (local amounts are not added across currencies)",
                        "Table of net sales in USD and in the local currency for each order currency",
                        [("Sales", "Currency")], [("Net Sales", "Net sales USD"), ("Net Sales Local Currency", "Local currency"), ("Orders", "Orders"),
                                                  ("Net Sales Δ% PY", "Δ% PY")],
                        bars=[("Net Sales", C["bar"])], sort_measure="Net Sales", color_rules=[("Net Sales Δ% PY", "UX Color Net Sales Δ PY")]))
    v.append(footer(spec["footer"]))
    return v


THEME = {"name": "Portfolio", "dataColors": [C["ac"], C["py"], C["accent"], "#9DB9D3", C["muted"], "#B07A2A", "#6B8E23", "#8C5A99"],
         "good": C["good"], "bad": C["bad"], "neutral": C["muted"], "maximum": C["good"], "center": C["muted"], "minimum": C["bad"],
         "foreground": C["text"], "foregroundNeutralSecondary": C["muted"], "background": "#FFFFFF", "tableAccent": C["ac"],
         "textClasses": {"callout": {"fontSize": 26, "fontFace": FONT, "color": C["text"]}, "title": {"fontSize": 12, "fontFace": f"{FONT} Semibold", "color": C["text"]},
                         "label": {"fontSize": 11, "fontFace": FONT, "color": C["text"]}},
         "visualStyles": {"*": {"*": {"background": [{"show": False}], "border": [{"show": False}], "dropShadow": [{"show": False}]}},
                          "page": {"*": {"background": [{"color": {"solid": {"color": UI["page"]}}, "transparency": 0}]}}}}

for report, spec in REPORTS.items():
    M, YEAR = spec.get("measures_table", "Sales"), spec.get("year", ("Date", "Year"))
    commercial = spec["model"] == "Commercial Sales"
    procurement = spec["model"] == "Procurement Budget"
    pages = [("cover", "Cover", cover(spec["company"], spec["title"], spec["description"], spec["pages"], spec.get("about", ABOUT), spec["years"],
                                      spec.get("note", NOTE))),
             ("overview", spec["pages"][0][2] if procurement else "Overview", budget_overview(spec) if procurement else overview(spec, commercial)),
             (spec["pages"][1][0], spec["pages"][1][2], requests_page(spec) if procurement else detail(spec, commercial))]
    base = ITEMS / spec["folder"]
    item = base / f"{report}.Report"
    shutil.rmtree(item, ignore_errors=True)
    files = {
        ".platform": {"$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
                      "metadata": {"type": "Report", "displayName": report}, "config": {"version": "2.0", "logicalId": "00000000-0000-0000-0000-000000000000"}},
        "definition.pbir": {"version": "4.0", "datasetReference": {"byPath": {"path": f"../{spec['model']}.SemanticModel"}}},
        "StaticResources/RegisteredResources/portfolio-theme.json": THEME,
        "StaticResources/SharedResources/BaseThemes/Fluent2-CY26SU10.json": json.loads((ROOT / "theme/Fluent2-CY26SU10.json").read_text(encoding="utf-8")),
        "definition/version.json": {"$schema": f"{SCHEMA}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"},
        "definition/report.json": {
            "$schema": f"{SCHEMA}/report/3.4.0/schema.json",
            "themeCollection": {"baseTheme": {"name": "Fluent2-CY26SU10", "reportVersionAtImport": VERSIONS, "type": "SharedResources"},
                                "customTheme": {"name": "portfolio-theme.json", "reportVersionAtImport": VERSIONS, "type": "RegisteredResources"}},
            "resourcePackages": [
                {"name": "SharedResources", "type": "SharedResources", "items": [{"name": "Fluent2-CY26SU10", "path": "BaseThemes/Fluent2-CY26SU10.json", "type": "BaseTheme"}]},
                {"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": "portfolio-theme.json", "path": "portfolio-theme.json", "type": "CustomTheme"}]}],
            "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized", "defaultDrillFilterOtherVisuals": True,
                         "allowChangeFilterTypes": True, "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True,
                         "locale": "en-US"},  # numbers and dates in English whatever the Windows or browser language
            "linguisticSchemaSyncVersion": 2},
        "definition/pages/pages.json": {"$schema": f"{SCHEMA}/pagesMetadata/1.1.0/schema.json", "pageOrder": [p[0] for p in pages], "activePageName": "cover"},
    }
    for page, display, visuals in pages:
        files[f"definition/pages/{page}/page.json"] = {"$schema": f"{SCHEMA}/page/2.1.0/schema.json", "name": page, "displayName": display,
                                                       "displayOption": "FitToPage", "height": 1080, "width": 1920,
                                                       "objects": {"background": [{"properties": {"color": fill(UI["page"]), "transparency": D(0)}}],
                                                                   "outspace": [{"properties": {"color": fill(UI["page"]), "transparency": D(0)}}]}}
        for i, vis in enumerate(visuals, start=1):
            files[f"definition/pages/{page}/visuals/{vis['name']}/visual.json"] = {
                "$schema": f"{SCHEMA}/visualContainer/2.9.0/schema.json", "name": vis["name"],
                "position": {**vis["pos"], "z": i * 1000, "tabOrder": i * 1000}, "visual": vis["visual"],
                **({"filterConfig": {"filters": vis["filters"]}} if vis.get("filters") else {})}
    for path, content in files.items():
        (item / path).parent.mkdir(parents=True, exist_ok=True)
        (item / path).write_text(json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8")
    (base / f"{report}.pbip").write_text(json.dumps({"version": "1.0", "artifacts": [{"report": {"path": f"{report}.Report"}}],
                                                     "settings": {"enableAutoRecovery": True}}, indent=2), encoding="utf-8")
    print("report", item.relative_to(ROOT), len(pages), "pages", sum(1 for p in files if p.endswith("visual.json")), "visuals")
