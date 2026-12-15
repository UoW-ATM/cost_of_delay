def crew(ac_type, scenario, crew_data):
    """Look up the crew cost for an aircraft type and scenario.

    Args:
        ac_type (str):
        scenario (str): Scenario name (e.g. 'low', 'base', 'high').
        crew_data (pandas.DataFrame): Table indexed by aircraft type, with
            scenarios as columns.

    Returns:
        float: The crew cost stored in `crew_data` for the given aircraft
            type and scenario. In EUR/min.

    Raises:
        KeyError: If `ac_type` or `scenario` is not found in `crew_data`.
    """
    cost = crew_data.loc[ac_type, scenario]

    return cost
