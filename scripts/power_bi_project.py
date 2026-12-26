"""Build a portable Power BI project from the reconciled Q1 aggregate CSVs."""
import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/power_bi"
SCHEMAS = "https://developer.microsoft.com/json-schemas/fabric/"
REPORT = Path("UrbanMobility.Report")
MODEL = Path("UrbanMobility.SemanticModel")
DEFINITION = REPORT / "definition"


def write(path, data, schema=None):
    path = OUT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    if schema:
        data = {"$schema": SCHEMAS + schema + "/schema.json", **data}
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def m_string(text):
    return '"' + text.replace("#", "#(#)").replace('"', '""') + '"'


def build_table(name, file, fields, measures):
    with (ROOT / "data/exports/q1" / file).open() as source:
        rows = list(csv.DictReader(source))
    types = {"string": "text", "int64": "Int64.Type", "double": "number"}
    signature = ", ".join(f"{col} = {types[kind]}" for col, kind in fields.items())
    records = []
    for row in rows:
        values = [m_string(row[col]) if kind == "string" else (row[col] or "null")
                  for col, kind in fields.items()]
        records.append("{" + ", ".join(values) + "}")
    expression = f"#table(type table [{signature}], {{" + ",\n".join(records) + "})"
    return {
        "name": name,
        "columns": [{"name": col, "dataType": kind, "sourceColumn": col} for col, kind in fields.items()],
        "partitions": [{"name": name, "mode": "import", "source": {"type": "m", "expression": expression}}],
        "measures": [{"name": measure, "expression": dax} for measure, dax in measures.items()],
    }


def field(table, column, is_measure):
    kind = "Measure" if is_measure else "Column"
    return {"field": {kind: {"Expression": {"SourceRef": {"Entity": table}}, "Property": column}},
            "queryRef": table + "." + column}


def main():
    tables = [
        build_table("Monthly", "transport_months.csv", {"month": "string", "pickups": "int64"},
                    {"Yellow taxi pickups": "SUM(Monthly[pickups])"}),
        build_table("Cuisine", "cuisines.csv", {"cuisine": "string", "restaurants": "int64"},
                    {"Inspected businesses": "SUM(Cuisine[restaurants])"}),
        build_table("Zones", "zones.csv", {"zone": "string", "borough": "string", "locationid": "int64",
                    "pickups": "int64", "dropoffs": "int64", "inspected_restaurants": "int64"},
                    {"Pickups": "SUM(Zones[pickups])", "Drop-offs": "SUM(Zones[dropoffs])",
                     "Mapped inspected businesses": "SUM(Zones[inspected_restaurants])"}),
        build_table("Grades", "grades.csv", {"grade": "string", "events": "int64"},
                    {"Inspection events": "SUM(Grades[events])"}),
    ]
    write("UrbanMobility.pbip", {"version": "1.0", "artifacts": [{"report": {"path": str(REPORT)}}]},
          "pbip/pbipProperties/1.0.0")
    write(MODEL / "definition.pbism", {"version": "1.0"}, "item/semanticModel/definitionProperties/1.0.0")
    write(MODEL / "model.bim", {"name": "UrbanMobility", "compatibilityLevel": 1600,
          "model": {"culture": "en-US", "defaultPowerBIDataSourceVersion": "powerBI_V3", "tables": tables}})
    write(REPORT / "definition.pbir", {"version": "4.0", "datasetReference": {"byPath": {"path": "../"+str(MODEL)}}},
          "item/report/definitionProperties/2.0.0")
    schema = "item/report/definition/"
    write(DEFINITION / "version.json", {"version": "2.0.0"}, schema+"versionMetadata/1.0.0")
    write(DEFINITION / "report.json", {"themeCollection": {"baseTheme": {"name": "CY24SU06",
          "reportVersionAtImport": "5.55", "type": "SharedResources"}}}, schema+"report/2.0.0")
    pages = [
        ("Transportation", "Monthly", "month", "Yellow taxi pickups"),
        ("Restaurant overview", "Cuisine", "cuisine", "Inspected businesses"),
        ("Geographic comparison", "Zones", "borough", "Mapped inspected businesses"),
        ("Inspection outcomes", "Grades", "grade", "Inspection events"),
    ]
    ids = [f"{i:020x}" for i in range(1, len(pages)+1)]
    write(DEFINITION / "pages/pages.json", {"pageOrder": ids, "activePageName": ids[0]}, schema+"pagesMetadata/1.0.0")
    for i, (title, table, category, measure) in enumerate(pages):
        folder = DEFINITION / "pages" / ids[i]
        write(folder / "page.json", {"name": ids[i], "displayName": title, "displayOption": "FitToPage",
              "width": 1280, "height": 720}, schema+"page/2.0.0")
        visuals = [
            ("slicer", {"Values": [field(table,category,False)]}, (20,20,280,680)),
            ("card", {"Values": [field(table,measure,True)]}, (320,20,930,160)),
            ("clusteredColumnChart", {"Category": [field(table,category,False)],
              "Y": [field(table,measure,True)]}, (320,200,930,500)),
        ]
        if table == "Zones":
            visuals[-1] = ("tableEx", {"Values": [field(table,"zone",False)] +
                           [field(table,m,True) for m in ("Pickups","Drop-offs",measure)]}, (320,200,930,500))
        for j,(kind,roles,(x,y,width,height)) in enumerate(visuals):
            vid = f"{100*(i+1)+j:020x}"
            write(folder / "visuals" / vid / "visual.json", {"name":vid,
                  "position":{"x":x,"y":y,"width":width,"height":height,"z":j,"tabOrder":j},
                  "visual":{"visualType":kind,"query":{"queryState":{
                      role:{"projections":projections} for role,projections in roles.items()}}}},
                  schema+"visualContainer/2.1.0")


if __name__ == "__main__":
    main()
