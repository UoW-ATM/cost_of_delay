"""Strategic delay cost calculations by flight phase.

This module computes strategic-level cost components (crew, fleet, fuel and
maintenance) for an aircraft type under a given scenario, for each of the
ground/air phases: at gate, taxi and enroute. Individual component costs are
delegated to the ``libs`` helpers and rounded to the nearest 10.
"""

import pandas as pd
import logging
import math
from libs.crew import crew
from libs.fleet import fleet
from libs.fuel import fuel_apu, fuel
from libs.maint_strategic import maint_strategic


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

#functions
def strategic_at_gate_crew(scenario='',ac_type='',data=None,config=None):
	"""Calculates the strategic crew cost.

	The same crew cost is used for the at gate, taxi and enroute phases.

	Args:
		scenario (str): Scenario name used to select the cost case.
		ac_type (str): Aircraft type identifier.
		data (dict): Input datasets. Must contain the key
			``'strategic_crew_data'``.
		config (dict, optional): Configuration parameters. Unused by this
			function; kept for a consistent signature.

	Returns:
		float: Crew cost rounded to the nearest 10.
	"""

	crew_data = data['strategic_crew_data']
	# print('m',fuel_at_gate(ac_type,scenario,fuel_data))


	cost = round(crew(ac_type,scenario,crew_data),-1)


	return cost

def strategic_at_gate_fleet(scenario='',ac_type='',data=None,config=None):
	"""Calculates the strategic fleet cost.

	The same fleet cost is used for the at gate, taxi and enroute phases.

	Args:
		scenario (str): Scenario name used to select the cost case.
		ac_type (str): Aircraft type identifier.
		data (dict): Input datasets. Must contain the key
			``'strategic_fleet_data'``.
		config (dict, optional): Configuration parameters. Unused by this
			function; kept for a consistent signature.

	Returns:
		float: Fleet cost rounded to the nearest 10.
	"""

	fleet_data = data['strategic_fleet_data']
	# print('m',fuel_at_gate(ac_type,scenario,fuel_data))


	cost = round(fleet(ac_type,scenario,fleet_data),-1)


	return cost

def strategic_at_gate_fuel(scenario='',ac_type='',data=None,config=None):
	"""Calculates the strategic fuel cost while at the gate (APU use).

	The fuel cost (EUR/min) returned by ``fuel_apu`` is multiplied by 60 before
	rounding to get EUR/h.

	Args:
		scenario (str): Scenario name used to select the cost case.
		ac_type (str): Aircraft type identifier.
		data (dict): Input datasets.

	Returns:
		float: At-gate fuel cost (EUR/h) rounded to the nearest 10.
	"""


	# print('m',fuel_at_gate(ac_type,scenario,fuel_data))



	cost = round(fuel_apu(scenario=scenario,ac_type=ac_type,data=data,config=config)*60,-1)


	return cost

def strategic_fuel(scenario='',ac_type='',phase='',data=None,config=None):
	"""Calculates the strategic fuel cost for a given flight phase.

	The fuel cost (EUR/min) returned by ``fuel`` is multiplied by 60 before rounding to get EUR/h.

	Args:
		scenario (str): Scenario name used to select the cost case.
		ac_type (str): Aircraft type identifier.
		phase (str): Flight phase, e.g. ``'taxi'`` or ``'enroute'``.
		data (dict): Input datasets.

	Returns:
		float: Fuel cost (EUR/h) for the phase, rounded to the nearest 10.
	"""


	# print('m',fuel_at_gate(ac_type,scenario,fuel_data))



	cost = round(fuel(phase=phase,scenario=scenario,ac_type=ac_type,data=data,config=config)*60,-1)


	return cost



def strategic_maint(scenario='',ac_type='',phase='',data=None,config=None):
	"""Calculates the strategic maintenance cost for a given flight phase.

	Args:
		scenario (str): Scenario name used to select the cost case.
		ac_type (str): Aircraft type identifier.
		phase (str): Flight phase. One of ``'at_gate'``, ``'enroute'`` or
			``'taxi'``. Selects the matching dataset from ``data``.
		data (dict): Input datasets.
		config (dict, optional): Configuration parameters. Unused by this
			function; kept for a consistent signature.

	Returns:
		float: Maintenance cost rounded to the nearest 10.

	Raises:
		UnboundLocalError: If ``phase`` is not one of the supported values.
	"""
	if phase == 'at_gate':
		maint_strategic_data = data['maint_strategic_at_gate_data']
	if phase == 'enroute':
		maint_strategic_data = data['maint_strategic_enroute_data']
	if phase == 'taxi':
		maint_strategic_data = data['maint_strategic_taxi_data']
	# print('m',fuel_at_gate(ac_type,scenario,fuel_data))


	cost = round(maint_strategic(ac_type,scenario,maint_strategic_data),-1)


	return cost

def strategic_at_gate(scenario='',ac_type='',data=None,config=None):
	"""Calculates the total strategic cost for the at gate phase.

	Sums the crew, fleet, fuel (including APU) and maintenance costs and logs
	each component at DEBUG level.

	Args:
		scenario (str): Scenario name used to select the cost case.
		ac_type (str): Aircraft type identifier.
		data (dict): Input datasets required by the component functions.
		config (dict): Configuration parameters, including fuel prices.

	Returns:
		tuple[float, dict]: A tuple ``(cost, cost_components)`` where ``cost``
			is the total rounded to the nearest 10 and ``cost_components`` is
			``{'strategic': {'crew': ..., 'fleet': ..., 'fuel': ...,
			'maint': ...}}``.
	"""



	cost_crew = strategic_at_gate_crew(scenario=scenario,ac_type=ac_type,data=data,config=config)
	cost_fleet = strategic_at_gate_fleet(scenario=scenario,ac_type=ac_type,data=data,config=config)
	cost_fuel = strategic_at_gate_fuel(scenario=scenario,ac_type=ac_type,data=data,config=config)
	cost_maint = strategic_maint(scenario=scenario,ac_type=ac_type,phase='at_gate',data=data,config=config)
	# cost_pax_hard = at_gate_primary_pax_hard(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	# cost_crew = at_gate_primary_crew(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	# cost_maint = at_gate_primary_maint(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	# cost_fuel = at_gate_primary_fuel(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	cost = round(cost_crew+cost_fleet+cost_fuel+cost_maint,-1)

	cost_components = {'strategic':{'crew':cost_crew,'fleet':cost_fleet,'fuel':cost_fuel,'maint':cost_maint}}#'primary':{'pax_soft':cost_pax_soft,'pax_hard':cost_pax_hard,'crew':cost_crew,'maint':cost_maint,'fuel':cost_fuel}}

	# logger.debug('cost_pax_soft')
	log_df('DEBUG',cost_crew,'cost_strategic_at_gate_crew')
	log_df('DEBUG',cost_fleet, 'cost_strategic_at_gate_fleet')
	log_df('DEBUG',cost_fuel, 'cost_strategic_at_gate_fuel')
	log_df('DEBUG',cost_maint, 'cost_strategic_at_gate_maint')


	return cost, cost_components

def strategic_taxi(scenario='',ac_type='',data=None,config=None):
	"""Calculates the total strategic cost for the taxi phase.

	Crew and fleet costs are the same as for the at gate phase. Fuel and
	maintenance costs are specific to taxi. Each component is logged at DEBUG
	level.

	Args:
		scenario (str): Scenario name used to select the cost case.
		ac_type (str): Aircraft type identifier.
		data (dict): Input datasets required by the component functions.
		config (dict): Configuration parameters, including fuel prices.

	Returns:
		tuple[float, dict]: A tuple ``(cost, cost_components)`` where ``cost``
			is the total rounded to the nearest 10 and ``cost_components`` is
			``{'strategic': {'crew': ..., 'fleet': ..., 'fuel': ...,
			'maint': ...}}``.
	"""


	#crew,fleet is the same as for at_gate
	cost_crew = strategic_at_gate_crew(scenario=scenario,ac_type=ac_type,data=data,config=config)
	cost_fleet = strategic_at_gate_fleet(scenario=scenario,ac_type=ac_type,data=data,config=config)
	cost_fuel = strategic_fuel(scenario=scenario,ac_type=ac_type,phase='taxi',data=data,config=config)
	cost_maint = strategic_maint(scenario=scenario,ac_type=ac_type,phase='taxi',data=data,config=config)
	# cost_pax_hard = at_gate_primary_pax_hard(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	# cost_crew = at_gate_primary_crew(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	# cost_maint = at_gate_primary_maint(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	# cost_fuel = at_gate_primary_fuel(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	cost = round(cost_crew+cost_fleet+cost_fuel+cost_maint,-1)

	cost_components = {'strategic':{'crew':cost_crew,'fleet':cost_fleet,'fuel':cost_fuel,'maint':cost_maint}}#'primary':{'pax_soft':cost_pax_soft,'pax_hard':cost_pax_hard,'crew':cost_crew,'maint':cost_maint,'fuel':cost_fuel}}

	# logger.debug('cost_pax_soft')
	log_df('DEBUG',cost_crew,'cost_strategic_taxi_crew')
	log_df('DEBUG',cost_fleet, 'cost_strategic_taxi_fleet')
	log_df('DEBUG',cost_fuel, 'cost_strategic_taxi_fuel')
	log_df('DEBUG',cost_maint, 'cost_strategic_taxi_maint')


	return cost, cost_components

def strategic_enroute(scenario='',ac_type='',data=None,config=None):
	"""Calculates the total strategic cost for the enroute phase.

	Crew and fleet costs are the same as for the at gate phase. Fuel and
	maintenance costs are specific to enroute. Each component is logged at
	DEBUG level.

	Args:
		scenario (str): Scenario name used to select the cost case.
		ac_type (str): Aircraft type identifier.
		data (dict): Input datasets required by the component functions.
		config (dict): Configuration parameters, including fuel prices.

	Returns:
		tuple[float, dict]: A tuple ``(cost, cost_components)`` where ``cost``
			is the total rounded to the nearest 10 and ``cost_components`` is
			``{'strategic': {'crew': ..., 'fleet': ..., 'fuel': ...,
			'maint': ...}}``.
	"""


	#crew,fleet is the same as for at_gate
	cost_crew = strategic_at_gate_crew(scenario=scenario,ac_type=ac_type,data=data,config=config)
	cost_fleet = strategic_at_gate_fleet(scenario=scenario,ac_type=ac_type,data=data,config=config)
	cost_fuel = strategic_fuel(scenario=scenario,ac_type=ac_type,phase='enroute',data=data,config=config)
	cost_maint = strategic_maint(scenario=scenario,ac_type=ac_type,phase='enroute',data=data,config=config)
	# cost_pax_hard = at_gate_primary_pax_hard(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	# cost_crew = at_gate_primary_crew(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	# cost_maint = at_gate_primary_maint(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	# cost_fuel = at_gate_primary_fuel(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	cost = round(cost_crew+cost_fleet+cost_fuel+cost_maint,-1)

	cost_components = {'strategic':{'crew':cost_crew,'fleet':cost_fleet,'fuel':cost_fuel,'maint':cost_maint}}#'primary':{'pax_soft':cost_pax_soft,'pax_hard':cost_pax_hard,'crew':cost_crew,'maint':cost_maint,'fuel':cost_fuel}}

	# logger.debug('cost_pax_soft')
	log_df('DEBUG',cost_crew,'cost_strategic_enroute_crew')
	log_df('DEBUG',cost_fleet, 'cost_strategic_enroute_fleet')
	log_df('DEBUG',cost_fuel, 'cost_strategic_enroute_fuel')
	log_df('DEBUG',cost_maint, 'cost_strategic_enroute_maint')


	return cost, cost_components

def strategic(scenario='',ac_type='',phase='',data=None,config=None):
	"""Calculates the total strategic cost for a given flight phase.

	Dispatches to ``strategic_at_gate``, ``strategic_taxi`` or
	``strategic_enroute`` depending on ``phase``.

	Args:
		scenario (str): Scenario name used to select the cost case.
		ac_type (str): Aircraft type identifier.
		phase (str): Flight phase. One of ``'at_gate'``, ``'taxi'`` or
			``'enroute'``.
		data (dict): Input datasets required by the component functions.
		config (dict): Configuration parameters, including fuel prices.

	Returns:
		tuple[float, dict]: A tuple ``(cost, components)`` where ``cost`` is
			the total strategic cost rounded to the nearest 10 and
			``components`` is the dict of per-component costs
			(``crew``, ``fleet``, ``fuel``, ``maint``) under the
			``'strategic'`` key.

	Raises:
		ValueError: If ``phase`` is not one of the supported values.
	"""
	if phase == 'at_gate':
		cost, components = strategic_at_gate(scenario=scenario,ac_type=ac_type,data=data,config=config)
	elif phase == 'taxi':
		cost, components = strategic_taxi(scenario=scenario,ac_type=ac_type,data=data,config=config)
	elif phase == 'enroute':
		cost, components = strategic_enroute(scenario=scenario,ac_type=ac_type,data=data,config=config)
	else:
		raise ValueError(phase,"phase is not supported for strategic costs.")

	return cost, components
