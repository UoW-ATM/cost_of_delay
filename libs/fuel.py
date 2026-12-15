# def fuel_at_gate(ac_type, scenario, fuel_data):
# 	"""Look up the at-gate fuel cost for an aircraft type and scenario.
#
# 	Args:
# 		ac_type (str):
# 		scenario (str):
# 		fuel_data (pandas.DataFrame): Table indexed by aircraft type, with
# 			scenarios as columns.
#
# 	Returns:
# 		float: The value stored in `fuel_data` for the given aircraft type
# 			and scenario (EUR/min).
#
# 	Raises:
# 		KeyError: If `ac_type` or `scenario` is not found in `fuel_data`.
# 	"""
# 	# print('mm',fuel_data)
# 	cost = fuel_data.loc[ac_type, scenario]
#
# 	return cost


def fuel(phase='', scenario='',ac_type='',data=None,config=None):
	"""Calculate the fuel cost (EUR/min) for an aircraft type in a given flight phase.

	The cost has two parts. The fuel flow for the aircraft type and phase is
	multiplied by the fuel price for the selected scenario, and the CO2
	emitted by that fuel flow is multiplied by the CO2 price. The CO2 price
	does not depend on the scenario.

	Args:
		phase (str): Flight phase. Must be a column of ``data['fuel_data']``.
		scenario (str): Price scenario. Must be 'low', 'base', or 'high'.
		ac_type (str): Aircraft type identifier. Must be in the index of
			``data['fuel_data']``.
		data (dict): Input datasets. Must contain ``'fuel_data'``, a
			pandas.DataFrame of fuel flow (kg/min) indexed by aircraft
			type, with flight phases as columns.
		config (dict): Configuration parameters. Must contain
			``config['parameters']['fuel']`` with the keys:

			* ``'fuel_price_low'``, ``'fuel_price_base'`` and
			  ``'fuel_price_high'``: fuel price for each scenario (EUR/kg).
			* ``'co2_price_per_tonne'``: CO2 price (EUR per tonne of CO2).
			* ``'co2_in_fuel'``: CO2 content of the fuel. The code divides it
			  by 1000 so that the fuel flow in kg/min gives tonnes of CO2.

	Returns:
		float: Fuel flow multiplied by the fuel price for the scenario, plus
			the CO2 cost of that fuel flow. In EUR/min.

	Raises:
		KeyError: If `ac_type` or `phase` is not found in the fuel data, or
			a required configuration key is missing.
		UnboundLocalError: If `scenario` is not 'low', 'base', or 'high'.
	"""
	fuel_price_low = config['parameters']['fuel']['fuel_price_low']
	fuel_price_base = config['parameters']['fuel']['fuel_price_base']
	fuel_price_high = config['parameters']['fuel']['fuel_price_high']
	fuel_data = data['fuel_data']
	co2_price_per_tonne = config['parameters']['fuel']['co2_price_per_tonne']
	co2_in_fuel = config['parameters']['fuel']['co2_in_fuel']/1000 #per t of fuel

	fuel_flow = fuel_data.loc[ac_type, phase]
	if scenario == 'low':
		cost = (fuel_flow * fuel_price_low) + (fuel_flow*co2_in_fuel*co2_price_per_tonne)
	if scenario == 'base':
		cost = (fuel_flow * fuel_price_base) + (fuel_flow*co2_in_fuel*co2_price_per_tonne)
	if scenario == 'high':
		cost = (fuel_flow * fuel_price_high) + (fuel_flow*co2_in_fuel*co2_price_per_tonne)
	return cost


def fuel_apu(scenario='',ac_type='',data=None,config=None):
	"""Calculate the fuel cost of running the APU while at the gate.

	The cost has two parts. The at-gate fuel flow is multiplied by the APU
	usage for the given scenario and by the fuel price for that scenario, and
	the CO2 emitted by that same APU fuel (at-gate fuel flow multiplied by
	APU usage) is multiplied by the CO2 price.

	Args:
		scenario (str): Scenario name. Must be 'low', 'base', or 'high'.
		ac_type (str): Aircraft type identifier.
		data (dict): Input datasets. Must contain:

			* ``'fuel_data'``: pandas.DataFrame of fuel flow (kg/min)
			  indexed by aircraft type, with flight phases as columns. Must
			  contain an 'at_gate' column.
			* ``'apu_use_data'``: pandas.DataFrame of APU usage indexed by
			  aircraft type, with scenarios as columns.
		config (dict): Configuration parameters. Must contain
			``config['parameters']['fuel']`` with the keys:

			* ``'fuel_price_low'``, ``'fuel_price_base'`` and
			  ``'fuel_price_high'``: fuel price for each scenario (EUR/kg).
			* ``'co2_price_per_tonne'``: CO2 price (EUR per tonne of CO2).
			* ``'co2_in_fuel'``: CO2 content of the fuel. The code divides it
			  by 1000 so that the fuel flow in kg/min gives tonnes of CO2.

	Returns:
		float: At-gate fuel flow multiplied by APU usage and the fuel price
			for the scenario, plus the CO2 cost of that APU fuel. In EUR/min.

	Raises:
		KeyError: If `ac_type` or `scenario` is missing from the APU usage
			data, if `ac_type` or 'at_gate' is missing from the fuel data, or
			if a required configuration key is missing.
		UnboundLocalError: If `scenario` is not 'low', 'base', or 'high'.
	"""
	# print('mm',fuel_data)
	fuel_price_low = config['parameters']['fuel']['fuel_price_low']
	fuel_price_base = config['parameters']['fuel']['fuel_price_base']
	fuel_price_high = config['parameters']['fuel']['fuel_price_high']
	fuel_data = data['fuel_data']
	fuel_apu_use = data['apu_use_data']
	co2_price_per_tonne = config['parameters']['fuel']['co2_price_per_tonne']
	co2_in_fuel = config['parameters']['fuel']['co2_in_fuel']/1000 #per t of fuel

	phase = 'at_gate'
	apu_use = fuel_apu_use.loc[ac_type, scenario]
	fuel_flow = fuel_data.loc[ac_type, phase]
	if scenario == 'low':
		cost = (fuel_flow * apu_use * fuel_price_low) + (fuel_flow * apu_use * co2_in_fuel*co2_price_per_tonne)
	if scenario == 'base':
		cost = (fuel_flow * apu_use * fuel_price_base) + (fuel_flow * apu_use * co2_in_fuel*co2_price_per_tonne)
	if scenario == 'high':
		cost = (fuel_flow * apu_use * fuel_price_high) + (fuel_flow * apu_use * co2_in_fuel*co2_price_per_tonne)
		# print('x',fuel_flow,apu_use,fuel_price_high,cost)
	return cost
