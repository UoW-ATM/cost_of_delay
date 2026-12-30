import pandas as pd
import numpy as np
import re
pd.set_option('display.precision', 8)

#data import
ATFM_delay=pd.read_csv('data/ATFM_delay.csv') #data courtesy of EUROCONTROL (for 2024). 'Sum of N' is total number of flights with that aircraft type that had delay
# in that period, 'Sum of DLY' is the sum of minutes of delay the flights counted in 'Sum of N' had, in the time period under analysis
average_MTOW=pd.read_csv('data/average_MTOW.csv') #data courtesy of EUROCONTROL (for 2024), where MTOW values are averaged over?
delay_dist=pd.read_csv('data/No_flights_with_ATFM_5min_bins.csv') #data courtesy of EUROCONTROL (for 2024), where each bin contains the number of flights that had that delay [x,y[
tactical=pd.read_csv('data/tactical_at_gate_base.csv') #Cost of delay data, can be obtained by running the Cost of delay library
ac_type=list(tactical['ac_type']) # Cost of delay core aircraft, also in tactical_at_gate_base.csv

def delay_dist_bins(delay_distribution):
    # make sure NM_DLY is numeric (empty cells become NaN -> treated as 0)
    ##dd stands for delay distribution
    dd = delay_distribution.copy()

    dd['NM_DLY'] = pd.to_numeric(dd['NM_DLY'], errors='coerce').fillna(0)

    # extract the lower bound of each band, e.g. "[45,50[" -> 45
    def lower_bound(band):
        m = re.match(r'\[(-?\d+)', str(band))
        if m:
            return int(m.group(1))
        return None

    dd['low'] = dd['DLY_BAND'].apply(lower_bound)

    # keep only the positive delay bands (1 min and up); "0", negatives etc. excluded
    pos = dd[dd['low'] >= 1].copy()

    # define the larger bins: [1-5[, [5-15[, [15-30[, [30-60[, [60-90[,
    # [90-120[, [120-180[, [180-240[, [240-300[, >=300
    bins = [1, 5, 15, 30, 60, 90, 120, 180, 240, 300, np.inf]
    labels = ['5', '15', '30', '60', '90','120', '180', '240', '300', '>300']

    pos['BIG_BAND'] = pd.cut(pos['low'], bins=bins, labels=labels, right=False)

    resulting_dist = pos.groupby('BIG_BAND', observed=False)['NM_DLY'].sum().reset_index()
    resulting_dist['proportion_delayed'] = resulting_dist['NM_DLY'] / sum(resulting_dist['NM_DLY'])
    # total number of flights with ATFM delay
    sum_n_ATFM_delayed_flights = sum(resulting_dist['NM_DLY'])

    return resulting_dist, sum_n_ATFM_delayed_flights

#calc
merged = ATFM_delay.merge(
        average_MTOW,
        how='left',
        left_on='AC_ICAO',
        right_on='aircraft'
    )

# drop the redundant 'aircraft' column (it duplicates AC_ICAO)
merged = merged.drop(columns='aircraft')

total_delay_core_ac = merged.loc[merged['AC_ICAO'].isin(ac_type), 'Sum of DLY'].sum()
total_delay_other_ac = merged.loc[~merged['AC_ICAO'].isin(ac_type), 'Sum of DLY'].sum()
total_delay=merged['Sum of DLY'].sum()
total_flights=merged['Sum of N'].sum()
num_core_flights = merged.loc[merged['AC_ICAO'].isin(ac_type), 'Sum of N'].sum()

core_ac= merged.loc[merged['AC_ICAO'].isin(ac_type)].copy()
core_ac['proportion_delay']=core_ac['Sum of DLY']/total_delay_core_ac
MTOW_core=sum(core_ac['MTOW (t)']**0.5*core_ac['proportion_delay'])
core_delay_proportion=core_ac[['AC_ICAO', 'proportion_delay']]

other_ac= merged.loc[~merged['AC_ICAO'].isin(ac_type)].copy()
other_ac['MTOW (t)'] = pd.to_numeric(other_ac['MTOW (t)'], errors='coerce').fillna(0)
other_ac['proportion_delay']=other_ac['Sum of DLY']/total_delay_other_ac
MTOW_other=sum(other_ac['MTOW (t)']**0.5*other_ac['proportion_delay'])

#unpacking the functions
resulting_distribution, sum_num_ATFM_delayed_flights = delay_dist_bins(delay_dist)
#to calculate cost weighted by MTOW ratio
MTOW_ratio=MTOW_other/MTOW_core

#for metrics calculation
core_h_ratio=total_delay_core_ac/total_delay
other_h_ratio=total_delay_other_ac/total_delay

#obtaining weighted average
# Set AC_ICAO as index in the second dataframe
proportions = core_delay_proportion.set_index('AC_ICAO')['proportion_delay']

# Multiply each row by its corresponding proportion
tactical.iloc[:, 1:] = tactical.iloc[:, 1:].mul(
    tactical['ac_type'].map(proportions), axis=0
)
weighted_average = tactical.iloc[:, 1:].sum().to_frame()
weighted_average = weighted_average.rename(columns={0: 'weighted average'}).reset_index()

# for final cost calculations
# left join: all rows from ATFM_delay, MTOW added where a match exists
merg = resulting_distribution.merge(
        weighted_average,
        how='left',
        left_on='BIG_BAND',
        right_on='index'
    )
merg['weighted average']=pd.to_numeric(merg['weighted average'], errors='coerce').fillna(0)
merg['position in band']=[0.5, 0.45,0.466666667,0.483333333,0.483333333,0.483333333,0.491666667,0.491666667,0.491666667,0 ]
merg['euro band']=merg['weighted average'].diff().fillna(merg['weighted average'])
merg['mid_range_cost']=merg['euro band']*merg['position in band']+merg['weighted average'].shift(1).fillna(0)
merg['delay_weighted_cost']=merg['mid_range_cost']*merg['proportion_delayed']
merg['cost_MTOW_weighted']=merg['mid_range_cost']*MTOW_ratio
merg['core_ATFM_cost']=merg['mid_range_cost']*core_h_ratio
merg['other_MTOW_w_cost']=merg['cost_MTOW_weighted']*other_h_ratio
merg['all_ac_avg']=merg['core_ATFM_cost']+merg['other_MTOW_w_cost']
merg['all_ac_avg_delay_w']=merg['all_ac_avg']*merg['proportion_delayed']

#cost calculation
sum_delay_weighted_cost=merg['delay_weighted_cost'].sum()
sum_cost=merg['all_ac_avg_delay_w'].sum()
total_cost=sum_cost*sum_num_ATFM_delayed_flights
cost_ATFM_minute=round(total_cost/total_delay,0)
ATFM_cost_per_flight=total_cost/total_flights

print('Total flights in 2024:', total_flights)
print('Total delayed flights in 2024:', sum_num_ATFM_delayed_flights)
print('Total ATFM minutes of delay in 2024:', total_delay)
print('Total cost (euros):', total_cost)
print('Total cost (million euros):', round(total_cost/1000000),0)
print('ATFM cost per flight delayed:', total_cost/sum_num_ATFM_delayed_flights)
print('ATFM cost per flight:', round(ATFM_cost_per_flight,0))
print('Cost of ATFM minute of delay in 2024:', cost_ATFM_minute)
