"""Command line entry point for cost of delay calculations.

Reads the configuration and input data, then either calculates the cost for a
single aircraft type, scenario, delay and phase (when ``--aircraft`` is
given), or runs the full batch: writes tactical and strategic cost tables for
all aircraft types to CSV and compares them with the reference files.

Examples:
    Calculate the cost for a single aircraft::

        python3 cost_of_delay.py -ac B737 -d 300 -ph at_gate -ct tactical

    Calculate the batch of all aircraft and write the output files::

        python3 cost_of_delay.py
"""

import os
import tomli
import tomli_w
from pathlib import Path
import pandas as pd
import logging
import argparse
from libs.tactical_at_gate import at_gate
from libs.tactical_taxi import taxi
from libs.tactical_enroute import enroute
from libs.tactical_arr_mgt import arr_mgt
from libs.strategic import strategic
from libs.general_tools import (important_info, setup_logging, IMPORTANT_INFO)
from libs.general_tools import flatten_dict


def process_config_file(toml_file):
	"""Loads a TOML configuration file and checks its parameters against allowed ranges.

	Each parameter is then validated:

	* A parameter with no matching entry in ``parameter_ranges`` is logged as a warning.
	* A parameter whose value is ``None`` or the string ``"None"`` is logged as a
	  warning and skipped.
	* An empty range (``[]``) means the parameter is unconstrained and is treated
	  as in range.
	* Otherwise the range is read as ``[min, max]`` and the check is inclusive on
	  both ends. Out-of-range values are logged as a warning.

	Out-of-range and undefined parameters are only reported, never raised or
	corrected, and the configuration is returned unchanged. Each parameter name
	and value is also printed to stdout.

	Args:
		toml_file (str | os.PathLike): Path to the TOML file.

	Returns:
		dict: The full parsed configuration, as loaded from the file (not the
		flattened copies used for validation).

	Raises:
		FileNotFoundError: If the file does not exist.
		tomli.TOMLDecodeError: If the file is not valid TOML.
		KeyError: If the ``parameters`` or ``parameter_ranges`` table is missing.
		TypeError: If a value cannot be compared with its range bounds
			(e.g. a string compared against numeric limits).
	"""
	logger = logging.getLogger(__name__)

	with open(Path(toml_file), mode="rb") as fp:
		toml_config = tomli.load(fp)

	logger.important_info("Checking input data...")
	parameters = flatten_dict(toml_config['parameters'])
	parameter_ranges = flatten_dict(toml_config['parameter_ranges'])
	for parameter in parameters:
		value = parameters[parameter]
		print(parameter, str(value))
		if parameter not in parameter_ranges:
			logger.log(logging.WARNING,parameter+" "+" not defined in parameter_ranges")
		if value is None or value == "None":
			logger.log(logging.WARNING,parameter+" "+str(value)+" not defined in parameters")
			continue
		#check range
		if len(parameter_ranges[parameter]) == 0:
			logger.important_info(parameter+" "+str(value)+" is in range")

		elif value >= parameter_ranges[parameter][0] and value <= parameter_ranges[parameter][1]:
			logger.important_info(parameter+" "+str(value)+" is in range")
		else:
			logger.log(logging.WARNING,parameter+" "+str(value)+" not in range")

	return toml_config

def read_input_data(config):
	"""Reads all input CSV files into a dict of DataFrames.

	Each file is located at ``config['input']['path_to_input']`` plus the file
	name stem from the matching ``config['input']`` key, with ``.csv`` added.
	The first column of every file is used as the index. The column labels of
	the soft and hard passenger files are converted to integers.

	Args:
		config (dict): Configuration parameters. Must contain an ``'input'``
			section with ``'path_to_input'`` and the file name stems
			(without extension) under the keys ``'ac_types'``,
			``'pax_onboard_master'``, ``'pax_soft'``, ``'pax_hard'``,
			``'crew'``, ``'strategic_crew'``, ``'strategic_fleet'``,
			``'maint_tact_at_gate'``, ``'maint_tact_taxi'``,
			``'maint_tact_enroute'``, ``'maint_strategic_at_gate'``,
			``'maint_strategic_enroute'``, ``'maint_strategic_taxi'``,
			``'fuel'``, ``'apu_use'`` and ``'delay_and_flight'``.

	Returns:
		dict[str, pandas.DataFrame]: The input data, with the keys
			``'ac_types'``, ``'pax_onboard_master'``, ``'pax_soft_data'``,
			``'pax_hard_data'``, ``'crew_data'``, ``'strategic_crew_data'``,
			``'strategic_fleet_data'``, ``'maint_tact_at_gate_data'``,
			``'maint_tact_taxi_data'``, ``'maint_tact_enroute_data'``,
			``'maint_strategic_at_gate_data'``,
			``'maint_strategic_enroute_data'``,
			``'maint_strategic_taxi_data'``, ``'fuel_data'``,
			``'apu_use_data'`` and ``'delay_and_flight_data'``.

	Raises:
		FileNotFoundError: If an input file is missing.
		KeyError: If a required configuration key is missing.
		ValueError: If a soft or hard passenger column label is not an
			integer.
	"""

	ac_types = pd.read_csv(Path(config['input']['path_to_input']) / (config['input']['ac_types']+'.csv'),index_col=0)
	pax_onboard_master = pd.read_csv(Path(config['input']['path_to_input']) / (config['input']['pax_onboard_master']+'.csv'),index_col=0)
	pax_soft_data = pd.read_csv(Path(config['input']['path_to_input']) / (config['input']['pax_soft']+'.csv'),index_col=0)
	pax_soft_data.columns = [int(x) for x in pax_soft_data.columns]
	pax_hard_data = pd.read_csv(Path(config['input']['path_to_input']) / (config['input']['pax_hard']+'.csv'),index_col=0)
	pax_hard_data.columns = [int(x) for x in pax_hard_data.columns]
	crew_data = pd.read_csv(Path(config['input']['path_to_input']) / (config['input']['crew']+'.csv'),index_col=0)
	strategic_crew_data = pd.read_csv(Path(config['input']['path_to_input']) / (config['input']['strategic_crew']+'.csv'),index_col=0)
	strategic_fleet_data = pd.read_csv(Path(config['input']['path_to_input']) / (config['input']['strategic_fleet']+'.csv'),index_col=0)
	maint_tact_at_gate_data = pd.read_csv(Path(config['input']['path_to_input']) / (config['input']['maint_tact_at_gate']+'.csv'),index_col=0)
	maint_tact_taxi_data = pd.read_csv(Path(config['input']['path_to_input']) / (config['input']['maint_tact_taxi']+'.csv'),index_col=0)
	maint_tact_enroute_data = pd.read_csv(Path(config['input']['path_to_input']) / (config['input']['maint_tact_enroute']+'.csv'),index_col=0)
	maint_strategic_at_gate_data = pd.read_csv(Path(config['input']['path_to_input']) / (config['input']['maint_strategic_at_gate']+'.csv'),index_col=0)
	maint_strategic_enroute_data = pd.read_csv(Path(config['input']['path_to_input']) / (config['input']['maint_strategic_enroute']+'.csv'),index_col=0)
	maint_strategic_taxi_data = pd.read_csv(Path(config['input']['path_to_input']) / (config['input']['maint_strategic_taxi']+'.csv'),index_col=0)
	fuel_data = pd.read_csv(Path(config['input']['path_to_input']) / (config['input']['fuel']+'.csv'),index_col=0)
	apu_use_data = pd.read_csv(Path(config['input']['path_to_input']) / (config['input']['apu_use']+'.csv'),index_col=0)
	delay_and_flight_data = pd.read_csv(Path(config['input']['path_to_input']) / (config['input']['delay_and_flight']+'.csv'),index_col=0)

	data = {}
	data['ac_types'] = ac_types
	data['pax_onboard_master'] = pax_onboard_master
	data['pax_soft_data'] = pax_soft_data
	data['pax_hard_data'] = pax_hard_data
	data['crew_data'] = crew_data
	data['strategic_crew_data'] = strategic_crew_data
	data['strategic_fleet_data'] = strategic_fleet_data
	data['maint_tact_at_gate_data'] = maint_tact_at_gate_data
	data['maint_tact_taxi_data'] = maint_tact_taxi_data
	data['maint_tact_enroute_data'] = maint_tact_enroute_data
	data['maint_strategic_at_gate_data'] = maint_strategic_at_gate_data
	data['maint_strategic_enroute_data'] = maint_strategic_enroute_data
	data['maint_strategic_taxi_data'] = maint_strategic_taxi_data
	data['fuel_data'] = fuel_data
	data['apu_use_data'] = apu_use_data
	data['delay_and_flight_data'] = delay_and_flight_data

	return data

def write_results(data=None,config=None):
	"""Calculates the costs for every aircraft type and writes them to CSV files.

	Tactical costs are written for each combination of phase (``'at_gate'``,
	``'taxi'``, ``'enroute'``, ``'arr_mgt'``) and scenario (``'low'``,
	``'base'``, ``'high'``) to ``tactical_<phase>_<scenario>.csv``. Each file
	has one row per aircraft type and one column per delay in
	``[5, 15, 30, 60, 90, 120, 180, 240, 300]``.

	Strategic costs are written for each phase except ``'arr_mgt'`` to
	``strategic_<phase>.csv``, with one row per aircraft type and one column
	per scenario.

	Args:
		data (dict[str, pandas.DataFrame]): Input data as returned by
			``read_input_data``. ``data['ac_types']`` supplies the aircraft
			types to calculate.
		config (dict): Configuration parameters passed to the cost
			functions. Must also contain
			``config['output']['path_to_output']``, the existing directory
			to write the CSV files to.

	Returns:
		None
	"""
	os.makedirs(Path(config['output']['path_to_output']), exist_ok=True)

	ac_types = data['ac_types']
	delays = [5,15,30,60,90,120,180,240,300]
	scenarios = ['low','base','high']
	phases = ['at_gate','taxi','enroute','arr_mgt']

	#tactical costs
	for phase in phases:
		for scenario in scenarios:

			path_to_output = Path(config['output']['path_to_output']) / ('tactical_'+phase+'_'+scenario+'.csv')
			rows = []

			for ac_type in ac_types.index:
				row = {'ac_type':ac_type}
				for delay in delays:
					if phase == 'at_gate':
						cost, _ = at_gate(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
					if phase == 'taxi':
						cost, _ = taxi(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
					if phase == 'enroute':
						cost, _ = enroute(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)
					if phase == 'arr_mgt':
						cost, _ = arr_mgt(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=config)

					row[delay]=cost
				rows.append(row)

			df = pd.DataFrame(rows)
			df = df.set_index('ac_type')
			df.to_csv(path_to_output)
	#strategic costs
	for phase in phases:
		if phase == 'arr_mgt':
			continue
		rows = []
		for ac_type in ac_types.index:
			row = {'ac_type':ac_type}
			path_to_output = Path(config['output']['path_to_output']) / ('strategic_'+phase+'.csv')

			for scenario in scenarios:

				cost, _ = strategic(scenario=scenario,ac_type=ac_type,phase=phase,data=data,config=config)

				row[scenario]=cost
			rows.append(row)

		df = pd.DataFrame(rows)
		df = df.set_index('ac_type')
		df.to_csv(path_to_output)
	print('Computation complete.')

def compare_reference(data=None,config=None):
	"""Compares the written result files with the reference files.

	For every tactical file (``tactical_<phase>_<scenario>.csv``) and strategic
	file (``strategic_<phase>.csv``, excluding ``'arr_mgt'``) written by
	``write_results``, reads the result and its matching reference file from
	``<path_to_input>/reference/<name>_reference.csv``. The reference is cast
	to ``float64``. The differences, the result of ``DataFrame.equals``, and
	both tables with their dtypes are printed to stdout.

	Args:
		data (dict[str, pandas.DataFrame], optional): Input data. Unused by
			this function; kept for a consistent signature.
		config (dict): Configuration parameters. Must contain
			``config['output']['path_to_output']`` and
			``config['input']['path_to_input']``.

	Returns:
		None

	Raises:
		FileNotFoundError: If a result or reference file is missing.
	"""

	scenarios = ['low','base','high']
	phases = ['at_gate','taxi','enroute','arr_mgt']
	equals = []
	if config['input']['reference']:
		#tactical
		for phase in phases:
			for scenario in scenarios:
				print('Comparing',('tactical_'+phase+'_'+scenario+'.csv'))
				path_to_output = Path(config['output']['path_to_output']) / ('tactical_'+phase+'_'+scenario+'.csv')
				path_to_reference = Path(config['input']['path_to_input']) / 'reference' / ('tactical_'+phase+'_'+scenario+'_reference.csv')

				results = pd.read_csv(path_to_output,index_col=0)
				reference = pd.read_csv(path_to_reference,index_col=0)
				reference = reference.astype('float64')
				print(results.compare(reference,result_names=('results', 'reference')))
				print(results.equals(reference))
				equals.append(results.equals(reference))
				print('results',results,results.dtypes)
				print('reference',reference,reference.dtypes)

		#strategic
		for phase in phases:
			if phase == 'arr_mgt':
				continue
			print('Comparing',('strategic_'+phase+'.csv'))
			path_to_output = Path(config['output']['path_to_output']) / ('strategic_'+phase+'.csv')
			path_to_reference = Path(config['input']['path_to_input']) / 'reference' / ('strategic_'+phase+'_reference.csv')

			results = pd.read_csv(path_to_output,index_col=0)
			reference = pd.read_csv(path_to_reference,index_col=0)
			reference = reference.astype('float64')
			print(results.compare(reference,result_names=('results', 'reference')))
			print(results.equals(reference))
			equals.append(results.equals(reference))
			print('results',results,results.dtypes)
			print('reference',reference,reference.dtypes)
		print("Reference matching for all", all(equals))

def components_to_csv(data=None,cost_type=None,scenario=None,ac_type=None,phase=None,delay=None,config=None):
	"""Flattens a cost component breakdown into a table and prints it.

	Builds a DataFrame with one row per category and subcategory pair, with
	the columns ``ac_type``, ``category``, ``subcategory`` and ``cost``.

	Note:
		Despite the name, this function currently only prints the table to
		stdout and does not write a CSV file.

	Args:
		data (dict[str, dict[str, float]]): Cost components as returned by
			the cost functions, in the form
			``{category: {subcategory: cost}}``.
		ac_type (str): Aircraft type identifier, recorded in every row.
		config (dict, optional): Configuration parameters. Unused by this
			function; kept for a consistent signature.

	Returns:
		None
	"""

	df_dict = []
	for cat in data:
		for subcat in data[cat]:
			row = {}
			cost = data[cat][subcat]
			row['ac_type'] = ac_type
			row['category'] = cat
			row['subcategory'] = subcat
			row['cost'] = cost
			df_dict.append(row)
	df = pd.DataFrame(df_dict)
	print(df)
	path_to_output = Path(config['output']['path_to_output']) / (ac_type+'_'+cost_type+'_'+phase+'_'+scenario+'_'+str(delay)+'.csv')
	df.to_csv(path_to_output)

# Setting up logging
logging.addLevelName(IMPORTANT_INFO, "IMPORTANT_INFO")
logging.Logger.important_info = important_info

if __name__ == '__main__':

	parser = argparse.ArgumentParser(description='Strategic pipeline', add_help=True)
	parser.add_argument('-ac', '--aircraft', help='Aircraft type, e.g. A332', required=False,
                        default=None)
	parser.add_argument('-sc', '--scenario', help='Scenario: low/base/high', required=False,
                        default='base')
	parser.add_argument('-d', '--delay', help='Delay in minutes, must be one of [5,15,30,60,90,120,180,240,300]', required=False,
                        default=300)
	parser.add_argument('-ph', '--phase', help='Phase of flight: at_gate/enroute/taxi/arr_mgt', required=False,
                        default='at_gate')
	parser.add_argument('-ct', '--cost_type', help='Cost type: strategic/tactical', required=False,
                        default='tactical')
	parser.add_argument('-c', '--config', help='Name of the config file', required=False,
                        default='config.toml')
	#Examples of usage
	#Calculate cost for a single aircraft
	# python3 cost_of_delay.py -ac B737 -d 300 -ph at_gate -ct tactical
	#Calculate batch of all aircraft and write output files
	# python3 cost_of_delay.py


    # Parse parameters
	args = parser.parse_args()

	#set up logging
	setup_logging(4, log_to_console=True, log_to_file='logs.txt', file_reset=True)

	logger = logging.getLogger(__name__)

	logger.important_info("Reading input data...")
	toml_config = process_config_file(args.config)
	print(toml_config)

	data = read_input_data(toml_config)
	# print(pax_soft_data)

	scenario = args.scenario #'low','base','high'
	ac_type = args.aircraft #'B737'#,'B763'  #single value
	delay = int(args.delay) #integer delay
	phase = args.phase
	cost_type = args.cost_type

	if phase not in ['at_gate','taxi','enroute','arr_mgt']:
		raise ValueError(phase, "phase not recognised")
	if cost_type not in ['strategic','tactical']:
		raise ValueError(cost_type, "cost type not recognised")

	if ac_type is not None:
		#calculating cost for a single aircraft
		if cost_type == 'tactical':
			if phase == 'at_gate':
				cost, cost_components = at_gate(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=toml_config)
			if phase == 'taxi':
				cost, cost_components = taxi(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=toml_config)
			if phase == 'enroute':
				cost, cost_components = enroute(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=toml_config)
			if phase == 'arr_mgt':
				cost, cost_components = arr_mgt(scenario=scenario,ac_type=ac_type,delay=delay,data=data,config=toml_config)

		if cost_type == 'strategic':
			cost, cost_components = strategic(scenario=scenario,ac_type=ac_type,phase=phase,data=data,config=toml_config)

		print('cost',cost)
		print('cost_components', cost_components)
		components_to_csv(data=cost_components,cost_type=cost_type,scenario=scenario,ac_type=ac_type,phase=phase,delay=delay,config=toml_config)
	if ac_type is None:
		#calculating batch
		write_results(data=data,config=toml_config)
		compare_reference(data=data,config=toml_config)
	print('args', args)
