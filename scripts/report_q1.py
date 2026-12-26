"""Refresh Q1 exports and workbooks from PostgreSQL."""
import csv
import io
import os
import shutil
import subprocess
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
PSQL = shutil.which("psql") or "/Applications/Postgres.app/Contents/Versions/latest/bin/psql"
QUERIES = {
    "Transport months": "SELECT * FROM analysis.q1_transport_month ORDER BY month",
    "Hour profile": "SELECT * FROM analysis.q1_hour_profile ORDER BY day_type,hour",
    "Zones": "SELECT * FROM analysis.q1_zone_comparison ORDER BY pickups DESC,locationid",
    "Mapping": "SELECT mapping_status,count(*) AS restaurants FROM analysis.q1_restaurant_zone GROUP BY 1 ORDER BY 2 DESC",
    "Inspection months": """SELECT date_trunc('month',inspection_date)::date AS month,
        count(*) AS events,count(score) AS scored,round(avg(score),2) AS mean_score
        FROM analysis.q1_inspections GROUP BY 1 ORDER BY 1""",
    "Borough inspections": """SELECT borough,count(*) AS events,count(DISTINCT camis) AS restaurants,
        count(score) AS scored,round(avg(score),2) AS mean_score FROM analysis.q1_inspections GROUP BY 1 ORDER BY 2 DESC""",
    "Cuisines": """SELECT coalesce(r.cuisine_description,'Unknown') AS cuisine,count(*) AS restaurants
        FROM analysis.restaurant r JOIN analysis.q1_restaurant_zone m USING (camis) GROUP BY 1 ORDER BY 2 DESC,1""",
    "Grades": """SELECT coalesce(grade,'Not recorded') AS grade,count(*) AS events
        FROM analysis.q1_inspections GROUP BY 1 ORDER BY 2 DESC,1""",
    "Violations": """SELECT violation_code,violation_description,critical_flag,count(*) AS recorded_rows
        FROM analysis.inspection_violation WHERE inspection_date >= '2025-01-01' AND inspection_date < '2025-04-01'
        GROUP BY 1,2,3 ORDER BY 4 DESC,1,2,3""",
    "Borough trips": """SELECT coalesce(z.borough,'Unmatched') AS pickup_borough,count(*) AS pickups,
        round(avg(t.trip_distance) FILTER (WHERE t.trip_distance>0)::numeric,2) AS mean_positive_miles
        FROM analysis.q1_2025_taxi_trips t LEFT JOIN staging.taxi_zone_lookup z ON z.locationid=t.pulocationid
        GROUP BY 1 ORDER BY 2 DESC""",
}


def number(value):
    try:
        return int(value)
    except ValueError:
        try:
            return float(Decimal(value))
        except ArithmeticError:
            return value or None


def workbook(path, sheets, chart_sheet, category, metric):
    book = Workbook()
    book.remove(book.active)
    for name, rows in sheets.items():
        sheet = book.create_sheet(name)
        sheet.append(list(rows[0]))
        for row in rows:
            sheet.append([value if key == "violation_code" else number(value) for key, value in row.items()])
        sheet.freeze_panes = "B2"
        sheet.auto_filter.ref = sheet.dimensions
        for cell in sheet[1]:
            cell.font = Font(color="FFFFFF", bold=True)
            cell.fill = PatternFill("solid", fgColor="174865")
        for col in sheet.columns:
            sheet.column_dimensions[col[0].column_letter].width = min(72, max(len(str(c.value)) for c in col)+3)
    sheet = book[chart_sheet]
    chart = BarChart()
    chart.title = f"{metric.replace('_',' ').title()} by {category}"
    keys = list(sheets[chart_sheet][0])
    chart.add_data(Reference(sheet,min_col=keys.index(metric)+1,min_row=1,max_row=sheet.max_row),titles_from_data=True)
    chart.set_categories(Reference(sheet,min_col=keys.index(category)+1,min_row=2,max_row=sheet.max_row))
    sheet.add_chart(chart, f"{get_column_letter(len(keys)+2)}2")
    book.save(path)
    check = load_workbook(path,read_only=True)
    for name, rows in sheets.items():
        assert check[name].max_row == len(rows)+1
    check.close()


def main():
    os.chdir(ROOT)
    data = {}
    for name,query in QUERIES.items():
        text = subprocess.check_output([PSQL,"-X","--csv","-v","ON_ERROR_STOP=1","-d","urban_mobility","-c",query],text=True)
        data[name] = list(csv.DictReader(io.StringIO(text)))
    def total(name,field):
        return sum(int(r[field]) for r in data[name])
    assert total("Transport months","pickups")==total("Hour profile","pickups")==total("Zones","pickups")==total("Zones","dropoffs")==total("Borough trips","pickups")==11197940
    assert total("Inspection months","events")==total("Grades","events")==total("Borough inspections","events")
    assert total("Cuisines","restaurants")==total("Mapping","restaurants")==total("Borough inspections","restaurants")
    assert total("Zones","inspected_restaurants")==next(int(r["restaurants"]) for r in data["Mapping"] if r["mapping_status"]=="mapped")
    folder = Path("data/exports/q1")
    folder.mkdir(exist_ok=True)
    for name,rows in data.items():
        with (folder/(name.lower().replace(" ","_")+".csv")).open("w",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    for name,sheets,chart in [
        ("transportation",["Transport months","Hour profile","Borough trips","Zones"],("Transport months","month","pickups")),
        ("restaurants",["Inspection months","Borough inspections","Cuisines","Grades","Violations","Mapping"],("Inspection months","month","events")),
    ]:
        workbook(Path(f"reports/excel/q1_{name}.xlsx"),{key:data[key] for key in sheets},*chart)


if __name__=="__main__":
    main()
