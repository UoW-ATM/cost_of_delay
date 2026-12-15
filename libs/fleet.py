
def fleet(ac_type, scenario, fleet_data):
    """Look up the fleet cost per service hour for an aircraft type and scenario.

    Args:
        ac_type (str):
        scenario (str): Scenario name (e.g. 'low', 'base', 'high').
        fleet_data (pandas.DataFrame): Table of fleet costs per service hour,
            indexed by aircraft type, with scenarios as columns.

    Returns:
        float: The fleet cost per service hour stored in `fleet_data` for the
            given aircraft type and scenario.

    Raises:
        KeyError: If `ac_type` or `scenario` is not found in `fleet_data`.
    """
    cost = fleet_data.loc[ac_type, scenario]

    return cost
