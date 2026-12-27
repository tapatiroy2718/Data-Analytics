"""STEP 4 - EXCEL WORKBOOK. Usage: python 04_build_workbook.py <data_folder> <clean_folder> <tables_folder> <out.xlsx>
Raw values and cleaned values are written as data; everything on Pivots, Tests and Dashboard is a live formula."""
import sys, json, pandas as pd, numpy as np
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.formula import ArrayFormula
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import ColorScaleRule, CellIsRule
from openpyxl.chart import BarChart, LineChart, Reference, Series
from openpyxl.cell import WriteOnlyCell
DATA, CLEAN, TAB, OUTF = map(Path, sys.argv[1:5])
raw = pd.read_csv(DATA/'city_day.csv', parse_dates=['Date']); C = pd.read_csv(CLEAN/'city_day_clean.csv', parse_dates=['Date'])
assert (raw.City==C.City).all() and (raw.Date==C.Date).all()
T = lambda n, **k: pd.read_csv(TAB/f'{n}.csv', **k); R = json.load(open(TAB/'extra_results.json'))
N = len(raw)+1; POLL = list(raw.columns[2:14])
F = 'Arial'; BLUE, NAVY, PALE, YEL, GREY = '1F5A94','14324F','E8EFF6','FFF2B3','6B6B6B'
f0 = Font(name=F,size=10); fb = Font(name=F,size=10,bold=True); fh = Font(name=F,size=10,bold=True,color='FFFFFF'); ft = Font(name=F,size=16,bold=True,color=NAVY); fs = Font(name=F,size=12,bold=True,color=NAVY); fn = Font(name=F,size=9,italic=True,color=GREY)
fillh = PatternFill('solid',fgColor=BLUE); fillp = PatternFill('solid',fgColor=PALE); filly = PatternFill('solid',fgColor=YEL); thin = Side(style='thin',color='D0D5DB')
wb = Workbook(); wb.remove(wb.active)
def put(ws, a, v, font=f0, fmt=None, fill=None, al=None):
    c = ws[a]; c.value = v; c.font = font
    if fmt: c.number_format = fmt
    if fill: c.fill = fill
    if al: c.alignment = al
    return c
def head(ws, row, col, names):
    for i, n in enumerate(names): put(ws, f'{L(col+i)}{row}', n, fh, fill=fillh, al=Alignment(wrap_text=True,vertical='center',horizontal='left' if i==0 else 'center'))
    ws.row_dimensions[row].height = 32
def title(ws, t, sub): put(ws,'A1',t,ft); put(ws,'A2',sub,fn); ws.sheet_view.showGridLines = False
WR = Alignment(wrap_text=True, vertical='top')
# ---- Raw
ws = wb.create_sheet('Raw')
for j, n in enumerate(raw.columns, 1): put(ws, f'{L(j)}1', n, fh, fill=fillh)
for r in raw.itertuples(index=False): ws.append([None if (isinstance(v,float) and np.isnan(v)) or v is pd.NaT else (v.to_pydatetime() if isinstance(v,pd.Timestamp) else v) for v in [None if pd.isna(x) else x for x in r]])
# ---- Clean
wc = wb.create_sheet('Clean')
cols = ['City','Date']+POLL+['AQI','AQI_Bucket','AQI_final']; CH = cols+['AQI_clean','Year','Month','MonthName','Season','Is_Poor','Ahmedabad_CO_issue','PM_flag']
for j, n in enumerate(CH, 1): put(wc, f'{L(j)}1', n, fh, fill=fillh)
K = {n:L(j) for j, n in enumerate(CH, 1)}
for i, r in enumerate(C[cols].itertuples(index=False), 2):
    q, d, b, m, y = K['AQI'], K['Date'], K['AQI_Bucket'], K['Month'], K['Year']
    wc.append([None if pd.isna(x) else (x.to_pydatetime() if isinstance(x,pd.Timestamp) else x) for x in r]+[
        f'=IF({q}{i}="","",MIN({q}{i},500))', f'=YEAR({d}{i})', f'=MONTH({d}{i})', f'=TEXT({d}{i},"mmm")',
        f'=IF(OR({m}{i}=12,{m}{i}<=2),"Winter",IF({m}{i}<=5,"Summer",IF({m}{i}<=9,"Monsoon","Post-monsoon")))',
        f'=IF({q}{i}="","",IF(OR({b}{i}="Poor",{b}{i}="Very Poor",{b}{i}="Severe"),1,0))', f'=A{i}="Ahmedabad"', f'=AND(C{i}<>"",D{i}<>"",C{i}>D{i})'])
for w_ in (ws, wc):
    w_.freeze_panes = 'C2'; w_.auto_filter.ref = f'A1:{L(w_.max_column)}{N}'; w_.column_dimensions['A'].width = 20; w_.column_dimensions['B'].width = 12
    for j in range(3, w_.max_column+1): w_.column_dimensions[L(j)].width = 12 if j<17 else 15
    for (c,) in w_.iter_rows(min_row=2, min_col=2, max_col=2): c.number_format = 'yyyy-mm-dd'
    w_.sheet_properties.tabColor = '8A97A6'
RG = lambda n: f'Clean!${K[n]}$2:${K[n]}${N}'
RR = lambda n: f'Raw!${L(list(raw.columns).index(n)+1)}$2:${L(list(raw.columns).index(n)+1)}${N}'
# ---- Assumptions
wa = wb.create_sheet('Assumptions'); title(wa,'Assumptions and cleaning rules','Source: CPCB daily readings, compiled on Kaggle (Air Quality Data in India), 1 Jan 2015 to 1 Jul 2020. Raw values are never changed; every rule is applied on the Clean sheet.')
head(wa,4,1,['Rule','What was decided','Why'])
rules = [('Blanks','A missing reading stays blank. It is never filled and never set to 0.','Averages skip blanks. Filling with 0 would make cities look cleaner than they are.'),
('Ahmedabad CO','All Ahmedabad CO readings are blanked.','Its CO column is an exact copy of its NO column on 1,317 of 1,400 days. NO read as CO gives impossible values and inflates the AQI.'),
('Flat zeros','A pollutant that reads exactly 0 for 5 or more days in a row is blanked.','A sensor that is offline often records 0. Mumbai CO reads 0 for 1,093 such days. My choice of threshold: 5 days.'),
('Stuck sensor','The same non-zero value for 5 or more days in a row is blanked.','Real air changes every day. Same 5-day threshold.'),
('PM2.5 above PM10','Flagged in PM_flag (256 rows), values kept.','PM2.5 is part of PM10, so it cannot be larger. We cannot tell which of the two is wrong.'),
('AQI','The AQI as reported in the source.','Used to match the check values in the project brief.'),
('AQI_clean','AQI capped at 500.','The official scale ends at 500; 543 rows are above it.'),
('AQI_final','AQI_clean for every city except Ahmedabad. For Ahmedabad, AQI is recalculated without CO from the CPCB breakpoints.','This is the fair figure for ranking. It is an estimate: the same method on the other cities misses the reported AQI by 25 points on a typical (mean) day and reads 11 points low.'),
('Mumbai 2015-16','Left out of every 2015-16 AQI ranking.','It has no AQI before May 2018 because it had no PM, NO2, SO2 or O3 readings.'),
('Seasons','Winter Dec-Feb, Summer Mar-May, Monsoon Jun-Sep, Post-monsoon Oct-Nov.','From the project brief. The winter test uses Nov-Jan against Jul-Sep, also from the brief.'),
('2020','2020 ends on 1 July.','The year has no October-December, the most polluted months, so a full-year comparison with 2020 is unfair.')]
for i, r in enumerate(rules, 5):
    for j, v in enumerate(r): put(wa, f'{L(j+1)}{i}', v, fb if j==0 else f0, al=WR)
rw = 5+len(rules)+1; put(wa,f'A{rw}','CPCB breakpoints used to recalculate Ahmedabad (concentration at each AQI value)',fs); bp = {'AQI':[0,50,100,200,300,400],'PM2.5':[0,30,60,90,120,250],'PM10':[0,50,100,250,350,430],'NO2':[0,40,80,180,280,400],'NH3':[0,200,400,800,1200,1800],'SO2':[0,40,80,380,800,1600],'O3':[0,50,100,168,208,748],'CO (not used)':[0,1,2,10,17,34]}
head(wa,rw+1,1,['Pollutant']+['AQI '+str(v) for v in bp['AQI']])
for i,(k,v) in enumerate(list(bp.items())[1:], rw+2):
    put(wa,f'A{i}',k,fb)
    for j,x in enumerate(v): put(wa,f'{L(j+2)}{i}',x,al=Alignment(horizontal='center'))
rw = rw+2+len(bp)+1; put(wa,f'A{rw}','Cleaning log (city_day)',fs); head(wa,rw+1,1,['Rule','Check','Action','Cells or rows']); lg = T('cleaning_log') if (TAB/'cleaning_log.csv').exists() else pd.read_csv(CLEAN/'cleaning_log.csv'); lg = lg[lg.File=='city_day']
for i, r in enumerate(lg.itertuples(), rw+2):
    for j, v in enumerate([r.Rule,r.Check,r.Action,r.Cells_or_rows]): put(wa,f'{L(j+1)}{i}',v,fmt='#,##0' if j==3 else None,al=WR)
for c, w_ in zip('ABCDEFG',[20,58,62,14,12,12,12]): wa.column_dimensions[c].width = w_
# ---- Pivots
wp = wb.create_sheet('Pivots'); title(wp,'Pivot tables','Every number is a live formula on the Raw or Clean sheet. Part A = 2015-16 (10 cities). Part B = 2015 to 1 Jul 2020 (26 cities).')
cities = sorted(C.City.unique()); cA = sorted(C[C.Date.dt.year<=2016].City.unique()); Y = RG('Year'); CT = RG('City')
def city_block(r0, names, yr, lab):
    put(wp,f'A{r0}',f'{lab}: city summary',fs); head(wp,r0+1,1,['City','Days','AQI days','Coverage','Average AQI (as reported)','Average AQI_clean (capped)','Average AQI_final (corrected)','Poor or worse','Severe days','AQI > 500','Average CO in raw data'])
    for i, c in enumerate(names, r0+2):
        k = f'{CT},$A{i},{Y},"{yr}"'; put(wp,f'A{i}',c,fb)
        fm = [(f'=COUNTIFS({k})','#,##0'),(f'=COUNTIFS({k},{RG("AQI")},">0")','#,##0'),(f'=C{i}/B{i}','0%')]
        fm += [(f'=IF($C{i}=0,"no AQI",AVERAGEIFS({RG(m)},{k}))','0.0') for m in ('AQI','AQI_clean','AQI_final')]
        fm += [(f'=IF($C{i}=0,"no AQI",AVERAGEIFS({RG("Is_Poor")},{k}))','0.0%'),(f'=COUNTIFS({k},{RG("AQI")},">400")','#,##0'),(f'=COUNTIFS({k},{RG("AQI")},">500")','#,##0'),(f'=IFERROR(AVERAGEIFS({RR("CO")},{k}),"")','0.0')]
        for j,(v,f_) in enumerate(fm): put(wp,f'{L(j+2)}{i}',v,fmt=f_,al=Alignment(horizontal='right'))
    e = r0+1+len(names); i = e+1; put(wp,f'A{i}','All cities',fb,fill=fillp); k = f'{Y},"{yr}"'
    tot = [(f'=SUM(B{r0+2}:B{e})','#,##0'),(f'=SUM(C{r0+2}:C{e})','#,##0'),(f'=C{i}/B{i}','0%')]+[(f'=AVERAGEIFS({RG(m)},{k})','0.0') for m in ('AQI','AQI_clean','AQI_final')]+[(f'=AVERAGEIFS({RG("Is_Poor")},{k})','0.0%'),(f'=SUM(I{r0+2}:I{e})','#,##0'),(f'=SUM(J{r0+2}:J{e})','#,##0'),(f'=AVERAGEIFS({RR("CO")},{k})','0.0')]
    for j,(v,f_) in enumerate(tot): put(wp,f'{L(j+2)}{i}',v,fb,f_,fillp,Alignment(horizontal='right'))
    wp.conditional_formatting.add(f'G{r0+2}:G{e}',ColorScaleRule(start_type='min',start_color='FFFFFF',end_type='max',end_color='E8743B'))
    return r0+2, e, i
ordA = list(T('L2_city_2015_16').City); ordB = list(T('L2_city_2015_20').City)
a1, a2, aT = city_block(4, ordA, '<=2016', 'Part A, 2015-16'); b1, b2, bT = city_block(aT+3, ordB, '>0', 'Part B, 2015-2020')
r0 = bT+3; put(wp,f'A{r0}','City x Year: average AQI (as reported)',fs); head(wp,r0+1,1,['City']+[str(y) for y in range(2015,2021)]+['2015 to 2016']); cy = r0+2
for i, c in enumerate(cities, cy):
    put(wp,f'A{i}',c,fb)
    for j, y in enumerate(range(2015,2021)): put(wp,f'{L(j+2)}{i}',f'=IFERROR(AVERAGEIFS({RG("AQI")},{CT},$A{i},{Y},{y}),"")',fmt='0.0')
    put(wp,f'H{i}',f'=IF(OR(B{i}="",C{i}=""),"",C{i}/B{i}-1)',fmt='+0.0%;-0.0%')
cyT = cy+len(cities)
for lab, cr in (('All cities',''),('Delhi',f',{CT},"Delhi"')):
    put(wp,f'A{cyT}',lab+(' (row used by charts)' if cr else ''),fb,fill=fillp)
    for j, y in enumerate(range(2015,2021)): put(wp,f'{L(j+2)}{cyT}',f'=AVERAGEIFS({RG("AQI")},{Y},{y}{cr})',fb,'0.0',fillp)
    cyT += 1
wp.conditional_formatting.add(f'B{cy}:G{cy+len(cities)-1}',ColorScaleRule(start_type='num',start_value=30,start_color='FFFFFF',mid_type='num',mid_value=200,mid_color='F7B267',end_type='num',end_value=400,end_color='B3261E'))
r0 = cyT+2; put(wp,f'A{r0}','AQI days by City x Year (when each city joins)',fs); head(wp,r0+1,1,['City']+[str(y) for y in range(2015,2021)])
for i, c in enumerate(cities, r0+2):
    put(wp,f'A{i}',c,fb)
    for j, y in enumerate(range(2015,2021)): put(wp,f'{L(j+2)}{i}',f'=COUNTIFS({CT},$A{i},{Y},{y},{RG("AQI")},">0")',fmt='#,##0;;-')
r0 = r0+len(cities)+4; MN = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']; put(wp,f'A{r0}','Month and season: average AQI (as reported)',fs); head(wp,r0+1,1,['Month','Part A 2015-16','Part B 2015-20','Part B corrected']); mo = r0+2
for i in range(12):
    q = mo+i; put(wp,f'A{q}',MN[i],fb)
    for j,(m,cr) in enumerate([('AQI','<=2016'),('AQI','>0'),('AQI_final','>0')]): put(wp,f'{L(j+2)}{q}',f'=AVERAGEIFS({RG(m)},{RG("Month")},{i+1},{Y},"{cr}")',fmt='0.0')
se = mo+12
for i, s in enumerate(['Winter','Summer','Monsoon','Post-monsoon']):
    q = se+i; put(wp,f'A{q}',s,fb,fill=fillp)
    for j,(m,cr) in enumerate([('AQI','<=2016'),('AQI','>0'),('AQI_final','>0')]): put(wp,f'{L(j+2)}{q}',f'=AVERAGEIFS({RG(m)},{RG("Season")},$A{q},{Y},"{cr}")',fmt='0.0',fill=fillp)
r0 = se+6; put(wp,f'A{r0}','Days in each AQI bucket, with lowest and highest AQI',fs); head(wp,r0+1,1,['Bucket','Days 2015-16','Days 2015-20','Min AQI','Max AQI','Official band']); bk = r0+2
for i,(b,bd) in enumerate([('Good','0-50'),('Satisfactory','51-100'),('Moderate','101-200'),('Poor','201-300'),('Very Poor','301-400'),('Severe','above 400')]):
    q = bk+i; put(wp,f'A{q}',b,fb); put(wp,f'B{q}',f'=COUNTIFS({RG("AQI_Bucket")},$A{q},{Y},"<=2016")',fmt='#,##0'); put(wp,f'C{q}',f'=COUNTIFS({RG("AQI_Bucket")},$A{q})',fmt='#,##0')
    put(wp,f'D{q}',f'=_xlfn.MINIFS({RG("AQI")},{RG("AQI_Bucket")},$A{q})',fmt='0'); put(wp,f'E{q}',f'=_xlfn.MAXIFS({RG("AQI")},{RG("AQI_Bucket")},$A{q})',fmt='0'); put(wp,f'F{q}',bd)
r0 = bk+8; put(wp,f'A{r0}','City x Month heat map: average AQI_final (corrected), 2015-2020',fs); head(wp,r0+1,1,['City']+MN); hm = r0+2
for i, c in enumerate(ordB, hm):
    put(wp,f'A{i}',c,fb)
    for j in range(12): put(wp,f'{L(j+2)}{i}',f'=IFERROR(AVERAGEIFS({RG("AQI_final")},{CT},$A{i},{RG("Month")},{j+1}),"")',fmt='0',al=Alignment(horizontal='center'))
heat = ColorScaleRule(start_type='num',start_value=30,start_color='FFFFFF',mid_type='num',mid_value=200,mid_color='F7B267',end_type='num',end_value=400,end_color='B3261E'); wp.conditional_formatting.add(f'B{hm}:M{hm+25}',heat)
r0 = hm+28; put(wp,f'A{r0}','Missing values in the raw data',fs); head(wp,r0+1,1,['Column','Missing 2015-16','Missing 2015-20']); ms = r0+2
for i, p in enumerate(POLL+['AQI'], ms):
    put(wp,f'A{i}',p,fb); put(wp,f'B{i}',f'=1-SUMPRODUCT(({Y}<=2016)*({RR(p)}<>""))/COUNTIFS({Y},"<=2016")',fmt='0.0%'); put(wp,f'C{i}',f'=1-COUNT({RR(p)})/ROWS({RR(p)})',fmt='0.0%')
r0 = ms+15; put(wp,f'A{r0}','Average AQI by state and worst stations, 2015-16 (fixed values from station_day.csv, too large to hold here)',fs); head(wp,r0+1,1,['State','Average AQI','Station days']); 
for i, r in enumerate(T('L2_state_2015_16').dropna().itertuples(index=False), r0+2): put(wp,f'A{i}',r[0],fb); put(wp,f'B{i}',r[1],fmt='0.0'); put(wp,f'C{i}',r[2],fmt='#,##0')
head(wp,r0+1,5,['Station','','','City','Average AQI','Days'])
for i, r in enumerate(T('L2_station_2015_16').head(9).itertuples(index=False), r0+2): put(wp,f'E{i}',r[1]); put(wp,f'H{i}',r[2]); put(wp,f'I{i}',r[3],fmt='0.0'); put(wp,f'J{i}',r[4],fmt='#,##0')
wp.column_dimensions['A'].width = 30
for j in range(2,14): wp.column_dimensions[L(j)].width = 13
wp.freeze_panes = 'B4'
# ---- Tests
wt = wb.create_sheet('Tests'); title(wt,'Tests','Part 1 compares this workbook with the check values in the project task list. Part 2 holds the statistical tests.')
head(wt,4,1,['Check','Expected in the brief','This workbook','Tolerance','Result']); P = 'Pivots!'
pa = {c:a1+i for i,c in enumerate(ordA)}; dl = f'{CT},"Delhi"'; DT = RG('Date')
dw = lambda y,a,b: f'{DT},">="&DATE({y},{a}),{DT},"<="&DATE({y},{b})'
def ds(n,y,a,b,x=''): return f'AVERAGEIFS({RR(n)},{dw(y,a,b)}{x})'
corf = lambda p: ArrayFormula('X', f'=CORREL(IF({Y}<=2016,IF({RR(p)}<>"",IF({RR("AQI")}<>"",{RR(p)}))),IF({Y}<=2016,IF({RR(p)}<>"",IF({RR("AQI")}<>"",{RR("AQI")}))))')
wn, mn = f'(({RG("Month")}>=11)+({RG("Month")}=1))*({Y}<=2016)*({RR("AQI")}<>"")', f'({RG("Month")}>=7)*({RG("Month")}<=9)*({Y}<=2016)*({RR("AQI")}<>"")'
checks = [('Rows in city_day (2015-16)',6279,f'=COUNTIFS({Y},"<=2016")',0,'#,##0'),('Rows in city_day (full)',29531,f'=ROWS({RR("City")})',0,'#,##0'),('Cities (full)',26,f'=COUNTA({P}A{b1}:A{b2})',0,'0'),
('Duplicate City + Date pairs',0,f'=SUMPRODUCT((Clean!$A$3:$A${N}=Clean!$A$2:$A${N-1})*(Clean!$B$3:$B${N}<=Clean!$B$2:$B${N-1}))',0,'0'),
('Blank AQI (2015-16)',1879,f'={P}B{aT}-{P}C{aT}',0,'#,##0'),('Blank AQI (full)',4681,f'=COUNTBLANK({RR("AQI")})',0,'#,##0'),('Non-blank AQI = pivot total (2015-16)',4400,f'=SUM({P}B{bk}:B{bk+5})',0,'#,##0'),
('Pivot total = raw total: sum of AQI (days x average)',f'=SUM({RR("AQI")})',f'=SUMPRODUCT({P}C{b1}:C{b2},{P}E{b1}:E{b2})',0.5,'#,##0'),
('PM10 missing (2015-16)',.73,f'={P}B{ms+1}',.005,'0.0%'),('AQI > 500 (2015-16)',109,f'={P}J{aT}',0,'0'),('  of which Ahmedabad',51,f'={P}J{pa["Ahmedabad"]}',0,'0'),('AQI > 500 (full)',543,f'={P}J{bT}',0,'0'),('  of which Ahmedabad',412,f'={P}J{b1+ordB.index("Ahmedabad")}',0,'0'),
('Ahmedabad average CO (2015-16)',14.0,f'={P}K{pa["Ahmedabad"]}',.05,'0.0'),('Ahmedabad average CO (full)',22.2,f'={P}K{b1+ordB.index("Ahmedabad")}',.05,'0.0'),
('Average AQI (2015-16)',203.5,f'={P}E{aT}',.05,'0.0'),('Average AQI_clean (2015-16)',200.2,f'={P}F{aT}',.05,'0.0'),('Median AQI (2015-16)',159,ArrayFormula('X',f'=MEDIAN(IF({Y}<=2016,IF({RR("AQI")}<>"",{RR("AQI")})))'),0,'0')]
for c, v in [('Delhi',299),('Patna',272),('Gurugram',227),('Ahmedabad',311),('Visakhapatnam',104)]: checks.append((f'{c} average AQI (2015-16)',v,f'={P}E{pa[c]}',.51,'0.0'))
checks += [('Delhi Poor-or-worse days (2015-16)',.81,f'={P}H{pa["Delhi"]}',.0051,'0.0%'),('Average AQI 2015',212,f'={P}B{cy+26}',.51,'0.0'),('Average AQI 2016',197,f'={P}C{cy+26}',.51,'0.0'),('January (2015-16)',290,f'={P}B{mo}',.51,'0.0'),('August (2015-16)',145,f'={P}B{mo+7}',.51,'0.0'),('Winter (2015-16)',271,f'={P}B{se}',.51,'0.0'),('Monsoon (2015-16)',150,f'={P}B{se+2}',.51,'0.0'),('Moderate days (2015-16)',1796,f'={P}B{bk+2}',0,'#,##0'),
('Correlation PM2.5 with AQI (2015-16)',.76,corf('PM2.5'),.0051,'0.00'),('Correlation PM10 with AQI (2015-16)',.88,corf('PM10'),.0051,'0.00'),
('Delhi PM2.5, 1-10 Nov 2015',239,'='+ds('PM2.5',2015,'11,1','11,10',','+dl),.51,'0.0'),('Delhi PM2.5, 1-10 Nov 2016',446,'='+ds('PM2.5',2016,'11,1','11,10',','+dl),.51,'0.0'),('Delhi highest AQI (2015-16)',716,f'=_xlfn.MAXIFS({RR("AQI")},{dl},{Y},"<=2016")',0,'0'),
('Delhi Severe days 2015',33,f'=COUNTIFS({dl},{Y},2015,{RR("AQI")},">400")',0,'0'),('Delhi Severe days 2016',85,f'=COUNTIFS({dl},{Y},2016,{RR("AQI")},">400")',0,'0')]
for y, v in zip(range(2017,2021),[181,183,157,114]): checks.append((f'Average AQI {y}',v,f'={P}{L(y-2013)}{cy+26}',.51,'0.0'))
for y, v in zip(range(2015,2021),[297,301,257,249,232,182]): checks.append((f'Delhi average AQI {y}',v,f'={P}{L(y-2013)}{cy+27}',.51,'0.0'))
for p, v in [('PM2.5',-.44),('NO2',-.44),('AQI',-.43)]: checks.append((f'Lockdown change in {p}, all rows',v,f'={ds(p,2020,"3,25","5,31")}/{ds(p,2019,"3,25","5,31")}-1',.0051,'0.0%'))
for p, v in [('PM2.5',-.44),('NO2',-.55)]: checks.append((f'Lockdown change in {p}, Delhi',v,f'={ds(p,2020,"3,25","5,31",","+dl)}/{ds(p,2019,"3,25","5,31",","+dl)}-1',.0051,'0.0%'))
for i,(n,e,f_,t,fm) in enumerate(checks, 5):
    put(wt,f'A{i}',n); put(wt,f'B{i}',e,Font(name=F,size=10,color='0000FF') if not isinstance(e,str) else f0,fm); 
    if isinstance(f_,ArrayFormula): f_.ref = f'C{i}'
    put(wt,f'C{i}',f_,fmt=fm); put(wt,f'D{i}',t,fmt='General'); put(wt,f'E{i}',f'=IF(ABS(C{i}-B{i})<=D{i},"Match","Differs")',fb,al=Alignment(horizontal='center'))
ce = 4+len(checks); wt.conditional_formatting.add(f'E5:E{ce}',CellIsRule(operator='equal',formula=['"Match"'],fill=PatternFill('solid',bgColor='CFE8D5'))); wt.conditional_formatting.add(f'E5:E{ce}',CellIsRule(operator='equal',formula=['"Differs"'],fill=PatternFill('solid',bgColor='F4C7C3')))
put(wt,f'A{ce+1}','Checks that match',fb,fill=fillp); put(wt,f'C{ce+1}',f'=COUNTIF(E5:E{ce},"Match")&" of "&ROWS(E5:E{ce})',fb,fill=fillp)
q = ce+4; put(wt,f'A{q}','Welch t-test on days: winter (Nov-Jan) against monsoon (Jul-Sep), 2015-16, live',fs); head(wt,q+1,1,['','Winter','Monsoon'])
A_ = RR('AQI')
for i,(n,fw,fm_,fmt) in enumerate([('Days',f'=SUMPRODUCT({wn})',f'=SUMPRODUCT({mn})','#,##0'),('Average AQI',f'=SUMPRODUCT({wn},{A_})/B{q+2}',f'=SUMPRODUCT({mn},{A_})/C{q+2}','0.0'),
    ('Variance',f'=(SUMPRODUCT({wn},{A_},{A_})-B{q+2}*B{q+3}^2)/(B{q+2}-1)',f'=(SUMPRODUCT({mn},{A_},{A_})-C{q+2}*C{q+3}^2)/(C{q+2}-1)','#,##0')], q+2): put(wt,f'A{i}',n,fb); put(wt,f'B{i}',fw,fmt=fmt); put(wt,f'C{i}',fm_,fmt=fmt)
b = q+2; put(wt,f'A{b+3}','t',fb); put(wt,f'B{b+3}',f'=(B{b+1}-C{b+1})/SQRT(B{b+2}/B{b}+C{b+2}/C{b})',fmt='0.00'); put(wt,f'A{b+4}','Degrees of freedom',fb); put(wt,f'B{b+4}',f'=(B{b+2}/B{b}+C{b+2}/C{b})^2/((B{b+2}/B{b})^2/(B{b}-1)+(C{b+2}/C{b})^2/(C{b}-1))',fmt='#,##0'); put(wt,f'A{b+5}','p (two-sided)',fb); put(wt,f'B{b+5}',f'=TDIST(B{b+3},B{b+4},2)',fmt='0.0E+00')
put(wt,f'A{b+6}','Paired t-test 2015 vs 2016, 7 cities: p',fb); A15 = [c for c in cities if c in ('Ahmedabad','Bengaluru','Chennai','Delhi','Hyderabad','Lucknow','Patna')]
for i, c in enumerate(A15): put(wt,f'D{b+i}',c); put(wt,f'E{b+i}',f'={P}B{cy+cities.index(c)}',fmt='0.0'); put(wt,f'F{b+i}',f'={P}C{cy+cities.index(c)}',fmt='0.0')
head(wt,b-1,4,['City','2015','2016']); put(wt,f'B{b+6}',f'=TTEST(E{b}:E{b+6},F{b}:F{b+6},2,1)',fmt='0.00')
q = b+10; put(wt,f'A{q}','All statistical tests (calculated in Python, fixed values)',fs); head(wt,q+1,1,['Question','Test','Group 1','Group 2','Statistic','p','n'])
for i, r in enumerate(T('L3_tests').itertuples(index=False), q+2):
    for j, v in enumerate(r): put(wt,f'{L(j+1)}{i}',(None if isinstance(v,float) and np.isnan(v) else ('< 1E-300' if j==5 and v==0 else v)),fmt=[None,None,'0.0','0.0','#,##0.00','0.0E+00' if isinstance(v,float) and v<.001 else '0.000','#,##0'][j],al=WR if j<2 else None)
put(wt,f'A{i+2}','Days that follow each other are similar, so p-values on days look stronger than they are. The paired tests on city averages are the safer ones.',fn)
for c, w_ in zip('ABCDEFG',[52,30,20,16,14,12,10]): wt.column_dimensions[c].width = w_
wt.freeze_panes = 'A5'
# ---- Advanced
wv = wb.create_sheet('Advanced'); title(wv,'Advanced analysis','Fixed values from the Python scripts (code folder). These methods are not practical as Excel formulas.')
r_ = 4
def tbl(df, t, note, fm='0.0'):
    global r_
    put(wv,f'A{r_}',t,fs); put(wv,f'A{r_+1}',note,fn); head(wv,r_+2,1,list(df.columns)); s = r_+3
    for i, r in enumerate(df.itertuples(index=False), s):
        for j, v in enumerate(r): put(wv,f'{L(j+1)}{i}',None if isinstance(v,float) and np.isnan(v) else v,fb if j==0 else f0,(fm[j] if isinstance(fm,list) else fm) if j else None)
    r_ = s+len(df)+2; return s
s_h = tbl(T('L4_delhi_hour')[['Hour','PM2.5','PM2.5_2015_20']].rename(columns={'PM2.5':'PM2.5, 2015-16','PM2.5_2015_20':'PM2.5, 2015-20'}),'Delhi PM2.5 by hour of day','Highest at midnight, lowest at 4 to 5 pm.')
dn = T('L4_diwali_night'); dn['Datetime'] = dn.Datetime.str[:16]; s_d = tbl(dn,'Diwali night, 30-31 Oct 2016, hourly PM2.5','From 172 at 6 pm to 759 at 3 am.')
sm = C[(C.City=='Delhi')]; s15 = sm[(sm.Date>='2015-10-15')&(sm.Date<='2015-11-30')].AQI.values; s16 = sm[(sm.Date>='2016-10-15')&(sm.Date<='2016-11-30')]; s_s = tbl(pd.DataFrame({'Day':s16.Date.dt.strftime('%d %b'),'2015':s15,'2016':s16.AQI.values}),'Delhi daily AQI, 15 Oct to 30 Nov','','0'); n_s = len(s15)
lk = T('L4_lockdown_city').dropna(subset=['PM2.5_change_pct']).sort_values('PM2.5_change_pct'); s_l = tbl(lk,'Lockdown, 25 Mar to 31 May, by city','Averages in µg/m³; change in %. AQI is the corrected version.'); n_l = len(lk)
D_ = R['lockdown_did']; tbl(pd.DataFrame([['PM2.5 change 2019 to 2020 before lockdown (1 Jan-24 Mar)',D_['pre_change']],['Change during the lockdown window',D_['lock_change']],['Extra fall linked to the lockdown window',D_['net']],['95% interval, low',D_['lo']],['95% interval, high',D_['hi']]],columns=['Measure','%']),'Lockdown effect after removing the change already under way','19 cities. 2020 was already cleaner before 25 March, so the plain comparison overstates the lockdown.')
tbl(T('L5_year_trend').rename(columns={'All_raw':'All cities','Delhi_raw':'Delhi','Cities':'Cities with AQI','All_JanJun':'All, Jan-Jun only','Delhi_JanJun':'Delhi, Jan-Jun only','Core7_final':'Same 7 cities'}),'Six-year trend, compared fairly','Last three columns use corrected AQI. 2020 has no second half, so compare January to June.')
tbl(T('L5_fixed_effects'),'AQI change from 2015 for the same city and month (%)','Regression of log AQI on year with a separate level for every city-month; errors clustered by city. Only 7 cities have 2015 data.','0.00')
tbl(T('L5_mann_kendall'),'Trend per city, 2015-2019 (seasonal Mann-Kendall)','Slope = AQI points per year.','0.0000')
tbl(T('L3_city_year_same_months'),'2015 vs 2016 using only months that both years have','Patna and Lucknow started in different months, which created most of their apparent change.')
tbl(T('L3_correlation').rename(columns={'Unnamed: 0':'Pollutant'}),'Correlation of each pollutant with AQI','','0.00')
tbl(T('L6_dominant_pollutant'),'Which pollutant sets the AQI (% of days)','Highest sub-index each day. In cities without PM10 sensors, PM2.5 wins by default.')
tbl(T('L7_clusters'),'City groups (k-means on pollution profile)','Weak grouping (silhouette 0.40), use as a rough guide only.','0.0')
tbl(T('L8_forecast'),'Next-day AQI forecast, tested on 2019','Trained on 2015-2018 only. Ahmedabad left out. Recall = share of Poor days caught; precision = share of alerts that were right.','0.00')
wv.column_dimensions['A'].width = 34
for j in range(2,14): wv.column_dimensions[L(j)].width = 15
# ---- Dashboard
wd = wb.create_sheet('Dashboard'); wd.sheet_view.showGridLines = False; wd.sheet_properties.tabColor = 'E8743B'
put(wd,'B1','India air quality dashboard',ft); put(wd,'B2','Pick from the lists in the yellow cells. The KPI cards and the first three charts recalculate. The other charts are fixed.',fn)
ctl = [('B','City','All',['All']+cities),('E','Year','All',['All']+list(range(2015,2021))),('H','Season','All',['All','Winter','Summer','Monsoon','Post-monsoon']),('K','AQI version','Corrected',['Corrected','As reported'])]
put(wd,'AA1','Lists and chart feeds',fb)
for n,(c,lab,v,opts) in enumerate(ctl):
    lc = ['AA','AB','AC','AD'][n]
    for i, o in enumerate(opts, 3): put(wd,f'{lc}{i}',o)
    put(wd,f'{c}4',lab,fb); x = put(wd,f'{c}5',v,Font(name=F,size=12,bold=True,color='0000FF'),fill=filly,al=Alignment(horizontal='center')); e = L(wd[f'{c}5'].column+1); wd.merge_cells(f'{c}5:{e}5')
    dv = DataValidation(type='list',formula1=f'${lc}$3:${lc}${2+len(opts)}',allow_blank=False); wd.add_data_validation(dv); dv.add(f'{c}5')
put(wd,'AF1','City criterion'); put(wd,'AF2','=IF($B$5="All","*",$B$5)'); put(wd,'AG1','Year low'); put(wd,'AG2','=IF($E$5="All",0,$E$5)'); put(wd,'AH1','Year high'); put(wd,'AH2','=IF($E$5="All",9999,$E$5)'); put(wd,'AI1','Season'); put(wd,'AI2','=IF($H$5="All","*",$H$5)'); put(wd,'AJ1','Version'); put(wd,'AJ2','=IF($K$5="Corrected",1,2)')
MV = f'CHOOSE($AJ$2,{RG("AQI_final")},{RG("AQI")})'; YS = f'{Y},">="&$AG$2,{Y},"<="&$AH$2,{RG("Season")},$AI$2'; ALL = f'{CT},$AF$2,{YS}'
# feeds: month
head(wd,30,27,['Month','Average AQI','Days','For ranking'])
for i in range(12): q=31+i; put(wd,f'AA{q}',MN[i]); put(wd,f'AC{q}',f'=COUNTIFS({ALL},{RG("Month")},{i+1},{MV},">0")'); put(wd,f'AB{q}',f'=IF(AC{q}=0,NA(),AVERAGEIFS({MV},{ALL},{RG("Month")},{i+1}))',fmt='0'); put(wd,f'AD{q}',f'=IF(AC{q}=0,-1,AB{q})',fmt='0')
# feeds: cities ranked
head(wd,30,31,['City','Days','Average AQI','Sort key','Rank','City, ranked','Average AQI, ranked'])
for i, c in enumerate(cities):
    q=31+i; put(wd,f'AE{q}',c); put(wd,f'AF{q}',f'=COUNTIFS({CT},AE{q},{YS},{MV},">0")'); put(wd,f'AG{q}',f'=IF(AF{q}=0,"",AVERAGEIFS({MV},{CT},AE{q},{YS}))',fmt='0.0'); put(wd,f'AH{q}',f'=IF(AF{q}=0,-ROW()/1000,AG{q}+ROW()/1000000)'); put(wd,f'AI{q}',i+1)
    put(wd,f'AJ{q}',f'=IF(AI{q}>COUNT($AG$31:$AG$56),"",INDEX($AE$31:$AE$56,MATCH(LARGE($AH$31:$AH$56,AI{q}),$AH$31:$AH$56,0)))'); put(wd,f'AK{q}',f'=IF(AJ{q}="",NA(),LARGE($AH$31:$AH$56,AI{q}))',fmt='0')
head(wd,30,39,['Bucket','Days'])
for i,(b_,lo,hi) in enumerate([('Good',0,50),('Satisfactory',50,100),('Moderate',100,200),('Poor',200,300),('Very Poor',300,400),('Severe',400,9999)]): q=31+i; put(wd,f'AM{q}',b_); put(wd,f'AN{q}',f'=COUNTIFS({ALL},{MV},">{lo}",{MV},"<={hi}")',fmt='#,##0')
head(wd,40,39,['Year','All cities','Delhi'])
for i, y in enumerate(range(2015,2021)): q=41+i; put(wd,f'AM{q}',str(y)); put(wd,f'AN{q}',f'=Pivots!{L(i+2)}{cy+26}',fmt='0'); put(wd,f'AO{q}',f'=Pivots!{L(i+2)}{cy+27}',fmt='0')
cnt = f'COUNTIFS({ALL},{MV},">0")'
kp = [('B','Average AQI',f'=IFERROR(AVERAGEIFS({MV},{ALL}),"no data")','0'),('D','Poor or worse days',f'=IFERROR(COUNTIFS({ALL},{MV},">200")/{cnt},"no data")','0%'),('F','Severe days',f'=IFERROR(COUNTIFS({ALL},{MV},">400")/{cnt},"no data")','0.0%'),('H','Days with an AQI',f'=IFERROR({cnt}/COUNTIFS({ALL}),"no data")','0%'),
 ('J','Worst month','=IFERROR(INDEX($AA$31:$AA$42,MATCH(MAX($AD$31:$AD$42),$AD$31:$AD$42,0)/(MAX($AD$31:$AD$42)>0)),"no data")',None),('L','Worst city*','=IF($AJ$31="","no data",$AJ$31)',None),('N','Cleanest city*','=IF($AJ$31="","no data",INDEX($AJ$31:$AJ$56,COUNT($AG$31:$AG$56)))',None)]
for c, lab, f_, fm in kp:
    e = L(wd[f'{c}7'].column+1); wd.merge_cells(f'{c}7:{e}7'); wd.merge_cells(f'{c}8:{e}8'); put(wd,f'{c}7',lab,Font(name=F,size=9,color=GREY),fill=fillp,al=Alignment(horizontal='center')); put(wd,f'{c}8',f_,Font(name=F,size=16 if c in 'BDFHJ' else 12,bold=True,color=NAVY),fm,fillp,Alignment(horizontal='center',vertical='center')); wd[f'{e}7'].fill = fillp; wd[f'{e}8'].fill = fillp
wd.row_dimensions[8].height = 34; put(wd,'B9','* Compares all cities for the chosen year, season and AQI version; not affected by the City cell.',fn)
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.chart.text import RichText
from openpyxl.drawing.text import Paragraph, ParagraphProperties, CharacterProperties, Font as DF
def tx(sz, b=False, col='404040'): cp = CharacterProperties(sz=sz*100,b=b,solidFill=col,latin=DF(typeface=F)); return RichText(p=[Paragraph(pPr=ParagraphProperties(defRPr=cp),endParaRPr=cp)])
def fin(ch, t, a, w=15.4, h=7.6, leg=None, yt=None):
    from openpyxl.chart.title import Title
    from openpyxl.chart.text import Text
    from openpyxl.drawing.text import RegularTextRun
    cp = CharacterProperties(sz=1100,b=True,solidFill=NAVY,latin=DF(typeface=F)); ch.title = Title(tx=Text(rich=RichText(p=[Paragraph(pPr=ParagraphProperties(defRPr=cp),r=[RegularTextRun(rPr=cp,t=t)])])),overlay=False)
    ch.width, ch.height = w, h; ch.roundedCorners = False; ch.x_axis.delete = False; ch.y_axis.delete = False; ch.x_axis.txPr = tx(9); ch.y_axis.txPr = tx(9); ch.y_axis.majorGridlines.spPr = GraphicalProperties(ln=__import__('openpyxl').drawing.line.LineProperties(solidFill='E3E6EA')); ch.y_axis.number_format = '0'
    if leg: ch.legend.position = leg; ch.legend.overlay = False; ch.legend.txPr = tx(9)
    else: ch.legend = None
    wd.add_chart(ch, a)
def ser(ch, w_, col, r1, r2, cat, color, name, line=False, dash=None):
    s = Series(Reference(w_,min_col=col,min_row=r1,max_row=r2),title=name)
    if line: s.graphicalProperties.line.solidFill = color; s.graphicalProperties.line.width = 26000; s.smooth = False; s.marker.symbol = 'none'; s.graphicalProperties.line.dashStyle = dash
    else: s.graphicalProperties.solidFill = color; s.invertIfNegative = False
    ch.series.append(s); ch.set_categories(Reference(w_,min_col=cat,min_row=r1,max_row=r2))
c = LineChart(); ser(c,wd,28,31,42,27,BLUE,'Average AQI',True); c.y_axis.scaling.min = 0; fin(c,'Average AQI by month (filtered)','B11')
c = BarChart(); ser(c,wd,40,31,36,39,BLUE,'Days'); c.gapWidth = 50; fin(c,'Days in each AQI band (filtered)','I11')
c = BarChart(); c.type = 'bar'; ser(c,wd,37,31,56,36,BLUE,'Average AQI'); c.gapWidth = 35; c.x_axis.scaling.orientation = 'maxMin'; c.x_axis.tickLblSkip = 1; c.y_axis.scaling.min = 0; fin(c,'City ranking, average AQI (year and season filters)','B27',15.4,14.4)
c = LineChart(); ser(c,wd,40,41,46,39,BLUE,'All cities',True); ser(c,wd,41,41,46,39,'E8743B','Delhi',True,'dash'); c.y_axis.scaling.min = 0; fin(c,'Average AQI by year, as reported (2020 = Jan to Jun)','I27',15.4,7.1,'b')
c = LineChart(); ser(c,wv,3,s_s,s_s+n_s-1,1,'E8743B','2016',True); ser(c,wv,2,s_s,s_s+n_s-1,1,'7A828C','2015',True,'dash'); c.x_axis.tickLblSkip = 7; c.y_axis.scaling.min = 0; fin(c,'Delhi smog: daily AQI, 15 Oct to 30 Nov','I41',15.4,7.1,'b')
c = BarChart(); ser(c,wv,2,s_l,s_l+n_l-1,1,'B8BEC6','2019'); ser(c,wv,3,s_l,s_l+n_l-1,1,BLUE,'2020'); c.gapWidth = 60; c.x_axis.tickLblSkip = 1; fin(c,'Lockdown: PM2.5 (µg/m³), 25 Mar to 31 May','B56',15.4,8.6,'b')
c = LineChart(); ser(c,wv,2,s_h,s_h+23,1,BLUE,'PM2.5',True); c.y_axis.scaling.min = 0; c.x_axis.tickLblSkip = 3; fin(c,'Delhi PM2.5 (µg/m³) by hour of day, 2015-16','I56',15.4,8.6)
put(wd,'B74','City x month heat map: average corrected AQI, 2015-2020 (not filtered)',fs); head(wd,75,2,['City','']+MN); wd.row_dimensions[75].height = 15
for i in range(26):
    q = 76+i; put(wd,f'B{q}',f'=Pivots!A{hm+i}',fb)
    for j in range(12): put(wd,f'{L(4+j)}{q}',f'=Pivots!{L(2+j)}{hm+i}',fmt='0',al=Alignment(horizontal='center'))
wd.conditional_formatting.add('D76:O101',heat); wd.column_dimensions['A'].width = 2
for j in range(2,16): wd.column_dimensions[L(j)].width = 11.5
for j in range(27,42): wd.column_dimensions[L(j)].width = 14
for j in range(1,111):
    if j not in (1,8): wd.row_dimensions[j].height = 15
wd.page_setup.orientation = 'portrait'; wd.page_setup.paperSize = 8; wd.page_setup.fitToWidth = 1; wd.page_setup.fitToHeight = 1; wd.sheet_properties.pageSetUpPr = __import__('openpyxl').worksheet.properties.PageSetupProperties(fitToPage=True); wd.page_margins.left = wd.page_margins.right = wd.page_margins.top = wd.page_margins.bottom = 0.3; wd.print_area = 'A1:O73'
# ---- Insights
wi = wb.create_sheet('Insights'); title(wi,'Insights and recommendations','The Evidence column is linked to the workbook where a live number exists.'); head(wi,4,1,['#','Finding','Evidence','What the number is']); X = 'Pivots!'
fnd = [('Delhi has the worst air, followed by Patna, Gurugram and Lucknow. The same four lead in 2015-16 and in 2015-2020.',f'={X}G{pa["Delhi"]}','0','Delhi average AQI, 2015-16, capped at 500'),
("Ahmedabad's top ranking is a data fault. Its CO column is a copy of its NO column. Without CO its AQI is about average.",f'={X}G{pa["Ahmedabad"]}','0','Ahmedabad corrected AQI, 2015-16 (reported: 311)'),
('Delhi breathes Poor-or-worse air on four days out of five.',f'={X}H{pa["Delhi"]}','0%','Share of Delhi days, 2015-16'),
('Winter is the problem season. January is the worst month in 2015-16 and November in 2015-2020.',f'={X}B{se}/{X}B{se+2}','0.0"x"','Winter AQI divided by monsoon AQI, 2015-16'),
('Dust and fine particles drive the AQI. PM2.5 or PM10 sets it on most days.',(R['dominant_all']['PM2.5']+R['dominant_all']['PM10'])/100,'0%','Share of days where PM2.5 or PM10 has the highest sub-index'),
('In November 2016 Delhi PM2.5 was almost double the same ten days of 2015.',f'=Tests!C{5+[c[0] for c in checks].index("Delhi PM2.5, 1-10 Nov 2016")}/Tests!C{5+[c[0] for c in checks].index("Delhi PM2.5, 1-10 Nov 2015")}-1','+0%','Change in average PM2.5, 1-10 November'),
('Air did not clearly change from 2015 to 2016. The large moves for Patna and Lucknow come mostly from comparing different months.',f'=Tests!B{b+6}','0.00','p-value, paired test on 7 cities (above 0.05 = no clear change)'),
('From 2015 to 2019 AQI fell for the same city and month.',T('L5_fixed_effects').set_index('Year').loc[2019,'Change_vs_2015_pct']/100,'0%','Change 2015 to 2019; 95% interval -36% to -13%'),
('In the lockdown window PM2.5 was 37% lower than in 2019 in the same 19 cities, but 2020 was already 19% lower before it began. The extra fall is about 23%.',D_['net']/100,'0%','Extra fall in PM2.5; 95% interval -33% to -11%'),
('Tomorrow\'s AQI can be predicted well enough for alerts. On unseen 2019 data the model caught most Poor days in Delhi.',float(T('L8_forecast').query("Scope=='Delhi 2019' and Model=='Gradient boosting'").Poor_day_recall.iloc[0]),'0%','Share of Delhi Poor-or-worse days predicted one day ahead')]
for i,(a,v,fm,n) in enumerate(fnd, 5): put(wi,f'A{i}',i-4,fb,al=WR); put(wi,f'B{i}',a,al=WR); put(wi,f'C{i}',v,Font(name=F,size=12,bold=True,color=BLUE),fm,al=Alignment(horizontal='center',vertical='top')); put(wi,f'D{i}',n,al=WR); wi.row_dimensions[i].height = 32
q = 5+len(fnd)+1; put(wi,f'A{q}','Recommendations',fs); head(wi,q+1,1,['#','Recommendation','From finding','Why'])
rec = [('Start winter action plans in Delhi, Patna, Gurugram and Lucknow in October.','1, 3, 4','They have the worst air, and levels jump in October before the November-January peak.'),('Give Delhi a late-October emergency plan, triggered by the forecast.','6, 10','The 2016 episode built up in the days around Diwali.'),('Put dust and fine-particle control first: construction sites, road dust, burning.','5','PM2.5 and PM10 set the AQI on most days.'),
('Fix the Ahmedabad CO feed and republish its AQI. Do not rank the city until then.','2','The reported AQI is wrong for almost the whole period.'),('Set a 90% completeness target per station and add PM10 and NH3 sensors where missing.','2, 7','PM10 is missing on 73% of 2015-16 days, and uneven months distort yearly comparisons.'),('Compare years using the same cities and the same months.','7, 8','Otherwise new cities and missing winters look like progress.')]
for i,(a,v,n) in enumerate(rec, q+2): put(wi,f'A{i}',i-q-1,fb,al=WR); put(wi,f'B{i}',a,al=WR); put(wi,f'C{i}',v,al=Alignment(horizontal='center',vertical='top')); put(wi,f'D{i}',n,al=WR); wi.row_dimensions[i].height = 32
for c_, w_ in zip('ABCD',[5,80,16,62]): wi.column_dimensions[c_].width = w_
for w_ in (wa,wt,wi): w_.page_setup.orientation='landscape'; w_.page_setup.fitToWidth=1; w_.page_setup.fitToHeight=0; w_.sheet_properties.pageSetUpPr = __import__('openpyxl').worksheet.properties.PageSetupProperties(fitToPage=True)
wb.active = wb.sheetnames.index('Dashboard')
for w_ in wb: w_.sheet_view.tabSelected = (w_.title=='Dashboard')
wb.save(OUTF); print('saved', len(checks))
