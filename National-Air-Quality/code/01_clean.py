"""STEP 1 - DATA CLEANING. Usage: python 01_clean.py <data_folder> <output_folder>
Reads the raw CPCB files, applies rules C1-C9 and writes cleaned CSVs plus a cleaning log.
Raw files are never modified."""
import sys, numpy as np, pandas as pd
from pathlib import Path
DATA, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
POLL = ['PM2.5','PM10','NO','NO2','NOx','NH3','CO','SO2','O3','Benzene','Toluene','Xylene']
BUCKETS = ['Good','Satisfactory','Moderate','Poor','Very Poor','Severe']
RUN = 5   # same value this many days in a row = sensor not really measuring
# CPCB sub-index breakpoints: concentration at AQI 0,50,100,200,300,400,500 (last value sets the slope above 400)
BP = {'PM2.5':[0,30,60,90,120,250,380],'PM10':[0,50,100,250,350,430,510],'NO2':[0,40,80,180,280,400,520],
      'NH3':[0,200,400,800,1200,1800,2700],'SO2':[0,40,80,380,800,1600,2400],'CO':[0,1,2,10,17,34,51],
      'O3':[0,50,100,168,208,748,1287]}
IDX = [0,50,100,200,300,400,500]
log = []
def note(file, rule, what, n, action): log.append(dict(File=file, Rule=rule, Check=what, Cells_or_rows=int(n), Action=action))

def sub_index(x, p):
    b = np.array(BP[p], float); y = np.interp(x, b, IDX)
    over = x > b[-2]
    y = np.where(over, 400 + (x - b[-2]) * 100 / (b[-1] - b[-2]), y)
    return np.where(np.isnan(x), np.nan, y)

def recompute(df, skip=()):
    s = pd.DataFrame({p: sub_index(df[p].to_numpy(float), p) for p in BP if p not in skip}, index=df.index)
    ok = (s.notna().sum(axis=1) >= 3) & s[['PM2.5','PM10']].notna().any(axis=1)
    return s.max(axis=1).where(ok).round(), s

def clean(name, key, city_of):
    raw = pd.read_csv(DATA/f'{name}.csv')
    d = raw.copy()
    d['Date'] = pd.to_datetime(d['Date'], format='%Y-%m-%d', errors='coerce')
    note(name,'C1','Dates that do not parse', d.Date.isna().sum(), 'Converted text to real dates')
    for p in POLL+['AQI']: d[p] = pd.to_numeric(d[p], errors='coerce')
    dup = d.duplicated([key,'Date']); note(name,'C2',f'Duplicate {key}+Date', dup.sum(), 'None to remove'); d = d[~dup]
    d = d.sort_values([key,'Date']).reset_index(drop=True)
    note(name,'C3','Negative values', (d[POLL+['AQI']] < 0).sum().sum(), 'None to remove')
    band = pd.cut(d.AQI, [-1,50,100,200,300,400,1e9], labels=BUCKETS).astype(object)
    note(name,'C3','AQI does not match its bucket', ((band != d.AQI_Bucket) & d.AQI.notna()).sum(), 'None to fix')
    # C4 Ahmedabad CO is a copy of the NO column
    city = city_of(d); m = (city == 'Ahmedabad') & d.CO.notna() & (d.CO == d.NO)
    nco = ((city=='Ahmedabad') & d.CO.notna()).sum()
    note(name,'C4',f'Ahmedabad CO identical to NO (of {nco} CO readings)', m.sum(), 'All Ahmedabad CO blanked')
    d.loc[city == 'Ahmedabad', 'CO'] = np.nan
    # C5/C6 flat-lined sensors
    for p in POLL:
        s = d[p]; r = ((s != s.shift()) | (d[key] != d[key].shift())).cumsum()
        L = s.groupby(r).transform('size').where(s.notna(), 0)
        z, k = (L >= RUN) & (s == 0), (L >= RUN) & (s != 0)
        if z.sum(): note(name,'C5',f'{p}: exact 0 for {RUN}+ days', z.sum(), 'Blanked (sensor offline, not clean air)')
        if k.sum(): note(name,'C6',f'{p}: same non-zero value {RUN}+ days', k.sum(), 'Blanked (stuck sensor)')
        d.loc[z | k, p] = np.nan
    # C7 physical check: PM2.5 is part of PM10
    d['PM_flag'] = d['PM2.5'] > d['PM10']
    note(name,'C7','PM2.5 larger than PM10', d.PM_flag.sum(), 'Flagged in PM_flag, values kept')
    # C8 AQI
    note(name,'C8','AQI above 500', (d.AQI > 500).sum(), 'Original kept in AQI; capped copy in AQI_clean')
    note(name,'C9','AQI blank', d.AQI.isna().sum(), 'Left blank, never filled')
    d['AQI_clean'] = d.AQI.clip(upper=500)
    est, _ = recompute(d, skip=('CO',))
    d['AQI_final'] = np.where(city == 'Ahmedabad', est.clip(upper=500), d.AQI_clean)
    d['Ahmedabad_CO_issue'] = (city == 'Ahmedabad')
    d['Year'], d['Month'], d['MonthName'] = d.Date.dt.year, d.Date.dt.month, d.Date.dt.strftime('%b')
    d['Season'] = d.Month.map({12:'Winter',1:'Winter',2:'Winter',3:'Summer',4:'Summer',5:'Summer',6:'Monsoon',7:'Monsoon',8:'Monsoon',9:'Monsoon',10:'Post-monsoon',11:'Post-monsoon'})
    d['Is_Poor'] = np.where(d.AQI.isna(), np.nan, d.AQI_Bucket.isin(['Poor','Very Poor','Severe']).astype(float))
    return raw, d

if __name__ == '__main__':
    st = pd.read_csv(DATA/'stations.csv')
    note('stations','C2','Duplicate StationId', st.StationId.duplicated().sum(), 'None to remove')
    note('stations','C9','Status blank', st.Status.isna().sum(), "Written as 'Unknown'")
    note('stations','C1','City misspelled (Bhiwandi for Bhiwadi RJ003, Muzzaffarnagar UP021)', st.City.isin(['Bhiwandi','Muzzaffarnagar']).sum(), 'Spelling corrected')
    st['Status'] = st.Status.fillna('Unknown'); st['City'] = st.City.replace({'Bhiwandi':'Bhiwadi','Muzzaffarnagar':'Muzaffarnagar'})
    _, c = clean('city_day','City', lambda d: d.City)
    cmap = st.set_index('StationId').City
    _, s = clean('station_day','StationId', lambda d: d.StationId.map(cmap))
    s = s.merge(st[['StationId','StationName','City','State']], on='StationId', how='left')
    c.to_csv(OUT/'city_day_clean.csv', index=False); s.to_csv(OUT/'station_day_clean.csv', index=False)
    st.to_csv(OUT/'stations_clean.csv', index=False); pd.DataFrame(log).to_csv(OUT/'cleaning_log.csv', index=False)
    print(pd.DataFrame(log).to_string()); print(c.shape, s.shape)
