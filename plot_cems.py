#%% Imports
import sys
from tqdm import tqdm
import pandas as pd
from pathlib import Path
import matplotlib.pyplot as plt
reeds_path = Path('~/github/ReEDS').expanduser()
sys.path.append(str(reeds_path))
import reeds

#%% Inputs
year = 2025
datapath = Path('~/Projects/Data/PUDL').expanduser()
quarters = range(1,5)

#%% Data
dfin = {}
for quarter in tqdm(quarters):
    fpath = Path(datapath,f'epacems-{year}',f'epacems-{year}q{quarter}.csv')
    dfin[quarter] = pd.read_csv(fpath)
dfin = pd.concat(dfin, axis=0)

#%%
print(dfin.shape)
print(dfin.columns)

#%%
maybe_cols = [
    'Heat Input Measure Indicator',
    'Primary Fuel Type',
    'Secondary Fuel Type',
    'Unit Type',
]
for col in maybe_cols:
    print(col)
    print('-'*len(col))
    print(dfin[col].value_counts())
    print('\n')

#%%
unit_type = 'Combined cycle'
unit_type = 'Combustion turbine'
dfunits = dfin.loc[dfin['Unit Type'] == unit_type].copy()

#%%
indexcols = ['Date','Hour']
datacols = ['Gross Load (MW)', 'CO2 Mass (short tons)']
dfplot = dfunits.groupby(indexcols, as_index=False)[datacols].sum()
## TODO Figure out what timezone these are in
dfplot.index = dfplot.apply(lambda row: pd.Timestamp(f'{row.Date} {row.Hour}:00'), axis=1)
dfplot.drop(columns=['Date','Hour'])

#%%
plotcol = 'Gross Load (MW)'
plt.close()
f,ax = reeds.plots.plotyearbymonth(dfplot[plotcol])
plt.show()
