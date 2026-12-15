
def maint_tact_at_gate(scenario='', ac_type='', delay='', data=None, config=None):
    """Look up the tactical maintenance cost for an aircraft type while at the gate.

    Args:
        scenario (str): Scenario name (e.g. 'low', 'base', 'high').
        ac_type (str): Aircraft type.
        delay (str): Not used by this function. Present so that all the
            `maint_tact_*` functions share the same signature.
        data (dict): Mapping of data table names to tables. Must contain the
            key 'maint_tact_at_gate_data', whose value is a
            pandas.DataFrame indexed by aircraft type, with scenarios as
            columns.
        config (dict): Not used by this function. Present so that all the
            `maint_tact_*` functions share the same signature.

    Returns:
        float: The at-gate tactical maintenance cost for the given aircraft
            type and scenario.

    Raises:
        TypeError: If `data` is None (the default).
        KeyError: If 'maint_tact_at_gate_data' is missing from `data`, or if
            `ac_type` or `scenario` is not found in that table.
    """
    maint_tact_at_gate_data = data['maint_tact_at_gate_data']
    # print('mm',maint_tact_at_gate_data)
    cost = maint_tact_at_gate_data.loc[ac_type, scenario]

    return cost


def maint_tact_taxi(scenario='', ac_type='', delay='', data=None, config=None):
    """Look up the tactical maintenance cost for an aircraft type during taxi.

    Args:
        scenario (str): Scenario name (e.g. 'low', 'base', 'high').
        ac_type (str): Aircraft type.
        delay (str): Not used by this function. Present so that all the
            `maint_tact_*` functions share the same signature.
        data (dict): Mapping of data table names to tables. Must contain the
            key 'maint_tact_taxi_data', whose value is a pandas.DataFrame
            indexed by aircraft type, with scenarios as columns.
        config (dict): Not used by this function. Present so that all the
            `maint_tact_*` functions share the same signature.

    Returns:
        float: The taxi tactical maintenance cost for the given aircraft type
            and scenario.

    Raises:
        TypeError: If `data` is None (the default).
        KeyError: If 'maint_tact_taxi_data' is missing from `data`, or if
            `ac_type` or `scenario` is not found in that table.
    """
    maint_tact_taxi_data = data['maint_tact_taxi_data']
    # print('mm',maint_tact_at_gate_data)
    cost = maint_tact_taxi_data.loc[ac_type, scenario]

    return cost


def maint_tact_enroute(scenario='', ac_type='', delay='', data=None, config=None):
    """Look up the tactical maintenance cost for an aircraft type while en route.

    Args:
        scenario (str): Scenario name (e.g. 'low', 'base', 'high').
        ac_type (str): Aircraft type.
        delay (str): Not used by this function. Present so that all the
            `maint_tact_*` functions share the same signature.
        data (dict): Mapping of data table names to tables. Must contain the
            key 'maint_tact_enroute_data', whose value is a pandas.DataFrame
            indexed by aircraft type, with scenarios as columns.
        config (dict): Not used by this function. Present so that all the
            `maint_tact_*` functions share the same signature.

    Returns:
        float: The en-route tactical maintenance cost for the given aircraft
            type and scenario.

    Raises:
        TypeError: If `data` is None (the default).
        KeyError: If 'maint_tact_enroute_data' is missing from `data`, or if
            `ac_type` or `scenario` is not found in that table.
    """
    maint_tact_enroute_data = data['maint_tact_enroute_data']
    # print('mm',maint_tact_at_gate_data)
    cost = maint_tact_enroute_data.loc[ac_type, scenario]

    return cost
