import math


def pax_soft(scenario, delay, pax_soft_data):
    """Look up the passenger soft cost for a scenario and delay length.

    Args:
        scenario (str): Scenario name (e.g. 'low', 'base', 'high').
        delay (int): Delay length, used as the column label in
            `pax_soft_data`. Must match one of the column labels exactly
            (for example, those produced by `save_pax_soft`).
        pax_soft_data (pandas.DataFrame): Table indexed by scenario, with
            delay lengths as columns.

    Returns:
        float: The passenger soft cost stored in `pax_soft_data` for the
            given scenario and delay.

    Raises:
        KeyError: If `scenario` or `delay` is not found in `pax_soft_data`.
    """

    cost = pax_soft_data.loc[scenario, delay]

    return cost


def logit_function(k, a, b, c, k_prime, t):
    """Evaluate the curve used to model passenger soft cost.

    Computes ``1 / (k * (1 + exp(a - b * t ** c))) - k_prime``.

    Args:
        k (float): Scaling constant applied to the function term. Must be
            non-zero.
        a (float): Offset inside the exponent.
        b (float): Coefficient applied to ``t ** c`` inside the exponent.
        c (float): Power to which `t` is raised.
        k_prime (float): Constant subtracted from the function term.
        t (int or float): Delay length. Must be non-negative if `c` is
            fractional.

    Returns:
        float: The value of the curve at `t`.

    Raises:
        ZeroDivisionError: If `k` is zero.
        OverflowError: If ``a - b * t ** c`` is large enough to overflow
            `math.exp`.
    """

    result = ((1/(k*(1+(math.exp(a-(b*((t)**c)))))))-k_prime)

    return result


def pax_soft_function(scenario='', ac_type='', delay='', data=None, config=None):
    """Calculate the passenger soft cost of a delay.

    The cost is computed as
    ``param * inflation_value * euro_scalar * logit_function(...)``, where
    ``param`` depends on the scenario, ``inflation_value`` is the inflation
    coefficient multiplied by the result of `inflation_function()`, and the
    logistic term is evaluated at the delay length using `logit_function`.

    Args:
        scenario (str): Scenario name. Must be 'low', 'base', or 'high'.
        ac_type (str): Not used by this function. Present so that it shares
            a signature with the other cost functions.
        delay (int or float): Length of the delay. Passed to
            `logit_function`, so it must be numeric despite the
            empty-string default.
        data (dict): Not used by this function. Present so that it shares a
            signature with the other cost functions.
        config (dict): Parsed configuration. Must contain
            ``config['parameters']['at_gate']['rotational']['pax_soft']``
            with the keys 'k', 'a', 'b', 'c', 'k_prime', 'param_low',
            'param_base', 'param_high', 'ntwrk_propn', 'euro_scalar' and
            'inflation_coeff'.

    Returns:
        float: The passenger soft cost for the given scenario and delay.

    Raises:
        UnboundLocalError: If `scenario` is not 'low', 'base', or 'high'.
        KeyError: If an expected key is missing from `config`.
        TypeError: If `config` is None (the default) or if `delay` is not
            numeric.
        NameError: If `inflation_function` has not been imported into this
            module's namespace.
    """

    k = config['parameters']['at_gate']['rotational']['pax_soft']['k']
    a = config['parameters']['at_gate']['rotational']['pax_soft']['a']
    b = config['parameters']['at_gate']['rotational']['pax_soft']['b']
    c = config['parameters']['at_gate']['rotational']['pax_soft']['c']
    k_prime = config['parameters']['at_gate']['rotational']['pax_soft']['k_prime']
    if scenario == 'low':
        param = config['parameters']['at_gate']['rotational']['pax_soft']['param_low']
    elif scenario == 'base':
        param = config['parameters']['at_gate']['rotational']['pax_soft']['param_base']
    elif scenario == 'high':
        param = config['parameters']['at_gate']['rotational']['pax_soft']['param_high']

    ntwrk_propn = config['parameters']['at_gate']['rotational']['pax_soft']['ntwrk_propn']
    euro_scalar = config['parameters']['at_gate']['rotational']['pax_soft']['euro_scalar']
    inflation_coeff = config['parameters']['at_gate']['rotational']['pax_soft']['inflation_coeff']

    inflation_value = inflation_coeff*inflation_function()
    t = delay

    logit_function_value = logit_function(k, a, b, c, k_prime, t)
    cost = param * inflation_value * euro_scalar * logit_function_value
    return cost


def save_pax_soft(config=''):
    """Tabulate passenger soft costs and save them to a CSV file. Use this function
	if you want to calculate your own pax_soft costs.

    Evaluates `pax_soft_function` for every combination of the 'low', 'base'
    and 'high' scenarios and the delay lengths 5, 15, 30, 60, 90, 120, 180,
    240 and 300. Each result is multiplied by 1.055 to apply a compound
    inflation of 5.5% (see the  reference in the source
    comment). The results are written to ``pax_soft.csv`` in the current
    working directory, with one row per scenario (the index) and one column
    per delay length. Each calculated cost is also printed to stdout.

    Args:
        config (dict): Parsed configuration, in the format expected by
            `pax_soft_function`.

    Returns:
        None

    Raises:
        KeyError: If `config` is missing a key that `pax_soft_function`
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
            c = pax_soft_function(scenario=scenario, ac_type='', delay=delay, data=None, config=config)*((100+5.5)/100)  # 5.5 is compound inflation in Pax_soft.BM25
            print(c)
            row[delay] = c
        rows.append(row)

    df = pd.DataFrame(rows)
    df = df.set_index('scenario')
    df.to_csv('pax_soft.csv')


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
    save_pax_soft(config=toml_config)
