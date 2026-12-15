import os
import tomli

import logging
from pathlib import Path
"""
General purpose functions.
"""
# Define custom logging levels
IMPORTANT_INFO = 35  # Between WARNING (30) and ERROR (40)
logger = logging.getLogger(__name__)

def body_type(ac_type,ac_types):

    types = ac_types.loc[ac_type,'bodytype']

    return types

def important_info(self, message, *args, **kwargs):
    if self.isEnabledFor(IMPORTANT_INFO):
        self._log(IMPORTANT_INFO, message, args, **kwargs)

def log_df(level, df, header):
    if isinstance(level, str):
        level = getattr(logging, level)
    logger.log(level, header)
    n_rows = len(df)
    for line in df.head(n_rows).to_string().splitlines():
        logger.log(level, line)

def setup_logging(verbosity, log_to_console=True, log_to_file=None, file_reset=False, file_level=None):
    # Define the log levels in order of increasing verbosity
    levels = [logging.ERROR, IMPORTANT_INFO, logging.WARNING, logging.INFO, logging.DEBUG]

    # ERROR and WARNING are always considered, if verbosity=1 then IMPORTANT_INFO too
    level = levels[min(len(levels) - 1, verbosity)]  # Ensure the level does not exceed DEBUG

    # Create the main logger
    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)

    # Remove default handlers if they exist
    logger.handlers = []

    # Format for log messages
    log_format = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s', datefmt='%H:%M:%S')

    # Console handler (if enabled)
    if log_to_console:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(level)  # Set console log level
        console_handler.setFormatter(log_format)
        logger.addHandler(console_handler)

        logger.important_info(f"Logging to console enabled set to {logging.getLevelName(level)}")

    # File handler (if enabled)
    if log_to_file:
        # Set mode: 'w' to overwrite (reset) the file or 'a' to append
        file_mode = 'w' if file_reset else 'a'
        file_handler = logging.FileHandler(log_to_file, mode=file_mode)

        # Ensure file_level defaults to WARNING if not passed
        file_logging_level = file_level if file_level is not None else logging.WARNING
        file_handler.setLevel(file_logging_level)
        file_handler.setFormatter(log_format)
        logger.addHandler(file_handler)

        logger.important_info(f"Logging to file: {log_to_file} set to {logging.getLevelName(file_handler.level)}")

def flatten_dict(d, parent_key="", sep="."):
    """Flatten a nested dict into a single-level dict with joined keys."""
    items = {}

    for key, value in d.items():
        new_key = f"{parent_key}{sep}{key}" if parent_key else str(key)

        if isinstance(value, dict) and value:
            items.update(flatten_dict(value, new_key, sep))
        else:
            items[new_key] = value

    return items
