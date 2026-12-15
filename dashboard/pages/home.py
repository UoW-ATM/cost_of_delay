import sys
sys.path.insert(1, '../..')
from dash import html, dcc, callback, Input, Output, State, dash_table, ctx
import tomli
import tomli_w
import pandas as pd
import os
import ast
import dash
from dash.exceptions import PreventUpdate
from functools import reduce  # forward compatibility for Python 3
import operator
from cost_of_delay import (write_results, read_input_data, process_config_file)

def is_number(s):
    if s in ('true', 'True'):
        return True
    if s in ('false', 'False'):
        return False
    if s in ('None', 'none'):
        return "None"#
    if isinstance(s, str) and s.startswith('[') and s.endswith(']'):
        try:
            return ast.literal_eval(s)
        except (ValueError, SyntaxError):
            return s
    try:
        int(s)
    except ValueError:
        try:
            float(s)
        except ValueError:
            return s
        else:
            return float(s)
    else:
        return int(s)


def getFromDict(dataDict, mapList):
	return reduce(operator.getitem, mapList, dataDict)

def setInDict(dataDict, mapList, value):
	getFromDict(dataDict, mapList[:-1])[mapList[-1]] = is_number(value)

def write_toml(toml_dict,filename):

	with open(filename, "wb") as f:
		tomli_w.dump(toml_dict, f)

def read_toml(file):
	"""
	Read a toml file and render it as a dictionary. The dictionary has three levels maximum.
	"""
	with open(file, mode="rb") as fp:
		conf = tomli.load(fp)

	# Convert properly the strings 'None' to None
	for k, v in conf.items():
		for kk, vv in v.items():
			if type(vv) is dict:
				for kkk, vvv in vv.items():
					if type(vvv) is dict:
						for kkkk, vvvv in vvv.items():
							if vvvv in ['None', 'none']:
								conf[k][kk][kkk][kkkk] = None
					elif vvv in ['None', 'none']:
						conf[k][kk][kkk] = None
			elif vv in ['None', 'none']:
				conf[k][kk] = None

	return conf

dash.register_page(__name__, path='/')
config = read_toml('config.toml')
form = []
form_ids = []
keys = []
def expand_dict(dictionary,cat,ids):

	ids+= '$'+cat

	if type(dictionary) is dict:
		for sub in dictionary:
			form.append(html.H4(sub.replace('_',' ').capitalize()))
			# ids+=sub
			# key.pop()
			expand_dict(dictionary[sub],sub,ids)

	else:
		form[-1] = html.P(cat)
		form.append(dcc.Input(id=ids.replace('$','_'),type='text', value=str(dictionary)))
		# print(cat,ids.replace('$','_'))
		# print(key)
		# print(ids.split('$')[2:])
		# print('xxx',getFromDict(config, ids.split('$')[2:]))
		form_ids.append(ids.replace('$','_'))
		keys.append(ids.split('$')[2:])
		ids =''

def save_config():
	write_toml(config,'config.toml')

def set_config(key,value):
	#config = self.config
	config[key[0]][key[1]] = value
	#print_log(config)
	#self.config = config
	#print_log('setting',key,value)

expand_dict(config,'config','')
# for cat in config:
# 	form.append(html.H4(cat))
# 	for sub in config[cat]:
# 		if type(config[cat][sub]) is dict:
# 			for subsub in config[cat][sub]:
# 				if type(config[cat][sub][subsub]) is dict:
# 					for subsubsub in config[cat][sub][subsub]:
# 						form.append(html.P(subsubsub))
# 						form.append(dcc.Input(id=sub+subsub+subsubsub,type='text', value=str(config[cat][sub][subsub][subsubsub])))
# 						form_ids.append(sub+subsub+subsubsub)
# 						keys.append((cat,sub))
# 				else:
# 					form.append(html.P(subsub))
# 					form.append(dcc.Input(id=sub+subsub,type='text', value=str(config[cat][sub][subsub])))
# 					form_ids.append(sub+subsub)
# 					keys.append((cat,sub))
# 		else:
# 			form.append(html.P(sub))
# 			form.append(dcc.Input(id=sub,type='text', value=str(config[cat][sub])))
# 			form_ids.append(sub)
# 			keys.append((cat,sub))

#dash section


layout = html.Div([
		html.Div([
				html.Div(
					[html.Div(form)],
					className="pretty_container four columns",

				),
				html.Div(
					[

						html.Div(
							[html.H3('Description'),html.P('Insert values of parameters on the left.'),html.P('Click the Run button to save the configuration and run batch calculation of tables.'),
							html.P('WARNING: Clicking the button will overwrite the configuration file.'),
							html.Div([html.Button('RUN', id='save_button_config', n_clicks=0)]),
							html.Div(id='status_message')],
							className="pretty_container",
						),
					],
					id="right-column",
					className="eight columns",
				),
			],
			className="row flex-display",
		),
			html.Div(['UoW 2026'],style={'text-align': 'left'},className='row flex-display'),

			],
				id="mainContainer",
	style={},
		)

@callback(
    Output("save_button_config", "title"),
    Output("status_message", "children"),
    Input("save_button_config", "n_clicks"),
    [State(form_id, 'value') for form_id in form_ids],
    prevent_initial_call=True,
)
def func(n_clicks,*args):
	for key,value in zip(keys,args):
		print(key,value)
		setInDict(config, key, value)
	#return dcc.send_file("../../input/scenario_test/scenario_config_template.toml")
	#print(input_man.config)
	save_config()

	#run batch
	toml_config = process_config_file("config.toml")
	data = read_input_data(toml_config)
	write_results(data=data,config=toml_config)
	return 'Save', 'Calculation complete.'
