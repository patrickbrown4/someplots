#%% Imports
import sys
from tqdm import tqdm
import numpy as np
import pandas as pd
from pathlib import Path
import matplotlib as mpl
import matplotlib.pyplot as plt
reeds_path = Path('~/github/ReEDS').expanduser()
sys.path.append(str(reeds_path))
import reeds
pd.options.display.max_columns = 100

#%% Inputs
year = 2025
pudlpath = Path('~/Projects/Data/PUDL').expanduser()
eiapath = Path('~/Projects/Data/EIA/eia8602025').expanduser()
figpath = Path('~/scratch/20261203').expanduser()
figpath.mkdir(exist_ok=True)

#%% CEMS data
## https://zenodo.org/records/24649313
quarters = range(1,5)
dfcems = {}
for quarter in tqdm(quarters):
    fpath = Path(pudlpath,f'epacems-{year}',f'epacems-{year}q{quarter}.csv')
    dfcems[quarter] = pd.read_csv(fpath)
dfcems = pd.concat(dfcems, axis=0)

#%% EIA data
## https://www.eia.gov/electricity/data/eia860/
plantpath = Path(eiapath, '2___Plant_Y2025.xlsx')
genpath = Path(eiapath, '3_1_Generator_Y2025.xlsx')

dfplant = pd.read_excel(plantpath, skiprows=1)
dfgen = pd.read_excel(genpath, skiprows=1, skipfooter=1)

#%% Line them up
sector_name = ' chp'
dfplant_chp = dfplant.loc[dfplant['Sector Name'].str.lower().str.contains(sector_name)].copy()
print(dfplant_chp['Sector Name'].value_counts())

dfgen_chp = dfgen.loc[dfgen['Sector Name'].str.lower().str.contains(sector_name)].copy()
print(dfgen_chp['Sector Name'].value_counts())

plant_codes_eia_chp = dfgen_chp['Plant Code'].unique()

# #%%
# print('CEMS')
# display(dfcems.sample(5))
# print('Plants')
# display(dfplant_chp.sample(5))
# print('Generators')
# display(dfgen_chp.sample(5))

#%% Crosswalk
## https://docs.catalyst.coop/pudl/en/latest/data_sources/epacamd_eia.html
lookuppath = Path(pudlpath, 'core_epa__assn_eia_epacamd.csv')
dflookup = pd.read_csv(lookuppath)
drop_cols = 'report_year'
keep_cols = [c for c in dflookup if c != drop_cols]
print(dflookup.report_year.value_counts())
dflookup = dflookup.sort_values('report_year').drop_duplicates(subset=keep_cols, keep='last')
print(dflookup.report_year.value_counts())

lookup_chp = dflookup.loc[dflookup.plant_id_eia.isin(plant_codes_eia_chp)].copy()

#%%
keep_eia_codes = sorted(lookup_chp.plant_id_epa.unique())
dfcems_chp = dfcems.loc[dfcems['Facility ID'].isin(keep_eia_codes)].copy()
colors = dict(zip(keep_eia_codes, [f'C{i}' for i in range(10)]*len(keep_eia_codes)))

#%% Take a look
indexcols = ['Date','Hour']
datacols = ['Gross Load (MW)', 'CO2 Mass (short tons)']
dfplot = dfcems_chp.groupby(indexcols, as_index=False)[datacols].sum()
dfplot.index = dfplot.apply(lambda row: pd.Timestamp(f'{row.Date} {row.Hour}:00'), axis=1)
dfplot.drop(columns=['Date','Hour'])

plotcol = 'Gross Load (MW)'
plt.close()
f,ax = reeds.plots.plotyearbymonth(dfplot[plotcol])
plt.show()

#%% One column per plant
dfcems_chp_plants = (
    dfcems_chp.groupby(['Date','Hour','Facility ID'])
    ['Gross Load (MW)'].sum().unstack('Facility ID')
)
index = np.linspace(0, 100, len(dfcems_chp_plants))
bins =  np.linspace(0, 100, 101)

# ## CDF
# plt.close()
# f,ax = plt.subplots()
# for i in dfplot:
#     df = dfplot[i] / dfplot[i].max()
#     ax.plot(index, df.sort_values(ascending=False).values)
# ax.set_ylabel('Dispatch [MW/MWpeak]')
# ax.set_xlabel(f'Hours of {year}')
# reeds.plots.despine(ax)
# plt.show()

# #%% Histogram
# bins =  np.linspace(0,100,101)
# ncols = dfplot.shape[1]
# nrows = 1
# plt.close()
# f,ax = plt.subplots(nrows, ncols, figsize=(0.2*ncols, 3.75), sharey=True)
# for col, plant in enumerate(dfplot.columns):
#     df = dfplot[plant]
#     hist_val, hist_y = np.histogram(df.values, bins=bins)
#     height = hist_y[1] - hist_y[0]
#     ax[col].barh(
#         y=hist_y[:-1],
#         width=(hist_val / max(hist_val) * 0.9),
#         height=height,
#         align='edge',
#     )
# reeds.plots.despine(ax)
# ax[0].set_ylabel('Dispatch [MW/MWpeak]')
# ax[0].set_ylim(0,100)
# plt.show()

#%% Histogram: All plants
xlabels = []
plt.close()
f,ax = plt.subplots(figsize=(0.2*dfcems_chp_plants.shape[1], 3.75))
for x, plant in enumerate(dfcems_chp_plants.columns):
    nameplate = dfcems_chp_plants[plant].max()
    xlabels.append(f'{plant} ({nameplate:.0f} MW)')
    df = dfcems_chp_plants[plant] / nameplate * 100
    hist_val, hist_y = np.histogram(df.values, bins=bins)
    height = hist_y[1] - hist_y[0]
    ax.barh(
        y=hist_y[:-1],
        width=(hist_val / max(hist_val) * 0.9),
        height=height,
        align='edge',
        left=x,
        color=colors[plant],
    )
ax.set_xticks(range(len(xlabels)))
ax.set_xticklabels(xlabels, rotation=90, fontsize=6)
reeds.plots.despine(ax)
ax.set_ylabel(f'{year} dispatch [MW/MWpeak]')
ax.set_xlabel('Plant ID')
ax.set_ylim(0,100)
ax.set_xlim(0, dfcems_chp_plants.shape[1])
ax.grid(axis='y', which='major', ls=':', lw=0.3, color='C7')
plt.savefig(Path(figpath, f'cems-chp_plants-{year}.png'))
plt.show()


#%% One column per unit
dfcems_chp_units = (
    dfcems_chp.groupby(['Date','Hour','Facility ID','Unit ID'])
    ['Gross Load (MW)'].sum().unstack(['Facility ID', 'Unit ID'])
)
index = np.linspace(0, 100, len(dfcems_chp_units))
bins =  np.linspace(0, 100, 101)

#%% Histogram: All units
plt.close()
f,ax = plt.subplots(figsize=(0.2*dfcems_chp_units.shape[1], 3.75))
xlabels = []
for x, plantunit in enumerate(dfcems_chp_units.columns):
    nameplate = dfcems_chp_units[plantunit].max()
    xlabels.append(f'{plantunit} ({nameplate:.0f} MW)')
    df = dfcems_chp_units[plantunit] / nameplate * 100
    hist_val, hist_y = np.histogram(df.values, bins=bins)
    height = hist_y[1] - hist_y[0]
    ax.barh(
        y=hist_y[:-1],
        width=(hist_val / max(hist_val) * 0.9),
        height=height,
        align='edge',
        left=x,
        color=colors[plantunit[0]],
    )
ax.set_xticks(range(len(xlabels)))
ax.set_xticklabels(xlabels, rotation=90, fontsize=6)
reeds.plots.despine(ax)
ax.set_ylabel(f'{year} dispatch [MW/MWpeak]')
ax.set_xlabel('(Plant ID, Unit ID)')
ax.set_ylim(0,100)
ax.set_xlim(0, dfcems_chp_units.shape[1]+1)
ax.grid(axis='y', which='major', ls=':', lw=0.3, color='C7')
plt.savefig(Path(figpath, f'cems-chp_units-{year}.png'))
plt.show()

#%% Only plants >= threshold MW
threshold = 10
nameplates = dfcems_chp_plants.max()
dfplot = dfcems_chp_plants[[c for c in dfcems_chp_plants if nameplates[c] >= threshold]].copy()
xlabels = []
plt.close()
f,ax = plt.subplots(figsize=(0.2*dfplot.shape[1], 3.75))
for x, plant in enumerate(dfplot.columns):
    nameplate = dfplot[plant].max()
    xlabels.append(f'{plant} ({nameplate:.0f} MW)')
    df = dfplot[plant] / nameplate * 100
    hist_val, hist_y = np.histogram(df.values, bins=bins)
    height = hist_y[1] - hist_y[0]
    ax.barh(
        y=hist_y[:-1],
        width=(hist_val / max(hist_val) * 0.9),
        height=height,
        align='edge',
        left=x,
        color=colors[plant],
    )
ax.set_xticks(range(len(xlabels)))
ax.set_xticklabels(xlabels, rotation=90, fontsize=6)
reeds.plots.despine(ax)
ax.set_ylabel(f'{year} dispatch [MW/MWpeak]')
ax.set_xlabel('Plant ID')
ax.set_ylim(0,100)
ax.set_xlim(0, dfplot.shape[1])
ax.grid(axis='y', which='major', ls=':', lw=0.3, color='C7')
plt.savefig(Path(figpath, f'cems-chp_plants-{year}-{threshold}MWmin.png'))
plt.show()

### Only units >= threshold MW
nameplates = dfcems_chp_units.max()
dfplot = dfcems_chp_units[[c for c in dfcems_chp_units if nameplates[c] >= threshold]].copy()
xlabels = []
plt.close()
f,ax = plt.subplots(figsize=(0.2*dfplot.shape[1], 3.75))
for x, plant_unit in enumerate(dfplot.columns):
    nameplate = dfplot[plant_unit].max()
    xlabels.append(f'({plant_unit[0]}, {plant_unit[1]}) ({nameplate:.0f} MW)')
    df = dfplot[plant_unit] / nameplate * 100
    hist_val, hist_y = np.histogram(df.values, bins=bins)
    height = hist_y[1] - hist_y[0]
    ax.barh(
        y=hist_y[:-1],
        width=(hist_val / max(hist_val) * 0.9),
        height=height,
        align='edge',
        left=x,
        color=colors[plant_unit[0]],
    )
ax.set_xticks(range(len(xlabels)))
ax.set_xticklabels(xlabels, rotation=90, fontsize=6)
reeds.plots.despine(ax)
ax.set_ylabel(f'{year} dispatch [MW/MWpeak]')
ax.set_xlabel('(Plant ID, Unit ID)')
ax.set_ylim(0,100)
ax.set_xlim(0, dfplot.shape[1])
ax.grid(axis='y', which='major', ls=':', lw=0.3, color='C7')
plt.savefig(Path(figpath, f'cems-chp_units-{year}-{threshold}MWmin.png'))
plt.show()

#%% Plant profiles
nameplates = dfcems_chp_plants.max()
dfplot = dfcems_chp_plants[[c for c in dfcems_chp_plants if nameplates[c] >= threshold]].copy()
dfplot.index = dfplot.apply(lambda row: pd.Timestamp(f'{row.name[0]} {row.name[1]}:00'), axis=1)
for plant in tqdm(dfplot.columns):
    df = dfplot[plant]
    plt.close()
    f,ax = reeds.plots.plotyearbymonth(df, colors=[colors[plant]])
    title = f'{year} {plant} ({nameplates[plant]:.0f} MW)'
    ax[0].set_title(title)
    plt.savefig(Path(figpath, f'cems-dispatch-{plant}-{year}.png'))
    plt.close()

#%% Fraction of time turned off
threshold_mw = 10
nameplates = dfcems_chp_plants.max()
dfplot = dfcems_chp_plants[[c for c in dfcems_chp_plants if nameplates[c] >= threshold_mw]].copy()
dfplot = (dfplot / nameplates * 100).dropna(axis=1, how='all')

threshold_dispatch = 1
percent_off = {}
for plant in dfplot:
    df = dfplot[plant]
    percent_off[plant] = df.loc[df < threshold_dispatch].shape[0] / df.shape[0] * 100
percent_off = pd.Series(percent_off).rename('percent_off').to_frame()
percent_off['MW'] = percent_off.index.map(nameplates)

#%% Try different ways of visualizing the percent idle time
### Scatter: Idle vs MW peak
plt.close()
f, ax = plt.subplots()
ax.scatter(
    percent_off.MW,
    percent_off.percent_off,
    alpha=0.8, lw=0,
)
ax.set_xlabel('Peak output [MW]')
ax.set_ylabel(f'Percent of {year} idle [%]')
ax.set_xlim(0)
ax.set_ylim(0,100)
reeds.plots.despine(ax)
plt.show()

#%% Histogram
plt.close()
f, ax = plt.subplots()
ax.hist(percent_off.percent_off.values, bins=21)
ax.set_xlabel(f'Percent of {year} idle [%]')
ax.set_xlim(0,100)
reeds.plots.despine(ax)
plt.show

#%% CDF
dfplot = percent_off.sort_values('percent_off')
dfplot['MW_cum'] = dfplot.MW.cumsum()
plt.close()
f, ax = plt.subplots()
ax.plot(
    dfplot.percent_off,
    dfplot.MW_cum / 1e3,
)
ax.set_xlabel(f'Percent of {year} idle [%]')
ax.set_ylabel('Cumulative peak output [GW]')
ax.set_xlim(0, 100)
ax.set_ylim(0, 30)
ax.xaxis.set_minor_locator(mpl.ticker.AutoMinorLocator(2))
reeds.plots.despine(ax)
plt.show
