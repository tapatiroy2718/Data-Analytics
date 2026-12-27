"""STEP 3 - FIGURES. Usage: python 03_figures.py <clean_folder> <tables_folder> <figures_folder> <raw data folder>"""
import sys, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.dates as mdates
from pathlib import Path
CLEAN, TAB, FIG, DATA = map(Path, sys.argv[1:5]); FIG.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':11,'axes.titlelocation':'left','axes.spines.top':False,'axes.spines.right':False,'legend.frameon':False,'savefig.dpi':200,'savefig.bbox':'tight','figure.constrained_layout.use':True})
BL, OR, GY, LG = '#1F5A94', '#D9601A', '#6B6B6B', '#B8BEC6'
C = pd.read_csv(CLEAN/'city_day_clean.csv', parse_dates=['Date']); T = lambda n, **k: pd.read_csv(TAB/f'{n}.csv', **k)
def out(fig, n): fig.savefig(FIG/n); plt.close(fig)
# 1 coverage
d = T('L1_coverage_by_city_2015_16', index_col=0); fig, ax = plt.subplots(figsize=(8,4)); im = ax.imshow(d, cmap='Blues', vmin=0, vmax=100, aspect='auto')
for i in range(d.shape[0]):
    for j in range(d.shape[1]): v = d.iat[i,j]; ax.text(j,i,f'{v:.0f}',ha='center',va='center',fontsize=9,color='white' if v>55 else 'black')
ax.set_xticks(range(d.shape[1]),d.columns,rotation=40,ha='right'); ax.set_yticks(range(len(d)),d.index); ax.spines[:].set_visible(False); ax.tick_params(length=0)
ax.set_title('PM10 is missing for most cities, and Mumbai has no AQI at all'); fig.colorbar(im,label='% of days with a reading, 2015-16'); out(fig,'01_data_coverage.png')
# 2 ranking
d = T('L2_city_2015_16').dropna(subset=['Mean_AQI']).sort_values('Mean_AQI_final'); fig, ax = plt.subplots(figsize=(7,4)); y = np.arange(len(d))
ax.barh(y,d.Mean_AQI_final,color=[OR if c=='Ahmedabad' else BL for c in d.City],height=.65)
a = list(d.City).index('Ahmedabad'); r = d.iloc[a]; ax.barh(a,r.Mean_AQI-r.Mean_AQI_final,left=r.Mean_AQI_final,color='none',edgecolor=OR,hatch='///',height=.65)
ax.text(r.Mean_AQI+4,a,f'reported {r.Mean_AQI:.0f}, corrected {r.Mean_AQI_final:.0f}',va='center',fontsize=9)
for i,(v,c) in enumerate(zip(d.Mean_AQI_final,d.City)):
    if c!='Ahmedabad': ax.text(v+4,i,f'{v:.0f}',va='center',fontsize=9)
ax.set_yticks(y,d.City); ax.set_xlim(0,470); ax.set_xlabel('Average AQI, 2015-16'); ax.set_title("Delhi is worst; Ahmedabad's high AQI comes from a data fault"); out(fig,'02_city_ranking.png')
# 3 heat map
d = T('L2_city_month_2015_20', index_col=0); d = d.loc[d.mean(axis=1).sort_values(ascending=False).index]; fig, ax = plt.subplots(figsize=(8,8.2)); im = ax.imshow(d,cmap='YlOrRd',aspect='auto',vmin=0,vmax=400)
for i in range(d.shape[0]):
    for j in range(12):
        v = d.iat[i,j]; ax.text(j,i,'' if np.isnan(v) else f'{v:.0f}',ha='center',va='center',fontsize=8,color='white' if v>270 else 'black')
ax.set_xticks(range(12),['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']); ax.set_yticks(range(len(d)),d.index); ax.spines[:].set_visible(False); ax.tick_params(length=0)
ax.set_title('The winter spike is strongest in the northern plains and the east'); fig.colorbar(im,label='Average corrected AQI, 2015 to Jul 2020 (blank = no data)',shrink=.6); out(fig,'03_city_month_heatmap.png')
# 4 drivers
A = C[(C.Year<=2016)&(C.City!='Ahmedabad')]; fig, axs = plt.subplots(1,2,figsize=(8,3.8),sharey=True)
for ax,p in zip(axs,['PM2.5','PM10']):
    q = A[[p,'AQI']].dropna(); b = np.polyfit(q[p],q.AQI,1); r = q.corr().iloc[0,1]; ax.scatter(q[p],q.AQI,s=6,alpha=.25,color=BL,lw=0); xx = np.array([q[p].min(),q[p].max()]); ax.plot(xx,np.polyval(b,xx),color=OR,lw=2)
    ax.set_xlabel(f'{p} (µg/m³)'); ax.set_title(f'{p}: R² = {r*r:.2f}, n = {len(q):,} days'); ax.margins(.04)
axs[0].set_ylabel('AQI as reported, 2015-16, without Ahmedabad'); out(fig,'04_pm_vs_aqi.png')
# 5 Delhi smog
fig, axs = plt.subplots(1,2,figsize=(9,3.8)); D = C[C.City=='Delhi'].set_index('Date').AQI
for y_,c,ls in [(2015,GY,'--'),(2016,OR,'-')]: s = D.loc[f'{y_}-10-15':f'{y_}-11-30']; axs[0].plot(range(len(s)),s.values,color=c,ls=ls,lw=2,label=str(y_))
axs[0].set_xticks([0,15,31,46],['15 Oct','30 Oct','15 Nov','30 Nov']); axs[0].set_ylabel('Delhi daily AQI'); axs[0].legend(loc='upper left'); axs[0].set_ylim(0,790); axs[0].annotate('716 on 7 Nov 2016',(23,716),(20,745),fontsize=9)
axs[0].set_title('Delhi, 15 Oct to 30 Nov')
n = T('L4_diwali_night',parse_dates=['Datetime']); axs[1].plot(range(len(n)),n['PM2.5'],color=OR,lw=2,marker='o',ms=4); axs[1].set_xticks(range(0,13,3),['6 pm','9 pm','midnight','3 am','6 am']); axs[1].set_ylim(0,830); axs[1].set_ylabel('PM2.5 (µg/m³)'); axs[1].set_title('Diwali night, 30-31 Oct 2016'); axs[1].text(9,785,'759',ha='center',fontsize=9); out(fig,'05_delhi_smog_2016.png')
# 6 hour of day
h = T('L4_delhi_hour'); fig, ax = plt.subplots(figsize=(6.5,3.8)); ax.plot(h.Hour,h['PM2.5'],color=BL,lw=2,marker='o',ms=4); ax.set_ylim(0,170); ax.set_xticks(range(0,24,3)); ax.set_xlabel('Hour of day'); ax.set_ylabel('Average PM2.5 (µg/m³)'); ax.set_title('Delhi, 2015-16: worst at midnight, best at 4 to 5 pm'); ax.axhline(60,color=GY,ls='--',lw=1); ax.text(23,53,'India 24-hour standard, 60',ha='right',va='top',color=GY,fontsize=9); out(fig,'06_delhi_hour_of_day.png')
# 7 trend
y = T('L5_year_trend',index_col=0); f = T('L5_fixed_effects'); fig, axs = plt.subplots(1,2,figsize=(9.5,3.9))
for col,c,ls,l in [('All_raw',GY,'--','All cities, all months, as reported'),('All_JanJun',BL,'-','All cities, Jan-Jun only, corrected'),('Delhi_JanJun',OR,'-','Delhi, Jan-Jun only')]: axs[0].plot(y.index,y[col],color=c,ls=ls,lw=2,marker='o',ms=4,label=l)
axs[0].set_ylim(0,430); axs[0].set_ylabel('Average AQI'); axs[0].legend(loc='upper right',fontsize=9); axs[0].set_title('Average AQI by year')
axs[1].errorbar(f.Year,f.Change_vs_2015_pct,yerr=[f.Change_vs_2015_pct-f.lo95,f.hi95-f.Change_vs_2015_pct],fmt='o',color=BL,capsize=3); axs[1].axhline(0,color=GY,lw=1); axs[1].set_xticks(f.Year); axs[1].set_ylabel('AQI change from 2015 (%)'); axs[1].set_title('Same city, same month (bars: 95% interval)'); axs[1].set_ylim(-58,8); out(fig,'07_six_year_trend.png')
# 8 lockdown
L = T('L4_lockdown_city').dropna(subset=['PM2.5_change_pct']).sort_values('PM2.5_change_pct',ascending=False); fig, ax = plt.subplots(figsize=(7,5.6)); y = np.arange(len(L)); ax.barh(y+.2,L['PM2.5_2019'],.38,color=LG,label='2019'); ax.barh(y-.2,L['PM2.5_2020'],.38,color=BL,label='2020')
for i,(a,b,c) in enumerate(zip(L['PM2.5_2019'],L['PM2.5_2020'],L['PM2.5_change_pct'])): ax.text(max(a,b)+1.5,i,f'{c:.0f}%',va='center',fontsize=9)
ax.set_yticks(y,L.City); ax.set_xlim(0,108); ax.set_xlabel('Average PM2.5, 25 Mar to 31 May (µg/m³)'); ax.legend(loc='lower right'); ax.set_title('PM2.5 fell in all 19 cities during the 2020 lockdown window'); out(fig,'08_lockdown.png')
# 9 forecast
p = T('L8_delhi_2019_predictions',parse_dates=['Date']); fig, ax = plt.subplots(figsize=(9,3.6)); ax.plot(p.Date,p.y,color=GY,lw=1.2,label='Actual'); ax.plot(p.Date,p.pred,color=OR,lw=1.4,label='Predicted one day ahead'); ax.axhline(200,color=BL,ls=':',lw=1.2); ax.text(pd.Timestamp('2019-08-20'),208,'Above 200 = Poor or worse',color=BL,ha='center',fontsize=9)
ax.set_ylim(0,560); ax.set_ylabel('Delhi AQI (capped at 500)'); ax.xaxis.set_major_formatter(mdates.DateFormatter('%b')); ax.legend(ncols=2,loc='upper center'); ax.set_title('Next-day forecast on 2019, a year the model never saw'); out(fig,'09_forecast_delhi_2019.png')
