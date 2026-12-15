def pax_hard(scenario, delay, pax_hard_data):
    """Look up the passenger hard cost for a scenario and delay length.

    Args:
        scenario (str): Scenario name (e.g. 'low', 'base', 'high'), used as
            the row label in `pax_hard_data`.
        delay (int): Delay length, used as the column label in
            `pax_hard_data`. Must match one of the column labels exactly
            (for example, those produced by `save_pax_hard`).
        pax_hard_data (pandas.DataFrame): Table indexed by scenario, with
            delay lengths as columns.

    Returns:
        float: The passenger hard cost stored in `pax_hard_data` for the
            given scenario and delay.

    Raises:
        KeyError: If `scenario` or `delay` is not found in `pax_hard_data`.
    """

    cost = pax_hard_data.loc[scenario, delay]

    return cost


def pax_hard_function(scenario='', ac_type='', delay='', data=None, config=None):
    """Calculate the passenger hard cost of a delay using a power-law model.

    The cost is computed as ``constant * delay ** power * inflation_value``,
    where ``constant``, ``power`` and the inflation coefficient are read from
    the configuration for the chosen scenario, and ``inflation_value`` is the
    inflation coefficient multiplied by the result of `inflation_function()`.

    Args:
        scenario (str): Scenario name. Must be 'low', 'base', or 'high'.
        ac_type (str): Not used by this function. Present so that it shares
            a signature with the other cost functions.
        delay (int or float): Length of the delay. Raised to the scenario's
            power, so it must be numeric despite the empty-string default.
        data (dict): Not used by this function. Present so that it shares a
            signature with the other cost functions.
        config (dict): Parsed configuration. Must contain
            ``config['parameters']['at_gate']['rotational']['pax_hard']``
            with the keys ``constant_<scenario>``, ``power_<scenario>`` and
            ``inflation_coeff_<scenario>`` for each scenario.

    Returns:
        float: The passenger hard cost for the given scenario and delay.

    Raises:
        UnboundLocalError: If `scenario` is not 'low', 'base', or 'high'.
        KeyError: If an expected key is missing from `config`.
        TypeError: If `config` is not a nested mapping (the default is an
            empty string) or if `delay` is not numeric.
        NameError: If `inflation_function` has not been imported into this
            module's namespace.
    """

    if scenario == 'low':
        constant = config['parameters']['at_gate']['rotational']['pax_hard']['constant_low']
        power = config['parameters']['at_gate']['rotational']['pax_hard']['power_low']
        inflation_coeff = config['parameters']['at_gate']['rotational']['pax_hard']['inflation_coeff_low']

        inflation_value = inflation_coeff * inflation_function()
    if scenario == 'base':
        constant = config['parameters']['at_gate']['rotational']['pax_hard']['constant_base']
        power = config['parameters']['at_gate']['rotational']['pax_hard']['power_base']
        inflation_coeff = config['parameters']['at_gate']['rotational']['pax_hard']['inflation_coeff_base']

        inflation_value = inflation_coeff * inflation_function()
    if scenario == 'high':
        constant = config['parameters']['at_gate']['rotational']['pax_hard']['constant_high']
        power = config['parameters']['at_gate']['rotational']['pax_hard']['power_high']

        inflation_coeff = config['parameters']['at_gate']['rotational']['pax_hard']['inflation_coeff_high']

        inflation_value = inflation_coeff * inflation_function()

    cost = (constant * ((delay) ** power)) * inflation_value
    return cost


def save_pax_hard(config=''):
    """Tabulate passenger hard costs and save them to a CSV file. Use this function
	if you want to calculate your own pax_hard costs.

    Evaluates `pax_hard_function` for every combination of the 'low', 'base'
    and 'high' scenarios and the delay lengths 5, 15, 30, 60, 90, 120, 180,
    240 and 300. The results are written to ``pax_hard.csv`` in the current
    working directory, with one row per scenario (the index) and one column
    per delay length. Each calculated cost is also printed to stdout.

    Args:
        config (dict): Parsed configuration, in the format expected by
            `pax_hard_function`.

    Returns:
        None

    Raises:
        KeyError: If `config` is missing a key that `pax_hard_function`
            needs.
        TypeError: If `config` is not a nested mapping (the default is an
            empty string).
        NameError: If `pd` or `inflation_function` has not been imported
            into this module's namespace.
    """
    delays = [5, 15, 30, 60, 90, 120, 180, 240, 300]
    scenarios = ['low', 'base', 'high']

    rows = []
    for scenario in scenarios:
        row = {'scenario': scenario}
        for delay in delays:
            c = pax_hard_function(scenario=scenario, ac_type='', delay=delay, data=None, config=config)
            print(c)
            row[delay] = c
        rows.append(row)

    df = pd.DataFrame(rows)
    df = df.set_index('scenario')
    df.to_csv('pax_hard.csv')


if __name__ == '__main__':

    import tomli
    from pathlib import Path
    import pandas as pd
    from inflation import inflation_function

    def process_config_file(toml_file):
        """Load a TOML configuration file.

        Args:
            toml_file (str or pathlib.Path): Path to the TOML file.

        Returns:
            dict: The parsed contents of the file.

        Raises:
            FileNotFoundError: If `toml_file` does not exist.
            tomli.TOMLDecodeError: If the file is not valid TOML.
        """
        with open(Path(toml_file), mode="rb") as fp:
            toml_config = tomli.load(fp)

        return toml_config

    toml_config = process_config_file("../config.toml")
    save_pax_hard(config=toml_config)
