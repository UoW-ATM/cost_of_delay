import sys
sys.path.insert(1, '../..')
from dash import html, dcc, callback, Input, Output, State, dash_table, ctx
import tomli
import pandas as pd
import os
from pathlib import Path
import plotly.express as px

import dash

dash.register_page(__name__)

def process_config_file(toml_file):
	with open(Path(toml_file), mode="rb") as fp:
		toml_config = tomli.load(fp)
	return toml_config

def file_kind(df):
	if 'cost' in df.columns and 'category' in df.columns:
		return 'breakdown'
	if all(pd.api.types.is_numeric_dtype(t) for t in df.dtypes):
		return 'delay'
	return 'strategic'

def to_long(df):
	kind = file_kind(df)
	if kind == 'breakdown':
		df = df.reset_index()
		df['x'] = df['category'] + ' / ' + df['subcategory']
		return df[['ac_type', 'x', 'cost']], kind
	df = df.reset_index()
	df = df.rename(columns={df.columns[0]: 'ac_type'})
	long = df.melt(id_vars='ac_type', var_name='x', value_name='cost')
	long['x'] = long['x'].astype(str)
	return long[['ac_type', 'x', 'cost']], kind

def box_plot_columns(files, acs, title=''):
	dfs = []
	for s in files:
		df = pd.read_csv(Path(config['output']['path_to_output']) / s, index_col=0)
		long, _ = to_long(df)
		long['scenario'] = s

		if acs:
			filtered = long[long['ac_type'].isin(acs)]
			if not filtered.empty:
				long = filtered

		dfs.append(long)

	df = pd.concat(dfs)
	fig = px.bar(df, x='x', y='cost', color='scenario', barmode='group')
	fig.update_layout(title=title + str(acs))
	if pd.to_numeric(df['x'], errors='coerce').notna().all():

		fig.update_xaxes(title_text='Delay [min.]')
	else:
		fig.update_xaxes(title_text='')
	return fig

#dash section
config = process_config_file("config.toml")
out_path = Path(config['output']['path_to_output'])
scenarios = sorted([f.name for f in os.scandir(out_path) if 'csv' in f.name])
results = {s: pd.read_csv(out_path / s, index_col=0) for s in scenarios}

def ac_options(df):
	if file_kind(df) == 'breakdown':
		return df['ac_type'].unique().tolist()
	return df.index.to_list()

ac_all = sorted(set().union(*[set(ac_options(df)) for df in results.values()]))

dropdown_files = dcc.Dropdown(id='dropdown_files', options=scenarios, multi=False, value=scenarios[0], clearable=False)
dropdown_ac = dcc.Dropdown(id='dropdown_ac', options=ac_all, multi=False, value=ac_all[0], clearable=False)
fig_column = box_plot_columns(scenarios[0:1], ac_all[0:1], title='Results for ')

layout = html.Div([
		html.Div([
				html.Div(
					[html.P('Scenario'), dropdown_files, html.P('Aircraft'), dropdown_ac],
					className="pretty_container four columns",
				),
				html.Div(
					[
						html.Div(
							[html.H3('Results'), html.P(''), dcc.Graph(figure=fig_column, id='fig_column', responsive=False), html.P('')],
							className="pretty_container",
						),
					],
					id="right-column",
					className="eight columns",
				),
		],
		className="row flex-display",
		),
		html.Div(['UoW 2026'], style={'text-align': 'left'}, className='row flex-display'),
		],
			id="mainContainer2",
	style={},
		)

@callback(
	[Output('fig_column', 'figure')],
	[Input("dropdown_files", "value"), Input("dropdown_ac", "value")],
	prevent_initial_call=False,
)
def col(files, acs):
	if not isinstance(files, list):
		files = [files]
	if not isinstance(acs, list):
		acs = [acs]
	fig_column = box_plot_columns(files, acs, title='Results for ')
	return [fig_column]
