#%% Imports
import sys
import pandas as pd
from pathlib import Path
import matplotlib as mpl
import matplotlib.pyplot as plt
sys.path.append(str(Path('~/github/ReEDS').expanduser()))
import reeds
# import input_plots
reeds.plots.plotparams()

#%% Fixed inputs
projpath = Path('~/Projects/Uncertainty').expanduser()
dollaryear = 2024
inflatable = reeds.io.get_inflatable()

#%%### Gas price
#%% Historical
# url = 'https://www.eia.gov/dnav/ng/hist_xls/RNGWHHDa.xls'
fpath = Path(projpath, 'data', 'RNGWHHDa.xls')
dfgas = pd.read_excel(
    fpath,
    sheet_name='Data 1',
    skiprows=2,
    index_col='Date',
    parse_dates=True,
).rename(columns={'Henry Hub Natural Gas Spot Price (Dollars per Million Btu)':'nominal'})
dfgas['year'] = dfgas.index.year
dfgas['inflator'] = dfgas.year.map(lambda x: 1 / inflatable[dollaryear][x])
costcol = f'USD{dollaryear}perMMBtu'
dfgas[costcol] = dfgas['nominal'] * dfgas['inflator']

# inflatable.loc[dfgas.index.year, dollaryear]
# dfgas.map(lambda row: 1 / inflatable[dollaryear][row.index.year])

#%% ATB
datayear = 2025
fpaths = {
    'low': 'ng_AEO_{datayear}_HOG.csv',
    'mid': 'ng_AEO_{datayear}_reference.csv',
    'high': 'ng_AEO_{datayear}_LOG.csv',
}
dictaeo = {}
for key, fpath in fpaths.items():
    dictaeo[key] = pd.read_csv(
        Path(
            reeds.io.reeds_path, 'inputs', 'fuelprices',
            fpath.format(datayear=datayear),
        ),
        index_col='year',
    ).mean(axis=1)

dfaeo = pd.concat(dictaeo, axis=1)
# dfaeo.index = dfaeo.index.map(lambda x: pd.Timestamp(f'{x}-06-30'))

#%% Plot it
plt.close()
# f,ax = plt.subplots()
f,ax = plt.subplots(figsize=(5, 2.5))
# dfgas[costcol].plot(ax=ax, color='k')
# dfaeo['mid'].loc[datayear+1:].plot(ax=ax, color='C0')
ax.plot(dfgas['year'].values, dfgas[costcol].values, color='k')
dfplot = dfaeo.loc[datayear+1:]
ax.plot(dfplot.index, dfplot['mid'], color='C3')
for col in ['low', 'high']:
    ax.plot(dfplot.index, dfplot[col], color='C3', lw=0.5)
ax.fill_between(dfplot.index, dfplot['high'], dfplot['low'], color='C3', lw=0, alpha=0.1)
ax.annotate(
    'Historical', (dfgas.year.mean(), 1), ha='center', va='center',
    fontsize=14, weight='bold',
)
ax.annotate(
    f'Projected (AEO {datayear})',
    (dfplot.index.values.mean(), 1), ha='center', va='center',
    fontsize=14, weight='bold', color='C3',
)
for col in ['low', 'mid', 'high']:
    ax.annotate(
        col.title(), (dfplot.index.max(), dfplot[col].tail(1).iloc[0]),
        xytext=(4, 0), textcoords='offset points',
        ha='left', va='center', color='C3', fontsize=12,
    )
ax.yaxis.set_minor_locator(mpl.ticker.MultipleLocator(1))
ax.xaxis.set_minor_locator(mpl.ticker.MultipleLocator(5))
ax.set_ylim(0)
reeds.plots.despine(ax)
ax.set_ylabel(f'U.S. gas price\n[{dollaryear}$/MMBtu]')
plt.show()


#%%### Wind
#%% Historical [2024$/kW]
### https://emp.lbl.gov/wind-technologies-market-report
fpath = Path(
    projpath, 'data',
    'DATA FILE_Land-Based Wind Energy Technology Update_2025 Edition.xlsx',
)
dfwind = pd.read_excel(
    fpath, sheet_name='CapEx Over Time',
    skiprows=26, index_col=0,
)
costcol = 'Capacity-Weighted Average Cost (2024$/kW)'
dfwind = dfwind.dropna(subset=costcol)
dfwind[costcol]

#%% ATB
datayear = 2024
atbdollaryear = 2022
inflator = inflatable[atbdollaryear, dollaryear]
fpaths = {
    'low': 'ons-wind_ATB_{datayear}_advanced.csv',
    'mid': 'ons-wind_ATB_{datayear}_moderate.csv',
    'high': 'ons-wind_ATB_{datayear}_conservative.csv',
}
dictatb = {}
for key, fpath in fpaths.items():
    dictatb[key] = pd.read_csv(
        Path(
            reeds.io.reeds_path, 'inputs', 'plant_characteristics',
            fpath.format(datayear=datayear)
        ),
        index_col='Year',
    )['Overnight Cap Cost $/kW'] * inflator
dfatb = pd.concat(dictatb, axis=1)

#%% Plot it
ylabel = 300
plt.close()
f,ax = plt.subplots(figsize=(5,2.5))
ax.plot(dfwind.index.values, dfwind[costcol].values, color='k', marker='o', markersize=3)
dfplot = dfatb.loc[datayear+1:]
ax.plot(dfplot.index, dfplot['mid'], color='C0')
for col in ['low', 'high']:
    ax.plot(dfplot.index, dfplot[col], color='C0', lw=0.5)
ax.fill_between(dfplot.index, dfplot['high'], dfplot['low'], color='C0', lw=0, alpha=0.1)
ax.annotate(
    'Historical', ((dfwind.index[0]+dfwind.index[-1])/2, ylabel), ha='center', va='center',
    fontsize=14, weight='bold',
)
ax.annotate(
    f'Projected (ATB {datayear})',
    (dfplot.index.values.mean(), ylabel), ha='center', va='center',
    fontsize=14, weight='bold', color='C0',
)
for col, yoffset in {'low':-7, 'mid':0, 'high':4}.items():
    ax.annotate(
        col.title(), (dfplot.index.max(), dfplot[col].tail(1).iloc[0]),
        xytext=(4, yoffset), textcoords='offset points',
        ha='left', va='center', color='C0', fontsize=12,
    )
ax.set_xlim(1990)
ax.set_ylim(0,4000)
ax.yaxis.set_minor_locator(mpl.ticker.MultipleLocator(250))
ax.xaxis.set_minor_locator(mpl.ticker.MultipleLocator(5))
reeds.plots.despine(ax)
ax.set_ylabel(f'Wind capex cost\n[{dollaryear}$/kW]')
plt.show()
