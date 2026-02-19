'''
En este archivo se declaran todos los sets del modelo.
La idea es que la función generate_sets sea la que compila todos los sets que
se crean, cosa que sólo se llame esa función en el archivo main y se creen
todos los sets que se necesitan.
'''
import pyomo.environ as pyo
import pandas as pd
from typing import Callable
from model.input_reading_params import *
from utils.utils import get_array_from_excel, load_param_sheet
from InputValidation.validation_mappings import *


def generate_sets(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Main function to generate and initialize all necessary sets in the model.

    This function sequentially calls different set-generation functions to
    populate the model with key sets required for the optimization problem.

    Parameters
    ----------
    model : pyo.ConcreteModel
        Pyomo optimization model where sets will be defined.

    Returns
    -------
    model : pyo.ConcreteModel
        The updated Pyomo model containing all the generated sets.

    Notes
    -----
    The function initializes the following sets in the model:

    - **generate_time_sets**: Defines time-related sets (years, months, etc).
    - **generate_bus_set**: Defines bus sets.
    - **generate_fossil_fuels_set**: Defines fossil fuel categories.
    - **generate_renewable_resources_set**: Defines renewable resource categories.
    - **generate_plants_sets**: Defines sets related to power plants.
    - **generate_combined_plants_sets**: Defines combined plant sets.
    - **generate_bess_sets**: Defines battery energy storage system (BESS) sets.
    - **generate_lines_sets**: Defines transmission line sets.
    - **generate_transmission_losses_sections_set**: Defines transmission segments for loss modeling.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model = generate_sets(model)
    '''
   
    model = generate_time_sets(model)
    model = generate_bus_set(model)
    model = generate_fossil_fuels_set(model)
    model = generate_renewable_resources_set(model)
    model = generate_plants_sets(model)
    model = generate_combined_plants_sets(model)
    model = generate_bess_sets(model)
    model = generate_lines_sets(model)
    model = generate_transmission_losses_sections_set(model)

    return model

def generate_params_dependent_sets(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates and initialize sets that depend on specific model parameters.

    This function initializes various sets that require pre-defined model
    parameters. Some sets are conditionally created based on configuration flags.

    Parameters
    ----------
    model : pyo.ConcreteModel
        Pyomo optimization model where sets will be defined.

    Returns
    -------
    model : pyo.ConcreteModel
        The updated Pyomo model containing the parameter-dependent sets.

    Notes
    -----
    - The model parameters must be defined first.

    The function initializes the following sets:

    - **generate_plants_per_bus_set**: Defines plants per bus.
    - **generate_bess_per_bus_set**: Defines battery energy storage systems (BESS) per bus.
    - **generate_origin_lines_set**: Defines lines originating from each bus.
    - **generate_destination_lines_set**: Defines lines ending at each bus.
    - **generate_lines_with_capacity_limits_set**: Defines lines with capacity limits.
    - **generate_lines_without_capacity_limits_set**: Defines lines without capacity limits.

    - The condition 'model.CONFIG['FLAG_UNINODAL'] == 0' ensures that transmission expansion-related sets are only created in multi-node models.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model = generate_sets(model)
    >>> model = set_parameters(model)
    >>> model = generate_params_dependent_sets(model)
    '''

    if model.CONFIG['FLAG_UNINODAL'] == False:
        
        model = generate_plants_per_bus_set(model)
        model = generate_bess_per_bus_set(model)
        model = generate_destination_lines_set(model)
        model = generate_origin_lines_set(model)
        model = generate_lines_with_capacity_limits_set(model)
        model = generate_lines_without_capacity_limits_set(model)
    

    return model 

def get_component_set(excel_file_dir: str, sheet_name: str, params_dict: dict, validation_functions: dict[str, Callable] = dict(),
                      model: pyo.ConcreteModel = None) -> list[str]:
    '''
    Extracts a list of components (e.g., plants) considered in the model.

    This function reads an Excel sheet containing technical parameters and
    filters the components where 'FLAG_GRAL = 1', meaning they are included
    in the modeling process.

    Parameters
    ----------
    excel_file_dir : str
        Path to the Excel file containing the data.
    sheet_name : str
        Name of the sheet within the Excel file that contains the relevant data.
    params_dict : dict
        Dictionary with parameters needed to correctly interpret the Excel file.

    Returns
    -------
    plants : list[str]
        List of plant names (or other components) included in the model.

    Notes
    -----
    - The function assumes that the Excel sheet contains a column 'FLAG_GRAL',
      which indicates whether a component is included ('1') or not ('0').
    - The function relies on 'load_param_sheet' to properly read and process
      the Excel file.

    Example
    -------
    >>> excel_file_dir = 'data/plants_data.xlsx'
    >>> sheet_name = 'TechnicalParams'
    >>> params_dict = {'Barra'         : 'BARRA',
                       'Potencia'      : 'POTENCIA'} 
    >>> plants = get_component_set(excel_file_dir, sheet_name, params_dict)
    >>> print(plants)
    ['Plant_A', 'Plant_B', 'Plant_C']
    '''

    technical_sheet = load_param_sheet(excel_file_dir,
                                        sheet_name,
                                        params_dict,
                                        validation_functions,
                                        model=model)

    modeled_mask = technical_sheet['FLAG_GRAL']==1
    components = list(technical_sheet[modeled_mask].index)
    
    return components


################# Time Sets #################
def generate_time_sets(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Initializes time-related sets in the optimization model.

    This function initializes a range of time-related sets, such as years, months,
    and time periods, based on the configuration parameters.

    These sets are essential for structuring time-dependent constraints and variables
    in the optimization model.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo optimization model where the time-related sets will be defined.

    Returns
    -------
    model : pyo.ConcreteModel
        The updated Pyomo model with defined time sets.

    Notes
    -----
    - This function defines the following sets based on the configuration parameters:
    - **SET_YEARS**: A range from `ANO_INICIO` to `ANO_FIN`, inclusive.
    - **SET_MONTHS**: A range from 1 to 12.
    - **SET_MONTHS_28**: A set containing the month of February (28 days).
    - **SET_MONTHS_30**: A set containing months with 30 days.
    - **SET_MONTHS_31**: A set containing months with 31 days.
    - **SET_YEARS_MONTHS_TIME**: A 3-dimensional set containing years, months, and time periods.
        Time periods can represent hours, representative hours, or blocks, depending on the configuration.
    - **SET_YEARS_MONTHS**: A 2-dimensional set containing years and months of the simulation period.
    - **SET_MONTHS_TIMES**: A 2-dimensional set containing months and their respective time periods of the simulation period.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model.CONFIG = {'FLAG_MODO': False, 'ANO_INICIO': 2020, 'ANO_FIN': 2030, 'MES_INICIO': 1, 'MES_FIN': 12, 'BLOQUES_28': 8, 'BLOQUES_30': 8, 'BLOQUES_31': 8}
    >>> model = generate_time_sets(model)
    >>> print(list(model.SET_YEARS))
    [2020, 2021, ..., 2030]
    >>> print(list(model.SET_YEAR_MONTHS))
    [(2020, 1), (2020, 2), ..., (2030, 12)]
    >>> print(list(model.SET_MONTHS_TIMES))
    [(1, 1), (1, 2), ..., (12, 24)]
    >>> print(list(model.SET_YEARS_MONTHS_TIMES))
    [(2020, 1, 1), (2020, 1, 2), ..., (2030, 12, 24)]
    '''

    model = generate_years_set(model)
    model = generate_months_sets(model)

    if model.CONFIG['FLAG_EX_OP'] == 0: 
        if model.CONFIG['FLAG_BLOQUES'] == 1:
            model = generate_years_months_blocks_set(model)
        else:
            model = generate_years_months_representative_hours_set(model)

    else: 
        model = generate_years_months_hours_set(model)

    model = generate_years_months_set(model)
    model = generate_months_times_set(model)

    return model

def generate_years_set(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates the set of years for the optimization model.

    This function initializes a range set representing the years from the initial 
    simulation year, ANO_INICIO, to the final simulation year, ANO_FIN.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model containing the configuration parameters.

    Returns
    -------
    model : pyo.ConcreteModel
        The updated optimization model with the defined years set.

    Equations
    ---------

    - :math:`\\mathcal{A}`: Set of years of the optimization model.

    Notes
    -----
    - The function uses parameter configured in the `CONFIG` dictionary to define the range of years.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model.CONFIG = {'ANO_INICIO': 2020, 'ANO_FIN': 2030}
    >>> model = generate_years_set(model)
    >>> print(list(model.SET_YEARS))
    [2020, 2021, ..., 2030]
    '''

    model.SET_YEARS = pyo.RangeSet(int(model.CONFIG['ANO_INICIO']),
                              int(model.CONFIG['ANO_FIN']))
    
    return model

def generate_months_sets(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates the set of months for the optimization model.

    This function initializes a range set representing the months of the year, including
    the months with 28, 30, and 31 days.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model containing the configuration parameters.
    
    Returns
    -------
    model : pyo.ConcreteModel
        The updated optimization model with the defined months set.

    Equations
    ---------
    - :math:`\\mathcal{M}`: Set of twelve months of the year.
    - :math:`\\mathcal{M_{28}}`: Set of months with 28 days.
    - :math:`\\mathcal{M_{30}}`: Set of months with 30 days.
    - :math:`\\mathcal{M_{31}}`: Set of months with 31 days.
    
    Notes
    -----
    - The function initializes three sets representing months with 28, 30, and 31 days.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model = generate_months_sets(model)
    >>> print(list(model.SET_MONTHS))
    [1, 2, ..., 12]
    '''
    
    model.SET_MONTHS    = pyo.RangeSet(12)
    model.SET_MONTHS_28 = pyo.Set(initialize=[2]) 
    model.SET_MONTHS_30 = pyo.Set(initialize=[4, 6, 9, 11])
    model.SET_MONTHS_31 = pyo.Set(initialize=[1, 3, 5, 7, 8, 10, 12])

    return model

def generate_years_months_blocks_set(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates the set of years, months, and blocks for the optimization model.

    This function initializes a 3-dimensional set representing the years, months, and blocks
    based on the number of blocks in each month of each year.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model containing the configuration parameters.

    Returns
    -------
    model : pyo.ConcreteModel
        The updated optimization model with the defined years, months, and blocks set.

    Equations
    ---------

    - :math:`\\mathcal{AMT}`: 3D set of years, months, and blocks of the optimization model.
    
    Notes
    -----
    - The function identifies the number of blocks in each month based on the number of blocks
      specified in the CONFIG dictionary for each type of month (28, 30, or 31 days).
    - The definition of the 'SET_YEARS_MONTH_TIME' set requires 'SET_YEARS' and 'SET_MONTHS' to be defined first.
    - The function uses the 'check_time_border_conditions' function to determine the years and months
      on the valid time range.
    - This set is defined for the expansion optimization mode.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model.CONFIG = {'ANO_INICIO': 2020, 'ANO_FIN': 2030, 'MES_INICIO': 1, 'MES_FIN': 12, 'BLOQUES_28': 8, 'BLOQUES_30': 8, 'BLOQUES_31': 8, 'FLAG_EX_OP': 0, 'FLAG_BLOQUES': 1}
    >>> model = generate_years_set(model)
    >>> model = generate_months_sets(model)
    >>> model = generate_years_months_blocks_set(model)
    >>> print(list(model.SET_YEARS_MONTHS_BLOCKS))
    [(2020, 1, 1), (2020, 1, 2), ..., (2030, 12, 8)]
    '''

    def identify_block(model, year, month):
        if month in model.SET_MONTHS_28:
            return pyo.RangeSet(model.CONFIG['BLOQUES_28'])
        elif month in model.SET_MONTHS_30:
            return pyo.RangeSet(model.CONFIG['BLOQUES_30'])
        else:  
            return pyo.RangeSet(model.CONFIG['BLOQUES_31'])

    model.SET_YEARS_MONTHS_TIME = pyo.Set(dimen=3, initialize=lambda model: (
                            (year, month, block)
                            for year in model.SET_YEARS
                            for month in model.SET_MONTHS
                            for block in identify_block(model, year, month)
                            if check_time_border_conditions(model, year, month))) 
    
    return model

def generate_years_months_representative_hours_set(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates the set of years, months, and representative hours for the optimization model.

    This function initializes a 3-dimensional set representing the years, months, and hours
    based on the number of hours of a representative day (24 hours).

    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model containing the configuration parameters.
    
    Returns
    -------
    model : pyo.ConcreteModel
        The updated optimization model with the defined years, months, and representative hours set.
    
    Equations
    ---------
    
    - :math:`\\mathcal{AMT}`: 3D set of years, months, and representative hours of the optimization model.
    
        
    Notes
    -----
    - The function initializes the 'SET_YEARS_MONTHS_TIME' set based on the number of hours in a representative day.
    - The definition of the 'SET_YEARS_MONTH_TIME' set requires 'SET_YEARS' and 'SET_MONTHS' to be defined first.
    - The function uses the 'check_time_border_conditions' function to determine the years and months
      on the valid time range.
    - This set is defined for the expansion optimization mode with the representative hours.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model.CONFIG = {'ANO_INICIO': 2020, 'ANO_FIN': 2030, 'MES_INICIO': 1, 'MES_FIN': 12, 'FLAG_EX_OP': 0, 'FLAG_BLOQUES': 0}
    >>> model = generate_years_set(model)
    >>> model = generate_months_sets(model)
    >>> model = generate_years_months_representative_hours_set(model)
    >>> print(list(model.SET_YEARS_MONTHS_TIME))
    [(2020, 1, 1), (2020, 1, 2), ..., (2030, 12, 24)]
    '''


    model.SET_YEARS_MONTHS_TIME = pyo.Set(dimen=3, initialize=lambda model: (
                            (year, month, hour)
                            for year in model.SET_YEARS
                            for month in model.SET_MONTHS
                            for hour in pyo.RangeSet(24)
                            if check_time_border_conditions(model, year, month))) 
    
    return model

def generate_years_months_hours_set(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates the set of years, months, and hours for the optimization model.

    This function initializes a 3-dimensional set representing the years, months, and hours
    based on the number of hours in each month (672, 720, or 744 hours for 28, 30, and 31-day months, respectively).

    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model containing the configuration parameters.

    Returns
    -------
    model : pyo.ConcreteModel
        The updated optimization model with the defined years, months, and hours set.
    
    Equations
    ---------
    
    - :math:`\\mathcal{AMT}`: 3D set of years, months, and hours of the optimization model.

        
    Notes
    -----
    - The function identifies the number of hours in each month based on the number of days in the month.
    - The definition of the 'SET_YEARS_MONTHS_TIME' set requires 'SET_YEARS' and 'SET_MONTHS' to be defined first.
    - The function uses the 'check_time_border_conditions' function to determine the years and months
      on the valid time range.
    - This set is defined for the operation optimization mode.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model.CONFIG = {'ANO_INICIO': 2020, 'ANO_FIN': 2030, 'MES_INICIO': 1, 'MES_FIN': 12, 'FLAG_EX_OP': 1}
    >>> model = generate_years_set(model)
    >>> model = generate_months_sets(model)
    >>> model = generate_years_months_hours_set(model)
    >>> print(list(model.SET_YEARS_MONTHS_TIME))
    [(2020, 1, 1), (2020, 1, 2), ..., (2030, 12, 744)]
    '''


    def identify_hours(model, year, month):
        if month in model.SET_MONTHS_28:
            return pyo.RangeSet(24 * 28)
        elif month in model.SET_MONTHS_30:
            return pyo.RangeSet(24 * 30)
        else:  
            return pyo.RangeSet(24 * 31)
    
    model.SET_YEARS_MONTHS_TIME = pyo.Set(dimen=3, initialize=lambda model: (
                            (year, month, hour)
                            for year in model.SET_YEARS
                            for month in model.SET_MONTHS
                            for hour in identify_hours(model, year, month)
                            if check_time_border_conditions(model, year, month)))

    return model

def generate_years_months_set(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates the set of years and months for the optimization model.

    This function initializes a 2-dimensional set representing the years and months
    based on the valid time range specified in the configuration.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model containing the configuration parameters.

    Returns
    -------
    model : pyo.ConcreteModel
        The updated optimization model with the defined years and months set.

    Equations
    ---------
    - :math:`\\mathcal{AM}`: 2D set of years and months of the optimization model.

    
    Notes
    -----
    - The definition of the 'SET_YEARS_MONTHS' set requires 'SET_YEARS' and 'SET_MONTHS' to be defined first.
    - The function uses the 'check_time_border_conditions' function to determine the years and months
      on the valid time range.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model.CONFIG = {'ANO_INICIO': 2020, 'ANO_FIN': 2030, 'MES_INICIO': 1, 'MES_FIN': 12}
    >>> model = generate_years_set(model)
    >>> model = generate_months_sets(model)
    >>> model = generate_years_months_set(model)
    >>> print(list(model.SET_YEARS_MONTHS))
    [(2020, 1), (2020, 2), ..., (2030, 12)]
    '''


    model.SET_YEARS_MONTHS = pyo.Set(dimen=2, initialize=lambda model: (
        (year, month)
        for year in model.SET_YEARS
        for month in model.SET_MONTHS
        if check_time_border_conditions(model, year, month)))

    return model
  
def generate_months_times_set(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates the set of months and time periods for the optimization model.

    This function initializes a 2-dimensional set representing the months and time periods
    based on the valid time range specified in the configuration.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model containing the configuration parameters.
    
    Returns
    -------
    model : pyo.ConcreteModel
        The updated optimization model with the defined months and time periods set.

    Equations
    ---------
    
    - :math:`\\mathcal{MT}`: 2D set of months and time periods of the optimization model.
    
    Notes
    -----
    - The definition of the 'SET_MONTHS_TIMES' set requires 'SET_MONTHS' and 'SET_YEARS' to be defined first.
    - The function uses the 'check_time_border_conditions' function to determine the years and months
      on the valid time range.
    - If the model contains fewer than 12 months, the function will only consider the corresponding months and their respective time periods within that range.
    - If it contains more than 12 months, the function will consider all months and time periods in the respective range.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model.CONFIG = {'ANO_INICIO': 2020, 'ANO_FIN': 2030, 'MES_INICIO': 1, 'MES_FIN': 12, 'FLAG_EX_OP': 1}
    >>> model = generate_months_sets(model)
    >>> model = generate_years_set(model)
    >>> model = generate_months_times_set(model)
    >>> print(list(model.SET_MONTHS_TIMES))
    [(1, 1), (1, 2), ..., (12, 744)]
    '''

    def identify_months(model):
        for year, month, time in model.SET_YEARS_MONTHS_TIME:
            if year != model.CONFIG['ANO_INICIO'] and month == model.CONFIG['MES_INICIO']:
                break
            else:
                yield (month, time)

    model.SET_MONTHS_TIME = pyo.Set(dimen=2, initialize=identify_months)

    return model

def check_time_border_conditions(model, year, month):
    '''
    Checks if the year and month are within the valid time range.

    This function validates whether the year and month are within the specified
    time range in the configuration parameters.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model containing the configuration parameters.
    year : int
        The year to be validated.
    month : int
        The month to be validated.
    
    Returns
    -------
    bool
        True if the year and month are within the valid time range; False otherwise.
    
    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model.CONFIG = {'ANO_INICIO': 2020, 'ANO_FIN': 2030, 'MES_INICIO': 1, 'MES_FIN': 12}
    >>> check_time_border_conditions(model, 2020, 1)
    True
    >>> check_time_border_conditions(model, 2019, 12)
    False
    >>> check_time_border_conditions(model, 2030, 12)
    True
    >>> check_time_border_conditions(model, 2031, 1)
    False
    '''

    if model.CONFIG['ANO_INICIO'] != model.CONFIG['ANO_FIN']:
        if year == model.CONFIG['ANO_INICIO'] and month >= model.CONFIG['MES_INICIO']:
            return True
        elif year == model.CONFIG['ANO_FIN'] and month <= model.CONFIG['MES_FIN']:
            return True
        elif model.CONFIG['ANO_INICIO'] < year < model.CONFIG['ANO_FIN']:
            return True
    else:
        if model.CONFIG['MES_INICIO'] <= month <= model.CONFIG['MES_FIN']:
            return True
    return False


################# Plants Sets ###############
def generate_plants_sets(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates sets of power plants for the optimization model.

    This function initializes various sets representing different types of
    power plants (fixed thermal, candidate thermal, fixed ERNC, candidate ERNC and failure.)
    by reading data from external Excel files.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model.

    Returns
    -------
    pyo.ConcreteModel
        The optimization model with initialized plant-related sets.

    Equations
    ---------
    - :math:`\\mathcal{J}_{term-f}`: Set of fixed thermal plants.
    - :math:`\\mathcal{J}_{term-c}`: Set of candidate thermal plants.
    - :math:`\\mathcal{J}_{ERNC-f}`: Set of fixed ERNC plants.
    - :math:`\\mathcal{J}_{ERNC-c}`: Set of candidate ERNC plants.
    - :math:`\\mathcal{F}`: Set of failure plants.

    Notes
    -----
    - Each set is populated by extracting plant names from predefined Excel
      files using 'get_component_set'.
    - The function also initializes a failure set ('SET_FAILURE_PLANTS') using
      'get_array_from_excel'.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = generate_plants_sets(model)
    >>> print(list(model.SET_FIXED_THERMAL_PLANTS))
    ['Plant_A', 'Plant_B', 'Plant_C']
    '''
    
    model.SET_FIXED_THERMAL_PLANTS = pyo.Set(
                initialize=get_component_set(
                excel_file_dir=THERMAL_PLANTS_FIXED_FILE,
                sheet_name=THERMAL_PLANTS_TECHNICAL_SHEET,
                params_dict=THERMAL_PLANTS_TECHNICAL_PARAMS,
                validation_functions=THERMAL_PLANTS_TECHNICAL_PARAMS_VALIDATION,
                model=model))
    
    model.SET_CANDIDATE_THERMAL_PLANTS = pyo.Set(
                initialize=get_component_set(
                excel_file_dir=THERMAL_PLANTS_CANDIDATE_FILE,
                sheet_name=THERMAL_PLANTS_TECHNICAL_SHEET,
                params_dict=THERMAL_PLANTS_TECHNICAL_PARAMS,
                validation_functions=THERMAL_PLANTS_TECHNICAL_PARAMS_VALIDATION,
                model=model))
        
    model.SET_FIXED_ERNC_PLANTS = pyo.Set(
                initialize=get_component_set(
                excel_file_dir=ERNC_PLANTS_FIXED_FILE,
                sheet_name=ERNC_PLANTS_TECHNICAL_SHEET,
                params_dict=ERNC_PLANTS_TECHNICAL_PARAMS,
                validation_functions=ERNC_PLANTS_TECHNICAL_PARAMS_VALIDATION,
                model=model))
    
    model.SET_CANDIDATE_ERNC_PLANTS = pyo.Set(
                initialize=get_component_set(
                excel_file_dir=ERNC_PLANTS_CANDIDATE_FILE,
                sheet_name=ERNC_PLANTS_TECHNICAL_SHEET,
                params_dict=ERNC_PLANTS_TECHNICAL_PARAMS,
                validation_functions=ERNC_PLANTS_TECHNICAL_PARAMS_VALIDATION,
                model=model))    

    model.SET_FAILURE_PLANTS = pyo.Set(
                initialize=get_array_from_excel(
                excel_file=FAILURE_PLANTS_FILE,
                sheet=FAILURE_PLANTS_SHEET,
                range=FAILURE_PLANTS_SET_RANGE))

    return model

def generate_combined_plants_sets(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates combined sets of power plants.

    This function creates aggregated sets by combining individual power plant
    sets (fixed thermal, candidate thermal, fixed ERNC and candidate ERNC).

    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model containing pre-defined plant sets.

    Returns
    -------
    pyo.ConcreteModel
        The optimization model with initialized combined sets.

    Combined Sets
    -------------
    - 'SET_ERNC_PLANTS': Includes all ERNC plants (fixed and candidate).
    - 'SET_THERMAL_PLANTS': Includes all thermal plants (fixed and candidate).
    - 'SET_FIXED_PLANTS': Includes all fixed plants (thermal and ERNC).
    - 'SET_CANDIDATE_PLANTS': Includes all candidate plants (thermal and ERNC).
    - 'SET_PLANTS': Includes all plants (fixed and candidate).

    Equations
    ---------
    - :math:`\\mathcal{J}_{term}`: Set of thermal plants.    
    - :math:`\\mathcal{J}_{ERNC}`: Set of ERNC plants.
    - :math:`\\mathcal{J}_{fixed}`: Set of fixed plants.
    - :math:`\\mathcal{J}_{candidate}`: Set of candidate plants.
    - :math:`\\mathcal{J}`: Set of plants.

    Notes
    -----
    - The function uses the predefined plant sets created by 'generate_plants_sets'.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = generate_plants_sets(model)
    >>> model = generate_combined_plants_sets(model)
    >>> print(list(model.SET_PLANTS))
    ['Plant_A', 'Plant_B', 'Plant_C', 'Plant_D']
    '''

    model.SET_ERNC_PLANTS = model.SET_FIXED_ERNC_PLANTS | model.SET_CANDIDATE_ERNC_PLANTS
    model.SET_THERMAL_PLANTS = model.SET_FIXED_THERMAL_PLANTS | model.SET_CANDIDATE_THERMAL_PLANTS
    model.SET_FIXED_PLANTS = model.SET_FIXED_THERMAL_PLANTS | model.SET_FIXED_ERNC_PLANTS
    model.SET_CANDIDATE_PLANTS = model.SET_CANDIDATE_THERMAL_PLANTS | model.SET_CANDIDATE_ERNC_PLANTS
    model.SET_PLANTS = model.SET_FIXED_PLANTS | model.SET_CANDIDATE_PLANTS

    return model

def generate_plants_per_bus_set(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates set of plants per bus.

    This function initializes a set of plants per bus by filtering based on the bus to which they are connected.
    
    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model containing pre-defined plant sets.
    
    Returns
    -------
    pyo.ConcreteModel
        The optimization model with initialized set of plants per bus.

    Equations
    ---------
    - :math:`\\mathcal{J}_{n}`: Set of plants connected to bus n.  

    Notes
    -----
    - The set is indexed by bus names.
    - Uses PARAM_PLANTS_PARAMETERS['BARRA', plant] to identify the bus to which each plant is connected,
      where plant is the plant name.
    - The definition of the 'SET_PLANTS_PER_BUS' set requires 'SET_BUSES' and 'SET_PLANTS' to be defined first.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = generate_plants_per_bus_set(model)
    >>> print(list(model.SET_PLANTS_PER_BUS['Bus_1']))
    ['Plant_A', 'Plant_B', 'Plant_C']

    '''

    def plants_per_bus_initializer(model: pyo.ConcreteModel, bus: str) -> pyo.ConcreteModel:
        '''
        Returns a generator of plants connected to a specific bus.

        Parameters
        ----------
        model : pyo.ConcreteModel
            The optimization model containing pre-defined plant sets.
        bus : str
            Name of the bus to which the plants are connected.
        
        Returns
        -------
        generator
            A generator of plants connected to the specified bus.

        Raises
        ------
        None
        '''

        return (plant for plant in model.SET_PLANTS if model.PARAM_PLANTS_PARAMETERS['BARRA', plant] == bus)
    
    model.SET_PLANTS_PER_BUS = pyo.Set(model.SET_BUSES, initialize=plants_per_bus_initializer)

    return model


################# Bus Sets ################
def generate_bus_set(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates the set of buses for the optimization model.

    This function reads the bus names from an external Excel file and initializes
    the bus set in the optimization model.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model where the bus set will be defined.

    Returns
    -------
    pyo.ConcreteModel
        The optimization model with the initialized bus set.

    Equations
    ---------
    - :math:`\\mathcal{N}`: Set of buses of the optimization model. 

    Notes
    -----
    - The function reads the bus names from the `CONFIG_FILE` Excel file.
    - The bus names are extracted from the `CONFIG_SETS_SHEET` sheet.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = generate_bus_set(model)
    >>> print(list(model.SET_BUSES))
    ['Bus_1', 'Bus_2', 'Bus_3']
    '''

    config_sets = pd.read_excel(CONFIG_FILE, sheet_name=CONFIG_SETS_SHEET)
    buses = config_sets['Barras'].dropna().values
    model.SET_BUSES = pyo.Set(initialize=buses)

    return model


################# Lines Sets ################
def generate_lines_sets(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates the set of transmission lines.

    This function reads transmission line data from external Excel files and
    initializes the fixed transmission lines, candidate transmission lines, and
    the combined set of all transmission lines.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model where the line set will be defined.
    
    Returns
    -------
    pyo.ConcreteModel
        The optimization model with the initialized line sets.

    Equations
    ---------
    - :math:`\\mathcal{L}`: Set of transmission lines.
    - :math:`\\mathcal{L}_{fixed}`: Set of fixed transmission lines.
    - :math:`\\mathcal{L}_{candidate}`: Set of candidate transmission lines. 
    
    Notes
    -----
    - The function reads line data from external Excel files using get_component_set.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = generate_lines_sets(model)
    >>> print(list(model.SET_LINES))
    ['Line_1', 'Line_2', 'Line_3']
    '''

    model.SET_FIXED_LINES = pyo.Set(
                    initialize=get_component_set(
                    excel_file_dir=LINES_FIXED_FILE,
                    sheet_name=LINES_TECHNICAL_SHEET,
                    params_dict=LINES_TECHNICAL_PARAMS,
                    validation_functions=LINES_TECHNICAL_PARAMS_VALIDATION,
                    model=model))
    
    model.SET_CANDIDATE_LINES = pyo.Set(
                    initialize=get_component_set(
                    excel_file_dir=LINES_CANDIDATE_FILE,
                    sheet_name=LINES_TECHNICAL_SHEET,
                    params_dict=LINES_TECHNICAL_PARAMS,
                    validation_functions=LINES_TECHNICAL_PARAMS_VALIDATION,
                    model=model))

    model.SET_LINES = model.SET_FIXED_LINES | model.SET_CANDIDATE_LINES

    return model

def generate_transmission_losses_sections_set(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates a Pyomo set for the linear sections of transmission lines, based on
    the number of transmission sections specified in the configuration.

    This function creates a range set representing the different sections of 
    transmission lines, which are used in loss calculations or other modeling 
    purposes in the optimization.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo optimization model that will be updated with the new set representing
        the transmission line sections.

    Returns
    -------
    pyo.ConcreteModel
        The updated Pyomo model with the set representing the transmission line sections.

    Equations
    ---------
    - :math:`\\mathcal{S}`: Set of transmission line sections.

    Notes
    -----
    - The set SET_TRANSMISSION_LOSSES_SECTIONS is initialized based on the value of TRAMOS_TX in the
      model.CONFIG dictionary, which specifies the total number of transmission sections.
    - This set is typically used in calculations related to transmission line losses,
      where each section corresponds to a specific part of the transmission network.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model.CONFIG = {'TRAMOS_TX': 5}
    >>> model = generate_transmission_losses_sections_set(model)
    >>> print(list(model.SET_TRANSMISSION_LOSSES_SECTIONS))
    [1, 2, 3, 4, 5]
    '''

    model.SET_TRANSMISSION_LOSSES_SECTIONS = pyo.RangeSet(model.CONFIG['TRAMOS_TX'])

    return model

def generate_origin_lines_set(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates the set of transmission lines originating from each bus.

    This function creates a set of lines originating from each bus by filtering
    the lines based on the origin bus.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model containing the transmission line sets.
    
    Returns
    -------
    pyo.ConcreteModel
        The updated optimization model with the set of transmission lines originating from each bus.

    Equations
    ---------
    - :math:`\\mathcal{L}^{O}_{n}`: Set of transmission lines originating from bus n.

    Notes
    -----
    - The set is indexed by bus names.
    - Uses the PARAM_LINES_PARAMETERS parameter to identify the origin bus of each line.
    - The definition of the 'SET_ORIGIN_LINES_PER_BUS' set requires 'SET_BUSES' and 'SET_LINES' to be defined first.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = generate_origin_lines_set(model)
    >>> print(list(model.SET_ORIGIN_LINES_PER_BUS['Bus_1']))
    ['Line_1', 'Line_2', 'Line_3']
    '''

    def origin_lines_nodes_per_bus_initializer(model: pyo.ConcreteModel, bus: str) -> pyo.ConcreteModel:
        '''
        Returns a generator of lines originating from a specific bus.

        Parameters
        ----------
        model : pyo.ConcreteModel
            The optimization model containing the transmission line sets.
            bus : str
                Name of the bus from which the lines originate.
        
        Returns
        -------
        generator
            A generator of lines originating from the specified bus.

        Raises
        ------
        None
        '''
        return (line for line in model.SET_LINES if model.PARAM_LINES_PARAMETERS['NODO_ORIGEN', line] == bus)
    
    model.SET_ORIGIN_LINES_PER_BUS = pyo.Set(model.SET_BUSES, initialize=origin_lines_nodes_per_bus_initializer)

    return model

def generate_destination_lines_set(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates the set of transmission lines ending at each bus.

    This function creates a set of lines ending at each bus by filtering the lines
    based on the destination bus.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model containing the transmission line sets.

    Returns
    -------
    pyo.ConcreteModel
        The updated optimization model with the set of transmission lines ending at each bus.

    Equations
    ---------
    - :math:`\\mathcal{L}^{D}_{n}`: Set of transmission lines ending at bus n.

    Notes
    -----
    - The set is indexed by bus names.
    - Uses the PARAM_LINES_PARAMETERS parameter to identify the destination bus of each line.
    - The definition of the 'SET_DESTINATION_LINES_PER_BUS' set requires 'SET_BUSES' and 'SET_LINES' to be defined first.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = generate_destination_lines_set(model)
    >>> print(list(model.SET_DESTINATION_LINES_PER_BUS['Bus_1']))
    ['Line_1', 'Line_2', 'Line_3']
    '''
   
    def destination_lines_nodes_per_bus_initializer(model: pyo.ConcreteModel, bus: str) -> pyo.ConcreteModel:
        '''
        Returns a generator of lines ending at a specific bus.

        Parameters
        ----------
        model : pyo.ConcreteModel
            The optimization model containing the transmission line sets.
            bus : str
                Name of the bus at which the lines end.

        Returns
        -------
        generator
            A generator of lines ending at the specified bus.
        
        Raises
        ------
        None
        '''
        return (line for line in model.SET_LINES if model.PARAM_LINES_PARAMETERS['NODO_DESTINO', line] == bus)
    
    model.SET_DESTINATION_LINES_PER_BUS = pyo.Set(model.SET_BUSES, initialize=destination_lines_nodes_per_bus_initializer)

    return model

def generate_lines_with_capacity_limits_set(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates the set of transmission lines with capacity limits.

    This function creates a set of lines with capacity limits by filtering the lines
    based on the capacity flag.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model containing the transmission line sets.

    Returns
    -------
    pyo.ConcreteModel
        The updated optimization model with the set of lines with capacity limits.

    Equations
    ---------
    - :math:`\\mathcal{L}^{Max}`: Set of transmission lines with capacity limits. 

    Notes
    -----
    - The set is indexed by line names.
    - Uses the PARAM_LINES_PARAMETERS parameter to identify the capacity flag of each line.
    - A transmission line with capacity limits means that the line can transmit a limited amount of power.
    - The capacity flag is defined in the 'FLAG_CAPACIDAD' column of the 'LINES_TECHNICAL_SHEET' sheet.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = generate_lines_with_capacity_limits_set(model)
    >>> print(list(model.SET_LINES_WITH_POWER_LIMITS))
    ['Line_1', 'Line_2', 'Line_3']
    '''

    model.SET_LINES_WITH_POWER_LIMITS = pyo.Set(dimen=1, initialize=lambda model: (
                                            (line)
                                            for line in model.SET_LINES
                                            if model.PARAM_LINES_PARAMETERS['FLAG_CAPACIDAD', line] == 1))

    return model

def generate_lines_without_capacity_limits_set(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates the set of transmission lines without capacity limits.

    This function creates a set of lines without capacity limits by filtering the lines
    based on the capacity flag.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model containing the transmission line sets.
    
    Returns
    -------
    pyo.ConcreteModel
        The updated optimization model with the set of lines without capacity limits.

    Equations
    ---------
    - :math:`\\mathcal{L}^{Inf}`: Set of transmission lines without capacity limits. 


    Notes
    -----
    - The set is indexed by line names.
    - Uses the `PARAM_LINES_PARAMETERS` parameter to identify the capacity flag of each line.
    - A transmission line without capacity limit means that a line can transmit an unlimited amount of power.
    - The capacity flag is defined in the 'FLAG_CAPACIDAD' column of the 'LINES_TECHNICAL_SHEET' sheet.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = generate_lines_without_capacity_limits_set(model)
    >>> print(list(model.SET_LINES_WITHOUT_POWER_LIMITS))
    ['Line_1', 'Line_2', 'Line_3']
    '''

    model.SET_LINES_WITHOUT_LIMITS = pyo.Set(dimen=1, initialize=lambda model: (
                                            (line)
                                            for line in model.SET_LINES
                                            if model.PARAM_LINES_PARAMETERS['FLAG_CAPACIDAD', line] == 0))

    return model


################# BESS Sets #################
def generate_bess_sets(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates the set of battery energy storage systems (BESS) for the optimization model.

    This function reads BESS data from external Excel files and initializes the fixed BESS,
    candidate BESS, and the combined set of all BESS.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model where the BESS set will be defined.

    Returns
    -------
    pyo.ConcreteModel
        The optimization model with the initialized BESS sets.

    Equations
    ---------
    - :math:`\\mathcal{B}`: Set of battery energy storage systems.
    - :math:`\\mathcal{B}_{fixed}`: Set of fixed battery energy storage systems.
    - :math:`\\mathcal{B}_{candidate}`: Set of candidate battery energy storage systems. 

    
    Notes
    -----
    - The function reads BESS data from external Excel files using get_component_set.
    
    Example
    -------
    >>> model = pyo.ConcreteModel() 
    >>> model = generate_bess_sets(model)
    >>> print(list(model.SET_BESS))
    ['BESS_1', 'BESS_2', 'BESS_3']
    '''
 
    model.SET_FIXED_BESS = pyo.Set(
                    initialize=get_component_set(
                    excel_file_dir=BESS_FIXED_FILE,
                    sheet_name=BESS_TECHNICAL_SHEET,
                    params_dict=BESS_TECHNICAL_PARAMS,
                    validation_functions=BESS_TECHNICAL_PARAMS_VALIDATION,
                    model=model))
    
    model.SET_CANDIDATE_BESS = pyo.Set(
                    initialize=get_component_set(
                    excel_file_dir=BESS_CANDIDATE_FILE,
                    sheet_name=BESS_TECHNICAL_SHEET,
                    params_dict=BESS_TECHNICAL_PARAMS,
                    validation_functions=BESS_TECHNICAL_PARAMS_VALIDATION,
                    model=model))
    
    model.SET_BESS = model.SET_FIXED_BESS | model.SET_CANDIDATE_BESS

    return model

def generate_bess_per_bus_set(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates the set of battery energy storage systems (BESS) per bus.

    This function creates a set of BESS per bus by filtering the BESS based on the bus to which they are connected.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model containing the BESS sets.
    
    Returns
    -------
    pyo.ConcreteModel
        The updated optimization model with the set of BESS per bus.

    Equations
    ---------
    - :math:`\\mathcal{B}_{n}`: Set of BESS connected to bus n. 

    
    Notes
    -----
    - The set is indexed by bus names.
    - Uses the PARAM_BESS_PARAMETERS parameter to identify the bus to which each BESS is connected.
    - The definition of the 'SET_BESS_PER_BUS' set requires 'SET_BUSES' and 'SET_BESS' to be defined first.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = generate_bess_per_bus_set(model)
    >>> print(list(model.SET_BESS_PER_BUS['Bus_1']))
    ['BESS_1', 'BESS_2', 'BESS_3']
    '''

    def bess_per_bus_initializer(model: pyo.ConcreteModel, bus: str) -> pyo.ConcreteModel:
        '''
        Returns a generator of BESS connected to a specific bus.

        Parameters
        ----------
        model : pyo.ConcreteModel
            The optimization model containing the BESS sets.
            bus : str
                Name of the bus to which the BESS are connected.
        
        Returns
        -------
        generator
            A generator of BESS connected to the specified bus.
        
        Raises
        ------
        None
        '''
        return (bess for bess in model.SET_BESS if model.PARAM_BESS_PARAMETERS['BARRA', bess] == bus)
    
    model.SET_BESS_PER_BUS = pyo.Set(model.SET_BUSES, initialize=bess_per_bus_initializer)

    return model


################# Fuel Sets #################
def generate_fossil_fuels_set(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Generates the set of fossil fuels for the optimization model.

    This function reads fossil fuel data from an external Excel file and initializes
    the fossil fuels set in the optimization model.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model where the fossil fuel set will be defined.
    
    Returns
    -------
    pyo.ConcreteModel
        The optimization model with the initialized fossil fuel set.
    
    Notes
    -----
    - The function reads fossil fuel names from the `CONFIG_FILE` Excel file.
    - The fossil fuel names are extracted from the `CONFIG_SETS_SHEET` sheet.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = generate_fossil_fuels_set(model)
    >>> print(list(model.SET_FOSSIL_FUELS))
    ['Fuel_1', 'Fuel_2', 'Fuel_3']    
    '''

    config_sets = pd.read_excel(CONFIG_FILE, sheet_name=CONFIG_SETS_SHEET)
    fuels = config_sets['Combustibles'].dropna().values
    model.SET_FOSSIL_FUELS = pyo.Set(initialize=fuels)

    return model

def generate_renewable_resources_set(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Initializes the set of renewable resources for the optimization model.

    This function reads renewable resource data from an external Excel file and initializes
    the renewable resources set in the optimization model.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The optimization model where the renewable resource set will be defined.

    Returns
    -------
    pyo.ConcreteModel
        The optimization model with the initialized renewable resource set.

    Notes
    -----
    - The function reads renewable resource names from the `CONFIG_FILE` Excel file.
    - The renewable resource names are extracted from the `CONFIG_SETS_SHEET` sheet.
    - This set is only used to validate the renewable sources in the input data.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = generate_renewable_resources_set(model)
    >>> print(list(model.SET_RENEWABLE_RESOURCES))
    ['Solar', 'Eolico', 'Hidro']
    '''

    config_sets = pd.read_excel(CONFIG_FILE, sheet_name=CONFIG_SETS_SHEET)
    renewables = config_sets['Renovables'].dropna().values
    model.SET_RENEWABLE_RESOURCES = pyo.Set(initialize=renewables)

    return model


