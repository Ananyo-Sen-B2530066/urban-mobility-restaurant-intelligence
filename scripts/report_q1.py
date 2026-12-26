"""Refresh Q1 exports, workbooks, and the standalone HTML dashboard from PostgreSQL."""
import csv
import html
import io
import json
import os
import shutil
import subprocess
from decimal import Decimal
from pathlib import Path

import plotly.graph_objects as go
from plotly.offline import get_plotlyjs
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


def bars(rows, x, y):
    return go.Figure(go.Bar(x=[r[x] for r in rows],y=[number(r[y]) for r in rows]))


def dashboard(data, path):
    zones = [r for r in data["Zones"] if int(r["locationid"]) <= 263]
    scatter = go.Figure()
    for borough in sorted({r["borough"] for r in zones}):
        rows = [r for r in zones if r["borough"] == borough]
        scatter.add_scatter(name=borough,mode="markers",text=[r["zone"] for r in rows],
            x=[int(r["pickups"]) for r in rows],y=[int(r["inspected_restaurants"]) for r in rows],
            hovertemplate="%{text}<br>%{x:,} pickups<br>%{y} inspected restaurants<extra></extra>")
    scatter.update_xaxes(title="Yellow taxi pickups")
    scatter.update_yaxes(title="Distinct restaurants inspected")
    hours = go.Figure()
    for kind in ("Weekday","Weekend"):
        rows = [r for r in data["Hour profile"] if r["day_type"] == kind]
        hours.add_scatter(name=kind,x=[int(r["hour"]) for r in rows],y=[float(r["mean_per_day"]) for r in rows])
    hours.update_xaxes(title="NYC pickup hour")
    hours.update_yaxes(title="Average pickups per day")
    panels = [
        ("Transportation", [("Monthly pickups",bars(data["Transport months"],"month","pickups")),("Weekday vs weekend",hours)]),
        ("Restaurants", [("Top 12 cuisines of inspected restaurants",bars(data["Cuisines"][:12],"cuisine","restaurants")),
                          ("Inspected restaurants by mapped borough",bars(data["Borough inspections"],"borough","restaurants"))]),
        ("Geography", [("Zone comparison · click a borough in the legend to toggle it",scatter),
                      ("Top 12 zones by inspected restaurants per km²",bars(sorted(zones,key=lambda r:float(r["inspected_restaurants_per_km2"]),reverse=True)[:12],"zone","inspected_restaurants_per_km2"))]),
        ("Inspections", [("Inspection grades (event counts)",bars(data["Grades"],"grade","events")),
                         ("Most recorded violation codes (rows by code, description and critical flag)",bars(data["Violations"][:12],"violation_code","recorded_rows"))]),
    ]
    buttons,plots=[],[]
    for i,(name,figures) in enumerate(panels):
        buttons.append(f'<button onclick="show({i})">{name}</button>')
        for title,fig in figures:
            fig.update_layout(title=title,template="plotly_white",height=410,margin=dict(b=100))
        plots.append([json.loads(fig.to_json()) for _,fig in figures])
    # Draw the actual projected boundaries without a web map or an external tile server.
    query = """SELECT locationid, ST_AsSVG(ST_SimplifyPreserveTopology(geom,120),0,0) AS path
        FROM staging.taxi_zone_boundary ORDER BY locationid"""
    shapes = subprocess.check_output([PSQL,"-X","--csv","-v","ON_ERROR_STOP=1","-d","urban_mobility","-c",query],text=True)
    by_id = {r["locationid"]:r for r in zones}
    paths = []
    for shape in csv.DictReader(io.StringIO(shapes)):
        r = by_id[shape["locationid"]]
        density = float(r["inspected_restaurants_per_km2"])
        color = "#eceff1" if density == 0 else "#b2dfdb" if density < 10 else "#4db6ac" if density < 50 else "#00695c"
        tip = html.escape(f"{r['zone']}: {density:.2f} inspected restaurants/km²; {int(r['pickups']):,} pickups")
        paths.append(f'<path d="{shape["path"]}" fill="{color}" stroke="white" stroke-width="100"><title>{tip}</title></path>')
    bbox = subprocess.check_output([PSQL,"-XAt","-d","urban_mobility","-c",
        "SELECT concat_ws(' ',ST_XMin(e),-ST_YMax(e),ST_XMax(e)-ST_XMin(e),ST_YMax(e)-ST_YMin(e)) FROM (SELECT ST_Extent(geom) e FROM staging.taxi_zone_boundary) b"],text=True).strip()
    map_html = '<h2>Inspected restaurants per km²</h2><p>Gray: zero · light teal: below 10 · teal: 10–49.99 · dark teal: 50 or more. Hover over a zone for counts.</p>'+f'<svg aria-label="NYC taxi-zone density map" width="100%" height="480" viewBox="{bbox}">'+"".join(paths)+"</svg>"
    path.write_text("""<!doctype html><html lang="en"><meta charset="utf-8"><title>NYC mobility · Q1 2025</title>
<style>body{font:16px system-ui;margin:3vw;color:#173e4d}button{padding:.6em;margin-right:.5em}button[aria-pressed=true]{background:#174865;color:white}</style>
<h1>NYC yellow taxis and restaurant inspections</h1><p>January–March 2025 · Inspection coverage does not measure all operating restaurants.</p><nav>"""
        +"".join(buttons)+'</nav><main></main><script>'+get_plotlyjs()+'</script><script>const pages='
        +json.dumps(plots).replace("<","\\u003c")+";const mapHtml="+json.dumps(map_html).replace("<","\\u003c")+""";function show(n){const m=document.querySelector('main');
for(const el of m.querySelectorAll('.js-plotly-plot')) Plotly.purge(el);m.replaceChildren();if(n===2)m.insertAdjacentHTML('afterbegin',mapHtml);document.querySelectorAll('button').forEach((b,i)=>b.setAttribute('aria-pressed',i===n));
for(const fig of pages[n]){const d=document.createElement('div');m.append(d);Plotly.newPlot(d,fig.data,fig.layout,{responsive:true,displaylogo:false})}}show(0);</script></html>""")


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
    dashboard(data,Path("reports/q1_dashboard.html"))


if __name__=="__main__":
    main()
