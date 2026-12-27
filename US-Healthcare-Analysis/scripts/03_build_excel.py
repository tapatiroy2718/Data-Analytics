"""STEP 3 - EXCEL WORKBOOK.  Clean data + results -> Healthcare_Analysis.xlsx (live formulas + native charts)
Run from the project folder:  python scripts/03_build_excel.py"""
import json
import pandas as pd
import xlsxwriter
from xlsxwriter.utility import xl_col_to_name as col, xl_rowcol_to_cell as rc

OUT = "Healthcare_Analysis.xlsx"
R = json.load(open("output/results.json"))
raw = pd.read_csv("data/healthcare_dataset.csv")
cl = pd.read_csv("data/healthcare_clean.csv", encoding="utf-8-sig")
log = pd.read_csv("output/cleaning_log.csv")
N = len(cl)

wb = xlsxwriter.Workbook(OUT)
wb.set_calc_mode("auto")
wb.formats[0].set_font_name("Arial"); wb.formats[0].set_font_size(10)
F = lambda **k: wb.add_format({"font_name": "Arial", "font_size": 10, "valign": "vcenter", **k})
INK, SUB, LINE, BLUE, ORANGE, AQUA = "#191919", "#666666", "#D9D9D9", "#257de0", "#f47230", "#00b894"
title, sub = F(bold=1, font_size=16, font_color=INK), F(font_color=SUB)
h2 = F(bold=1, font_size=12, font_color=INK)
hd = F(bold=1, bg_color="#0e3d7e", font_color="#FFFFFF", text_wrap=1)
hr = F(bold=1, bg_color="#0e3d7e", font_color="#FFFFFF", text_wrap=1, align="right")
tx, wrap = F(), F(text_wrap=1, valign="top")
it, usd, usd2, pct, d1, d4, d2 = (F(num_format=x) for x in ("#,##0", "$#,##0", "$#,##0.00", "0.0%", "0.0", "0.0000", "0.00"))
T = lambda f: F(num_format=f, bold=1, top=1)
good, bad = F(font_color="#006c10", bold=1), F(font_color="#dc3c3d", bold=1)
names = ["Raw", "Clean", "Cleaning_Log", "Pivots", "Tests", "Advanced", "Insights"]
S = {n: wb.add_worksheet(n) for n in names}
for n in names[2:]: S[n].hide_gridlines(2)
for n, c in zip(names, ["#999999"] * 3 + [BLUE] * 3 + [ORANGE]): S[n].set_tab_color(c)

# ---------------------------------------------------------------- Raw, Clean
def dump(ws, d, dates, money, widths):
    ws.freeze_panes(1, 1)
    fd = F(num_format="yyyy-mm-dd")
    for j, c in enumerate(d.columns):
        fmt = fd if c in dates else usd2 if c in money else None
        ws.write(0, j, c, hd); ws.set_column(j, j, widths.get(c, 13))
        v = pd.to_datetime(d[c]) if c in dates else d[c]
        for i, x in enumerate(v, 1):
            if pd.isna(x): continue
            if c in dates: ws.write_datetime(i, j, x.to_pydatetime(), fmt)
            elif isinstance(x, str): ws.write_string(i, j, x)
            else: ws.write_number(i, j, x, fmt)
    ws.autofilter(0, 0, len(d), d.shape[1] - 1)
W = {"Name": 24, "Doctor": 22, "Hospital": 28, "Medical Condition": 18, "Insurance Provider": 19, "Date of Admission": 18, "Discharge Date": 15, "Is_Near_Duplicate": 18, "Billing Amount": 15}
dump(S["Raw"], raw, [], ["Billing Amount"], W)          # raw dates stay as text, exactly as supplied
dump(S["Clean"], cl, ["Date of Admission", "Discharge Date"], ["Billing Amount", "Billing_Valid"], W)
nm = {"Medical Condition": "c_Condition", "Insurance Provider": "c_Insurer", "Admission Type": "c_AdmType", "Test Results": "c_Result",
      "Billing Amount": "c_Bill", "Billing_Valid": "c_BillValid", "Date of Admission": "c_Admit", "Discharge Date": "c_Discharge", "LOS_Days": "c_LOS",
      "Is_Near_Duplicate": "c_NearDup", "Is_Refund": "c_Refund", "Age_Group": "c_AgeGroup", "Bill_Band": "c_BillBand"}
for j, c in enumerate(cl.columns):
    wb.define_name(nm.get(c, "c_" + c.replace(" ", "")), f"=Clean!${col(j)}$2:${col(j)}${N + 1}")
wb.define_name("r_Bill", f"=Raw!$J$2:$J${len(raw) + 1}")

# ---------------------------------------------------------------- Cleaning log
ws = S["Cleaning_Log"]; ws.set_column("A:A", 6); ws.set_column("B:B", 40); ws.set_column("C:C", 58); ws.set_column("D:D", 58)
ws.write("A1", "Data cleaning log", title); ws.write("A2", "Every change made between the Raw and Clean sheets, in order", sub)
for j, h in enumerate(["Step", "Action", "How to do it in Excel", "Result"]): ws.write(3, j, h, hd)
for i, r in enumerate(log.itertuples(index=False), 4):
    for j, v in enumerate(r): ws.write_string(i, j, str(v), wrap) if j else ws.write_number(i, 0, v, F(align="left", valign="top"))
r = 5 + len(log)
ws.write(r, 1, "Assumptions", h2)
for k, a in enumerate([
    "Main record basis is 54,966 rows (exact duplicates removed), as the project brief asks.",
    "4,966 more rows match another admission on 14 of 15 columns; only Age differs, by 1 to 5 years. They are flagged in Is_Near_Duplicate, not deleted.",
    "Revenue = sum of non-negative bills. Refunds (negative bills) are reported separately and left out of averages.",
    "Billing Amount is the amount billed, not the amount paid or the cost of care.",
    "The brief's '75+' age group is labelled 76+ here, because age 75 falls in 61–75."]):
    ws.merge_range(r + 1 + k, 1, r + 1 + k, 3, a, wrap)

# ---------------------------------------------------------------- Pivots
ws = S["Pivots"]; ws.set_column("A:A", 24); ws.set_column("B:H", 18); ws.set_column("I:I", 3)
ws.write("A1", "Pivot tables", title); ws.write("A2", "Live formulas on the Clean sheet (54,966 admissions). Averages exclude refunds.", sub)
DIMS = [("Medical condition", "c_Condition", sorted(cl["Medical Condition"].unique())),
        ("Insurer", "c_Insurer", sorted(cl["Insurance Provider"].unique())),
        ("Admission type", "c_AdmType", ["Elective", "Urgent", "Emergency"]),
        ("Medication", "c_Medication", sorted(cl["Medication"].unique())),
        ("Test result", "c_Result", ["Normal", "Abnormal", "Inconclusive"]),
        ("Gender", "c_Gender", ["Female", "Male"]),
        ("Age group", "c_AgeGroup", ["Under 18", "18–30", "31–45", "46–60", "61–75", "76+"]),
        ("Bill band", "c_BillBand", ["Under 10k", "10–25k", "25–40k", "40k+", "Refund"])]
row, pos = 3, {}
def bar(ws, cell, name, cats, vals, fmt, color=BLUE, size=(470, 230), kind="bar", mn=0, gap=60, labels=True):
    ch = wb.add_chart({"type": kind})
    ch.add_series({"categories": cats, "values": vals, "fill": {"color": color}, "gap": gap,
                   "data_labels": {"value": labels, "num_format": fmt, "font": {"name": "Arial", "size": 9, "color": INK}}})
    style(ch, name, size)
    vx, cx = (ch.set_x_axis, ch.set_y_axis) if kind == "bar" else (ch.set_y_axis, ch.set_x_axis)
    cat = {"num_font": {"name": "Arial", "size": 9, "color": SUB}, "line": {"color": "#c2c2c2"}, "major_tick_mark": "none"}
    val = {"min": mn, "num_format": fmt, "num_font": {"name": "Arial", "size": 9, "color": SUB}, "major_gridlines": {"visible": not labels, "line": {"color": "#e7e7e7"}}, "visible": not labels, "line": {"none": True}}
    # xlsxwriter bar charts: x_axis = category axis on the vertical
    if kind == "bar": ch.set_x_axis(val); ch.set_y_axis({**cat, "reverse": True})
    else: ch.set_y_axis(val); ch.set_x_axis(cat)
    ws.insert_chart(cell, ch); return ch
def style(ch, name, size, legend=False):
    ch.set_title({"name": name, "overlay": False, "name_font": {"name": "Arial", "size": 11, "bold": True, "color": INK}})
    ch.set_legend({"position": "bottom", "font": {"name": "Arial", "size": 9, "color": SUB}} if legend else {"none": True})
    ch.set_size({"width": size[0], "height": size[1]}); ch.set_chartarea({"border": {"color": LINE}})
for lab, rng, vals in DIMS:
    ws.write(row, 0, lab, hd)
    for j, h in enumerate(["Admissions", "% of total", "Revenue", "% of revenue", "Average bill", "Average stay (days)"], 1): ws.write(row, j, h, hr)
    a, z = row + 1, row + len(vals)
    for i, v in enumerate(vals, a):
        k = f"$A{i + 1}"
        ws.write(i, 0, v, tx)
        ws.write_formula(i, 1, f"=COUNTIFS({rng},{k})", it); ws.write_formula(i, 2, f"=B{i+1}/B${z+2}", pct)
        ws.write_formula(i, 3, f"=SUMIFS(c_BillValid,{rng},{k})", usd); ws.write_formula(i, 4, f"=D{i+1}/D${z+2}", pct)
        ws.write_formula(i, 5, f'=IFERROR(AVERAGEIFS(c_BillValid,{rng},{k}),"-")', F(num_format="$#,##0", align="right")); ws.write_formula(i, 6, f"=AVERAGEIFS(c_LOS,{rng},{k})", d1)
    t = z + 1
    ws.write(t, 0, "Total", T("@"))
    ws.write_formula(t, 1, f"=SUM(B{a+1}:B{z+1})", T("#,##0")); ws.write_formula(t, 2, f"=SUM(C{a+1}:C{z+1})", T("0.0%"))
    ws.write_formula(t, 3, f"=SUM(D{a+1}:D{z+1})", T("$#,##0")); ws.write_formula(t, 4, f"=SUM(E{a+1}:E{z+1})", T("0.0%"))
    ws.write_formula(t, 5, "=AVERAGE(c_BillValid)", T("$#,##0")); ws.write_formula(t, 6, "=AVERAGE(c_LOS)", T("0.0"))
    pos[lab] = (a, z, t); row = t + 3
def grid(name, corner, rows, cols, fn, fmt, scale=None, total=False):
    global row
    ws.write(row, 0, name, h2); row += 1; ws.write(row, 0, corner, hd)
    for j, c in enumerate(cols, 1): ws.write(row, j, c, hr)
    head = row
    for i, r_ in enumerate(rows, row + 1):
        ws.write(i, 0, r_, F(align="left"))
        for j in range(1, len(cols) + 1): ws.write_formula(i, j, fn(f"$A{i+1}", f"{col(j)}${head+1}"), F(num_format=fmt))
    end = row + len(rows)
    if scale: ws.conditional_format(row + 1, 1, end, len(cols), {"type": "2_color_scale", "min_color": "#FFFFFF", "max_color": "#84b9f3", **scale})
    if total:
        ws.write(end + 1, 0, "Total", T("@"))
        for j in range(1, len(cols) + 1): ws.write_formula(end + 1, j, f"=SUM({rc(head+1,j)}:{rc(end,j)})", T(fmt))
    pos[name] = (head, end); row = end + 4
CO, IN, AG = DIMS[0][2], DIMS[1][2], DIMS[6][2]; YR = [2019, 2020, 2021, 2022, 2023, 2024]
grid("Revenue by year and insurer (2019 and 2024 are partial years)", "Year", YR, IN, lambda a, b: f"=SUMIFS(c_BillValid,c_Year,{a},c_Insurer,{b})", "$#,##0", total=True)
grid("Admissions by month and year (2019 and 2024 are partial years)", "Month", list(range(1, 13)), YR, lambda a, b: f"=COUNTIFS(c_Month,{a},c_Year,{b})", "#,##0", {}, True)
grid("Admissions: condition by age group", "Condition", CO, AG, lambda a, b: f"=COUNTIFS(c_Condition,{a},c_AgeGroup,{b})", "#,##0", {}, True)
grid("Average bill: condition by insurer (color scale runs $20k to $30k)", "Condition", CO, IN, lambda a, b: f"=AVERAGEIFS(c_BillValid,c_Condition,{a},c_Insurer,{b})", "$#,##0", {"min_type": "num", "max_type": "num", "min_value": 20000, "max_value": 30000})
grid("Share of test results within each condition", "Condition", CO, DIMS[4][2], lambda a, b: f"=COUNTIFS(c_Condition,{a},c_Result,{b})/COUNTIFS(c_Condition,{a})", "0.0%")
def hist(name, rng, edges, fmt):
    global row
    ws.write(row, 0, name, h2); row += 1
    for j, h in enumerate(["Range", "From", "To (below)", "Admissions"]): ws.write(row, j, h, hd if not j else hr)
    s = row + 1
    for i, (lo, hi) in enumerate(zip(edges[:-1], edges[1:]), s):
        ws.write_formula(i, 0, f'=TEXT(B{i+1},"{fmt}")&" – "&TEXT(C{i+1}-1,"{fmt}")', tx); ws.write(i, 1, lo, it); ws.write(i, 2, hi, it)
        ws.write_formula(i, 3, f'=COUNTIFS({rng},">="&B{i+1},{rng},"<"&C{i+1})', it)
    e = s + len(edges) - 2; pos[name] = (s, e); row = e + 4
hist("Distribution of age", "c_Age", list(range(10, 91, 10)), "0"); hist("Distribution of bill ($)", "c_BillValid", list(range(0, 60001, 5000))[:12], "#,##0"); hist("Distribution of length of stay (days)", "c_LOS", list(range(1, 32, 3)), "0")
P = lambda a, z, c: f"=Pivots!${c}${a+1}:${c}${z+1}"
for lab, t in [("Medical condition", "Average bill by condition"), ("Insurer", "Average bill by insurer"), ("Admission type", "Average bill by admission type"), ("Medication", "Average bill by medication")]:
    a, z, _ = pos[lab]; bar(ws, f"J{[4, 17, 30, 43][['Medical condition','Insurer','Admission type','Medication'].index(lab)]}", t, P(a, z, "A"), P(a, z, "F"), "$#,##0", size=(520, 245))
h, e = pos["Revenue by year and insurer (2019 and 2024 are partial years)"]
ch = wb.add_chart({"type": "column"})
PAL = [BLUE, ORANGE, AQUA, "#f2a600", "#ee7fac"]
for j in range(1, 6): ch.add_series({"name": ["Pivots", h, j], "categories": ["Pivots", h + 1, 0, e, 0], "values": ["Pivots", h + 1, j, e, j], "fill": {"color": PAL[j-1]}, "gap": 60})
style(ch, "Revenue by year and insurer ($ million)", (620, 300), True)
ax = {"num_font": {"name": "Arial", "size": 9, "color": SUB}, "line": {"color": "#c2c2c2"}}
ch.set_y_axis({**ax, "num_format": '$#,##0,,"M"', "major_gridlines": {"visible": True, "line": {"color": "#e7e7e7"}}, "line": {"none": True}}); ch.set_x_axis(ax); ws.insert_chart(h - 1, 9, ch)
for k, (n, t) in enumerate([("Distribution of age", "Age is flat, not bell-shaped"), ("Distribution of bill ($)", "Bills are flat up to $50,000"), ("Distribution of length of stay (days)", "Stays are spread evenly over 1 to 30 days")]):
    a, z = pos[n]; bar(ws, rc(pos["Distribution of age"][0] - 2 + k * 14, 9), t, P(a, z, "A"), P(a, z, "D"), "#,##0", size=(620, 265), kind="column", gap=8, labels=False)
ws.freeze_panes(3, 1)

# ---------------------------------------------------------------- Tests
ws = S["Tests"]; ws.set_column("A:A", 44); ws.set_column("B:H", 18)
ws.write("A1", "Tests", title); ws.write("A2", "Sections A to E are live formulas. Section F was computed in Python (scripts/02_analysis.py).", sub)
ws.write("A4", "A. Data validation", h2)
for j, x in enumerate(["Check", "Result", "Expected", "Status"]): ws.write(4, j, x, hd if not j else hr)
ca, cz, ct = pos["Medical condition"]
pt = lambda l, c: f"Pivots!{c}{pos[l][2]+1}"
V = [("Rows in Raw", "=ROWS(r_Bill)", 55500), ("Rows in Clean (exact duplicates removed)", "=ROWS(c_Age)", 54966), ("Exact duplicates removed", "=ROWS(r_Bill)-ROWS(c_Age)", 534),
     ("Near-duplicates flagged", "=SUM(c_NearDup)", 4966), ("Discharge before admission", "=SUMPRODUCT(--(c_Discharge<c_Admit))", 0),
     ("LOS not equal to discharge minus admission", "=SUMPRODUCT(--(c_Discharge-c_Admit<>c_LOS))", 0), ("Negative bills in Raw", '=COUNTIF(r_Bill,"<0")', 108),
     ("Negative bills in Clean (refunds)", "=SUM(c_Refund)", 106), ("Pivot revenue minus SUMIFS on Clean", f'=ROUND({pt("Medical condition","D")}-SUMIFS(c_Bill,c_Bill,">=0"),2)', 0),
     ("Rows with a valid condition (6)", f'={pt("Medical condition","B")}', 54966), ("Rows with a valid insurer (5)", f'={pt("Insurer","B")}', 54966), ("Rows with a valid admission type (3)", f'={pt("Admission type","B")}', 54966), ("Rows in an age group (6)", f'={pt("Age group","B")}', 54966)]
for i, (a, f, x) in enumerate(V, 5):
    ws.write(i, 0, a, tx); ws.write_formula(i, 1, f, it); ws.write(i, 2, x, it); ws.write_formula(i, 3, f'=IF(B{i+1}=C{i+1},"PASS","CHECK")', F(bold=1, align="right"))
ws.conditional_format(5, 3, 4 + len(V), 3, {"type": "cell", "criteria": "==", "value": '"PASS"', "format": good}); ws.conditional_format(5, 3, 4 + len(V), 3, {"type": "cell", "criteria": "==", "value": '"CHECK"', "format": bad})
r = 7 + len(V)
ws.write(r, 0, "B. Is the average bill the same for all 6 conditions? (one-way ANOVA)", h2); r += 1
ws.write(r, 0, "", hd); ws.merge_range(r, 1, r, 2, "54,966 rows (brief)", hr); ws.merge_range(r, 3, r, 4, "50,000 unique admissions", hr); r += 1
for j, x in enumerate(["Condition", "Bills", "Average bill", "Bills", "Average bill"]): ws.write(r, j, x, hd if not j else hr)
a = r + 1
for i, c in enumerate(CO, a):
    ws.write(i, 0, c, tx); k = f"$A{i+1}"
    ws.write_formula(i, 1, f"=COUNTIFS(c_Condition,{k},c_Refund,0)", it); ws.write_formula(i, 2, f"=AVERAGEIFS(c_BillValid,c_Condition,{k})", usd)
    ws.write_formula(i, 3, f"=COUNTIFS(c_Condition,{k},c_Refund,0,c_NearDup,0)", it); ws.write_formula(i, 4, f"=AVERAGEIFS(c_BillValid,c_Condition,{k},c_NearDup,0)", usd)
z = a + 5; r = z + 1
def stat(lbl, f1, f2, fmt):
    global r
    ws.write(r, 0, lbl, tx); ws.write_formula(r, 2, f1, fmt); ws.write_formula(r, 4, f2, fmt); r += 1; return r
nm1, nm2 = f"B{a+1}:B{z+1}", f"C{a+1}:C{z+1}"; un1, un2 = f"D{a+1}:D{z+1}", f"E{a+1}:E{z+1}"
g = stat("Overall average", f"=SUMPRODUCT({nm1},{nm2})/SUM({nm1})", f"=SUMPRODUCT({un1},{un2})/SUM({un1})", usd)
sb = stat("Between-group sum of squares", f"=SUMPRODUCT({nm1},({nm2}-C{g})^2)", f"=SUMPRODUCT({un1},({un2}-E{g})^2)", F(num_format="0.00E+00"))
st = stat("Total sum of squares", "=DEVSQ(c_BillValid)", f"=SUMPRODUCT((c_NearDup=0)*(c_Refund=0)*(c_Bill-E{g})^2)", F(num_format="0.00E+00"))
ff = stat("F statistic", f"=(C{sb}/5)/((C{st}-C{sb})/(SUM({nm1})-6))", f"=(E{sb}/5)/((E{st}-E{sb})/(SUM({un1})-6))", d2)
pp = stat("p-value", f"=FDIST(C{ff},5,SUM({nm1})-6)", f"=FDIST(E{ff},5,SUM({un1})-6)", F(num_format="0.000", bold=1))
stat("Effect size (eta squared: share of variation explained)", f"=C{sb}/C{st}", f"=E{sb}/E{st}", F(num_format="0.000%"))
stat("Largest gap between two conditions", f"=(MAX({nm2})-MIN({nm2}))/C{g}", f"=(MAX({un2})-MIN({un2}))/E{g}", pct)
ws.write(r, 0, "Reading", tx); ws.write_formula(r, 1, f'=IF(C{pp}<0.05,"Just significant with the copies in","Not significant")&"; "&IF(E{pp}<0.05,"still significant without them.","not significant once they are removed.")', F(bold=1)); r += 3
ws.write(r, 0, "C. Are test results related to condition? (chi-square)", h2); r += 1
for j, x in enumerate(["Condition"] + DIMS[4][2] + ["Total"] + ["Exp. " + q for q in DIMS[4][2]]): ws.write(r, j, x, hd if not j else hr)
a = r + 1; z = a + 5; hh = r
for i, c in enumerate(CO, a):
    ws.write(i, 0, c, tx)
    for j in (1, 2, 3):
        ws.write_formula(i, j, f"=COUNTIFS(c_Condition,$A{i+1},c_Result,{col(j)}${hh+1})", it); ws.write_formula(i, j + 4, f"=$E{i+1}*{col(j)}${z+2}/$E${z+2}", d1)
    ws.write_formula(i, 4, f"=SUM(B{i+1}:D{i+1})", it)
ws.write(z + 1, 0, "Total", T("@"))
for j in range(1, 5): ws.write_formula(z + 1, j, f"=SUM({rc(a,j)}:{rc(z,j)})", T("#,##0"))
r = z + 2
def one(lbl, f, fmt):
    global r
    ws.write(r, 0, lbl, tx); ws.write_formula(r, 1, f, fmt); r += 1; return r
p3 = F(num_format="0.000", bold=1)
one("p-value", f"=CHITEST(B{a+1}:D{z+1},F{a+1}:H{z+1})", p3)
x2 = one("Chi-square statistic", f"=SUMPRODUCT((B{a+1}:D{z+1}-F{a+1}:H{z+1})^2/F{a+1}:H{z+1})", d2)
one("Effect size (Cramér's V; below 0.1 is negligible)", f"=SQRT(B{x2}/(E{z+2}*2))", F(num_format="0.000")); ws.write(r, 0, "Reading: no relationship.", F(bold=1)); r += 3
ws.write(r, 0, "D. Do emergency patients stay longer than elective ones? (Welch t-test)", h2); r += 1
for j, x in enumerate(["", "Emergency", "Elective"]): ws.write(r, j, x, hd if not j else hr)
r += 1; ws.write(r, 0, "Admissions", tx); ws.write(r+1, 0, "Average stay (days)", tx); ws.write(r+2, 0, "Variance", tx)
for j, k in ((1, "Emergency"), (2, "Elective")):
    c = col(j)
    ws.write_formula(r, j, f'=COUNTIFS(c_AdmType,"{k}")', it); ws.write_formula(r+1, j, f'=AVERAGEIFS(c_LOS,c_AdmType,"{k}")', d2)
    ws.write_formula(r+2, j, f'=SUMPRODUCT((c_AdmType="{k}")*(c_LOS-{c}{r+2})^2)/({c}{r+1}-1)', d2)
q = r + 1; r += 3
t = one("t statistic", f"=(B{q+1}-C{q+1})/SQRT(B{q+2}/B{q}+C{q+2}/C{q})", d2); one("p-value (two-sided)", f"=TDIST(ABS(B{t}),B{q}+C{q}-2,2)", p3)
one("Effect size (Cohen's d; below 0.2 is negligible)", f"=(B{q+1}-C{q+1})/SQRT((B{q+2}+C{q+2})/2)", F(num_format="0.000")); ws.write(r, 0, "Reading: no difference.", F(bold=1)); r += 3
ws.write(r, 0, "E. Do older patients or longer stays cost more? (correlation)", h2); r += 1
for x in ["Pair"]: ws.write(r, 0, x, hd)
ws.write(r, 1, "r", hr); ws.write(r, 2, "p-value", hr); r += 1
for lbl, x, y in [("Age and bill", "c_Age", "c_BillValid"), ("Length of stay and bill", "c_LOS", "c_BillValid"), ("Age and length of stay", "c_Age", "c_LOS")]:
    ws.write(r, 0, lbl, tx); ws.write_formula(r, 1, f"=CORREL({x},{y})", F(num_format="0.000")); ws.write_formula(r, 2, f"=TDIST(ABS(B{r+1})*SQRT((COUNT({y})-2)/(1-B{r+1}^2)),COUNT({y})-2,2)", F(num_format="0.000")); r += 1
ws.write(r, 0, "Reading: no relationship. A real hospital would show a strong link between stay and bill.", F(bold=1)); r += 3
ws.write(r, 0, f"F. All {len(R['tests'])} tests, corrected for multiple testing (Python)", h2); r += 1
ws.write(r, 0, "Running many tests makes a false alarm likely, so 'adjusted' p-values use the Benjamini-Hochberg method.", sub); r += 1
for j, x in enumerate(["Test", "Method", "p-value", "Adjusted p", "p, unique admissions", "Adjusted p, unique", "Effect measure", "Effect size"]): ws.write(r, j, x, hd if not j else hr)
nice = lambda s: s.replace("AdmType", "admission type").replace("Age_Group", "age group").replace("Billing_Valid", "bill").replace("LOS_Days", "length of stay").replace("LOS", "Length of stay").replace("Blood", "blood type").replace("Result", "test result").replace("Condition", "condition").replace("Insurer", "insurer").replace("Medication", "medication").replace("Gender", "gender")
R3 = F(num_format="0.000"); RT = F(align="right")
for x in R["tests"]:
    r += 1; s = nice(x["test"]); ws.write(r, 0, s[0].upper() + s[1:], tx); ws.write(r, 1, x["method"], RT)
    for j, k in enumerate(["p", "p_adj", "p_unique", "p_adj_unique"], 2): ws.write(r, j, x[k], R3)
    ws.write(r, 6, {"eta2": "Eta squared", "Cramer V": "Cramér's V", "r": "r"}[x["effect"]], RT); ws.write(r, 7, x["size"], d4)
ws.conditional_format(r - len(R["tests"]) + 1, 2, r, 5, {"type": "cell", "criteria": "<", "value": .05, "format": wb.add_format({"bg_color": "#fbd9c8", "bold": 1})})

# ---------------------------------------------------------------- Advanced
ws = S["Advanced"]; ws.set_column("A:A", 42); ws.set_column("B:F", 17); ws.set_column("G:G", 3)
ws.write("A1", "Advanced analytics", title); ws.write("A2", "Models fitted in Python (scripts/02_analysis.py). The forecast table is a live formula.", sub)
def table(r, name, note, heads, rows, fmts):
    ws.write(r, 0, name, h2); ws.write(r + 1, 0, note, sub)
    for j, x in enumerate(heads): ws.write(r + 2, j, x, hd if not j else hr)
    for i, q in enumerate(rows, r + 3):
        for j, v in enumerate(q): ws.write(i, j, v, fmts[j])
    return r + 3, r + 2 + len(rows)
o = R["ols"]
table(3, "1. Can we explain the bill? Multiple regression", "Bill predicted from age, stay, gender, condition, insurer, admission type, medication, test result and year (50,000 unique admissions).",
      ["Measure", "Value"], [["Bills used", o["n"]], ["Predictor terms", o["terms"]], ["Terms with p < 0.05", o["sig"]]], [tx, it])
ws.write(9, 0, "R² (variation in bills explained)", tx); ws.write(9, 1, o["r2"], F(num_format="0.00%")); ws.write(10, 0, "p-value of the whole model", tx); ws.write(10, 1, o["f_p"], R3)
ws.write(11, 0, "Reading: nothing in the data explains the bill.", F(bold=1))
ks = ["Baseline (most common)", "Logistic regression", "Random forest"]
a, z = table(14, "2. Can we predict the test result? Classification", "20% of rows held out. A grouped split keeps a record and its near-copy on the same side.",
             ["Model", "Random split", "Grouped split"], [[k, R["ml_random"][k], R["ml_group"][k]] for k in ks], [tx, pct, pct])
ws.write(z + 1, 0, f"Reading: the random forest's {R['ml_random']['Random forest']:.0%} is false. It is {R['ml_random']['_acc_twin']:.0%} right on rows whose copy it has already seen, and {R['ml_random']['_acc_new']:.0%} on the rest.", F(bold=1))
ch = wb.add_chart({"type": "column"})
for j, c in ((1, ORANGE), (2, BLUE)): ch.add_series({"name": ["Advanced", a - 1, j], "categories": ["Advanced", a, 0, z, 0], "values": ["Advanced", a, j, z, j], "fill": {"color": c}, "gap": 70, "data_labels": {"value": True, "num_format": "0%", "font": {"name": "Arial", "size": 9}}})
style(ch, "Copied rows make a useless model look useful", (560, 290), True); ch.set_y_axis({"min": 0, "visible": False, "major_gridlines": {"visible": False}}); ch.set_x_axis(ax); ws.insert_chart("H4", ch)
a, z = table(22, "3. Are there natural patient groups? K-means clustering", "Silhouette score on age, bill and stay (1 = clear groups). Random noise is scored for comparison.",
             ["Number of clusters", "Hospital data", "Random noise"], [[int(k), v["data"], v["noise"]] for k, v in R["clusters"].items()], [F(align="left"), d2, d2])
ws.write(z + 1, 0, "Reading: the data clusters no better than random noise, so there are no patient segments.", F(bold=1))
a, z = table(33, "4. Can we forecast admissions? Backtest on the last 12 full months", "Average error for May 2023 to April 2024, using only earlier months.", ["Method", "Average error"], [[k, v] for k, v in R["forecast_mape"].items()], [tx, pct])
ws.write(z + 1, 0, "Reading: every method lands within about 2 to 3%, so the simplest one is used below.", F(bold=1))
r = z + 4; ws.write(r, 0, "5. Admissions forecast, next 12 months", h2); r += 1
ws.write(r, 0, "Average admissions per day (Jun 2019 – Apr 2024)", tx); ws.write(r, 1, R["daily_rate"], d2); rr = r + 1; r += 1
ws.write(r, 0, "Typical monthly error (standard deviation)", tx); ws.write(r, 1, R["resid_sd"], d1); re_ = r + 1; r += 2
for j, x in enumerate(["Month", "Days", "Forecast", "Low (95%)", "High (95%)"]): ws.write(r, j, x, hd if not j else hr)
a = r + 1
for x in R["forecast"]:
    r += 1; ws.write(r, 0, x["month"], tx); ws.write(r, 1, x["days"], it); ws.write_formula(r, 2, f"=B{r+1}*$B${rr}", it); ws.write_formula(r, 3, f"=C{r+1}-1.96*$B${re_}", it); ws.write_formula(r, 4, f"=C{r+1}+1.96*$B${re_}", it)
ch = wb.add_chart({"type": "line"})
for j, c, n, dsh in ((2, BLUE, "Forecast", "solid"), (3, "#999999", "Low (95%)", "dash"), (4, "#999999", "High (95%)", "dash")): ch.add_series({"name": n, "categories": ["Advanced", a, 0, r, 0], "values": ["Advanced", a, j, r, j], "line": {"color": c, "width": 2 if j == 2 else 1.25, "dash_type": dsh}})
style(ch, "Expect about 900 admissions a month", (560, 290), True); ch.set_y_axis({**ax, "min": 0, "num_format": "#,##0", "major_gridlines": {"visible": True, "line": {"color": "#e7e7e7"}}}); ch.set_x_axis(ax); ws.insert_chart(a - 5, 7, ch)

# ---------------------------------------------------------------- Insights
ws = S["Insights"]; ws.set_column("A:A", 4); ws.set_column("B:B", 46); ws.set_column("C:C", 72); ws.set_column("D:D", 52)
ws.write("A1", "Insights and recommendations", title); ws.write("A2", "Conclusion: no condition, insurer or admission type costs meaningfully more than another.", F(bold=1, font_color=SUB))
for j, x in enumerate(["#", "Finding", "Evidence", "What it means"]): ws.write(3, j, x, hd)
k, u = R["kpi"], R["kpi_unique"]; an = R["tests"][0]
INS = [
 ("The network billed $1.40 billion over five years", f"{k['admissions']:,} admissions, average bill ${k['avg_bill']:,.0f}, average stay {k['avg_los']:.1f} days.", "These are the headline figures."),
 ("Every group looks the same", "Average bill runs from $25,206 to $25,859 by condition, $25,459 to $25,678 by insurer and $25,551 to $25,663 by admission type.", "Do not base pricing or insurer decisions on this data."),
 ("No insurer dominates revenue", "Each of the five brings in about 20%.", "Revenue follows patient numbers, not price."),
 ("The brief's cleaning step misses 4,966 copied rows", f"They match another admission on every column except age, which is off by 1 to 5 years. Without them there are 50,000 admissions and ${u['revenue']/1e9:.2f} billion billed.", "Volume and revenue are overstated by about 10%. Averages barely move."),
 ("The one 'significant' result comes from those copies", f"Bill by condition: p = {an['p']:.3f} with the copies, {an['p_unique']:.2f} without them, and {an['p_adj']:.2f} after correcting for {len(R['tests'])} tests.", "Check duplicates before trusting a p-value near 0.05."),
 ("Test results cannot be predicted", f"Fair accuracy is {R['ml_group']['Random forest']:.0%}, against {R['ml_group']['Baseline (most common)']:.0%} for always guessing one answer. The copies push it to a false {R['ml_random']['Random forest']:.0%}.", "Any higher score on this dataset should be checked for leaked rows."),
 ("Admissions are nearly flat, with no clear season", f"About 11,000 a year from 2020 to 2023. Season test p = {R['season']['p']:.2f}. The daily rate slipped about {-R['trend']['total_change']:.0%} over almost five years (p = {R['trend']['p']:.2f}).", f"Plan for about {k['beds']:.0f} occupied beds, or {u['beds']:.0f} if the copies are excluded."),
 ("The data is synthetic", "Age, bill and stay are spread evenly instead of clustering, stay has no link to the bill, and all 116 patients under 18 are among the copied rows.", "Use the workbook as a template, not as evidence about real hospitals.")]
for i, q in enumerate(INS, 4):
    ws.write(i, 0, i - 3, F(align="left", valign="top")); ws.write(i, 1, q[0], F(bold=1, text_wrap=1, valign="top")); ws.write(i, 2, q[1], wrap); ws.write(i, 3, q[2], wrap); ws.set_row(i, 32)
r = 6 + len(INS); ws.write(r, 1, "Recommendations", h2)
for i, q in enumerate(["Stop duplicates at the source: match on patient, admission date and hospital, and ignore age when matching.", "Block negative bills unless they are coded as refunds, and standardise names on entry.",
    "Make no pricing or insurer decisions from this data.", "Collect the fields that would explain cost: diagnosis and procedure codes, cost, amount paid, readmission flag and real hospital IDs.", "Connect the workbook to real data and reuse the same checks and tests."], 1):
    ws.write(r + i, 0, i, F(align="left", valign="top")); ws.merge_range(r + i, 1, r + i, 3, q, wrap)
for n in names[2:]:
    S[n].set_landscape(); S[n].fit_to_pages(1, 0)
S["Insights"].activate()
wb.close(); print("saved", OUT)
