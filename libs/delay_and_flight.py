"""
The flight_data.csv comes from 'Delay and flight' sheet. The values (F82:F96) are then used to calculate averages for non-rotational costs (G97:O97). The value from table e.g. G82 is multiplied by F82.
"""
def delay_and_flight_function(ac_type, flight_data):
    """Look up the share of total traffic accounted for by an aircraft type.

    Args:
        ac_type (str):
        flight_data (pandas.DataFrame): Table indexed by aircraft type, listing
            each type's proportion of flights in the total traffic. Must
            contain a 'proportion_of_core' column.

    Returns:
        float: The proportion of flights in the total traffic that
            `ac_type` accounts for, taken from the 'proportion_of_core'
            column of `flight_data`.

    Raises:
        KeyError: If `ac_type` is not found in the index of `flight_data`, or
            if the 'proportion_of_core' column is missing.
    """
    value = flight_data.loc[ac_type, 'proportion_of_core']

    return value
