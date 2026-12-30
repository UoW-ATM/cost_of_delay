# Cost of Delay — Guidance Material

*This is the initial release of the guidance material for the new open-source tool, at the time of publication. Guidance will be maintained in GitHub.*

## Overview

- The code is a Python module, i.e. can be imported as other code.
- Set up as repository on GitHub: [https://github.com/UoW-ATM/cost_of_delay](https://github.com/UoW-ATM/cost_of_delay)
- Released under GPL v3 licence.

The code structure is based on the type of cost:

- **Tactical**
- **Strategic**
- **Cost of ATFM delay at network level** 

and then by cost elements and by phase of flight (for tactical and strategic):

- **Cost elements:** fuel, crew, fleet, maintenance, passenger (hard & soft)
- **Phases:** at-gate / taxi / en-route / arrival management

At-gate code is the most complex function. Other phases (taxi / en-route / arrival management) mostly use sub-functions from the at-gate function.

## Prerequisites



The tool requires **Python 3.11 or newer**. Install the required packages from
`requirements.txt` in the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```



## Structure

### Folders

```
cost_of_delay/
├── input/            # folder containing the input files (csv)
├── libs/             # folder with individual .py files, each file corresponds to a cost component
├── dashboard/        # folder for the dashboard
├── docs/             # folder with documentation
├── ATFM_network_cost_of_delay/ #  folder with the data and script for calculation of ATFM delay costs (network wide), where Average_ATFM_delay_cost.py is main executable file
├── Config.toml       # file containing configuration parameters and various computational coefficients
├── Cost_of_delay.py  # the main executable file
├── logs.txt          # logging output
└── Results/          # folder with output files
```

### Input files

> Names of the input files can be configured in the configuration file.

| File name | Description |
|---|---|
| `reference/` | This folder contains reference cost from the report. It is used to check the calculated values with the reference from the report. |
| `ac_types` | List of aircraft types. |
| `crew_strategic` | Crew (strategic) cost per aircraft type and scenario. |
| `crew` | Crew (tactical) cost per aircraft type and scenario. |
| `fleet_strategic` | Fleet costs per service hour. |
| `flight_data` | List of aircraft types and their proportion of flights in the total traffic. |
| `fuel_apu_use` | APU use as percent of turnaround time per aircraft type. |
| `fuel` | Fuel consumption (kg/min) per phase and aircraft type. |
| `maint_strategic_at_gate` | Maintenance cost (strategic, at gate) per aircraft type and scenario. |
| `maint_strategic_enroute` | Maintenance cost (strategic, at en-route) per aircraft type and scenario. |
| `maint_strategic_taxi` | Maintenance cost (strategic, taxi) per aircraft type and scenario. |
| `maint_tact_at_gate` | Maintenance cost (tactical, at gate) per aircraft type and scenario. |
| `maint_tact_enroute` | Maintenance cost (tactical, en-route) per aircraft type and scenario. |
| `maint_tact_taxi` | Maintenance cost (tactical, taxi) per aircraft type and scenario. |
| `pax_hard` | Pax hard cost per delay and scenario. \* |
| `pax_soft` | Pax soft cost per delay and scenario. \* |
| `pax_onboard_master` | Number of seats per aircraft type and scenario. |

\* Pax hard and soft cost files can be calculated and saved by executing `pax_hard.py` and `pax_soft.py`.

### Parameters

#### `[input]`

| Parameter name | Value | Description |
|---|---|---|
| `path_to_input` | `"input"` | Name of folder where input csv files are located |
| `ac_types` | `"ac_types"` | Name of the file with aircraft types. |
| `pax_onboard_master` | `"pax_onboard_master"` | Name of the input file |
| `pax_soft` | `"pax_soft"` | Name of the input file |
| `pax_hard` | `"pax_hard"` | Name of the input file |
| `crew` | `"crew"` | Name of the input file |
| `strategic_crew` | `"crew_strategic"` | Name of the input file |
| `strategic_fleet` | `"fleet_strategic"` | Name of the input file |
| `maint_strategic_at_gate` | `"maint_strategic_at_gate"` | Name of the input file |
| `maint_strategic_enroute` | `"maint_strategic_enroute"` | Name of the input file |
| `maint_strategic_taxi` | `"maint_strategic_taxi"` | Name of the input file |
| `maint_tact_at_gate` | `"maint_tact_at_gate"` | Name of the input file |
| `maint_tact_enroute` | `"maint_tact_enroute"` | Name of the input file |
| `maint_tact_taxi` | `"maint_tact_taxi"` | Name of the input file |
| `fuel` | `"fuel"` | Name of the input file |
| `apu_use` | `"fuel_apu_use"` | Name of the input file |
| `delay_and_flight` | `"flight_data"` | Name of the input file |
| `reference` | `"false"` | Flag to indicate if reference check is performed |

#### `[output]`

| Parameter name | Value | Description |
|---|---|---|
| `path_to_output` | `"../results/"` | Name of folder where output files are written |

#### `[parameters.fuel]`

| Parameter name | Value | Description |
|---|---|---|
| `fuel_price_low` | 0.7 | Fuel price for low scenario (EUR/kg) |
| `fuel_price_base` | 0.9 | Fuel price for base scenario (EUR/kg) |
| `fuel_price_high` | 1.1 | Fuel price for high scenario (EUR/kg) |
| `co2_price_per_tonne` | 64.76 | Price of emissions per tonne (EUR) |
| `co2_in_fuel` | 3.16 | kg of CO2 per kg of fuel burned |

#### `[parameters.at_gate.primary]`

| Parameter name | Value | Description |
|---|---|---|
| `ntwrk_propn` | 0.1 | |
| `ntwrk_propn2` | 1 | |

#### `[parameters.at_gate.rotational]`

| Parameter name | Value | Description |
|---|---|---|
| `N_rot_low` | 4 | |
| `W_rot_low` | 2 | |
| `N_rot_base` | 2 | |
| `W_rot_base` | `"None"` | |
| `N_rot_high` | 1 | |
| `W_rot_high` | 1 | |
| `rotational_reactionary_multiplier` | 0.86 | |
| `m` | 0.018090826165503 | |
| `c` | 1.426496 | |
| `narrowbody_cap` | 240 | |
| `widebody_cap` | 300 | |
| `W_base_split2` | 0.25 | |

##### `[parameters.at_gate.rotational.pax_soft]`

| Parameter name | Value | Description |
|---|---|---|
| `param_low` | 0.277777777777778 | |
| `param_base` | 1 | |
| `param_high` | 1.11111111111111 | |

###### Logit function

| Parameter name | Value | Description |
|---|---|---|
| `k` | 0.954721499256371 | |
| `a` | 3 | |
| `b` | 0.1 | |
| `c` | 0.9 | |
| `k_prime` | 0.0496750866242214 | |
| `ntwrk_propn` | 0.1 | |
| `euro_scalar` | 0.953399656923469 | |
| `inflation_coeff` | 1 | |

##### `[parameters.at_gate.rotational.pax_hard]`

| Parameter name | Value | Description |
|---|---|---|
| `power_low` | 0.7846 | |
| `power_base` | 0.7846 | |
| `power_high` | 0.7846 | |
| `constant_low` | 0.0099 | |
| `constant_base` | 0.01628 | |
| `constant_high` | 0.01991 | |
| `inflation_coeff_low` | 1 | |
| `inflation_coeff_base` | 1 | |
| `inflation_coeff_high` | 1 | |
| `inflation_value` | 1 | |

#### `[parameters.at_gate.nonrotational]`

| Parameter name | Value | Description |
|---|---|---|
| `ntwrk_propn` | 0.1 | |
| `gen_rot` | 8 | |

## Functions

### Individual functions

Individual function that calculates the cost and cost components of a flight phase for a single aircraft, delay and scenario:

**Tactical cost:**

- `at_gate`
- `taxi`
- `enroute`
- `arr_mgt`

**Strategic:**

- `strategic` — calculates all phases (`at_gate`, `taxi`, `enroute`)

**Output:**

- `components_to_csv` — function to save output for a single aircraft

### General functions (batch computation)

- `write_results` — function to calculate and write results (tactical and strategic) for a batch of aircraft, delay and scenarios
- `compare_reference` — function to calculate and write results (all aircraft, delay, scenarios) and compare with the reference files. Useful for internal checking of calculation

## Execution

Calculate cost for a single aircraft:

```bash
python3 cost_of_delay.py -ac B737 -d 300 -ph at_gate -ct tactical
```

Calculate batch of all aircraft and write output files:

```bash
python3 cost_of_delay.py
```

### Input parameters

| Argument | Long form | Default | Allowed values | Description |
|---|---|---|---|---|
| `-ac` | `--aircraft` | None | An aircraft type identifier, e.g. A332 or B737 | Aircraft type to calculate. If omitted, the script runs in batch mode instead (see Execution). Available aircraft types are: B737, B38M, CRJX, B738, A21N, B763, B744, A319, A320, A321, DH8A, AT76, DH8D, E190, A332 |
| `-sc` | `--scenario` | base | low, base, high | Cost scenario. |
| `-d` | `--delay` | 300 | 5, 15, 30, 60, 90, 120, 180, 240, 300 | Delay in minutes, must be one of [5,15,30,60,90,120,180,240,300], since default pax_soft and pax_hard tables are indexed with those values. You can use custom value if you calculate pax_soft and pax_hard tables yourself. |
| `-ph` | `--phase` | at_gate | at_gate, taxi, enroute, arr_mgt | Phase of flight. |
| `-ct` | `--cost_type` | tactical | tactical, strategic | Type of cost to calculate. |
| `-c` | `--config` | config.toml | | Name of the configuration file. |

## Code structure

An individual cost function (e.g. `at_gate`) has the following arguments:

- **Scenario:** one of the `low`, `base`, `high`
- **Aircraft type**
- **Delay** (min.)

Strategic cost function has also the input of phase, one of `at_gate`, `enroute`, `taxi`.

The result of the function is Cost (Sum) and Cost components (Partial sums).

The results can be calculated for a single aircraft, delay and scenario or a batch.

## Example

The table below shows an output of the `at_gate` function: the tactical cost components for B744 and 15 minutes of delay at the base scenario.

| ac_type | category | subcategory (unit) | cost |
|---|---|---|---|
| B744 | primary | pax_soft (€) | 62 |
| B744 | primary | pax_hard (€) | 1125 |
| B744 | primary | crew (€) | 299 |
| B744 | primary | maint (€) | 29 |
| B744 | primary | fuel (€/min) | 7 |
| B744 | rotational | pax_soft (€) | 10 |
| B744 | rotational | pax_hard (€) | 225 |
| B744 | rotational | crew (€) | 90 |
| B744 | rotational | maint (€) | 0 |
| B744 | nonrotational | pax_soft (€) | 0 |
| B744 | nonrotational | pax_hard (€) | 1 |
| B744 | nonrotational | crew (€) | 0 |
| B744 | nonrotational | maint (€) | 0 |
| B744 | nonrotational | fuel (€/min) | 0 |

# Running the dashboard

In addition to the command line version of the tool, a graphical dashboard is
provided that can run the tool and view the results.

From the **project root** (the directory containing `gui.py` and `config.toml` —
not from inside `dashboard/`) execute:

```bash
python3 gui.py
```

Then open **[http://127.0.0.1:8050](http://127.0.0.1:8050)** in your browser.

## Using the dashboard

You can navigate between pages with the **Pages** dropdown at the top.

1. **Home page** — edit the parameter fields (they're generated from `config.toml`).

2. Click **RUN**. This:

   * **Overwrites** `config.toml` (there's no confirmation — back it up first if
     needed), and runs the batch calculation of the strategic and tactical costs
     for all aircraft.
   * Resulting CSVs are written into the configured output directory.
   * The status message below the button shows *Calculation complete.* when done.

3. **Results page** — pick a **Scenario** (a CSV in the output folder) and an
   **Aircraft type**; the chart updates automatically. The page classifies each
   CSV as a tactical cost table, strategic cost table, or cost breakdown.
