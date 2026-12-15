"""Tactical arrival management delay cost calculations.

This module computes the cost of an arrival management delay for an aircraft
type under a given scenario. The total is built from primary costs (soft and
hard passenger, crew, maintenance and fuel) plus rotational and
non-rotational costs, which are delegated to the ``libs.tactical_at_gate``
helpers.
"""

import pandas as pd
import logging
import math
from libs.maint_tact import maint_tact_enroute
from libs.tactical_at_gate import at_gate_rotational, at_gate_nonrotational, at_gate_primary_pax_soft, at_gate_primary_pax_hard, at_gate_primary_crew
from libs.fuel import fuel

logger = logging.getLogger(__name__)

def log_df(level, df, header):
	"""Logs a header line followed by the contents of a DataFrame, Series or value.

	DataFrames and Series are written to the logger one line per row of their
	string representation. Any other object is logged as-is.

	Args:
		level (int | str): Logging level, either a numeric level or its name
			(e.g. ``'DEBUG'``).
		df (pandas.DataFrame | pandas.Series | object): Data to log.
		header (str): Header message logged before the data.

	Returns:
		None
	"""
	if isinstance(level, str):
		level = getattr(logging, level)
	logger.log(level, header)
	# print(type(df))
	if isinstance(df, pd.DataFrame) or isinstance(df, pd.Series):
		n_rows = len(df)
		for line in df.head(n_rows).to_string().splitlines():
			logger.log(level, line)
	else:
		logger.log(level, df)

#Primary cost functions
def arr_mgt_primary_maint(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the primary maintenance cost of an arrival management delay.

	The delay is applied to the enroute tactical maintenance cost rate from
	``maint_tact_enroute``. Both delay components are currently equal to
	``delay``, so the result is ``delay`` multiplied by that rate.

	Args:
		scenario (str): Scenario name used to select the cost case.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets required by ``maint_tact_enroute``.
		config (dict): Configuration parameters required by
			``maint_tact_enroute``.

	Returns:
		float: Maintenance cost for the delay.
	"""


	# print('m',maint_tact_arr_mgt(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config))
	delay1 = delay
	delay2 = delay1

	cost = (((delay1*maint_tact_enroute(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config))+(delay2*maint_tact_enroute(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)))/2)


	return cost

def arr_mgt_primary_fuel(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the primary fuel cost of an arrival management delay.

	Uses the ``'arr_mgt'`` phase fuel cost from ``fuel`` multiplied by the
	delay.

	Args:
		scenario (str): Scenario name used to select the cost case.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets. Must contain the key ``'fuel_data'``.
		config (dict): Configuration parameters.

	Returns:
		float: Fuel cost for the delay.
	"""


	phase = 'arr_mgt'

	# print('m',fuel_apu(ac_type,scenario,fuel_price_low,fuel_price_base,fuel_price_high,apu_use,fuel_data))
	delay1 = delay

	cost = delay1*fuel(phase=phase,scenario=scenario,ac_type=ac_type,data=data,config=config)


	return cost

def arr_mgt_primary(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the total primary cost of an arrival management delay.

	Sums the soft passenger, hard passenger, crew, maintenance and fuel costs
	and logs each component at DEBUG level. Passenger and crew costs reuse the
	at gate primary cost functions.

	Args:
		scenario (str): Scenario name used to select the cost case.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets required by the component functions.
		config (dict): Configuration parameters.

	Returns:
		tuple[float, dict]: A tuple ``(cost, cost_components)`` where ``cost``
			is the total rounded to the nearest 10 and ``cost_components`` is
			``{'primary': {'pax_soft': ..., 'pax_hard': ..., 'crew': ...,
			'maint': ..., 'fuel': ...}}``.
	"""


	ntwrk_propn2 = config['parameters']['at_gate']['primary']['ntwrk_propn2']
	cost_pax_soft = at_gate_primary_pax_soft(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	cost_pax_hard = at_gate_primary_pax_hard(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	cost_crew = at_gate_primary_crew(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	cost_maint = arr_mgt_primary_maint(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	cost_fuel = arr_mgt_primary_fuel(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	cost = round(cost_pax_soft + cost_pax_hard + cost_crew + cost_maint + cost_fuel,-1)

	cost_components = {'primary':{'pax_soft':cost_pax_soft,'pax_hard':cost_pax_hard,'crew':cost_crew,'maint':cost_maint,'fuel':cost_fuel}}

	# logger.debug('cost_pax_soft')
	log_df('DEBUG',cost_pax_soft,'cost_arr_mgt_primary_pax_soft')
	log_df('DEBUG',cost_pax_hard, 'cost_arr_mgt_primary_pax_hard')
	log_df('DEBUG',cost_crew, 'cost_arr_mgt_primary_crew')
	log_df('DEBUG',cost_maint, 'cost_arr_mgt_primary_maint')
	log_df('DEBUG',cost_fuel, 'cost_arr_mgt_primary_fuel')

	return cost, cost_components

#Grand total
def arr_mgt(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the grand total cost (EUR/min) of an arrival management delay.

	Combines the primary cost with the rotational and non-rotational costs
	from the at gate tactical functions, and merges all of their component
	breakdowns into a single dict.

	Args:
		scenario (str): Scenario name used to select the cost case.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets required by the component functions.
		config (dict): Configuration parameters required by the component
			functions.

	Returns:
		tuple[float, dict]: A tuple ``(cost, cost_components)`` where ``cost``
			is the grand total rounded to the nearest 10 and
			``cost_components`` merges the primary, rotational and
			non-rotational component dicts.
	"""

	cost_primary, components_primary = arr_mgt_primary(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)

	cost_rotational, components_rotational = at_gate_rotational(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	cost_nonrotational, components_nonrotational = at_gate_nonrotational(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)

	cost_components = {}
	cost_components.update(components_primary)
	cost_components.update(components_rotational)
	cost_components.update(components_nonrotational)

	cost = round(cost_primary + cost_rotational + cost_nonrotational,-1)

	return cost, cost_components
