'''
    This file contains all functions needed to read the configuration file and
    set that configuration in the model.
'''

import pyomo.environ as pyo
import pandas as pd
from model.input_reading_params import *
from InputValidation.validation_mappings import CONFIG_SETTINGS_PARAMS_VALIDATION
from InputValidation.input_checker import validate_config_dataframe

def import_config(file_dir: str,
                  sheet: str) -> dict:
    '''
    Reads the configuration file that contains configuration flags and
    parameters.

    Parameters:
    -----------
    input_dir : str
        Configuration file path.

    Returns:
    --------
    config_dict : dict
        Dictionary with parameter names as keys associated to the
        corresponding value.
    '''

    config_df = pd.read_excel(file_dir, sheet_name=sheet, usecols='A:B',
                              index_col=0)

    validate_config_dataframe(file_dir, sheet, config_df, CONFIG_SETTINGS_PARAMS_VALIDATION)

    config_dict = config_df.to_dict()['Value']
    return config_dict

def set_model_config(model: pyo.ConcreteModel,
                     file_dir: str) -> pyo.ConcreteModel:
    '''
    Set model configuration parameters based on an input file.

    Parameters
    ----------
    model : pyo.ConcreteModel
        Pyomo concrete model instance.
    file_dir : str
        Directory path of the input file.

    Returns
    -------
    pyo.ConcreteModel
        Updated Pyomo concrete model with configuration parameters.

    Notes
    -----
    This function sets configuration parameters for a Pyomo concrete model
    based on information from an input file. The input file is expected to be
    in a specific format, with configuration parameters specified in a sheet
    named 'Config'. Configuration parameters are stored in the model as a
    indexed pyo.Param instance called 'CONFIG' which Set in stored in
    arr_config.

    Examples
    --------
    >>> model = pyo.ConcreteModel()
    >>> updated_model = set_model_config(model, '/path/to/config_file.xlsx')
    >>> print('Set parameters are:', updated_model.arr_config.data())
    >>> print(updated_model.CONFIG['DISCOUNT_RATE'])
    '''

    _config_dict = import_config(file_dir=file_dir,
                                 sheet=CONFIG_PARAMETERS_SHEET)


    model.arr_config = pyo.Set(initialize=_config_dict.keys())

    model.CONFIG = pyo.Param(model.arr_config, initialize=_config_dict)

    return model
