"""STEP 2 - ANALYSIS, basic to advanced. Usage: python 02_analyse.py <data_folder> <clean_folder> <tables_folder>
Part A = 2015-2016, 10 cities. Part B = 2015 to 1 Jul 2020, 26 cities."""
import sys, json, warnings, importlib.util, numpy as np, pandas as pd
from pathlib import Path
from scipy import stats
import statsmodels.formula.api as smf
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score, r2_score
warnings.filterwarnings('ignore')
DATA, CLEAN, OUT = map(Path, sys.argv[1:4]); OUT.mkdir(exist_ok=True, parents=True)
spec = importlib.util.spec_from_file_location('clean01', Path(__file__).with_name('01_clean.py')); c1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c1)
POLL, BUCKETS = c1.POLL, c1.BUCKETS
C = pd.read_csv(CLEAN/'city_day_clean.csv', parse_dates=['Date']); S = pd.read_csv(CLEAN/'station_day_clean.csv', parse_dates=['Date'])
RAW = pd.read_csv(DATA/'city_day.csv', parse_dates=['Date']).sort_values(['City','Date']).reset_index(drop=True)
RAW['Year'] = RAW.Date.dt.year
A, RA = C[C.Year <= 2016], RAW[RAW.Year <= 2016]
R = {}
def save(df, name, **k): df.to_csv(OUT/f'{name}.csv', **k); return df

# ---------- LEVEL 1 basic: describe, coverage ----------
save(pd.concat([RA[POLL+['AQI']].describe().T.assign(median=RA[POLL+['AQI']].median(), skew=RA[POLL+['AQI']].skew())]).round(2), 'L1_describe_2015_16')
save((RA.set_index('City')[POLL+['AQI']].notna().groupby(level=0).mean()*100).round(1), 'L1_coverage_by_city_2015_16')
save(A.AQI_Bucket.value_counts().reindex(BUCKETS).rename('Days'), 'L1_bucket_days_2015_16')
# ---------- LEVEL 2 comparisons ----------
def city_table(d):
    g = d.groupby('City'); t = pd.DataFrame({'AQI_days':g.AQI.count(),'Coverage_pct':g.AQI.apply(lambda s:s.notna().mean()*100),'Mean_AQI':g.AQI.mean(),
        'Mean_AQI_clean':g.AQI_clean.mean(),'Mean_AQI_final':g.AQI_final.mean(),'Median_AQI':g.AQI.median(),'Poor_or_worse_pct':g.Is_Poor.mean()*100,
        'Severe_days':g.AQI.apply(lambda s:(s>400).sum()),'Mean_PM25':g['PM2.5'].mean(),
        'PM25_over_60_pct':g['PM2.5'].apply(lambda s:(s.dropna()>60).mean()*100)})
    return t.sort_values('Mean_AQI_final', ascending=False)
save(city_table(A).round(1),'L2_city_2015_16'); save(city_table(C).round(1),'L2_city_2015_20')
save(A.pivot_table(index='City',columns='Year',values='AQI').round(1).assign(change_pct=lambda t:((t[2016]/t[2015]-1)*100).round(1)),'L2_city_year_2015_16')
save(C.pivot_table(index='City',columns='Year',values='AQI_final').round(1),'L2_city_year_2015_20')
save(A.pivot_table(index='City',columns='Month',values='AQI').round(0),'L2_city_month_2015_16'); save(C.pivot_table(index='City',columns='Month',values='AQI_final').round(0),'L2_city_month_2015_20')
save(pd.DataFrame({'A_2015_16':A.groupby('Month').AQI.mean(),'B_2015_20':C.groupby('Month').AQI.mean(),'B_final':C.groupby('Month').AQI_final.mean()}).round(1),'L2_month')
save(pd.DataFrame({'A_2015_16':A.groupby('Season').AQI.mean(),'B_2015_20':C.groupby('Season').AQI.mean()}).round(1),'L2_season')
SA = S[S.Year <= 2016]
save(SA.groupby('State').AQI.agg(['mean','count']).sort_values('mean',ascending=False).round(1),'L2_state_2015_16')
save(SA.groupby(['StationId','StationName','City']).AQI.agg(['mean','count']).dropna().sort_values('mean',ascending=False).round(1),'L2_station_2015_16')
# ---------- LEVEL 3 relationships and tests ----------
def cor(d, m): return d[POLL].apply(lambda s: s.corr(d.AQI, method=m))
RB = RAW
corr = pd.DataFrame({'Pearson_raw_2015_16':cor(RA,'pearson'),'Pearson_raw_no_Ahmedabad':cor(RA[RA.City!='Ahmedabad'],'pearson'),
    'Spearman_clean_no_Ahmedabad':cor(A[A.City!='Ahmedabad'],'spearman'),'Pearson_clean_2015_20_no_Ahmedabad':cor(C[C.City!='Ahmedabad'],'pearson'),
    'n_pairs_2015_16':RA[POLL].apply(lambda s:(s.notna()&RA.AQI.notna()).sum())}).round(3); save(corr,'L3_correlation')
save(RA[POLL+['AQI']].corr().round(2),'L3_corr_matrix_2015_16')
T = []
w, m = RA[RA.Date.dt.month.isin([11,12,1])].AQI.dropna(), RA[RA.Date.dt.month.isin([7,8,9])].AQI.dropna()
t = stats.ttest_ind(w, m, equal_var=False); T.append(['Winter (Nov-Jan) vs monsoon (Jul-Sep), 2015-16','Welch t-test on days',w.mean(),m.mean(),t.statistic,t.pvalue,len(w)+len(m)])
T.append(['same','Mann-Whitney U on days',w.median(),m.median(),*stats.mannwhitneyu(w,m),len(w)+len(m)])
cs = pd.DataFrame({'w':RA[RA.Date.dt.month.isin([11,12,1])].groupby('City').AQI.mean(),'m':RA[RA.Date.dt.month.isin([7,8,9])].groupby('City').AQI.mean()}).dropna()
t = stats.ttest_rel(cs.w, cs.m); T.append(['same, one pair per city (days are not independent)','Paired t-test on city means',cs.w.mean(),cs.m.mean(),t.statistic,t.pvalue,len(cs)])
y = RA.pivot_table(index='City',columns='Year',values='AQI').dropna(); t = stats.ttest_rel(y[2016],y[2015]); T.append(['2015 vs 2016, same city','Paired t-test on city means',y[2015].mean(),y[2016].mean(),t.statistic,t.pvalue,len(y)])
yf = A.pivot_table(index='City',columns='Year',values='AQI_final').dropna(); t = stats.ttest_rel(yf[2016],yf[2015]); T.append(['2015 vs 2016, corrected AQI','Paired t-test on city means',yf[2015].mean(),yf[2016].mean(),t.statistic,t.pvalue,len(yf)])
ym = RA.assign(Mo=RA.Date.dt.month).pivot_table(index=['City','Mo'],columns='Year',values='AQI').dropna(); ymc = ym.groupby('City').mean(); t = stats.ttest_rel(ymc[2016],ymc[2015]); T.append(['2015 vs 2016, only months both years have','Paired t-test on city means',ymc[2015].mean(),ymc[2016].mean(),t.statistic,t.pvalue,len(ymc)])
save(ymc.assign(change_pct=(ymc[2016]/ymc[2015]-1)*100).round(1),'L3_city_year_same_months')
for p in ['PM2.5','PM10']:
    d = RA[[p,'AQI']].dropna(); r, pv = stats.pearsonr(d[p], d.AQI); T.append([f'{p} vs AQI, 2015-16','Pearson r (stat = r)',np.nan,np.nan,r,pv,len(d)])
gr = [g.AQI.dropna() for _, g in A[A.City!='Ahmedabad'].groupby('City') if g.AQI.notna().any()]; h = stats.kruskal(*gr); T.append(['AQI differs between the 8 rankable cities','Kruskal-Wallis',np.nan,np.nan,h.statistic,h.pvalue,sum(map(len,gr))])
# ---------- LEVEL 4 events ----------
D = RAW[RAW.City=='Delhi'].set_index('Date'); ev = []
for p in ['PM2.5','PM10','AQI']:
    a, b = D.loc['2015-11-01':'2015-11-10', p].mean(), D.loc['2016-11-01':'2016-11-10', p].mean(); ev.append([p,a,b,(b/a-1)*100])
save(pd.DataFrame(ev,columns=['Measure','1-10 Nov 2015','1-10 Nov 2016','Change_pct']).round(1),'L4_delhi_smog',index=False)
R['delhi_severe'] = {str(y):int((D[D.Year==y].AQI>400).sum()) for y in range(2015,2021)}
R['delhi_max'] = [str(D.loc[:'2016'].AQI.idxmax().date()), float(D.loc[:'2016'].AQI.max())]
H = pd.read_csv(DATA/'city_hour.csv', parse_dates=['Datetime'], usecols=['City','Datetime','PM2.5','PM10','NO2','O3']); H['Hour'] = H.Datetime.dt.hour
dh = H[(H.City=='Delhi')&(H.Datetime<'2017')]
save(dh.groupby('Hour')['PM2.5'].mean().round(1).to_frame().join(H[H.City=='Delhi'].groupby('Hour')[['PM2.5','NO2','O3']].mean().round(1).add_suffix('_2015_20')),'L4_delhi_hour')
save(dh[(dh.Datetime>='2016-10-30 18:00')&(dh.Datetime<='2016-10-31 06:00')][['Datetime','PM2.5']],'L4_diwali_night',index=False)
i = dh['PM2.5'].idxmax(); R['delhi_hour_peak'] = [str(dh.Datetime[i]), float(dh['PM2.5'][i])]
# lockdown
def win(y, a, b, d=C): return d[(d.Date>=f'{y}-{a}')&(d.Date<=f'{y}-{b}')]
allr = []
for p in ['PM2.5','PM10','NO2','SO2','O3','AQI']:
    a, b = win(2019,'03-25','05-31',RAW)[p].mean(), win(2020,'03-25','05-31',RAW)[p].mean(); allr.append([p,a,b,(b/a-1)*100])
save(pd.DataFrame(allr,columns=['Measure','2019','2020','Change_pct']).round(1),'L4_lockdown_all',index=False)
L = None
for p in ['PM2.5','NO2','AQI']:
    src = RAW if p!='AQI' else RAW.assign(AQI=C.AQI_final.values)
    t_ = pd.DataFrame({f'{p}_2019':win(2019,'03-25','05-31',src).groupby('City')[p].mean(),f'{p}_2020':win(2020,'03-25','05-31',src).groupby('City')[p].mean()})
    t_[f'{p}_change_pct'] = (t_.iloc[:,1]/t_.iloc[:,0]-1)*100; L = t_ if L is None else L.join(t_, how='outer')
save(L.round(1),'L4_lockdown_city')
q = L[['PM2.5_2019','PM2.5_2020']].dropna(); t = stats.ttest_rel(q.iloc[:,1],q.iloc[:,0]); T.append(['Lockdown PM2.5, 25 Mar-31 May, 2020 vs 2019','Paired t-test on city means',q.iloc[:,0].mean(),q.iloc[:,1].mean(),t.statistic,t.pvalue,len(q)])
wx = stats.wilcoxon(q.iloc[:,1],q.iloc[:,0]); T.append(['same','Wilcoxon signed-rank',q.iloc[:,0].median(),q.iloc[:,1].median(),wx.statistic,wx.pvalue,len(q)])
# difference-in-differences on log PM2.5: had 2020 already been cleaner before 25 March?
pre = pd.DataFrame({'a':win(2019,'01-01','03-24',RAW).groupby('City')['PM2.5'].mean(),'b':win(2020,'01-01','03-24',RAW).groupby('City')['PM2.5'].mean()}).dropna()
dd = pre.join(q).dropna(); gpre, gpost = np.log(dd.b/dd.a), np.log(dd['PM2.5_2020']/dd['PM2.5_2019']); did = gpost-gpre
ci = stats.t.interval(.95,len(did)-1,did.mean(),stats.sem(did)); f = lambda v:(np.exp(v)-1)*100
R['lockdown_did'] = dict(n=len(did),pre_change=f(gpre.mean()),lock_change=f(gpost.mean()),net=f(did.mean()),lo=f(ci[0]),hi=f(ci[1]),p=float(stats.ttest_1samp(did,0).pvalue))
# ---------- LEVEL 5 trend, like for like ----------
yr = pd.DataFrame({'All_raw':RAW.groupby('Year').AQI.mean(),'Delhi_raw':RAW[RAW.City=='Delhi'].groupby('Year').AQI.mean(),'Cities':RAW[RAW.AQI.notna()].groupby('Year').City.nunique()})
h1 = C[C.Month<=6]; yr['All_JanJun'] = h1.groupby('Year').AQI_final.mean(); yr['Delhi_JanJun'] = h1[h1.City=='Delhi'].groupby('Year').AQI_final.mean()
core = ['Ahmedabad','Bengaluru','Chennai','Delhi','Hyderabad','Lucknow','Patna']
yr['Core7_final'] = C[C.City.isin(core)].groupby(['Year','City']).AQI_final.mean().groupby('Year').mean()
d = C.dropna(subset=['AQI_final']).copy(); d = d.groupby(['City','Year','Month']).AQI_final.mean().reset_index(); d['lg'] = np.log(d.AQI_final)
d['cm'] = d.City+'_'+d.Month.astype(str); d['yr'] = 'Y'+d.Year.astype(str)
mod = smf.ols('lg ~ yr + cm', d).fit(cov_type='cluster', cov_kwds={'groups':d.City.astype('category').cat.codes})
fe = []
for k in range(2016,2021):
    n = f'yr[T.Y{k}]'; c = mod.params[n]; se = mod.bse[n]; fe.append([k,f(c),f(c-1.96*se),f(c+1.96*se),mod.pvalues[n]])
save(pd.DataFrame(fe,columns=['Year','Change_vs_2015_pct','lo95','hi95','p']).round(3),'L5_fixed_effects',index=False)
save(yr.round(1),'L5_year_trend')
# Seasonal Mann-Kendall with Sen slope on monthly means (complete years 2015-2019)
def smk(s):
    s = s.dropna(); sl, S_, V = [], 0, 0
    for mth, g in s.groupby(s.index.month):
        v, yv = g.values, g.index.year.values; n = len(v)
        for i in range(n):
            for j in range(i+1,n): S_ += np.sign(v[j]-v[i]); sl.append((v[j]-v[i])/(yv[j]-yv[i]))
        V += n*(n-1)*(2*n+5)/18
    z = (S_-np.sign(S_))/np.sqrt(V) if V else np.nan; return np.median(sl), 2*stats.norm.sf(abs(z)), len(s)
mk = []
for city in core:
    s = C[(C.City==city)&(C.Year<=2019)].set_index('Date').AQI_final.resample('MS').agg(['mean','count']); s = s['mean'].where(s['count']>=10)
    a, p, n = smk(s); mk.append([city,a,p,n])
save(pd.DataFrame(mk,columns=['City','Sen_slope_AQI_per_year','p','Months']).round(4),'L5_mann_kendall',index=False)
# ---------- LEVEL 6 what drives AQI: dominant pollutant from sub-indices ----------
_, sub = c1.recompute(C); sub['City'] = C.City; ok = C.AQI.notna() & sub[list(c1.BP)].notna().any(axis=1)
dom = sub.loc[ok, list(c1.BP)].idxmax(axis=1)
save((pd.crosstab(C.City[ok], dom, normalize='index')*100).round(1),'L6_dominant_pollutant')
both = ok & C['PM2.5'].notna() & C['PM10'].notna(); R['dominant_all'] = (dom.value_counts(normalize=True)*100).round(1).to_dict(); R['dominant_bothPM'] = (dom[both].value_counts(normalize=True)*100).round(1).to_dict()
full, _ = c1.recompute(RAW); est, _ = c1.recompute(C); k = C.AQI.notna()&est.notna()&(C.City!='Ahmedabad')
R['recalc_check'] = dict(n=int(k.sum()),r=float(np.corrcoef(C.AQI[k],est[k])[0,1]),mae=float((est-C.AQI)[k].abs().mean()),bias=float((est-C.AQI)[k].mean()))
# ---------- LEVEL 7 city profiles: k-means ----------
F = C.groupby('City').agg(PM25=('PM2.5','mean'),NO2=('NO2','mean'),SO2=('SO2','mean'),O3=('O3','mean'),AQI=('AQI_final','mean'))
nw = C[C.Month.isin([11,12,1])].groupby('City').AQI_final.mean()/C[C.Month.isin([7,8,9])].groupby('City').AQI_final.mean(); F['Winter_ratio'] = nw
F = F.dropna(); X = StandardScaler().fit_transform(F); sil = {k:silhouette_score(X,KMeans(k,n_init=50,random_state=0).fit_predict(X)) for k in range(2,7)}
bk = max(sil,key=sil.get); F['Cluster'] = KMeans(bk,n_init=50,random_state=0).fit_predict(X); R['silhouette'] = {str(a):round(float(b),3) for a,b in sil.items()}
save(F.sort_values(['Cluster','AQI']).round(2),'L7_clusters')
# ---------- LEVEL 8 next-day forecast, tested on unseen later dates ----------
Z = C[C.City!='Ahmedabad'].sort_values(['City','Date']).copy(); g = Z.groupby('City')
for l in [0,1,2,6]: Z[f'aqi_l{l}'] = g.AQI_clean.shift(l)
for p in ['PM2.5','PM10','NO2','O3','CO']: Z[p+'_l0'] = Z[p]
Z['roll7'] = g.AQI_clean.transform(lambda s:s.rolling(7,min_periods=3).mean()); Z['y'] = g.AQI_clean.shift(-1)
doy = (Z.Date+pd.Timedelta(days=1)).dt.dayofyear; Z['sin'], Z['cos'] = np.sin(2*np.pi*doy/365.25), np.cos(2*np.pi*doy/365.25); Z['city_id'] = Z.City.astype('category').cat.codes
FE = ['aqi_l0','aqi_l1','aqi_l2','aqi_l6','roll7','PM2.5_l0','PM10_l0','NO2_l0','O3_l0','CO_l0','sin','cos','city_id']
Z = Z[Z.y.notna()&Z.aqi_l0.notna()]; tr, te = Z[Z.Date<'2018-12-31'], Z[(Z.Date>='2018-12-31')&(Z.Date<'2019-12-31')]
gb = HistGradientBoostingRegressor(loss='absolute_error',max_iter=300,learning_rate=.05,max_leaf_nodes=15,min_samples_leaf=40,random_state=0,categorical_features=[len(FE)-1]).fit(tr[FE],tr.y)
P_ = {'Same as today (baseline)':te.aqi_l0.values,'7-day average (baseline)':te.roll7.fillna(te.aqi_l0).values,'Gradient boosting':gb.predict(te[FE])}
fc = []
for scope, mk_ in [('All cities 2019',np.ones(len(te),bool)),('Delhi 2019',(te.City=='Delhi').values)]:
    for n, pr in P_.items():
        yt, pp = te.y.values[mk_], pr[mk_]; al, tru = pp>200, yt>200
        fc.append([scope,n,len(yt),np.abs(yt-pp).mean(),np.sqrt(((yt-pp)**2).mean()),r2_score(yt,pp),(al&tru).sum()/tru.sum(),(al&tru).sum()/max(al.sum(),1)])
save(pd.DataFrame(fc,columns=['Scope','Model','Days','MAE','RMSE','R2','Poor_day_recall','Poor_day_precision']).round(3),'L8_forecast',index=False)
o = te[['City','Date','y']].assign(pred=P_['Gradient boosting']); o['Date'] += pd.Timedelta(days=1); save(o[o.City=='Delhi'].round(1),'L8_delhi_2019_predictions',index=False)
R['forecast_train_n'] = len(tr)
rng = np.random.default_rng(0); e = pd.DataFrame({'wk':te.Date.dt.strftime('%G%V').values,'d':np.abs(te.y-P_['Same as today (baseline)']).values-np.abs(te.y-P_['Gradient boosting']).values}).groupby('wk').d.agg(['sum','count']).values
bs = [ (lambda s:s[:,0].sum()/s[:,1].sum())(e[rng.integers(0,len(e),len(e))]) for _ in range(2000)]; R['forecast_gain_vs_persistence'] = [float(e[:,0].sum()/e[:,1].sum()),*map(float,np.percentile(bs,[2.5,97.5]))]
# station_hour is too big for Excel: read in chunks here, hourly pattern for the largest cities
stn = pd.read_csv(CLEAN/'stations_clean.csv').set_index('StationId').City; acc = []; rows = 0
for ck in pd.read_csv(DATA/'station_hour.csv', usecols=['StationId','Datetime','PM2.5'], chunksize=500000):
    rows += len(ck); ck = ck.dropna(); ck['City'] = ck.StationId.map(stn); ck['Hour'] = ck.Datetime.str[11:13].astype(int); acc.append(ck.groupby(['City','Hour'])['PM2.5'].agg(['sum','count']))
hh = pd.concat(acc).groupby(level=[0,1]).sum(); hp = (hh['sum']/hh['count']).unstack('Hour'); R['station_hour_rows'] = rows
save(hp.assign(peak_hour=hp.idxmax(axis=1),low_hour=hp.idxmin(axis=1),peak_to_low=hp.max(axis=1)/hp.min(axis=1)).round(2),'L4_hourly_by_city')
save(pd.DataFrame(T,columns=['Question','Test','Mean_or_median_1','Mean_or_median_2','Statistic','p_value','n']),'L3_tests',index=False)
json.dump(R,open(OUT/'extra_results.json','w'),indent=1,default=float)
