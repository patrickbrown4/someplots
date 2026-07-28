"""
Sources
- https://www.eia.gov/outlooks/aeo/archive.php
"""

#%% Imports
import sys
import yaml
import pandas as pd
from pathlib import Path
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib import patheffects as pe
sys.path.append(str(Path('~/github/ReEDS').expanduser()))
import reeds
reeds.plots.plotparams()

#%% Fixed inputs
projpath = Path('~/Projects/Uncertainty').expanduser()
datapath = Path('~/Projects/Data').expanduser()
dollaryear = 2025
inflatable = reeds.io.get_inflatable()
years = list(range(2005,2027))
years.remove(2024)

# #%% Get data
# urls = [
#     'https://www.eia.gov/outlooks/archive/aeo07/aeoref_tab.html',
#     'https://www.eia.gov/outlooks/archive/aeo25/tables_ref.php',
#     'https://www.eia.gov/outlooks/aeo/tables_ref.php'
# ]
# year = 2007
# fpath = Path(datapath, f'EIA/AEO/{year}')
# fpath.mkdir(parents=True, exist_ok=True)
# url = f'https://www.eia.gov/outlooks/archive/aeo{str(year)[-2:]}/excel/aeotab_8.xls'
# reeds.remote.download(url, fpath)

#%%### Demand
# #%% PUDL
# fpath = Path(datapath, 'PUDL', 'core_eiaaeo__yearly_projected_electric_sales.parquet')
# url = 's3://pudl.catalyst.coop/nightly/core_eiaaeo__yearly_projected_electric_sales.parquet'
# df = pd.read_parquet(fpath)

#%% Actual
### Historical demand
# dfin = pd.read_csv('https://www.eia.gov/totalenergy/data/browser/csv.php?tbl=T07.01')
dfin = pd.read_csv(Path(datapath,'EIA','MER_T07_01.csv'))
description = 'Electricity Sales to Ultimate Customers'
description = 'Electricity End Use, Total'
df = dfin.loc[
    (dfin.Description==description)
    & (dfin.YYYYMM.astype(str).str.endswith('13'))
].copy()
df['year'] = ((dfin.YYYYMM - 13) / 100).astype(int)
demand_historical = df.set_index('year').Value.rename('TWh').astype(float)

#%% AEO
configfile = Path('aeo.yaml')
with open(configfile, 'r') as f:
    config = yaml.safe_load(f)

fnames = [
    'aeotab_8.xls',
    'aeotab8.xls',
    'aeotab_8.xlsx',
    'aeotab8.xlsx',
]

dictdemand = {}
# for year in [y for y in years if y >= 2005]:
# for year in [y for y in years if y >= 2007]:
for year in years:
    for fname in fnames:
        fpath = Path(datapath, 'EIA', 'AEO', str(year), fname)
        if fpath.is_file():
            break
    _read = config.get(year,{}).get('read',{})
    _config = config.get(year,{}).get('demand',{})
    df = pd.read_excel(fpath, **_read).dropna()
    df = df.loc[_config['userow']].astype(float)
    if 'keeprow' in _config:
        df = df.iloc[_config['keeprow']]
    df.index = df.index.astype(int)
    dictdemand[year] = df

dfdemand = pd.concat(dictdemand, axis=1)

#%% Plot it
plotyears = dfdemand.columns
colors = reeds.plots.rainbowmapper(plotyears)
plt.close()
f,ax = plt.subplots(figsize=(4,5))
for year in plotyears:
    df = dfdemand[year].dropna().loc[year-1:]
    ax.plot(df.index, df.values, color=colors[year], label=year)
    ## Label final year
    x = df.index[-1]
    y = df.values[-1]
    ax.annotate(
        year, (x, y), xytext=(3,0), textcoords='offset points',
        ha='left', va='center', color=colors[year], annotation_clip=False,
    )
## Historical
ax.plot(
    demand_historical.index, demand_historical.values, zorder=1e6,
    # lw=0, marker='o', markerfacecolor='k', markeredgecolor='w', markersize=4,
    lw=0, marker='o', markerfacecolor='w', markeredgecolor='k', markersize=4,
    # c='k', ls='--', lw=1.7, zorder=1e6,
    # path_effects=[pe.withStroke(linewidth=3.0, foreground='w', alpha=1)],
)
## Formatting
ax.set_ylim(0)
ax.set_ylabel('Electricity demand [TWh/y]')
ax.yaxis.set_minor_locator(mpl.ticker.AutoMinorLocator(2))
ax.set_xlim(1980,2050)
ax.xaxis.set_minor_locator(mpl.ticker.MultipleLocator(5))
reeds.plots.despine(ax)
plt.show()


#%%### Gas price
#%% Actual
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
costcol = 'USDperMMBtu'
dfgas[costcol] = dfgas['nominal'] * dfgas['inflator']


#%% Just central
configfile = Path('aeo.yaml')
with open(configfile, 'r') as f:
    config = yaml.safe_load(f)

fnames = [
    'aeotab_13.xls',
    'aeotab13.xls',
    'aeotab_13.xlsx',
    'aeotab13.xlsx',
]

dictgasprice = {}
for year in [y for y in years if y >= 2005]:
# for year in [y for y in years if y >= 2007]:
# for year in [2026]:
    for fname in fnames:
        fpath = Path(datapath, 'EIA', 'AEO', str(year), fname)
        if fpath.is_file():
            break
    _read = config.get(year,{}).get('read',{})
    _config = config.get(year,{}).get('gas',{})
    df = pd.read_excel(fpath, **_read).dropna()
    df.index = df.index.str.strip()
    df = (
        df.loc[_config['userow']].astype(float)
        * inflatable[_config['dollaryear'],dollaryear]
    )
    if 'keeprow' in _config:
        df = df.iloc[_config['keeprow']]
    df.index = df.index.astype(int)
    dictgasprice[year] = df

# df.index.unique()
# dictgasprice[year].plot()
# df

#%% Plot it
dfgasprice = pd.concat(dictgasprice, axis=1)
plotyears = dfgasprice.columns
colors = reeds.plots.rainbowmapper(plotyears)
plt.close()
f,ax = plt.subplots()
for year in plotyears:
    df = dfgasprice[year].dropna().loc[year-1:]
    ax.plot(df.index, df.values, color=colors[year], label=year)
    ## Label final year
    x = df.index[-1]
    y = df.values[-1]
    ax.annotate(
        year, (x, y), xytext=(3,0), textcoords='offset points',
        ha='left', va='center', color=colors[year], annotation_clip=False,
    )
## Historical
ax.plot(
    dfgas['year'], dfgas['USDperMMBtu'], zorder=1e6,
    marker='o', markerfacecolor='k', markeredgecolor='none', markersize=5,
    c='k', ls=':', lw=1.5,
    path_effects=[pe.withStroke(linewidth=3.0, foreground='w', alpha=1)],
)
## Formatting
ax.set_ylim(0)
# ax.set_xlim(plotyears[0])
ax.set_ylabel('Gas price [$/MMBtu]')
ax.yaxis.set_minor_locator(mpl.ticker.MultipleLocator(1))
ax.xaxis.set_minor_locator(mpl.ticker.MultipleLocator(5))
reeds.plots.despine(ax)
plt.show()



#%%### ATB technology costs
def get_atb(year=2018, tech='pv', datum='capex'):
    """Load ATB data"""
    #%%
    configfile = Path('atb.yaml')
    with open(configfile, 'r') as f:
        config_all = yaml.safe_load(f)
    config = config_all[year]

    fpath = Path(datapath, 'NREL', 'ATB', str(year), config['filename'])
    dfin = pd.read_excel(
        fpath,
        sheet_name=config['sheet_name'][tech],
        skiprows=config['skiprows'][tech][datum],
        usecols=config['usecols'],
        nrows=config['nrows'][tech],
        index_col=0,
    )
    dfin.columns = range(config['startyear'], 2051)
    dfin
