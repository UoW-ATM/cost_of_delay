"""Tactical at gate delay cost calculations.

This module computes the cost of an at gate delay for an aircraft type under a
given scenario (``'low'``, ``'base'`` or ``'high'``). The grand total is built
from three groups of costs:

* Primary costs: soft passenger, hard passenger, crew, maintenance and fuel
  costs of the delay itself.
* Rotational costs: costs of the reactionary delay on subsequent
  flights of the same aircraft type, split into narrowbody and widebody.
* Non-rotational costs: costs of non-rotational reactionary effects on other flights, averaged
  across all aircraft types weighted by their share of delay and flights.

Cost-rate lookups are delegated to the ``libs`` helper modules. Final totals
are rounded to the nearest 10 where noted.
"""

import pandas as pd
import logging
import math
from libs.fuel import fuel_apu
from libs.pax_soft import pax_soft
from libs.pax_soft import logit_function
from libs.pax_hard import pax_hard
from libs.crew import crew
from libs.maint_tact import maint_tact_at_gate
from libs.rotational import rotational_function
from libs.rotational import rotational_cap
from libs.rotational import W_base_split
from libs.inflation import inflation_function
from libs.general_tools import body_type
from libs.delay_and_flight import delay_and_flight_function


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

def at_gate_primary_pax_soft(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the primary soft passenger cost of an at gate delay.

	Multiplies the delay by the soft passenger rate from ``pax_soft``, the
	passenger cost for the aircraft type and scenario, and the network
	proportion. Both delay legs are currently equal, so the averaging reduces
	to ``delay * pax_soft``.

	Args:
		scenario (str): Scenario name: ``'low'``, ``'base'`` or ``'high'``.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets.
		config (dict): Configuration parameters.

	Returns:
		float: Soft passenger cost for the delay.
	"""

	pax_onboard_master = data['pax_onboard_master']
	pax_soft_data = data['pax_soft_data']
	ntwrk_propn = config['parameters']['at_gate']['primary']['ntwrk_propn']

	#print('pax_onboard_master',pax_onboard_master)
	pax_onboard_master_cost = pax_onboard_master.loc[ac_type,scenario]
	# print('pax_onboard_master_cost',pax_onboard_master_cost)
	pax_soft1 = pax_soft(scenario,delay,pax_soft_data)
	pax_soft2 = pax_soft1
	delay1 = delay
	delay2 = delay1

	cost = (((delay1*pax_soft1)+(delay2*pax_soft2))/2)*pax_onboard_master_cost*ntwrk_propn


	return cost

def at_gate_primary_pax_hard(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the primary hard passenger cost of an at gate delay.

	Multiplies the delay by the hard passenger rate from ``pax_hard``, the
	passenger cost for the aircraft type and scenario, and the network
	proportion. Both delay legs are currently equal, so the averaging reduces
	to ``delay * pax_hard``.

	Args:
		scenario (str): Scenario name: ``'low'``, ``'base'`` or ``'high'``.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets.
		config (dict): Configuration parameters.

	Returns:
		float: Hard passenger cost for the delay.
	"""

	pax_onboard_master = data['pax_onboard_master']
	pax_hard_data = data['pax_hard_data']
	ntwrk_propn2 = config['parameters']['at_gate']['primary']['ntwrk_propn2']

	# print('pax_onboard_master',pax_onboard_master)
	pax_onboard_master_cost = pax_onboard_master.loc[ac_type,scenario]
	# print('pax_onboard_master_cost',pax_onboard_master_cost)
	pax_hard1 = pax_hard(scenario,delay,pax_hard_data)
	pax_hard2 = pax_hard1
	delay1 = delay
	delay2 = delay1

	cost = (((delay1*pax_hard1)+(delay2*pax_hard2))/2)*pax_onboard_master_cost*ntwrk_propn2


	return cost

def at_gate_primary_crew(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the primary crew cost of an at gate delay.

	Multiplies the delay by the crew cost rate from ``crew``. Both delay legs
	are currently equal, so the averaging reduces to ``delay * crew``.

	Args:
		scenario (str): Scenario name: ``'low'``, ``'base'`` or ``'high'``.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets.
		config (dict): Configuration parameters. Unused by this function; kept for a
			consistent signature.

	Returns:
		float: Crew cost for the delay.
	"""

	crew_data = data['crew_data']

	delay1 = delay
	delay2 = delay1

	cost = (((delay1*crew(ac_type,scenario,crew_data))+(delay2*crew(ac_type,scenario,crew_data)))/2)


	return cost

def at_gate_primary_maint(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the primary maintenance cost of an at gate delay.

	Multiplies the delay by the at gate tactical maintenance cost rate from
	``maint_tact_at_gate``. Both delay legs are currently equal, so the
	averaging reduces to ``delay`` times that rate.

	Args:
		scenario (str): Scenario name: ``'low'``, ``'base'`` or ``'high'``.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets.
		config (dict): Configuration parameters required by ``maint_tact_at_gate``.

	Returns:
		float: Maintenance cost for the delay.
	"""

	maint_tact_at_gate_data = data['maint_tact_at_gate_data']
	# print('m',maint_tact_at_gate(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config))
	delay1 = delay
	delay2 = delay1

	cost = (((delay1*maint_tact_at_gate(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config))+(delay2*maint_tact_at_gate(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)))/2)


	return cost

def at_gate_primary_fuel(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the primary fuel cost of an at gate delay, including APU use.

	Multiplies the delay by the fuel and APU cost rate from ``fuel_apu``.

	Args:
		scenario (str): Scenario name: ``'low'``, ``'base'`` or ``'high'``.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets.
		config (dict): Configuration parameters.

	Returns:
		float: Fuel cost for the delay.
	"""


	# print('m',fuel_apu(scenario=scenario,ac_type=ac_type,data=data,config=config))
	delay1 = delay

	cost = delay1*fuel_apu(scenario=scenario,ac_type=ac_type,data=data,config=config)


	return cost

def at_gate_primary(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the total primary cost of an at gate delay.

	Sums the soft passenger, hard passenger, crew, maintenance and fuel costs
	and logs each component at DEBUG level.

	Args:
		scenario (str): Scenario name: ``'low'``, ``'base'`` or ``'high'``.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets required by the component functions.
		config (dict): Configuration parameters required by the component functions.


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
	cost_maint = at_gate_primary_maint(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	cost_fuel = at_gate_primary_fuel(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	cost = round(cost_pax_soft + cost_pax_hard + cost_crew + cost_maint + cost_fuel,-1)

	cost_components = {'primary':{'pax_soft':cost_pax_soft,'pax_hard':cost_pax_hard,'crew':cost_crew,'maint':cost_maint,'fuel':cost_fuel}}

	logger.debug('cost_pax_soft')
	log_df('DEBUG',cost_pax_soft,'cost_at_gate_primary_pax_soft')
	log_df('DEBUG',cost_pax_hard, 'cost_at_gate_primary_pax_hard')
	log_df('DEBUG',cost_crew, 'cost_at_gate_primary_crew')
	log_df('DEBUG',cost_maint, 'cost_at_gate_primary_maint')
	log_df('DEBUG',cost_fuel, 'cost_at_gate_primary_fuel')

	return cost, cost_components
#Rotational costs

def rotational_minutes(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates rotational (reactionary) delay minutes by body type.

	For narrowbody and widebody aircraft the rotational minutes are
	``delay * (((delay * m) + c) - 1) * rotational_reactionary_multiplier``,
	capped at the narrowbody or widebody cap respectively. The coefficients
	come from ``rotational_function`` and the caps from ``rotational_cap``.

	For the ``'base'`` scenario the widebody minutes are split into two parts
	using ``W_base_split``. For ``'low'`` and ``'high'`` the second widebody
	value is ``None``.

	Note:
		Prints a debug line to stdout when called.

	Args:
		scenario (str): Scenario name: ``'low'``, ``'base'`` or ``'high'``.
		ac_type (str): Aircraft type identifier. Unused by this function.
		delay (int | float): Delay duration.
		data (dict, optional): Unused by this function; kept for a consistent
			signature.
		config (dict, optional): Unused by this function; kept for a
			consistent signature.

	Returns:
		tuple[float, float, float | None]: A tuple ``(rot_N, rot_W1, rot_W2)``
			of narrowbody minutes, first widebody part and second widebody part.
			If ``scenario`` is not recognised, an error is logged and ``None``
			is returned.
	"""

	rotational_reactionary_multiplier, non_rotational_reactionary_multiplier, m, c = rotational_function(config=config)
	narrowbody_cap, widebody_cap = rotational_cap(config=config)
	W_base_split1, W_base_split2 = W_base_split(config=config)
	print('xx',delay, m)
	rot_N = min((delay*((((delay*m)+c)-1)*(rotational_reactionary_multiplier))),narrowbody_cap)
	rot_W1 = min((delay*((((delay*m)+c)-1)*(rotational_reactionary_multiplier))),widebody_cap)
	rot_W2 = None

	if scenario == 'low':

		return rot_N, rot_W1, rot_W2

	elif scenario == 'base':

		rot_W2 = rot_W1 * W_base_split2
		rot_W1 = rot_W1 * W_base_split1


		return rot_N, rot_W1, rot_W2

	elif scenario == 'high':


		return rot_N, rot_W1, rot_W2

	else:
		logger.error('Undefined scenario')



def at_gate_rotational_pax_soft(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the rotational soft passenger cost of an at gate delay.

	Uses the rotational minutes ``rot_N``, ``rot_W1`` and ``rot_W2`` stored in
	``data`` (set by ``at_gate_rotational`` or ``at_gate_nonrotational``). The
	cost scales the passenger cost by the rotational minutes, the scenario
	parameter, network proportion, inflation, euro scalar and a logit function
	of the rotational minutes relative to the scenario baseline. For widebody
	aircraft in the ``'base'`` scenario the two widebody parts are costed
	separately and summed.

	Note:
		Prints a debug line to stdout when called.

	Args:
		scenario (str): Scenario name: ``'low'``, ``'base'`` or ``'high'``.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets.
		config (dict): Configuration parameters. 

	Returns:
		float: Rotational soft passenger cost.

	Raises:
		UnboundLocalError: If ``scenario`` or the aircraft body type is not
			recognised.
	"""

	ac_types = data['ac_types']
	pax_onboard_master = data['pax_onboard_master']

	rot_N = data['rot_N']
	rot_W1 = data['rot_W1']
	rot_W2 = data['rot_W2']

	log_df('DEBUG',rot_N,'rot_N')
	log_df('DEBUG',rot_W1,'rot_W1')
	log_df('DEBUG',rot_W2,'rot_W2')

	k = config['parameters']['at_gate']['rotational']['pax_soft']['k']
	a = config['parameters']['at_gate']['rotational']['pax_soft']['a']
	b = config['parameters']['at_gate']['rotational']['pax_soft']['b']
	c = config['parameters']['at_gate']['rotational']['pax_soft']['c']
	k_prime = config['parameters']['at_gate']['rotational']['pax_soft']['k_prime']

	print('body_type','widebody' == body_type(ac_type,ac_types))
	pax_onboard_master_cost = pax_onboard_master.loc[ac_type,scenario]
	ntwrk_propn = config['parameters']['at_gate']['rotational']['pax_soft']['ntwrk_propn']
	euro_scalar = config['parameters']['at_gate']['rotational']['pax_soft']['euro_scalar']
	inflation_coeff = config['parameters']['at_gate']['rotational']['pax_soft']['inflation_coeff']

	inflation_value = inflation_coeff*inflation_function(config=config)

	if scenario == 'low':
		N_rot = config['parameters']['at_gate']['rotational']['N_rot_low']
		W_rot = config['parameters']['at_gate']['rotational']['W_rot_low']
		param = config['parameters']['at_gate']['rotational']['pax_soft']['param_low']

		if body_type(ac_type,ac_types) == 'narrowbody':
			logit_function_value = logit_function(k,a,b,c,k_prime,rot_N/N_rot)

			cost = pax_onboard_master_cost * N_rot * (rot_N/N_rot) * param * ntwrk_propn * inflation_value * euro_scalar * logit_function_value

		elif body_type(ac_type,ac_types) == 'widebody':
			logit_function_value = logit_function(k,a,b,c,k_prime,rot_W1/W_rot)
			cost = pax_onboard_master_cost * W_rot * (rot_W1/W_rot) * param * ntwrk_propn * inflation_value * euro_scalar * logit_function_value

	if scenario == 'base':
		N_rot = config['parameters']['at_gate']['rotational']['N_rot_base']
		W_rot = config['parameters']['at_gate']['rotational']['W_rot_base']
		param = config['parameters']['at_gate']['rotational']['pax_soft']['param_base']

		if body_type(ac_type,ac_types) == 'narrowbody':
			logit_function_value = logit_function(k,a,b,c,k_prime,rot_N/N_rot)

			cost = pax_onboard_master_cost * N_rot * (rot_N/N_rot) * param * ntwrk_propn * inflation_value * euro_scalar * logit_function_value

		elif body_type(ac_type,ac_types) == 'widebody':
			logit_function_value1 = logit_function(k,a,b,c,k_prime,rot_W1/1)
			logit_function_value2 = logit_function(k,a,b,c,k_prime,rot_W2/1)
			cost = (pax_onboard_master_cost * rot_W1 * param * ntwrk_propn * inflation_value * euro_scalar * logit_function_value1) + (pax_onboard_master_cost * rot_W2 * param * ntwrk_propn * inflation_value * euro_scalar * logit_function_value2)

	if scenario == 'high':
		N_rot = config['parameters']['at_gate']['rotational']['N_rot_high']
		W_rot = config['parameters']['at_gate']['rotational']['W_rot_high']
		param = config['parameters']['at_gate']['rotational']['pax_soft']['param_high']

		if body_type(ac_type,ac_types) == 'narrowbody':
			logit_function_value = logit_function(k,a,b,c,k_prime,rot_N/N_rot)

			cost = pax_onboard_master_cost * N_rot * (rot_N/N_rot) * param * ntwrk_propn * inflation_value * euro_scalar * logit_function_value

		elif body_type(ac_type,ac_types) == 'widebody':
			logit_function_value = logit_function(k,a,b,c,k_prime,rot_W1/W_rot)
			cost = pax_onboard_master_cost * W_rot * (rot_W1/W_rot) * param * ntwrk_propn * inflation_value * euro_scalar * logit_function_value

	return cost

def at_gate_rotational_pax_hard(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the rotational hard passenger cost of an at gate delay.

	Uses the rotational minutes ``rot_N``, ``rot_W1`` and ``rot_W2`` stored in
	``data``. The cost follows a power-law form
	``constant * (minutes / baseline) ** power`` scaled by the passenger cost
	and an inflation value. For widebody aircraft in the ``'base'`` scenario
	the two widebody parts are costed separately and summed.

	Args:
		scenario (str): Scenario name: ``'low'``, ``'base'`` or ``'high'``.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets.
		config (dict): Configuration parameters. 

	Returns:
		float: Rotational hard passenger cost.

	Raises:
		UnboundLocalError: If ``scenario`` or the aircraft body type is not
			recognised.
	"""

	ac_types = data['ac_types']
	pax_onboard_master = data['pax_onboard_master']
	rot_N = data['rot_N']
	rot_W1 = data['rot_W1']
	rot_W2 = data['rot_W2']

	pax_onboard_master_cost = pax_onboard_master.loc[ac_type,scenario]


	if scenario == 'low':
		constant = config['parameters']['at_gate']['rotational']['pax_hard']['constant_low']
		power = config['parameters']['at_gate']['rotational']['pax_hard']['power_low']
		N_rot = config['parameters']['at_gate']['rotational']['N_rot_low']
		W_rot = config['parameters']['at_gate']['rotational']['W_rot_low']
		inflation_coeff = config['parameters']['at_gate']['rotational']['pax_hard']['inflation_coeff_low']

		inflation_value = inflation_coeff*inflation_function(config=config)

		if body_type(ac_type,ac_types) == 'narrowbody':
			cost = pax_onboard_master_cost*N_rot*(rot_N/N_rot)*(constant*((rot_N/N_rot)**power))*inflation_value

		elif body_type(ac_type,ac_types) == 'widebody':
			cost = pax_onboard_master_cost*W_rot*(rot_W1/W_rot)*(constant*((rot_W1/W_rot)**power))*inflation_value


	if scenario == 'base':
		constant = config['parameters']['at_gate']['rotational']['pax_hard']['constant_base']
		power = config['parameters']['at_gate']['rotational']['pax_hard']['power_base']
		N_rot = config['parameters']['at_gate']['rotational']['N_rot_base']
		W_rot = config['parameters']['at_gate']['rotational']['W_rot_base']
		inflation_coeff = config['parameters']['at_gate']['rotational']['pax_hard']['inflation_coeff_base']

		inflation_value = inflation_coeff*inflation_function(config=config)

		if body_type(ac_type,ac_types) == 'narrowbody':
			cost = pax_onboard_master_cost*N_rot*(rot_N/N_rot)*(constant*((rot_N/N_rot)**power))*inflation_value

		elif body_type(ac_type,ac_types) == 'widebody':
			cost = pax_onboard_master_cost*rot_W1*(constant*((rot_W1)**power))*inflation_value + pax_onboard_master_cost*rot_W2*(constant*((rot_W2)**power))*inflation_value

	if scenario == 'high':
		constant = config['parameters']['at_gate']['rotational']['pax_hard']['constant_high']
		power = config['parameters']['at_gate']['rotational']['pax_hard']['power_high']
		N_rot = config['parameters']['at_gate']['rotational']['N_rot_high']
		W_rot = config['parameters']['at_gate']['rotational']['W_rot_high']
		inflation_coeff = config['parameters']['at_gate']['rotational']['pax_hard']['inflation_coeff_high']

		inflation_value = inflation_coeff*inflation_function(config=config)

		if body_type(ac_type,ac_types) == 'narrowbody':
			cost = pax_onboard_master_cost*N_rot*(rot_N/N_rot)*(constant*((rot_N/N_rot)**power))*inflation_value

		elif body_type(ac_type,ac_types) == 'widebody':
			cost = pax_onboard_master_cost*W_rot*(rot_W1/W_rot)*(constant*((rot_W1/W_rot)**power))*inflation_value





	return cost

def at_gate_rotational_maint(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the rotational maintenance cost of an at gate delay.

	Determines the rotational excess over the primary delay for the aircraft
	body type (limited by the narrowbody or widebody cap) and multiplies it by
	the at gate tactical maintenance cost rate from ``maint_tact_at_gate``.
	Uses ``rot_N``, ``rot_W1`` and ``rot_W2`` stored in ``data``.

	Args:
		scenario (str): Scenario name: ``'low'``, ``'base'`` or ``'high'``.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets.
		config (dict): Configuration parameters.

	Returns:
		float: Rotational maintenance cost.

	Raises:
		UnboundLocalError: If ``scenario`` is not recognised.
	"""

	ac_types = data['ac_types']
	rot_N = data['rot_N']
	rot_W1 = data['rot_W1']
	rot_W2 = data['rot_W2']

	narrowbody_cap, widebody_cap = rotational_cap(config=config)

	if scenario == 'low':

		N_rot = config['parameters']['at_gate']['rotational']['N_rot_low']
		W_rot = config['parameters']['at_gate']['rotational']['W_rot_low']

		if body_type(ac_type,ac_types) == 'narrowbody':

			if rot_N>=narrowbody_cap:
				rot_XS_over_prim = (narrowbody_cap/N_rot)
			else:
				rot_XS_over_prim = max(((rot_N/N_rot)-delay),0)


		elif body_type(ac_type,ac_types) == 'widebody':
			if rot_W1>=widebody_cap:
				rot_XS_over_prim = (widebody_cap/W_rot)
			else:
				rot_XS_over_prim = max(((rot_W1/W_rot)-delay),0)

		cost = rot_XS_over_prim * maint_tact_at_gate(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)

	elif scenario == 'base':

		N_rot = config['parameters']['at_gate']['rotational']['N_rot_base']
		W_rot = config['parameters']['at_gate']['rotational']['W_rot_base']

		if body_type(ac_type,ac_types) == 'narrowbody':

			if rot_N>=narrowbody_cap:
				rot_XS_over_prim = (narrowbody_cap/N_rot)
			else:
				rot_XS_over_prim = max(((rot_N/N_rot)-delay),0)


		elif body_type(ac_type,ac_types) == 'widebody':
			W_base_split1, W_base_split2 = W_base_split(config=config)

			if rot_W1>=(widebody_cap*W_base_split1):
				rot_XS_over_prim = (widebody_cap*W_base_split1)
			else:
				rot_XS_over_prim = max((max(rot_W1,rot_W2)-delay),0)

		cost = rot_XS_over_prim * maint_tact_at_gate(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)

	if scenario == 'high':

		N_rot = config['parameters']['at_gate']['rotational']['N_rot_high']
		W_rot = config['parameters']['at_gate']['rotational']['W_rot_high']

		if body_type(ac_type,ac_types) == 'narrowbody':

			if rot_N>=narrowbody_cap:
				rot_XS_over_prim = (narrowbody_cap/N_rot)
			else:
				rot_XS_over_prim = max(((rot_N/N_rot)-delay),0)


		elif body_type(ac_type,ac_types) == 'widebody':
			if rot_W1>=widebody_cap:
				rot_XS_over_prim = (widebody_cap/W_rot)
			else:
				rot_XS_over_prim = max(((rot_W1/W_rot)-delay),0)

		cost = rot_XS_over_prim * maint_tact_at_gate(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)

	return cost

def at_gate_rotational_crew(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the rotational crew cost of an at gate delay.

	The cost is the crew cost rate from ``crew`` times the rotational minutes
	for the aircraft body type. It is zero for the ``'low'`` scenario. Uses
	``rot_N``, ``rot_W1`` and ``rot_W2`` stored in ``data``.

	Args:
		scenario (str): Scenario name: ``'low'``, ``'base'`` or ``'high'``.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets.
		config (dict): Configuration parameters. Unused by this function; kept for a
			consistent signature.

	Returns:
		float: Rotational crew cost.

	Raises:
		UnboundLocalError: If ``scenario`` or the aircraft body type is not
			recognised.
	"""

	ac_types = data['ac_types']
	crew_data = data['crew_data']
	rot_N = data['rot_N']
	rot_W1 = data['rot_W1']
	rot_W2 = data['rot_W2']

	narrowbody_cap, widebody_cap = rotational_cap(config=config)

	if scenario == 'low':
		cost = crew(ac_type,scenario,crew_data)*0


	elif scenario == 'base':
		W = (rot_W1 + rot_W2)*0.5
		if rot_N>=narrowbody_cap:
			rot_N1 = narrowbody_cap*0.5
			rot_N2 = narrowbody_cap*0.5
		else:
			rot_N1 = (rot_N*0.5)-delay
			rot_N2 = (rot_N*0.5)

		if body_type(ac_type,ac_types) == 'narrowbody':
			cost = crew(ac_type,scenario,crew_data)*((rot_N1+rot_N2)*0.5)
		elif body_type(ac_type,ac_types) == 'widebody':
			cost = crew(ac_type,scenario,crew_data)*W

	elif scenario == 'high':

		if rot_N>=narrowbody_cap:
			rot_N_prim = narrowbody_cap

		else:
			rot_N_prim = rot_N-delay

		if body_type(ac_type,ac_types) == 'narrowbody':
			cost = crew(ac_type,scenario,crew_data)*rot_N_prim
		elif body_type(ac_type,ac_types) == 'widebody':
			cost = crew(ac_type,scenario,crew_data)*rot_W1


	return max(cost,0)

def at_gate_rotational_fuel(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the rotational fuel cost of an at gate delay, including APU use.

	Determines the rotational excess over the primary delay for the aircraft
	body type (limited by the narrowbody or widebody cap) and multiplies it by
	the fuel and APU cost rate from ``fuel_apu``. It is zero for the ``'low'``
	scenario. Uses ``rot_N``, ``rot_W1`` and ``rot_W2`` stored in ``data``.

	Args:
		scenario (str): Scenario name: ``'low'``, ``'base'`` or ``'high'``.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets.
		config (dict): Configuration parameters.

	Returns:
		float: Rotational fuel cost.

	Raises:
		UnboundLocalError: If ``scenario`` is not recognised.
	"""

	ac_types = data['ac_types']

	rot_N = data['rot_N']
	rot_W1 = data['rot_W1']
	rot_W2 = data['rot_W2']

	narrowbody_cap, widebody_cap = rotational_cap(config=config)

	if scenario == 'low':


		rot_XS_over_prim = 0

		cost = rot_XS_over_prim * fuel_apu(scenario=scenario,ac_type=ac_type,data=data,config=config)

	elif scenario == 'base':

		N_rot = config['parameters']['at_gate']['rotational']['N_rot_base']
		W_rot = config['parameters']['at_gate']['rotational']['W_rot_base']

		if body_type(ac_type,ac_types) == 'narrowbody':

			if rot_N>=narrowbody_cap:
				rot_XS_over_prim = (narrowbody_cap/N_rot)
			else:
				rot_XS_over_prim = max(((rot_N/N_rot)-delay),0)


		elif body_type(ac_type,ac_types) == 'widebody':
			W_base_split1, W_base_split2 = W_base_split(config=config)

			if rot_W1>=(widebody_cap*W_base_split1):
				rot_XS_over_prim = (widebody_cap*W_base_split1)
			else:
				rot_XS_over_prim = max((max(rot_W1,rot_W2)-delay),0)

		cost = rot_XS_over_prim * fuel_apu(scenario=scenario,ac_type=ac_type,data=data,config=config)

	if scenario == 'high':

		N_rot = config['parameters']['at_gate']['rotational']['N_rot_high']
		W_rot = config['parameters']['at_gate']['rotational']['W_rot_high']

		if body_type(ac_type,ac_types) == 'narrowbody':

			if rot_N>=narrowbody_cap:
				rot_XS_over_prim = (narrowbody_cap/N_rot)
			else:
				rot_XS_over_prim = max(((rot_N/N_rot)-delay),0)


		elif body_type(ac_type,ac_types) == 'widebody':
			if rot_W1>=widebody_cap:
				rot_XS_over_prim = (widebody_cap/W_rot)
			else:
				rot_XS_over_prim = max(((rot_W1/W_rot)-delay),0)

		cost = rot_XS_over_prim * fuel_apu(scenario=scenario,ac_type=ac_type,data=data,config=config)

	return cost

def at_gate_rotational(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the total rotational cost of an at gate delay.

	Computes the rotational minutes with ``rotational_minutes`` and stores them
	in ``data`` under ``'rot_N'``, ``'rot_W1'`` and ``'rot_W2'`` for the
	component functions to use. Then sums the soft passenger, hard passenger,
	crew and maintenance costs and logs each component at DEBUG level.

	Note:
		This function modifies ``data`` in place.

		The fuel cost is still calculated and logged at DEBUG level, but it is
		excluded from both the returned total (the ``+cost_fuel`` term is
		commented out in the code) and from ``cost_components``.

	Args:
		scenario (str): Scenario name: ``'low'``, ``'base'`` or ``'high'``.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets required by the component functions. Updated in
			place with ``'rot_N'``, ``'rot_W1'`` and ``'rot_W2'``.
		config (dict): Configuration parameters required by the component functions.

	Returns:
		tuple[float, dict]: A tuple ``(cost, cost_components)`` where ``cost``
			is the rotational total (not rounded) and ``cost_components`` is
			``{'rotational': {'pax_soft': ..., 'pax_hard': ..., 'crew': ...,
			'maint': ...}}``.
	"""

	rot_N, rot_W1, rot_W2 = rotational_minutes(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	data['rot_N'] = rot_N
	data['rot_W1'] = rot_W1
	data['rot_W2'] = rot_W2

	cost_pax_soft = at_gate_rotational_pax_soft(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	cost_pax_hard = at_gate_rotational_pax_hard(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	cost_crew = at_gate_rotational_crew(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	cost_maint = at_gate_rotational_maint(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	cost_fuel = at_gate_rotational_fuel(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)

	cost_components = {'rotational':{'pax_soft':cost_pax_soft,'pax_hard':cost_pax_hard,'crew':cost_crew,'maint':cost_maint}}

	log_df('DEBUG',cost_pax_soft,'cost_at_gate_rotational_pax_soft')
	log_df('DEBUG',cost_pax_hard,'cost_at_gate_rotational_pax_hard')
	log_df('DEBUG',cost_crew,'cost_at_gate_rotational_crew')
	log_df('DEBUG',cost_maint,'cost_at_gate_rotational_maint')
	log_df('DEBUG',cost_fuel,'cost_at_gate_rotational_fuel')

	cost = cost_pax_soft+cost_pax_hard+cost_crew+cost_maint#+cost_fuel

	return cost, cost_components

#Non Rotational

def at_gate_nonrotational_pax_soft(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the non-rotational soft passenger cost of an at gate delay.

	Non-rotational minutes are
	``(((delay * m) + c) - 1) * delay * non_rotational_reactionary_multiplier``
	using the coefficients from ``rotational_function``. The cost scales the
	passenger cost by those minutes, the scenario parameter, network
	proportion, inflation, euro scalar and a logit function of the minutes
	relative to ``gen_rot``. Rotational soft passenger parameters are reused.

	Args:
		scenario (str): Scenario name: ``'low'``, ``'base'`` or ``'high'``.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets.
		config (dict): Configuration parameters.

	Returns:
		float: Non-rotational soft passenger cost.

	Raises:
		UnboundLocalError: If ``scenario`` is not recognised.
	"""

	ac_types = data['ac_types']
	pax_onboard_master = data['pax_onboard_master']
	ntwrk_propn = config['parameters']['at_gate']['nonrotational']['ntwrk_propn']
	gen_rot = config['parameters']['at_gate']['nonrotational']['gen_rot']


	rotational_reactionary_multiplier, non_rotational_reactionary_multiplier, m, c = rotational_function(config=config)

	N_rot = (((delay*m)+c)-1)*delay*non_rotational_reactionary_multiplier
	W_rot = (((delay*m)+c)-1)*delay*non_rotational_reactionary_multiplier

	pax_onboard_master_cost = pax_onboard_master.loc[ac_type,scenario]

	k = config['parameters']['at_gate']['rotational']['pax_soft']['k']
	a = config['parameters']['at_gate']['rotational']['pax_soft']['a']
	b = config['parameters']['at_gate']['rotational']['pax_soft']['b']
	c = config['parameters']['at_gate']['rotational']['pax_soft']['c']
	k_prime = config['parameters']['at_gate']['rotational']['pax_soft']['k_prime']


	euro_scalar = config['parameters']['at_gate']['rotational']['pax_soft']['euro_scalar']
	inflation_coeff = config['parameters']['at_gate']['rotational']['pax_soft']['inflation_coeff']
	inflation_value = inflation_coeff*inflation_function(config=config)

	if scenario == 'low':

		param = config['parameters']['at_gate']['rotational']['pax_soft']['param_low']
	elif scenario == 'base':

		param = config['parameters']['at_gate']['rotational']['pax_soft']['param_base']
	elif scenario == 'high':

		param = config['parameters']['at_gate']['rotational']['pax_soft']['param_high']

	logit_function_value = logit_function(k,a,b,c,k_prime,N_rot/gen_rot)

	cost = pax_onboard_master_cost *gen_rot*(N_rot/gen_rot) * param * ntwrk_propn * inflation_value * euro_scalar * logit_function_value

	return cost

def at_gate_nonrotational_pax_hard(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the non-rotational hard passenger cost of an at gate delay.

	Non-rotational minutes are
	``(((delay * m) + c) - 1) * delay * non_rotational_reactionary_multiplier``
	using the coefficients from ``rotational_function``. The cost follows a
	power-law form ``constant * (minutes / gen_rot) ** power`` scaled by the
	passenger cost and an inflation value. Rotational hard passenger
	parameters are reused.

	Args:
		scenario (str): Scenario name: ``'low'``, ``'base'`` or ``'high'``.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets.
		config (dict): Configuration parameters.

	Returns:
		float: Non-rotational hard passenger cost.

	Raises:
		UnboundLocalError: If ``scenario`` is not recognised.
	"""

	ac_types = data['ac_types']
	pax_onboard_master = data['pax_onboard_master']
	gen_rot = config['parameters']['at_gate']['nonrotational']['gen_rot']

	rotational_reactionary_multiplier, non_rotational_reactionary_multiplier, m, c = rotational_function(config=config)

	N_rot = (((delay*m)+c)-1)*delay*non_rotational_reactionary_multiplier
	W_rot = (((delay*m)+c)-1)*delay*non_rotational_reactionary_multiplier #not used

	pax_onboard_master_cost = pax_onboard_master.loc[ac_type,scenario]


	if scenario == 'low':
		constant = config['parameters']['at_gate']['rotational']['pax_hard']['constant_low']
		power = config['parameters']['at_gate']['rotational']['pax_hard']['power_low']

		inflation_coeff = config['parameters']['at_gate']['rotational']['pax_hard']['inflation_coeff_low']

		inflation_value = inflation_coeff*inflation_function(config=config)






	if scenario == 'base':
		constant = config['parameters']['at_gate']['rotational']['pax_hard']['constant_base']
		power = config['parameters']['at_gate']['rotational']['pax_hard']['power_base']

		inflation_coeff = config['parameters']['at_gate']['rotational']['pax_hard']['inflation_coeff_base']

		inflation_value = inflation_coeff*inflation_function(config=config)


	if scenario == 'high':
		constant = config['parameters']['at_gate']['rotational']['pax_hard']['constant_high']
		power = config['parameters']['at_gate']['rotational']['pax_hard']['power_high']

		inflation_coeff = config['parameters']['at_gate']['rotational']['pax_hard']['inflation_coeff_high']

		inflation_value = inflation_coeff*inflation_function(config=config)


	# print('x',pax_onboard_master_cost,gen_rot,N_rot,non_rotational_reactionary_multiplier,m,c)
	cost = pax_onboard_master_cost*gen_rot*(N_rot/gen_rot)*(constant*((N_rot/gen_rot)**power))*inflation_value




	return cost

def at_gate_nonrotational_crew(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the non-rotational crew cost of an at gate delay.

	Scales the rotational crew cost by the ratio of the non-rotational to the
	rotational reactionary multiplier. The result is floored at zero.

	Args:
		scenario (str): Scenario name: ``'low'``, ``'base'`` or ``'high'``.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets.
		config (dict): Configuration parameters required by ``at_gate_rotational_crew``.

	Returns:
		float: Non-rotational crew cost, never below zero.
	"""

	ac_types = data['ac_types']
	crew_data = data['crew_data']
	rot_N = data['rot_N']
	rot_W1 = data['rot_W1']
	rot_W2 = data['rot_W2']

	rot_cost_crew = at_gate_rotational_crew(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	rotational_reactionary_multiplier, non_rotational_reactionary_multiplier, m, c = rotational_function(config=config)
	n_rot_rot_mins = non_rotational_reactionary_multiplier/rotational_reactionary_multiplier

	cost = max(n_rot_rot_mins*rot_cost_crew,0)


	return cost

def at_gate_nonrotational_maint(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the non-rotational maintenance cost of an at gate delay.

	Scales the rotational maintenance cost by the ratio of the non-rotational
	to the rotational reactionary multiplier. The result is floored at zero.

	Args:
		scenario (str): Scenario name: ``'low'``, ``'base'`` or ``'high'``.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets.
		config (dict): Configuration parameters required by ``at_gate_rotational_maint``.

	Returns:
		float: Non-rotational maintenance cost, never below zero.
	"""

	ac_types = data['ac_types']
	maint_tact_at_gate_data = data['maint_tact_at_gate_data']
	rot_N = data['rot_N']
	rot_W1 = data['rot_W1']
	rot_W2 = data['rot_W2']

	rot_cost_maint = at_gate_rotational_maint(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	rotational_reactionary_multiplier, non_rotational_reactionary_multiplier, m, c = rotational_function(config=config)
	n_rot_rot_mins = non_rotational_reactionary_multiplier/rotational_reactionary_multiplier

	cost = max(n_rot_rot_mins*rot_cost_maint,0)


	return cost

def at_gate_nonrotational_fuel(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the non-rotational fuel cost of an at gate delay.

	Scales the rotational fuel cost by the ratio of the non-rotational to the
	rotational reactionary multiplier. The result is floored at zero.

	Args:
		scenario (str): Scenario name: ``'low'``, ``'base'`` or ``'high'``.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets.
		config (dict): Configuration parameters required by ``at_gate_rotational_fuel``.

	Returns:
		float: Non-rotational fuel cost, never below zero.
	"""

	ac_types = data['ac_types']
	fuel_data = data['fuel_data']
	rot_N = data['rot_N']
	rot_W1 = data['rot_W1']
	rot_W2 = data['rot_W2']

	rot_cost_fuel = at_gate_rotational_fuel(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	rotational_reactionary_multiplier, non_rotational_reactionary_multiplier, m, c = rotational_function(config=config)
	n_rot_rot_mins = non_rotational_reactionary_multiplier/rotational_reactionary_multiplier

	cost = max(n_rot_rot_mins*rot_cost_fuel,0)


	return cost


def nonrotational_average_function(function,ac_types,flight_data,args=[],kwargs={}):
	"""Averages a cost function across aircraft types, weighted by flight share.

	Calls ``function`` once for every aircraft type in ``ac_types`` and sums the
	results weighted by each type's proportion, which is
	``delay_and_flight_function(ac_type, flight_data) / 100``.

	Note:
		The ``'ac_type'`` entry of ``kwargs`` is overwritten on each iteration,
		so the dict passed in is modified in place. Prints a debug line to
		stdout for each aircraft type. The mutable default values for ``args``
		and ``kwargs`` are shared between calls, so pass your own.

	Args:
		function (Callable): Cost function to evaluate. It must accept an
			``ac_type`` keyword argument.
		ac_types (pandas.DataFrame): Aircraft type table whose index lists the
			aircraft types to average over.
		flight_data (pandas.DataFrame): Delay and flight data passed to
			``delay_and_flight_function`` to get each type's weight.
		args (Sequence, optional): Positional arguments passed to ``function``.
			Defaults to an empty list.
		kwargs (dict, optional): Keyword arguments passed to ``function``.
			Defaults to an empty dict.

	Returns:
		float: Weighted sum of ``function`` over all aircraft types.
	"""

	total = 0

	for ac_type in ac_types.index:

		proportion = delay_and_flight_function(ac_type,flight_data)/100.0
		kwargs['ac_type'] = ac_type
		f_val = function(*args,**kwargs)
		print('avg',ac_type,proportion,f_val)

		total += proportion*f_val

	return total

def at_gate_nonrotational(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the total non-rotational cost of an at gate delay.

	Computes the rotational minutes with ``rotational_minutes`` and stores them
	in ``data`` for the component functions. Each component (soft passenger,
	hard passenger, crew, maintenance and fuel) is then averaged across all
	aircraft types with ``nonrotational_average_function`` and summed. Each
	component is logged at DEBUG level.

	Note:
		This function modifies ``data`` in place.

	Args:
		scenario (str): Scenario name: ``'low'``, ``'base'`` or ``'high'``.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets.
		config (dict): Configuration parameters required by the component functions.

	Returns:
		tuple[float, dict]: A tuple ``(cost, cost_components)`` where ``cost``
			is the non-rotational total (not rounded) and ``cost_components``
			is ``{'nonrotational': {'pax_soft': ..., 'pax_hard': ...,
			'crew': ..., 'maint': ..., 'fuel': ...}}``.
	"""


	ac_types = data['ac_types']
	delay_and_flight_data = data['delay_and_flight_data']
	rot_N, rot_W1, rot_W2 = rotational_minutes(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	data['rot_N'] = rot_N
	data['rot_W1'] = rot_W1
	data['rot_W2'] = rot_W2

	cost_pax_soft = nonrotational_average_function(at_gate_nonrotational_pax_soft,ac_types,delay_and_flight_data,args=(),kwargs={'scenario':scenario,'ac_type':ac_type,'delay':delay,'data':data,'config':config})
	cost_pax_hard = nonrotational_average_function(at_gate_nonrotational_pax_hard,ac_types,delay_and_flight_data,args=(),kwargs={'scenario':scenario,'ac_type':ac_type,'delay':delay,'data':data,'config':config})
	cost_crew = nonrotational_average_function(at_gate_nonrotational_crew,ac_types,delay_and_flight_data,args=(),kwargs={'scenario':scenario,'ac_type':ac_type,'delay':delay,'data':data,'config':config})
	cost_maint = nonrotational_average_function(at_gate_nonrotational_maint,ac_types,delay_and_flight_data,args=(),kwargs={'scenario':scenario,'ac_type':ac_type,'delay':delay,'data':data,'config':config})
	cost_fuel = nonrotational_average_function(at_gate_nonrotational_fuel,ac_types,delay_and_flight_data,args=(),kwargs={'scenario':scenario,'ac_type':ac_type,'delay':delay,'data':data,'config':config})

	cost_components = {'nonrotational':{'pax_soft':cost_pax_soft,'pax_hard':cost_pax_hard,'crew':cost_crew,'maint':cost_maint,'fuel':cost_fuel}}

	log_df('DEBUG',cost_pax_soft,'cost_at_gate_nonrotational_pax_soft')
	log_df('DEBUG',cost_pax_hard,'cost_at_gate_nonrotational_pax_hard')
	log_df('DEBUG',cost_crew,'cost_at_gate_nonrotational_crew')
	log_df('DEBUG',cost_maint,'cost_at_gate_nonrotational_maint')
	log_df('DEBUG',cost_fuel,'cost_at_gate_nonrotational_fuel')

	cost = cost_pax_soft+cost_pax_hard+cost_crew+cost_maint+cost_fuel

	return cost, cost_components

#Grand total
def at_gate(scenario='',ac_type='',delay='',data=None,config=None):
	"""Calculates the grand total cost (EUR/min) of an at gate delay.

	Combines the primary, rotational and non-rotational costs and merges all of
	their component breakdowns into a single dict.

	Note:
		``data`` is modified in place by the rotational and non-rotational
		calculations.

	Args:
		scenario (str): Scenario name: ``'low'``, ``'base'`` or ``'high'``.
		ac_type (str): Aircraft type identifier.
		delay (int | float): Delay duration.
		data (dict): Input datasets required by the component functions.
		config (dict): Configuration parameters required by the component functions.

	Returns:
		tuple[float, dict]: A tuple ``(cost, cost_components)`` where ``cost``
			is the grand total rounded to the nearest 10 and
			``cost_components`` merges the primary, rotational and
			non-rotational component dicts.
	"""

	cost_primary, components_primary = at_gate_primary(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)

	cost_rotational, components_rotational = at_gate_rotational(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
	cost_nonrotational, components_nonrotational = at_gate_nonrotational(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)

	cost_components = {}
	cost_components.update(components_primary)
	cost_components.update(components_rotational)
	cost_components.update(components_nonrotational)

	cost = round(cost_primary + cost_rotational + cost_nonrotational,-1)

	return cost, cost_components
