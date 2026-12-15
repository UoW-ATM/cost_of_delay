
def maint_strategic(ac_type, scenario, data):
    """Look up the strategic maintenance cost for an aircraft type and scenario.

    Args:
        ac_type (str): Aircraft type.
        scenario (str): Scenario name (e.g. 'low', 'base', 'high').
        data (pandas.DataFrame): Table indexed by aircraft type, with
            scenarios as columns.

    Returns:
        float: The strategic maintenance cost stored in `data` for the given
            aircraft type and scenario.

    Raises:
        KeyError: If `ac_type` or `scenario` is not found in `data`.
    """
    cost = data.loc[ac_type, scenario]

    return cost
