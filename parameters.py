'''
File where the parameters used in the optimization model are declared
'''

import pyomo.environ as pyo
import pandas as pd
from model.input_reading_params import *
from utils.utils import load_param_sheet
from InputValidation.validation_mappings import *
from InputValidation.input_checker import validate_parameter_dataframe

################# Set Parameters #################
def set_parameters(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    This function declares all parameters of the model. 

    Parameters
    ----------
    model : pyo.ConcreteModel
        Optimization model
        The model must contain the following sets:

        - 'SET_PLANTS'
        - 'SET_FIXED_PLANTS'
        - 'SET_CANDIDATE_PLANTS'
        - 'SET_BESS'
        - 'SET_FIXED_BESS'
        - 'SET_CANDIDATE_BESS'
        - 'SET_YEARS_MONTHS'
        - 'SET_YEARS_MONTHS_TIME'
        - 'SET_MONTHS_TIME'
        - 'SET_ERNC_PLANTS'

    Returns
    -------
    model : pyo.ConcreteModel
        Optimization model with parameters declared

    Notes
    -----
    - The function sets various parameters in the optimization model related to plants,
      BESS, instalment, demand, renewable profiles, failure, fuels prices, fuels power limit,
      plants total variable costs, renewable quota, and line parameters.
    - If the configuration parameter 'FLAG_EX_OP' is set to 0, the function sets the time
      durations for blocks or representative days.
    - If the configuration parameter 'FLAG_UNINODAL' is set to 0, the function sets all the
      lines related parameters.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model = generate_sets(model)
    >>> model = set_parameters(model)
    '''

    model = set_plants_params(model)
    model = set_bess_params(model)
    model = set_instalment_params(model)
    model = set_demand(model)                   
    model = set_renewable_profiles(model)
    model = set_failure_params(model)
    model = set_fuels_prices(model)
    model = set_fuels_power_limit(model)
    model = set_plants_total_variable_costs(model)
    model = set_renewable_quota(model)

    if model.CONFIG['FLAG_EX_OP'] == 0:
        model = set_time_durations(model)

    if model.CONFIG['FLAG_UNINODAL'] == 0:
        model = set_lines_params(model)
        model = set_line_sections_capacities_params(model)
        model = set_line_losses_params(model)

    return model

################# Plants Parameters #################
def set_plants_params(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    This function declares the parameter called 'PARAM_PLANTS_PARAMETERS', which contains
    all the parameters related to the plant name. This can be accessed
    by the model.PARAM_PLANTS_PARAMETERS['param name', 'plant name'].

    Parameters
    ----------
    model : pyo.ConcreteModel
        Optimization model
        The model must contain the following sets:

        - SET_PLANTS: Set with the plants in the optimization model
        - SET_FIXED_PLANTS: Set with the fixed plants in the optimization model
        - SET_CANDIDATE_PLANTS: Set with the candidate plants in the optimization model

    Returns
    -------
    model : pyo.ConcreteModel
        Optimization model with 'PARAM_PLANTS_PARAMETERS' declared

    Notes
    -----
    - It combine data from thermal and ernc plants excel files into a single parameter
      set for the optimization model.
    - The plants_params_initializer function provides the initialization for the
      'PARAM_PLANTS_PARAMETERS' parameter, which depends on the specific plant and
      parameter name.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model = generate_sets(model)
    >>> model = set_plants_params(model)
    >>> model.PARAM_PLANTS_PARAMETERS['param name', 'plant name']
    >>> model.PARAM_PLANTS_PARAMETERS.pprint()
    '''
    thermal_sheets = load_thermal_plants_sheets(model)
    ernc_plants_sheet = load_ernc_plants_sheets(model)

    plants_sheets = pd.concat([thermal_sheets,
                               ernc_plants_sheet], axis=0)
    
    model.SET_PLANTS_PARAMS = pyo.Set(initialize=list(plants_sheets.columns))

    def plants_params_initializer(model, param, plant):

        return plants_sheets.at[plant, param]
    
    model.PARAM_PLANTS_PARAMETERS = pyo.Param(model.SET_PLANTS_PARAMS,
                                    model.SET_PLANTS,
                                    initialize=plants_params_initializer,
                                    within=pyo.Any)

    if any(model.PARAM_PLANTS_PARAMETERS['FLAG_INVERSION', plant] == 1 for plant in model.SET_FIXED_PLANTS):
        print("\033[1mAdvertencia: Se ha considerado la inversión de al menos una planta fija.\033[0m")

    return model
    
def load_thermal_plants_sheets(model: pyo.ConcreteModel) -> pd.DataFrame:
    '''
    This function reads the parameters provided in folder 'Termicas' that
    depends only on the plant name and conglomerates them into one DataFrame.
    This parameter are in fixed and candidate thermal plants excel files.

    Parameters
    ----------
    model : pyo.ConcreteModel
        Optimization model

    Returns
    -------
    thermal_sheets : pd.DataFrame
        DataFrame with all thermal plants parameters
    
    Notes
    -----
    - The function loads the parameters from the fixed and candidate thermal plants, 
      and validates the data according to the validation functions provided in the
      InputValidation/validation_mappings.py file.
    
    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> thermal_sheets = load_thermal_plants_sheets(model)
    '''
    try:
        fixed_thermal_technical_sheet = load_param_sheet(
                            excel_file_dir=THERMAL_PLANTS_FIXED_FILE,
                            sheet_name=THERMAL_PLANTS_TECHNICAL_SHEET,
                            params_dict=THERMAL_PLANTS_TECHNICAL_PARAMS,
                            model=model)
        fixed_thermal_costs_sheet = load_param_sheet(
                            excel_file_dir=THERMAL_PLANTS_FIXED_FILE,
                            sheet_name=THERMAL_PLANTS_COSTS_SHEET,
                            params_dict=FIXED_THERMAL_PLANTS_COSTS_PARAMS,
                            validation_functions=FIXED_THERMAL_PLANTS_COSTS_PARAMS_VALIDATION,
                            model=model)
        candidate_thermal_technical_sheet = load_param_sheet(
                            excel_file_dir=THERMAL_PLANTS_CANDIDATE_FILE,
                            sheet_name=THERMAL_PLANTS_TECHNICAL_SHEET,
                            params_dict=THERMAL_PLANTS_TECHNICAL_PARAMS,
                            model=model)
        candidate_thermal_costs_sheet = load_param_sheet(
                            excel_file_dir=THERMAL_PLANTS_CANDIDATE_FILE,
                            sheet_name=THERMAL_PLANTS_COSTS_SHEET,
                            params_dict=CANDIDATE_THERMAL_PLANTS_COSTS_PARAMS,
                            validation_functions=CANDIDATE_THERMAL_PLANTS_COSTS_PARAMS_VALIDATION,
                            model=model)
        fixed_sheets = pd.concat([fixed_thermal_technical_sheet,
                                  fixed_thermal_costs_sheet], axis=1)
        candidate_sheets = pd.concat([candidate_thermal_technical_sheet,
                                      candidate_thermal_costs_sheet], axis=1)
        
        thermal_sheets = pd.concat([fixed_sheets,
                                    candidate_sheets], axis=0)
        
    except pd.errors.InvalidIndexError:
        raise ValueError(
            'Make sure that rows bellow data are clean in thermal plants excel file')

    return thermal_sheets

def load_ernc_plants_sheets(model: pyo.ConcreteModel) -> pd.DataFrame:
    '''
    This function reads the parameters provided in folder 'ERNC' that
    depends only on the plant name and conglomerates them into one DataFrame.
    This parameter are in fixed and candidate remewable plants excel files.

    Parameters
    ----------
    model : pyo.ConcreteModel
        Optimization model

    Returns
    -------
    thermal_sheets : pd.DataFrame
        DataFrame with all ernc plants parameters
    
    Notes
    -----
    - The function loads the parameters from the fixed and candidate ernc plants, 
      and validates the data according to the validation functions provided in the
      InputValidation/validation_mappings.py file.
    
    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> ernc_sheets = load_ernc_plants_sheets(model)
    '''
    try:
        fixed_ernc_technical_sheet = load_param_sheet(
                            excel_file_dir=ERNC_PLANTS_FIXED_FILE,
                            sheet_name=ERNC_PLANTS_TECHNICAL_SHEET,
                            params_dict=ERNC_PLANTS_TECHNICAL_PARAMS,
                            model=model)
        fixed_ernc_costs_sheet = load_param_sheet(
                            excel_file_dir=ERNC_PLANTS_FIXED_FILE,
                            sheet_name=ERNC_PLANTS_COSTS_SHEET,
                            params_dict=FIXED_ERNC_PLANTS_COSTS_PARAMS,
                            validation_functions=FIXED_ERNC_PLANTS_COSTS_PARAMS_VALIDATION,
                            model=model)
        candidate_ernc_technical_sheet = load_param_sheet(
                            excel_file_dir=ERNC_PLANTS_CANDIDATE_FILE,
                            sheet_name=ERNC_PLANTS_TECHNICAL_SHEET,
                            params_dict=ERNC_PLANTS_TECHNICAL_PARAMS,
                            model=model)
        candidate_ernc_costs_sheet = load_param_sheet(
                            excel_file_dir=ERNC_PLANTS_CANDIDATE_FILE,
                            sheet_name=ERNC_PLANTS_COSTS_SHEET,
                            params_dict=CANDIDATE_ERNC_PLANTS_COSTS_PARAMS,
                            validation_functions=CANDIDATE_ERNC_PLANTS_COSTS_PARAMS_VALIDATION,
                            model=model)

        fixed_sheet = pd.concat([fixed_ernc_technical_sheet,
                                fixed_ernc_costs_sheet], axis=1)
        
        candidate_sheet = pd.concat([candidate_ernc_technical_sheet,
                                    candidate_ernc_costs_sheet], axis=1)

        fixed_sheet = fixed_sheet.dropna(axis=1, how='all')
        candidate_sheet = candidate_sheet.dropna(axis=1, how='all')

        ernc_sheets = pd.concat([fixed_sheet,
                                candidate_sheet], axis=0)
        
    except pd.errors.InvalidIndexError:
        raise ValueError(
            'Make sure that rows bellow data are clean in ENRC plants excel file')

    return ernc_sheets  

################# BESS Parameters #################
def set_bess_params(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    This function declares the parameter called 'PARAM_BESS_PARAMETERS', which contains
    all the parameters related to the bess name. This can be accessed
    by the model.PARAM_BESS_PARAMETERS['param name', 'bess name'].

    Parameters
    ----------
    model : pyo.ConcreteModel
        Optimization model
        The model must contain the following sets:

        - SET_BESS: Set with the bess in the optimization model

    Returns
    -------
    model : pyo.ConcreteModel
        Optimization model with PARAM_BESS_PARAMETERS declared

    Notes
    -----
    - The bess_params_initializer function provides the initialization for the
      PARAM_BESS_PARAMETERS parameter, which depends on the specific bess and
      parameter name.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = generate_sets(model)
    >>> model = set_bess_params(model)
    >>> model.PARAM_BESS_PARAMETERS['param name', 'bess name']
    >>> model.PARAM_BESS_PARAMETERS.pprint()
    '''
    bess_sheets = load_bess_sheets(model)

    model.SET_BESS_PARAMETERS = pyo.Set(initialize=list(bess_sheets.columns))

    def bess_params_initializer(model, param, battery):

        return bess_sheets.at[battery, param]
    
    model.PARAM_BESS_PARAMETERS = pyo.Param(model.SET_BESS_PARAMETERS,
                                    model.SET_BESS,
                                    initialize=bess_params_initializer,
                                    within=pyo.Any)

    if any(model.PARAM_BESS_PARAMETERS['FLAG_INVERSION', battery] == 1 for battery in model.SET_FIXED_BESS):
        print("\033[1mAdvertencia: Se ha considerado la inversión de al menos una batería fija.\033[0m")

    return model

def load_bess_sheets(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    This function reads the parameters provided in folder 'Almacenamiento' that
    depends only on the plant name and conglomerates them into one DataFrame.
    This parameter are in fixed and candidate bess plants excel files.

    Parameters
    ----------
    model : pyo.ConcreteModel
        Optimization model

    Returns
    -------
    bess_sheets : pd.DataFrame
        DataFrame with all bess plants parameters
    
    Notes
    -----
    - The function loads the parameters from the fixed and candidate bess plants, 
      and validates the data according to the validation functions provided in the
      InputValidation/validation_mappings.py file.
    
    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> bess_sheets = load_bess_sheets(model)
    '''

    fixed_bess_technical_sheet = load_param_sheet(
                            excel_file_dir=BESS_FIXED_FILE,
                            sheet_name=BESS_TECHNICAL_SHEET,
                            params_dict=BESS_TECHNICAL_PARAMS,
                            model=model)
    
    fixed_bess_costs_sheet = load_param_sheet(
                            excel_file_dir=BESS_FIXED_FILE,
                            sheet_name=BESS_COSTS_SHEET,
                            params_dict=FIXED_BESS_COSTS_PARAMS,
                            validation_functions=FIXED_BESS_COSTS_PARAMS_VALIDATION,
                            model=model)
    
    candidate_bess_technical_sheet = load_param_sheet(
                            excel_file_dir=BESS_CANDIDATE_FILE,
                            sheet_name=BESS_TECHNICAL_SHEET,
                            params_dict=BESS_TECHNICAL_PARAMS,
                            model=model)
    
    candidate_bess_costs_sheet = load_param_sheet(
                            excel_file_dir=BESS_CANDIDATE_FILE,
                            sheet_name=BESS_COSTS_SHEET,
                            params_dict=CANDIDATE_BESS_COSTS_PARAMS,
                            validation_functions=CANDIDATE_BESS_COSTS_PARAMS_VALIDATION,
                            model=model)
    

    fixed_sheets = pd.concat([fixed_bess_technical_sheet,
                              fixed_bess_costs_sheet], axis=1)
    
    candidate_sheets = pd.concat([candidate_bess_technical_sheet,
                                  candidate_bess_costs_sheet], axis=1)
        
    bess_sheets = pd.concat([fixed_sheets,
                             candidate_sheets], axis=0)
    
    return bess_sheets

################# Installation Schedulling #################
def instalment_sheet_parser(model: pyo.ConcreteModel,                
                            instalment_sheet: pd.DataFrame
                            ) -> pd.DataFrame:
    '''
    This funciton creates new columns in the provided DataFrame, that contains
    'ANO_ENTRADA', 'MES_ENTRADA', 'ANO_SALIDA', 'MES_SALIDA' parameters.

    Parameters
    ----------
    model : pyo.ConcreteModel
        Optimization model
        The model must contain the following sets:

        - 'SET_YEARS': Set with the years in the optimization model
        - 'SET_MONTHS': Set with the months in the optimization model
    instalment_sheet : pd.DataFrame
        DataFrame with the instalment parameters
    
    Returns
    -------
    updated_instalment_sheet : pd.DataFrame
        DataFrame with new parameters added as columns.

    Notes
    -----
    - The function processes the instalment sheet and adds the respective
      parameters based on conditions like the '*' symbol and missing values.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> updated_sheet = instalment_sheet_parser(model, instalment_sheet)
    '''

    param_dict = {  'ANO_ENTRADA'   :'ANO_EN',
                    'MES_ENTRADA'   :'MES_EN',
                    'ANO_SALIDA'    :'ANO_SA',
                    'MES_SALIDA'    :'MES_SA'}


    for column in instalment_sheet.columns:
        new_param = param_dict[column]

        # handle '*' inputs
        mask = instalment_sheet[column]=='*'
        instalment_sheet.loc[mask, new_param] = 0

        # handle number inputs
        mask = instalment_sheet[column] != '*'          
        int_values = instalment_sheet.loc[mask, column].astype(int)
        instalment_sheet.loc[mask, new_param] = int_values

    # undefined exit
    mask = (instalment_sheet['ANO_SA'] == 0)
    instalment_sheet.loc[mask, 'ANO_SA'] = model.CONFIG['ANO_FIN'] + 1
    instalment_sheet.loc[mask, 'MES_SA'] = model.CONFIG['MES_FIN']

    mask = (instalment_sheet['MES_SA'] == 0)
    instalment_sheet.loc[mask, 'MES_SA'] = model.CONFIG['MES_FIN']

    # defined entry
    mask = (instalment_sheet['ANO_EN'] == 0)
    instalment_sheet.loc[mask, 'ANO_EN'] = model.CONFIG['ANO_INICIO']
    instalment_sheet.loc[mask, 'MES_EN'] = model.CONFIG['MES_INICIO']

    return instalment_sheet

def set_instalment_params(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    This function loads the instalment parameters for different components
    and sets the corresponding binary parameter for each component in each
    year and month.

    It processes and parses data from various sheets related to different plants
    (fixed thermal, candidate thermal, fixed ernc, candidate ernc, fixed bess, candidate bess,
    fixed lines, candidate lines) and combines the into a unified DataFrame with
    the instalment parameters. Then, the new DataFrame is used to set the binary
    parameter 'PARAM_INSTALLMENTS_PARAMETERS'.

    Parameters
    ----------
    model : pyo.ConcreteModel
        Optimization model
        The model must contain the following sets:

        - 'SET_PLANTS': Set with the plants in the optimization model
        - 'SET_LINES': Set with the lines in the optimization model
        - 'SET_BESS': Set with the bess in the optimization model
        - 'SET_YEARS_MONTHS': Set with the years and months in the optimization model

    Returns
    -------
    model : pyo.ConcreteModel
        Optimization model with 'PARAM_INSTALLMENTS_PARAMETERS' declared
    
    Notes
    -----
    - The function sets the 'PARAM_INSTALLMENTS_PARAMETERS' parameter, which is a binary
      parameter that indicates if the component is installed in a specific year and month.
    
    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model = generate_sets(model)
    >>> model = set_instalment_params(model)
    >>> model.PARAM_INSTALLMENTS_PARAMETERS['component name', 'year', 'month']
    >>> model.PARAM_INSTALLMENTS_PARAMETERS.pprint()
    '''
    thermal_fixed_instalment_sheet = load_param_sheet(
                        excel_file_dir=THERMAL_PLANTS_FIXED_FILE,
                        sheet_name=THERMAL_PLANTS_INSTALMENT_SHEET,
                        params_dict=THERMAL_PLANTS_INSTALMENT_PARAMS,
                        validation_functions=PLANTS_INSTALMENT_PARAMS_VALIDATION,
                        model=model)
    thermal_candidate_instalment_sheet = load_param_sheet(
                        excel_file_dir=THERMAL_PLANTS_CANDIDATE_FILE,
                        sheet_name=THERMAL_PLANTS_INSTALMENT_SHEET,
                        params_dict=THERMAL_PLANTS_INSTALMENT_PARAMS,
                        validation_functions=PLANTS_INSTALMENT_PARAMS_VALIDATION,
                        model=model)
    ernc_fixed_instalment_sheet = load_param_sheet(
                        excel_file_dir=ERNC_PLANTS_FIXED_FILE,
                        sheet_name=ERNC_PLANTS_INSTALMENT_SHEET,
                        params_dict=ERNC_PLANTS_INSTALMENT_PARAMS,
                        validation_functions=PLANTS_INSTALMENT_PARAMS_VALIDATION,
                        model=model)
    ernc_canditate_instalment_sheet = load_param_sheet(
                        excel_file_dir=ERNC_PLANTS_CANDIDATE_FILE,
                        sheet_name=ERNC_PLANTS_INSTALMENT_SHEET,
                        params_dict=ERNC_PLANTS_INSTALMENT_PARAMS,
                        validation_functions=PLANTS_INSTALMENT_PARAMS_VALIDATION,
                        model=model)
    bess_fixed_instalment_sheet = load_param_sheet(
                        excel_file_dir=BESS_FIXED_FILE,
                        sheet_name=BESS_INSTALMENT_SHEET,
                        params_dict=BESS_INSTALMENT_PARAMS,
                        validation_functions=BESS_INSTALMENT_PARAMS_VALIDATION,
                        model=model)
    bess_candidate_instalment_sheet = load_param_sheet(
                        excel_file_dir=BESS_CANDIDATE_FILE,
                        sheet_name=BESS_INSTALMENT_SHEET,
                        params_dict=BESS_INSTALMENT_PARAMS,
                        validation_functions=BESS_INSTALMENT_PARAMS_VALIDATION,
                        model=model)

    if model.CONFIG['FLAG_UNINODAL'] == False:
        lines_fixed_instalment_sheet = load_param_sheet(
                            excel_file_dir=LINES_FIXED_FILE,
                            sheet_name=LINES_INSTALMENT_SHEET,
                            params_dict=LINES_INSTALMENT_PARAMS,
                            validation_functions=LINES_INSTALMENT_PARAMS_VALIDATION,
                            model=model)
        
        lines_candidate_instalment_sheet = load_param_sheet(
                            excel_file_dir=LINES_CANDIDATE_FILE,
                            sheet_name=LINES_INSTALMENT_SHEET,
                            params_dict=LINES_INSTALMENT_PARAMS,
                            validation_functions=LINES_INSTALMENT_PARAMS_VALIDATION,
                            model=model)

        component_installment = pd.concat([ thermal_fixed_instalment_sheet,
                                            thermal_candidate_instalment_sheet,
                                            ernc_fixed_instalment_sheet,
                                            ernc_canditate_instalment_sheet,
                                            bess_fixed_instalment_sheet,
                                            bess_candidate_instalment_sheet,
                                            lines_fixed_instalment_sheet,
                                            lines_candidate_instalment_sheet],
                                            axis=0)
        centrales = list(model.SET_PLANTS | model.SET_LINES | model.SET_BESS)
    else:
        component_installment = pd.concat([ thermal_fixed_instalment_sheet,
                                            thermal_candidate_instalment_sheet,
                                            ernc_fixed_instalment_sheet,
                                            ernc_canditate_instalment_sheet,
                                            bess_fixed_instalment_sheet,
                                            bess_candidate_instalment_sheet],
                                            axis=0)
        centrales = list(model.SET_PLANTS | model.SET_BESS)
    
    component_installment = instalment_sheet_parser(model,
                                                    component_installment)
    
    years_months = {}
    for ano, mes in model.SET_YEARS_MONTHS:
        if ano not in years_months:
            years_months[ano] = []
        years_months[ano].append(mes)
    index_tuples = []
    
    for name in centrales:
        for year, months in years_months.items():
            for month in months:
                index_tuples.append((name, year, month))
    sets = ['CENTRALES', 'ANOS', 'MESES']
    multindx = pd.MultiIndex.from_tuples(index_tuples, names=sets)
    xc = pd.DataFrame(index=multindx, columns=component_installment.columns)
    xc = xc.reset_index(level = sets)
    xc['xc'] = 0
    # xc =
    #   CENTRALES     |   ANOS    |   MESES   |   ARGS  |   xc
    #   CENTRAL1      |   2020    |   1       |   NaN   |   0
    #   CENTRAL1      |   2020    |   2       |   NaN   |   0
    #   ...
    #   CENTRAL2      |   2020    |   1       |   NaN0  |   0
    #   CENTRAL2      |   2020    |   2       |   NaN0  |   0

    for plant in centrales:
        instal_year = component_installment.at[(plant, 'ANO_EN')]
        instal_month = component_installment.at[(plant, 'MES_EN')]
        exit_year = component_installment.at[(plant, 'ANO_SA')]
        exit_month = component_installment.at[(plant, 'MES_SA')]

        plant_mask = xc['CENTRALES'] == plant                                   # Columna de Trues donde se cumple la 
                                                                                # condición y False donde no

        inner_years = (xc['ANOS'] > instal_year) & (xc['ANOS'] < exit_year)
        xc.loc[plant_mask & inner_years,'xc'] = 1                               # Central instalada

        instal_months = (xc['ANOS']==instal_year) & (xc['MESES']>=instal_month) # caso borde inicial
        xc.loc[plant_mask & instal_months,'xc'] = 1

        exit_months = (xc['ANOS']==exit_year) & (xc['MESES']<exit_month)        # caso borde final
        xc.loc[plant_mask & exit_months,'xc'] = 1
    
    xc.set_index(sets, inplace=True)

    model.PARAM_INSTALLMENTS_PARAMETERS = pyo.Param(model.SET_PLANTS | model.SET_LINES | model.SET_BESS,
                                        model.SET_YEARS_MONTHS,
                                        initialize = xc['xc'],
                                        domain = pyo.Binary)

    
    return model

################# Demand #################
def set_demand(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    This function set the demand parameter for the optimization model by reading
    demand data from an external file. 
    Depending on the 'FLAG_EX_OP' and the 'FLAG_BLOQUES', the demand data can be read
    from different sheets in the demand folder.
    
    Parameters
    ----------
    model : pyo.ConcreteModel
        Optimization model
        The model must contain the following sets:

        - 'SET_BUSES': Set with the buses in the optimization model
        - 'SET_YEARS_MONTHS_TIME': Set with the years, months and hours in the optimization model

    Returns
    -------
    model : pyo.ConcreteModel
        Optimization model with 'PARAM_DEMAND' declared

    Notes
    -----
    - The demand is load ussing model.BUS and model.SET_YEARS_MONTHS_TIME as index.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model = generate_sets(model)
    >>> model = set_demand(model)
    >>> model.PARAM_DEMAND['bus', 'year', 'month', 'hour']
    >>> model.PARAM_DEMAND.pprint()
    '''
    if model.CONFIG['FLAG_EX_OP'] == 0 and model.CONFIG['FLAG_BLOQUES'] == 1:
    
        demand_sheet = pd.read_excel(DEMAND_BLOQUES_FILE,
                                    sheet_name=DEMAND_BLOQUES_DEMAND_SHEET,
                                    usecols=DEMAND_BLOQUES_RANGE,
                                    index_col=[0,1,2,3])
        
    elif model.CONFIG['FLAG_EX_OP'] == 0 and model.CONFIG['FLAG_BLOQUES'] == 0:

        demand_sheet = pd.read_excel(DEMAND_HORARIA_REPRESENTATIVA_FILE,
                                    sheet_name=DEMAND_HORARIA_REPRESENTATIVA_DEMAND_SHEET,
                                    usecols=DEMAND_HORARIA_REPRESENTATIVA_RANGE,
                                    index_col=[0,1,2,3])
        
    else:
        demand_sheet = pd.read_excel(DEMAND_HORARIA_FILE,
                                    sheet_name=DEMAND_HORARIA_DEMAND_SHEET,
                                    usecols=DEMAND_HORARIA_RANGE,
                                    index_col=[0,1,2,3])

    
    def demand_initializer(model,bus,year,month,hour):

        try:
            demand = demand_sheet.at[(bus, year, month, hour),'Demanda']
        except KeyError:
            demand = 0
        return demand


    model.PARAM_DEMAND = pyo.Param(model.SET_BUSES,
                              model.SET_YEARS_MONTHS_TIME,
                              initialize = demand_initializer)
            
    return model

################# Hours per Block #################
def set_time_durations(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    This function set the duration of each block or each representative hour, depending
    on the 'FLAG_BLOQUES' parameter. For the block case, the duration is read from an
    external file, and for the representative hour case, the duration is set to 28, 30, or 31
    depending on the month.

    Parameters
    ----------
    model : pyo.ConcreteModel
        Optimization model

    Returns
    -------
    model : pyo.ConcreteModel
        Optimization model with 'PARAM_DURATION' declared
        The model must contain the following sets:

        - 'SET_YEARS_MONTHS_TIME': Set with the years, months and hours in the optimization model

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model = generate_sets(model)
    >>> model = set_time_durations(model)
    >>> model.PARAM_DURATION['year', 'month', 'block']
    >>> model.PARAM_DURATION.pprint()
    '''
    if model.CONFIG['FLAG_BLOQUES'] == 1:

        block_duration_sheet = pd.read_excel(DEMAND_BLOQUES_FILE,
                                            sheet_name=DEMAND_BLOQUES_BLOQUES_SHEET,
                                            usecols=DEMAND_BLOQUES_DURATION_RANGE,
                                            index_col=[0,1,2])
        #validate_parameter_dataframe(DEMAND_BLOQUES_FILE, DEMAND_BLOQUES_BLOQUES_SHEET, block_duration_sheet, DEMAND_BLOQUES_BLOQUES_PARAMS_VALIDATION, model)
        
        def duration_initializer(model, year, month, block):

            try:
                duration = block_duration_sheet.at[(year, month, block), 'Duracion']   
            except KeyError:
                duration = 0
            return duration
        
    else:

        def duration_initializer(model, year, month, hour):

            if month in [1, 3, 5, 7, 8, 10, 12]:
                duration = 31
            elif month in [4, 6, 9, 11]:
                duration = 30
            else:
                duration = 28
            
            return duration
        
    model.PARAM_DURATION = pyo.Param(model.SET_YEARS_MONTHS_TIME,
                                        initialize = duration_initializer)

    return model

################# Renewable Profiles #################
def set_renewable_profiles(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    This function initializes the renewable profiles for different time periods
    in the optimization model. The profiles are read from an external file and are
    assigned in the Pyomo model as parameters.

    The renewable_profiles_initializer function provides the initialization for the
    'PARAM_RENEWABLE_FACTOR' parameter, which depends on the specific month, hour, and
    ernc type. Then, it assigns the renewable id profile for each plant according to the
    PARAM_PLANTS_PARAMETERS['id_ernc', 'plant name'] parameter.

    Parameters
    ----------
    model : pyo.ConcreteModel
        Optimization model
        The model must contain the following sets:

        - 'SET_MONTHS_TIME': Set with the months and hours in the optimization model
        - 'SET_ERNC_PLANTS': Set with the ernc plants in the optimization model

    Returns
    -------
    model : pyo.ConcreteModel
        Optimization model with 'PARAM_RENEWABLE_FACTOR' declared
    
    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model = generate_sets(model)
    >>> model = set_renewable_profiles(model)
    >>> model.PARAM_RENEWABLE_FACTOR['month', 'hour', 'plant name']
    >>> model.PARAM_RENEWABLE_FACTOR.pprint()
    '''
    if model.CONFIG['FLAG_EX_OP'] == 0:
        wind_profile_sheet = pd.read_excel(BLOCK_ERNC_FILE,
                                    sheet_name=BLOCK_WIND_FACTOR_SHEET,
                                    header= 1,
                                    index_col=[0,1])
        wind_profile_sheet["ERNC"] = "Eolico"
        wind_profile_sheet.set_index("ERNC", append=True , inplace=True)
        ror_profile_sheet = pd.read_excel(BLOCK_ERNC_FILE,
                                    sheet_name=BLOCK_ROR_FACTOR_SHEET,
                                    header= 1,
                                    index_col=[0,1])
        ror_profile_sheet["ERNC"] = "Pasada"
        ror_profile_sheet.set_index("ERNC", append=True , inplace=True)
        solar_profile_sheet = pd.read_excel(BLOCK_ERNC_FILE,
                                    sheet_name=BLOCK_SOLAR_FACTOR_SHEET,
                                    header= 1,
                                    index_col=[0,1])
        solar_profile_sheet["ERNC"] = "Solar"
        solar_profile_sheet.set_index("ERNC", append=True , inplace=True)
    else:
        wind_profile_sheet = pd.read_excel(HOURLY_ERNC_FILE,
                                    sheet_name=HOURLY_WIND_FACTOR_SHEET,
                                    header= 1,
                                    index_col=[0,1])
        wind_profile_sheet["ERNC"] = "Eolico"
        wind_profile_sheet.set_index("ERNC", append=True , inplace=True)
        ror_profile_sheet = pd.read_excel(HOURLY_ERNC_FILE,
                                    sheet_name=HOURLY_ROR_FACTOR_SHEET,
                                    header= 1,
                                    index_col=[0,1])
        ror_profile_sheet["ERNC"] = "Pasada"
        ror_profile_sheet.set_index("ERNC", append=True , inplace=True)
        solar_profile_sheet = pd.read_excel(HOURLY_ERNC_FILE,
                                    sheet_name=HOURLY_SOLAR_FACTOR_SHEET,
                                    header= 1,
                                    index_col=[0,1])
        solar_profile_sheet["ERNC"] = "Solar"
        solar_profile_sheet.set_index("ERNC", append=True , inplace=True)
    
    renewable_profile = pd.concat([wind_profile_sheet,
                               ror_profile_sheet,
                               solar_profile_sheet], axis=0)

    def renewable_profile_initializer(model, month, hour, name):
        '''
        #TODO: doc
        '''
        ernc = model.PARAM_PLANTS_PARAMETERS['COMBUSTIBLE', name]
        id_ernc = model.PARAM_PLANTS_PARAMETERS['ID_ERNC', name]
        try:
            renewable_production = renewable_profile.at[(month, hour, ernc), id_ernc]
        except KeyError:
            raise KeyError(f'Month ({month}) or hour/timeblock ({hour}) not defined in \
                {ernc} profile - Nº{id_ernc}')
        except:
            raise Exception(f'Something went wrong defining FACTOR_{ernc} parameter for \
                month: {month}, hour: {hour} and profile id: {id_ernc}')
            
        return renewable_production
    
    model.PARAM_RENEWABLE_FACTOR = pyo.Param(model.SET_MONTHS_TIME,
                                        model.SET_ERNC_PLANTS,
                                       initialize=renewable_profile_initializer)
    
    return model

################# Renewable Quotas #################
def set_renewable_quota(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    This function initializes the renewable quotas for different years in the optimization
    model. The quotas are read from the config sheet. If  the year is not in the quotas, the
    quota_initializer function returns False. So, the quota constrain can skip that year.

    Parameters
    ----------
    model : pyo.ConcreteModel
        Optimization model

    Returns
    -------
    model : pyo.ConcreteModel
        Optimization model with PARAM_RENEWABLE_QUOTA declared
        The model must contain the following sets:
        - SET_YEARS: Set with the years in the optimization model

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model = generate_sets(model)
    >>> model = set_renewable_quota(model)
    >>> model.PARAM_RENEWABLE_QUOTA['year']
    >>> model.PARAM_RENEWABLE_QUOTA.pprint()s
    '''
    ernc_quota = pd.read_excel(CONFIG_FILE,
                                sheet_name=CONFIG_CONSTRAINTS_SHEET,
                                usecols='A:B',
                                index_col=[0])
    
    def quota_initializer(model, year):

        if year not in ernc_quota.index:
            return False
        else:
            return ernc_quota.at[year, 'Cuota']

    model.PARAM_RENEWABLE_QUOTA = pyo.Param(model.SET_YEARS,
                                    initialize=quota_initializer)
    
    return model

################# Failure Plants Parameters #################
def set_failure_params(model:pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    This function initializes the parameters related to failure in the optimization model. The 
    failure are read from the failure sheet and are assigned in the Pyomo model as parameters.

    - The failure depth set the percentage of the demand that the failure plant can supply.
    - The failure variable cost set the cost of the failure plant in case of failure.
    - The failure power limit set the maximum power that the failure plant can supply in case
      of failure.

    Parameters
    ----------
    model : pyo.ConcreteModel
        Optimization model
        The model must contain the following sets:

        - SET_FAILURE_PLANTS: Set with the failure plants in the optimization model
        - SET_BUSES: Set with the buses in the optimization model
        - SET_YEARS_MONTHS_TIME: Set with the years, months and hours in the optimization model
    
    Returns
    -------
    model : pyo.ConcreteModel
        Optimization model with PARAM_FAILURE_DEPTH, PARAM_FAILURE_VARIABLE_COST and
        PARAM_FAILURE_POWER_LIMIT declared

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = generate_sets(model)
    >>> model = set_failure_params(model)
    >>> model.PARAM_FAILURE_DEPTH['failure plant']
    >>> model.PARAM_FAILURE_VARIABLE_COST['failure plant']
    >>> model.PARAM_FAILURE_POWER_LIMIT['failure plant', 'bus', 'year', 'month', 'hour']
    '''
    failure_plant_sheet = load_param_sheet(FAILURE_PLANTS_FILE,
                                        sheet_name=FAILURE_PLANTS_SHEET,
                                        params_dict=FAILURE_PLANTS_PARAMS,
                                        validation_functions=FAILURE_PLANTS_PARAMS_VALIDATION,
                                        model=model)

    model.PARAM_FAILURE_DEPTH = pyo.Param(
                model.SET_FAILURE_PLANTS,
                initialize=failure_plant_sheet['DEPTH']
                )

    model.PARAM_FAILURE_VARIABLE_COST = pyo.Param(
                model.SET_FAILURE_PLANTS,
                initialize=failure_plant_sheet['CV']
                )
    def failure_power_initializer(model, failure, bus, year, month, hour):

        outage_power = model.PARAM_DEMAND[bus,year,month,hour] \
                            * model.PARAM_FAILURE_DEPTH[failure]
        return outage_power
    
    model.PARAM_FAILURE_POWER_LIMIT = pyo.Param(model.SET_FAILURE_PLANTS,
                                   model.SET_BUSES,
                                   model.SET_YEARS_MONTHS_TIME,
                                   initialize=failure_power_initializer)

    return model

################# Fossil Fuels Prices #################
def set_fuels_power_limit(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    This function initializes the parameters related to the fuels power limits for different scenarios
    in the optimization model. The power limits are read from the fixed and candidate thermal
    sheet and are assigned in the Pyomo model as parameters. The power limits are only for the plants
    that have the FLAG_LIM_POT parameter set to 1.
    The fuels_power_limit_initializer function set the PMAX for the plants that have it, and set a big M
    for the plants that don't have it.

    Parameters
    ----------
    model : pyo.ConcreteModel
        Optimization model
        The model must contain the following sets:

        - SET_THERMAL_PLANTS: Set with the thermal plants in the optimization model
        - SET_YEARS_MONTHS: Set with the years and months of the optimization model

    Returns
    -------
    model : pyo.ConcreteModel
        Optimization model with PARAM_MAX_POWER_WITH_FUEL_LIMITS declared

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = generate_sets(model)
    >>> model = set_fuels_power_limit(model)
    >>> model.PARAM_MAX_POWER_WITH_FUEL_LIMITS['plant', 'year', 'month']
    >>> model.PARAM_MAX_POWER_WITH_FUEL_LIMITS.pprint()
    '''
    limited_power_plants = []
    for plant in model.SET_THERMAL_PLANTS:
        if model.PARAM_PLANTS_PARAMETERS['FLAG_LIM_POT', plant] == 1:
            limited_power_plants.append(plant)

    model.SET_PLANTS_WITH_FUEL_LIMITS = pyo.Set(initialize=limited_power_plants)

    fixed_anual_limited_power = load_param_sheet(excel_file_dir=THERMAL_PLANTS_FIXED_FILE,
                                                sheet_name=THERMAL_PLANTS_FUEL_LIMITATIONS_SHEET,
                                                params_dict=THERMAL_PLANTS_FUEL_LIMITATIONS_PARAMS,
                                                model = model)

    candidate_anual_limited_power = load_param_sheet(excel_file_dir=THERMAL_PLANTS_CANDIDATE_FILE,
                                                    sheet_name=THERMAL_PLANTS_FUEL_LIMITATIONS_SHEET,
                                                    params_dict=THERMAL_PLANTS_FUEL_LIMITATIONS_PARAMS,
                                                    model = model)
    
    
    # if fixed_anual_limited_power.empty and candidate_anual_limited_power.empty:
    #     power_limit = pd.DataFrame()
    #     return model
    # elif fixed_anual_limited_power.empty:
    #     power_limit = candidate_anual_limited_power
    # elif candidate_anual_limited_power.empty:
    #     power_limit = fixed_anual_limited_power
    # else:
    #     power_limit = pd.concat([fixed_anual_limited_power,
    #                             candidate_anual_limited_power], axis=0)
    # power_limit = power_limit.reset_index()
    # power_limit.set_index(['Proyecto', 'ESCENARIO', 'ANO', 'MES'], inplace=True)
    

    # def fuels_power_limit_initializer(model, plant, year, month):

    #     if (plant, 1, year, month) in power_limit.index:
    #         return power_limit.at[(plant, 1, year, month), 'PMAX']
    #     else:
    #         return 10 ** 6

    # model.PARAM_MAX_POWER_WITH_FUEL_LIMITS = pyo.Param(model.SET_PLANTS_WITH_FUEL_LIMITS,
    #                                     model.SET_YEARS_MONTHS,
    #                                     initialize=fuels_power_limit_initializer)
    
    # return model

# Propuesta Tomás, Unificación general.
    # pd.concat es inteligente: si uno está vacío, usa el otro. Si ambos están vacíos, crea un DF vacío.
    power_limit = pd.concat([fixed_anual_limited_power, candidate_anual_limited_power])
    if not power_limit.empty:
        # lo que hace es dejar la primera columna como índice, por lo que esta se devuelve al documento
        power_limit = power_limit.reset_index()
    # se revisa que efectivamente la primera columna sea 'Proyecto' antes de renombrar
        power_limit.rename(columns={power_limit.columns[0]: 'Proyecto'}, inplace=True)
    #    # se crea un indice de 4 niveles ordenados en proyecto, escenario, año, mes
        power_limit.set_index(['Proyecto', 'ESCENARIO', 'ANO', 'MES'], inplace=True)
    #    print(power_limit)

    # inicializador
    def fuels_power_limit_initializer(model, plant, year, month):
    #    # revisa si la tabla está vacia y si no lo está, revisa si el índice existe
        if not power_limit.empty and (plant, 1, year, month) in power_limit.index:
            return power_limit.at[(plant, 1, year, month), 'PMAX']
        else: #Si está vacia se ponen limites big M
            return 10 ** 6 # Valor "infinito" si no hay restricción

    # Creación del Parámetro (SIEMPRE se ejecuta, nunca se salta)
    model.PARAM_MAX_POWER_WITH_FUEL_LIMITS = pyo.Param(
        model.SET_PLANTS_WITH_FUEL_LIMITS,
        model.SET_YEARS_MONTHS,
        initialize=fuels_power_limit_initializer,
        default=10**6
    )
    return model
    

def set_fuels_prices(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    This function initializes the parameters related to the fuels prices for different scenarios
    in the optimization model. The prices are read from the fuels sheet and are assigned in the
    Pyomo model as parameters.

    Parameters
    ----------
    model : pyo.ConcreteModel
        Optimization model
        The model must contain the following sets:

        - SET_YEARS_MONTHS: Set with the years and months of the optimization model
        - SET_FOSSIL_FUELS: Set with the fossil fuels used in the optimization model

    Returns
    -------
    model : pyo.ConcreteModel
        Optimization model with PARAM_FUEL_PRICES declared

    Notes
    -----
    - The fuel price data is read from an Excel sheet using a predefined range.
    - The sheet must have an index composed of (year, month, fuel) and a column named 'Precio'.

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = generate_sets(model)
    >>> model = set_fuels_prices(model)
    >>> model.PARAM_FUEL_PRICES['year', 'month', 'fuel']
    >>> model.PARAM_FUEL_PRICES.pprint()
    '''
    fuels_price_sheet = pd.read_excel(FUELS_FILE,
                                      sheet_name=FUELS_SCENARIO_SHEET,
                                      usecols=FUELS_PRICE_RANGE,
                                      index_col=[0,1,2])
    validate_parameter_dataframe(FUELS_FILE, FUELS_SCENARIO_SHEET, fuels_price_sheet, FUELS_SCENARIO_PARAMS_VALIDATION, model)

    def fuels_price_initializer(model, year, month, fuel):

        return fuels_price_sheet.at[(year,month,fuel), 'Precio']

    model.PARAM_FUEL_PRICES = pyo.Param(model.SET_YEARS_MONTHS,
                                      model.SET_FOSSIL_FUELS,
                                      initialize=fuels_price_initializer)

    return model

################# Plants Costs Parameters #################
def set_plants_total_variable_costs(
                        model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    This function initializes the parameters related to the plants total variable costs for different
    scenarios in the optimization model. The costs are calculated based on the fuel price, the thermal
    performance, the variable operation and maintenance cost, and the variable cost for each plant.

    Parameters
    ----------
    model : pyo.ConcreteModel
        Optimization model
        The model must contain the following sets:

        - SET_PLANTS: Set with the plants in the optimization model
        - SET_YEARS_MONTHS: Set with the years and months of the optimization model
        - SET_FOSSIL_FUELS: Set with the fossil fuels used in the optimization model
    
    Returns
    -------
    model : pyo.ConcreteModel
        Optimization model with PARAM_PLANTS_TOTAL_VARIABLE_GENERATION_COSTS declared
    
    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = generate_sets(model)
    >>> model = set_plants_params(model)
    >>> model = set_fuels_prices(model)
    >>> model = set_plants_total_variable_costs(model)
    >>> model.PARAM_PLANTS_TOTAL_VARIABLE_GENERATION_COSTS['plant', 'year', 'month']
    >>> model.PARAM_PLANTS_TOTAL_VARIABLE_GENERATION_COSTS.pprint()
    '''
    def total_variable_costs_initializer(model: pyo.ConcreteModel,
                                         plant: str,
                                         year: int,
                                         month: int) -> float:
        '''
        The initializer function calculates the total variable costs for each plant.

        Equation for Thermal Plants:
        ----------------------------
        .. math::
            C_{var} = HR \\cdot Precio_{comb} + COMA_{variable}
        
        Equation for ERNC Plants:
        -------------------------
        .. math::
            C_{var} = COSVAR + COMA_{variable}
        '''

        plant_fuel = model.PARAM_PLANTS_PARAMETERS['COMBUSTIBLE',plant]
        thermal_performance = model.PARAM_PLANTS_PARAMETERS['HR',plant]
        variable_om_cost = model.PARAM_PLANTS_PARAMETERS['COMA_VARIABLE', plant]
        variable_cost = model.PARAM_PLANTS_PARAMETERS['COSVAR', plant]

        if model.CONFIG['FLAG_RENDIMIENTO_TERMICO'] == 1 and model.PARAM_PLANTS_PARAMETERS['FLAG_REND_TER', plant] == 1:
            # COMPLETAR
            return

        elif plant_fuel not in ['*', 'Solar', 'Eolico', 'Pasada', 'Embalse', 'Serie']:
            fuel_cost = model.PARAM_FUEL_PRICES[year, month, plant_fuel]
            total_variable_costs = thermal_performance*fuel_cost + variable_om_cost
        else:
            total_variable_costs = variable_om_cost + variable_cost

        return total_variable_costs

    model.PARAM_PLANTS_TOTAL_VARIABLE_GENERATION_COSTS = pyo.Expression(model.SET_PLANTS,
                               model.SET_YEARS_MONTHS,
                               initialize=total_variable_costs_initializer)

    return model

################# Transmission Lines Parameters #################
def set_lines_params(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Sets all line parameters for the optimization model. The function reads the line parameters
    from the LINES_FIXED_FILE and LINES_CANDIDATE_FILE and sets the corresponding parameters
    in the Pyomo model. The parameter include technical, cost, and capacity parameters.

    Parameters
    ----------
    model : pyo.ConcreteModel
        Optimization model
        The model must contain the following sets:

        - SET_LINES: Set with the lines in the optimization model
        - SET_YEARS_MONTHS: Set with the years and months of the optimization model
    
    Returns
    -------
    model : pyo.ConcreteModel
        Optimization model with PARAM_LINES_PARAMETERS declared

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = generate_sets(model)
    >>> model = set_lines_params(model)
    >>> model.PARAM_LINES_PARAMETERS['line', 'parameter']
    >>> model.PARAM_LINES_PARAMETERS.pprint()
    '''
    try:
        fixed_lines_technical_sheet = load_param_sheet(
                                excel_file_dir=LINES_FIXED_FILE,
                                sheet_name=LINES_TECHNICAL_SHEET,
                                params_dict=LINES_TECHNICAL_PARAMS,
                                model=model)
        
        fixed_lines_costs_sheet = load_param_sheet(
                                excel_file_dir=LINES_FIXED_FILE,
                                sheet_name=LINES_INVESTMENTS_COSTS_SHEET,
                                params_dict=FIXED_LINES_INVESTMENTS_COSTS_PARAMS,
                                validation_functions=FIXED_LINES_INVESTMENTS_COSTS_PARAMS_VALIDATION,
                                model=model)
        
        candidate_lines_technical_sheet = load_param_sheet(
                                excel_file_dir=LINES_CANDIDATE_FILE,
                                sheet_name=LINES_TECHNICAL_SHEET,
                                params_dict=LINES_TECHNICAL_PARAMS,
                                model=model)
        
        candidate_lines_costs_sheet = load_param_sheet(
                                excel_file_dir=LINES_CANDIDATE_FILE,
                                sheet_name=LINES_INVESTMENTS_COSTS_SHEET,
                                params_dict=CANDIDATE_LINES_INVESTMENTS_COSTS_PARAMS,
                                validation_functions=CANDIDATE_LINES_INVESTMENTS_COSTS_PARAMS_VALIDATION,
                                model=model)
        
        fixed_sheet = pd.concat([fixed_lines_technical_sheet,
                                fixed_lines_costs_sheet], axis=1)
        
        candidate_sheet = pd.concat([candidate_lines_technical_sheet,
                                    candidate_lines_costs_sheet], axis=1)
        
        lines_sheets = pd.concat([fixed_sheet,
                                candidate_sheet], axis=0)
    except pd.errors.InvalidIndexError:
        raise ValueError(
            'Make sure that rows bellow data are clean in LINES excel file')
    
    model.SET_LINES_PARAMETERS = pyo.Set(initialize=lines_sheets.columns)

    def lines_params_init(model, param, line):
        '''
        Initializes the value for a specific line parameter based on the line, year, and month.

        Parameters
        ----------
        model : pyo.ConcreteModel
            The optimization model containing the lines and the parameters.
        param : str
            The parameter name (e.g., 'Cost', 'Capacity').
        line : str
            The line identifier.
        year : int
            The year for which the parameter is set.
        month : int
            The month for which the parameter is set.

        Returns
        -------
        float
            The value of the parameter for the given line, year, and month.
        '''
        
        return lines_sheets.at[line, param]


    model.PARAM_LINES_PARAMETERS = pyo.Param( model.SET_LINES_PARAMETERS,
                                    model.SET_LINES,
                                    initialize=lines_params_init,
                                    within=pyo.Any)
    
    if any(model.PARAM_LINES_PARAMETERS['FLAG_INVERSION', plant] == 1 for plant in model.SET_FIXED_LINES):
        print("\033[1mAdvertencia: Se ha considerado la inversión de al menos una línea de transmisión fija.\033[0m")

    return model

def set_line_sections_capacities_params(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    This function sets the line sections capacities parameters for the optimization model. The 
    parameter is set for origin and destination sections of the lines. The capacity is calculated
    based on the line capacity and the number of sections in the line.

    Parameters
    ----------
    model : pyo.ConcreteModel
        Optimization model
        The model must contain the following sets:

        - SET_LINES: Set with the lines in the optimization model
        - SET_TRANSMISSION_LOSSES_SECTIONS: Set with the transmission losses sections in the optimization model

    Returns
    -------
    model : pyo.ConcreteModel
        Optimization model with PARAM_ORIGIN_LINES_SECTIONS_CAPACITIES and PARAM_DESTINATION_LINES_SECTIONS_CAPACITIES declared

    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model = generate_sets(model) 
    >>> model = set_line_sections_capacities_params(model)
    >>> model.PARAM_ORIGIN_LINES_SECTIONS_CAPACITIES['line', 'section']
    >>> model.PARAM_DESTINATION_LINES_SECTIONS_CAPACITIES['line', 'section']
    '''
    def origin_line_capacities_initializer(model, line, section):
        '''
        The origin_line_capacities_initializer function calculates the capacity of the origin
        section of the line based on the line capacity and the number of sections in the line.

        Equation:
        ---------
        .. math::
            PARAM_ORIGIN = CAPACIDAD_{OD} / TRAMOS_{TX}
        '''
        return model.PARAM_LINES_PARAMETERS['CAPACIDAD_OD', line] / model.CONFIG['TRAMOS_TX']
    
    def destination_line_capacities_initializer(model, line, section):
        '''
        The destination_line_capacities_initializer function calculates the capacity of the destination
        section of the line based on the line capacity and the number of sections in the line.

        Equation:
        ---------
        .. math::
            PARAM_DESTINATION = CAPACIDAD_{DO} / TRAMOS_{TX}
        '''
        return model.PARAM_LINES_PARAMETERS['CAPACIDAD_DO', line] / model.CONFIG['TRAMOS_TX']

    model.PARAM_ORIGIN_LINES_SECTIONS_CAPACITIES = pyo.Param(model.SET_LINES,
                                                             model.SET_TRANSMISSION_LOSSES_SECTIONS,
                                                             initialize=origin_line_capacities_initializer)

    model.PARAM_DESTINATION_LINES_SECTIONS_CAPACITIES = pyo.Param(model.SET_LINES,
                                                              model.SET_TRANSMISSION_LOSSES_SECTIONS,
                                                              initialize=destination_line_capacities_initializer)
    return model

def set_line_losses_params(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    This function sets the line losses parameters for the optimization model. The
    parameter is set for origin and destination sections of the lines. The losses are
    calculated based on the line resistance, the section capacity, and the voltage.

    Parameters
    ----------
    model : pyo.ConcreteModel
        Optimization model
        The model must contain the following sets:

        - SET_LINES: Set with the lines in the optimization model
        - SET_TRANSMISSION_LOSSES_SECTIONS: Set with the transmission losses sections in the optimization model
    
    Returns
    -------
    model : pyo.ConcreteModel
        Optimization model with PARAM_ORIGIN_LINES_LOSSES and PARAM_DESTINATION_LINES_LOSSES declared
    
    Example
    -------
    >>> model = pyo.ConcreteModel()
    >>> model = generate_sets(model)
    >>> model = set_line_losses_params(model)
    >>> model.PARAM_ORIGIN_LINES_LOSSES['line', 'section']
    >>> model.PARAM_DESTINATION_LINES_LOSSES['line', 'section']
    '''
    def origin_losses_initializer(model, line, section):
        '''
        The origin_losses_initializer function calculates the losses of the origin
        section of the line based on the line resistance, the section capacity, and the voltage.

        Equation:
        ---------
        .. math::
            LOSSES = RESISTENCIA \\cdot CAPACIDAD_TRAMO_{OD} \\cdot \\left( \\frac{TRAMO}{VOLTAJE} \\right)^2
            \\forall \quad section = 1
                ORIGIN_LOSSES = LOSSES
            \\forall \quad section > 1
                ORIGIN_LOSSES = LOSSES - \sum_{s=1}^{section-1} ORIGIN_LOSSES_{s}
        '''
        resistance = model.PARAM_LINES_PARAMETERS["RESISTENCIA", line]
        voltage = model.PARAM_LINES_PARAMETERS["VOLTAJE", line]
        current_section_capacity = model.PARAM_ORIGIN_LINES_SECTIONS_CAPACITIES[line, section]
        current_section_losses = resistance * current_section_capacity * (section / voltage) ** 2
        if section == 1:
            return current_section_losses
        else:
            previous_section_losses = sum(model.PARAM_ORIGIN_LINES_LOSSES[line, s] * model.PARAM_ORIGIN_LINES_SECTIONS_CAPACITIES[line, s] for s in range(1, section)) / current_section_capacity
            return current_section_losses - previous_section_losses

    def destiny_losses_initializer(model, line, section):
        '''
        The destiny_losses_initializer function calculates the losses of the destination
        section of the line based on the line resistance, the section capacity, and the voltage.

        Equation:
        ---------
        .. math::
            LOSSES = RESISTENCIA \\cdot CAPACIDAD_TRAMO_{DO} \\cdot \\left( \\frac{TRAMO}{VOLTAJE} \\right)^2
            \\forall \quad section = 1
                DESTINY_LOSSES = LOSSES
            \\forall \quad section > 1
                DESTINY_LOSSES = LOSSES - \sum_{s=1}^{section-1} DESTINY_LOSSES_{s}
        '''
        resistance = model.PARAM_LINES_PARAMETERS["RESISTENCIA", line]
        voltage = model.PARAM_LINES_PARAMETERS["VOLTAJE", line]
        current_section_capacity = model.PARAM_DESTINATION_LINES_SECTIONS_CAPACITIES[line, section]
        current_section_losses = resistance * current_section_capacity * (section / voltage) ** 2
        if section == 1:
            return current_section_losses
        else:
            previous_section_losses = sum(model.PARAM_DESTINATION_LINES_LOSSES[line, s] * model.PARAM_DESTINATION_LINES_SECTIONS_CAPACITIES[line, s] for s in range(1, section)) / current_section_capacity
            return current_section_losses - previous_section_losses   
        
    model.PARAM_ORIGIN_LINES_LOSSES = pyo.Param(model.SET_LINES,
                                    model.SET_TRANSMISSION_LOSSES_SECTIONS,
                                    initialize=origin_losses_initializer)
    
    model.PARAM_DESTINATION_LINES_LOSSES = pyo.Param(model.SET_LINES,
                                    model.SET_TRANSMISSION_LOSSES_SECTIONS,
                                    initialize=destiny_losses_initializer)

    return model

