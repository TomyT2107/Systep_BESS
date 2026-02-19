import re
import pyomo.environ as pyo
import pandas as pd
import numpy as np
from model.input_reading_params import *
from utils.utils import component_to_df, discount_factor

OPERATION_INDEX = ['plant', 'year', 'month', 'hour']
FAILURE_INDEX = ['plant', 'BARRA', 'year', 'month', 'hour']
BESS_OP_INDEX = ['bess', 'year', 'month', 'hour']
INSTALLMENT_INDEX = ['plant', 'year', 'month']
LINES_LOSSES_INDEX = ['line', 'section']
LINES_FLOW_INDEX = ['line', 'section', 'year', 'month', 'hour']

def export_results(model):
    '''
    This function exports the results of the model to csv files.

    Parameters
    ---------- 
    model : pyomo.ConcreteModel
        The model that has been solved.
    
    Returns
    -------
    None

    Notes
    -----
    This function distinguishes between Expansion mode and Operation mode.
    Then, it calls the corresponding function to export the results, considering if
    the model is uninodal or multinodal and if it has BESS or not.

    Examples
    --------
    >>> model = create_model()
    >>> opt = pyo.SolverFactory(solver, executable=SOLVER_PATH_DICT[solver])
    >>> opt = options_config(model, opt)
    >>> results = opt.solve(model)
    >>> export_results(model)
    '''
    
    if model.CONFIG["FLAG_EX_OP"] == False:
        if len(model.SET_BESS) != 0:
            bess_op = export_bess_results(model)
            export_expansion_results(model, bess_op)
        else:
            export_expansion_results(model, None)
        export_costs_details(model)
        if model.CONFIG['FLAG_UNINODAL'] == False:
            export_lines_flow(model)

def export_cmg(model):
    '''
    This function exports the marginal costs of the model to a csv file for a LP model.

    Parameters
    ----------
    model : pyomo.ConcreteModel
        The model that has been solved.

    Returns
    -------
    None

    Notes
    -----
    The function distinguishes between uninodal and multinodal models.
    '''
    if model.CONFIG['FLAG_UNINODAL']==True:
        export_uninodal_marginal_costs(model)
    else:
        export_multinodal_marginal_costs(model)

# PLANTS

def export_expansion_results(model, bess_op, operation_index = OPERATION_INDEX, installment_index = INSTALLMENT_INDEX):
    '''
    This function exports the operation results of the model to csv files. It considers generation, expansion and failure
    of the plants, and export a detailed and a summarized version of the results.

    Parameters
    ----------
    model : pyomo.ConcreteModel
        The model that has been solved.
    bess_op : pd.DataFrame
        The operation results of the BESS.
    operation_index : list
        The indexes of the operation results.
    installment_index : list
        The indexes of the installment results.
    
    Returns
    -------
    None

    Notes
    -----
    This function gets the operation results of the plants and the expansion results of the model. It export
    a csv file called 'results.csv' with the detailed results of the operation and expansion of the plants, and
    another csv file called 'resumen_expansion.csv' with the summarized results of the expansion of the plants.
    '''

    plants_expansion = get_plants_expansion(model)
    plants_operation = get_plants_operation(model)
    plants_operation = append_plants_params(model,
                                            plants_operation,
                                            plants_expansion)
    
    plants_operation = append_failure(model, plants_operation)

    if bess_op is not None:
        plants_operation = append_bess_op(model, bess_op, plants_operation)

    mask_bess = plants_operation.index.get_level_values('plant').isin(list(model.SET_BESS))
    
    plants_operation.loc[mask_bess, 'COMBUSTIBLE'] = plants_operation.loc[mask_bess, 'COMBUSTIBLE'].fillna('BESS')

    plants_expansion_resumen = get_plants_expansion_resumen(plants_operation)

    plants_operation.to_csv(OUTPUT_DIR+'/Expansion/results.csv')

    plants_expansion_resumen.to_csv(OUTPUT_DIR+'/Expansion/resumen_expansion.csv')

def get_plants_expansion(model, installment_index = INSTALLMENT_INDEX):
    '''
    This function gets the expansion results of the plants.

    Parameters
    ----------
    model : pyomo.ConcreteModel
        The model that has been solved.
    installment_index : list
        The indexes of the installment results.

    Returns
    -------
    pd.DataFrame
        The expansion results of the plants.

    Notes
    -----
    This function gets the fixed and candidate plants, and then merge them to get the expansion results.
    Also, it creates a column called 'fixed' to distinguish between fixed and candidate plants and another column
    called 'instalment' wich details the values of the installment variable (var_xc) and merge it with the fixed plants.
    '''
    fixed_plants = component_to_df( model.PARAM_INSTALLMENTS_PARAMETERS,
                                    var_name='xc',
                                    index_list=installment_index)
    
    candidate_plants = component_to_df( model.var_xc,
                                        var_name='instalment',
                                        index_list=installment_index)
    if len(candidate_plants) != 0:
        candidate_plants['fixed'] = 0
        plants = pd.concat([fixed_plants, candidate_plants],axis=1)
        plants['fixed'] = plants['fixed'].fillna(1)
    else:
        plants = fixed_plants
        plants['fixed'] = 1

    plants.loc[(model.SET_FIXED_PLANTS, slice(None)), 'instalment'] = \
                plants.loc[(model.SET_FIXED_PLANTS, slice(None)), 'xc']
    
    plants.drop(columns='xc', inplace=True)

    return plants

def get_plants_expansion_resumen(plants_operation: pd.DataFrame):
    '''
    This function gets the summarized expansion results of the plants. The function detects the changes
    in the installment variable (var_xc) from 0 to 1, and gets the exact period when the plant is expanded.

    Parameters
    ----------
    plants_operation : pd.DataFrame
        The operation results of the plants.

    Returns
    -------
    pd.DataFrame
        The summarized expansion results of the plants.
    '''
    plants_operation = plants_operation.reset_index()
    plants_operation = plants_operation.sort_values(by=['plant', 'year', 'month'])

    def detectar_cambio(grupo):
        cambio = round(grupo['instalment'].diff()) == 1
        if round(grupo['instalment'].iloc[0]) == 1:
            cambio.iloc[0] = True
        return grupo[cambio]
    
    plants_expansion = plants_operation.groupby('plant', group_keys=False).apply(detectar_cambio)
    plants_expansion = plants_expansion[['year', 'month', 'plant', 'BARRA', 'POTENCIA', 'FACTOR_DESPACHO', 'COMBUSTIBLE', 'fixed']]
    plants_expansion = plants_expansion.drop_duplicates(subset=['year', 'month', 'plant'])
    
    plants_expansion = plants_expansion.set_index(['year', 'month'])

    return plants_expansion
                                         
def get_plants_operation(model, operation_indexes = OPERATION_INDEX):
    '''
    This function gets the operation results of the plants.

    Parameters
    ----------
    model : pyomo.ConcreteModel
        The model that has been solved.
    operation_indexes : list
        The indexes of the operation results.
    
    Returns
    -------
    pd.DataFrame
        The operation results of the plants.
    '''
    plants_generation = component_to_df(model.var_g,
                                'generation [MW]',
                                operation_indexes)
    
    plants_reserve = component_to_df(
        model.var_gr,
        'reserva [MW]',   
        operation_indexes
    )

    
    plants_operation = pd.concat([plants_generation, plants_reserve], axis=1)
    
    if 'reserva [MW]' in plants_operation.columns:
        plants_operation['reserva [MW]'] = plants_operation['reserva [MW]'].fillna(0)
    
    return plants_operation

def append_plants_params(model, plants_operation: pd.DataFrame,
                                plants_expansion: pd.DataFrame, 
                                operation_index = OPERATION_INDEX, installment_index = INSTALLMENT_INDEX):
    '''
    This function appends the parameters of the plants to the operation results.

    Parameters
    ----------
    model : pyomo.ConcreteModel
        The model that has been solved.
    plants_operation : pd.DataFrame
        The operation results of the plants.
    plants_expansion : pd.DataFrame
        The expansion results of the plants.
    operation_index : list
        The indexes of the operation results.
    installment_index : list
        The indexes of the installment results.

    Returns
    -------
    pd.DataFrame
        The operation results of the plants with the parameters of the plants.
    '''

    plants_params = component_to_df(
                        model.PARAM_PLANTS_PARAMETERS,
                        var_name='value',
                        index_list=['Param','plant']).loc[[ 'BARRA',
                                                            'POTENCIA',
                                                            'FACTOR_DESPACHO',
                                                            'COMBUSTIBLE',
                                                            'MINTEC',
                                                            'RES_GIRO',
                                                            'ID_ERNC']]
    plants_params = plants_params.unstack(level=0).droplevel(level=0, axis=1)

    plants_operation.reset_index(inplace=True)

    plants_operation = plants_operation.merge(plants_params,
                                          on='plant', how='left')
    plants_expansion = plants_expansion.reset_index()
    plants_expansion.columns = ['plant', 'year', 'month'] + list(plants_expansion.columns[3:])

    plants_operation = plants_operation.merge(plants_expansion, how='left',
                                          on=installment_index)

    plants_operation.infer_objects(copy=False).fillna(
                            value={'FACTOR_DESPACHO': 1,
                                  'MINTEC': 0,
                                  'RES_GIRO': 0,
                                  'instalment': 1,
                                  'POTENCIA': 0})

    plants_operation.set_index(operation_index, inplace=True)

    return plants_operation

def append_bess_op(model, bess_op: pd.DataFrame, plants_operation: pd.DataFrame) -> pd.DataFrame:

    '''
    This function appends the operation results of the BESS to the operation results of the plants.
    Parameters
    ----------
    model : pyomo.ConcreteModel
        The model that has been solved.
    bess_op : pd.DataFrame
        The operation results of the BESS.
    plants_operation : pd.DataFrame
        The operation results of the plants.
    Returns
    -------
    pd.DataFrame
        The operation results of the plants with the operation results of the BESS.
    '''

    plants_operation = plants_operation[
        ~plants_operation.index.get_level_values('plant').isin(model.SET_BESS)
    ]

    bess_op = bess_op.copy()
    bess_op['generation [MW]'] = bess_op['discharge [MW]'] - bess_op['charge [MW]']
    bess_op['COMBUSTIBLE'] = 'BESS'
    bess_op['FACTOR_DESPACHO'] = 1


    bess_op = bess_op.reset_index()  

    bess_reserve = component_to_df(
        model.var_gr,
        'reserva [MW]',
        ['plant', 'year', 'month', 'hour']
    ).reset_index()

    if not bess_reserve.empty:
        bess_reserve = bess_reserve[bess_reserve['plant'].isin(list(model.SET_BESS))].copy()

    bess_reserve = bess_reserve.rename(columns={'plant': 'bess'})

    bess_op = bess_op.merge(
        bess_reserve,
        on=['bess', 'year', 'month', 'hour'],
        how='left'
    )

    bess_op['reserva [MW]'] = bess_op['reserva [MW]'].fillna(0.0)

    bess_op = bess_op.rename(columns={'bess': 'plant'})

    bess_op = bess_op[['plant', 'year', 'month', 'hour',
                       'generation [MW]', 'reserva [MW]',
                       'BARRA', 'POTENCIA', 'FACTOR_DESPACHO',
                       'COMBUSTIBLE', 'instalment', 'fixed']]

    bess_op = bess_op.set_index(['plant', 'year', 'month', 'hour'])

    bess_op = bess_op[~bess_op.index.duplicated(keep='first')]
   
    plants_operation = pd.concat([plants_operation, bess_op], axis=0)

    return plants_operation

def append_failure(model, plants_operation, operation_index = OPERATION_INDEX, failure_index = FAILURE_INDEX):

    '''
    This function appends the failure results of the plants to the operation results of the plants.

    Parameters
    ----------
    model : pyomo.ConcreteModel
        The model that has been solved.
    plants_operation : pd.DataFrame
        The operation results of the plants.
    operation_index : list
        The indexes of the operation results.
    failure_index : list
        The indexes of the failure results.

    Returns
    -------
    pd.DataFrame
        The operation results of the plants with the failure results of the plants
    '''
    
    plants_failure = component_to_df(model.var_bo,
                                    'generation [MW]',
                                    failure_index)
    plants_failure.reset_index(inplace=True)
    plants_failure.set_index(operation_index, inplace=True)
    plants_failure['fixed'] = 1
    plants_failure['COMBUSTIBLE'] = 'FALLA'
    plants_failure['instalment'] = 0
    #failure_mask = plants_failure['generation [MW]'] > 0
    #plants_failure.loc[failure_mask, 'instalment'] = 1

    plants_failure = plants_failure.merge(  plants_operation, 
                                            on=operation_index, 
                                            how='outer', 
                                            suffixes=('_df1', '_df2'))

    plants_failure['generation [MW]'] = plants_failure['generation [MW]_df1'].combine_first(plants_failure['generation [MW]_df2'])
    plants_failure['BARRA']           = plants_failure['BARRA_df1'].combine_first(plants_failure['BARRA_df2'])
    plants_failure['fixed']           = plants_failure['fixed_df1'].combine_first(plants_failure['fixed_df2'])
    plants_failure['COMBUSTIBLE']     = plants_failure['COMBUSTIBLE_df1'].combine_first(plants_failure['COMBUSTIBLE_df2'])
    plants_failure['instalment']      = plants_failure['instalment_df1'].combine_first(plants_failure['instalment_df2'])
    plants_failure = plants_failure.drop(columns=['generation [MW]_df1', 'generation [MW]_df2',
                                                  'BARRA_df1', 'BARRA_df2', 
                                                  'fixed_df1', 'fixed_df2',
                                                  'COMBUSTIBLE_df1', 'COMBUSTIBLE_df2',
                                                  'instalment_df1', 'instalment_df2'])
    
    return plants_failure

# BESS

def export_bess_results(model: pyo.ConcreteModel,
                        save: bool = True,
                        output_dir: str = OUTPUT_DIR + 'Expansion/'                        
                        ) -> pd.DataFrame:
    '''
    This function exports the detail operation results of the BESS to a csv file.

    Parameters
    ----------
    model : pyomo.ConcreteModel
        The model that has been solved.
    save : bool
        A flag to save the results to a csv file.
    output_dir : str
        The path where the results will be saved.

    Returns
    -------
    pd.DataFrame
        The operation results of the BESS.
    '''
    bess_operation = get_bess_operation(model)
    bess_expansion = get_bess_expansion(model)
    bess_operation = append_bess_params(model, bess_operation)
    
    bess_operation = bess_operation.merge(bess_expansion, on=['bess', 'year', 'month'], how='left')
    bess_operation = bess_operation[['bess', 'year', 'month', 'hour', 'BARRA', 'SOC [MWh]', 'charge [MW]', 'discharge [MW]', 'SOC_MAX', 'SOC_MIN', 'POTENCIA', 'instalment', 'fixed']]
    bess_operation.set_index(['bess', 'year', 'month', 'hour'], inplace=True)

    if save==True:
        bess_operation.to_csv(output_dir+'almacenamiento.csv',
        encoding='CP1252')
    
    return bess_operation

def get_bess_operation(model, operation_index = BESS_OP_INDEX):
    '''
    This function gets the operation results of the BESS from the bess variables, such
    as the state of charge, charge and discharge. Then, it concatenates the results to get
    the operation and export it as a DataFrame.

    Parameters
    ----------
    model : pyomo.ConcreteModel
        The model that has been solved.
    operation_index : list
        The indexes of the operation results.

    Returns
    -------
    pd.DataFrame
        The operation results of the BESS.
    '''

    bess_soc = component_to_df(model.var_soc,
                               'SOC [MWh]',
                               operation_index)
    bess_charge = component_to_df(model.var_pc,
                                'charge [MW]',
                                operation_index)
    bess_discharge = component_to_df(model.var_pd,
                                'discharge [MW]',
                                operation_index)
    
    bess_operation = pd.concat([bess_soc,
                                bess_charge,
                                bess_discharge],
                                axis=1)
    
    return bess_operation

def get_bess_expansion(model, installment_index = INSTALLMENT_INDEX):
    '''
    This function gets the expansion results of the BESS from the installment variables and
    parameters. It merges the fixed and candidate BESS to get the expansion results. Also, it
    creates a column called 'fixed' to distinguish between fixed and candidate BESS and another column
    called 'instalment' wich details the values of the installment variable (var_xc) and merge it with the fixed BESS.

    Parameters
    ----------
    model : pyomo.ConcreteModel
        The model that has been solved.
    installment_index : list
        The indexes of the installment results.

    Returns
    -------
    pd.DataFrame
        The expansion results of the BESS.
    '''
    fixed_bess = component_to_df( model.PARAM_INSTALLMENTS_PARAMETERS,
                                var_name='xc',
                                index_list=installment_index)
    
    candidate_bess = component_to_df( model.var_xc,
                                    var_name='instalment',
                                    index_list=installment_index)
    if len(candidate_bess) != 0:        
        candidate_bess['fixed'] = 0
        bess = pd.concat([fixed_bess, candidate_bess],axis=1)
        bess['fixed'] = bess['fixed'].fillna(1)
    else:
        bess = fixed_bess
        bess['fixed'] = 1
    bess.loc[(model.SET_FIXED_BESS, slice(None)), 'instalment'] = \
                bess.loc[(model.SET_FIXED_BESS, slice(None)), 'xc']
    
    bess.drop(columns='xc', inplace=True)
    bess = bess.rename_axis(index={'plant': 'bess'})

    bess = bess[bess.index.get_level_values('bess').isin(list(model.SET_BESS))]
    bess = bess.reset_index()

    return bess

def append_bess_params(model, bess_operation: pd.DataFrame):
    '''
    This function appends the parameters of the BESS to the operation results of the BESS.

    Parameters
    ----------
    model : pyomo.ConcreteModel
        The model that has been solved.
    bess_operation : pd.DataFrame
        The operation results of the BESS.

    Returns
    -------
    pd.DataFrame
        The operation results of the BESS with the parameters of the BESS.
    '''
    bess_params = component_to_df( model.PARAM_BESS_PARAMETERS,
                                var_name='value',
                                index_list=['Param','bess']).loc[[ 'BARRA',
                                                                'POTENCIA',
                                                                'ALMACENAMIENTO',
                                                                'EFICIENCIA']]
    bess_params.reset_index(inplace=True)
    bess_params = bess_params.pivot(index='bess', columns='Param', values='value')
    bess_params.columns.name = None  
    bess_params = bess_params.rename(columns={'ALMACENAMIENTO': 'SOC_MAX'})
    bess_params['SOC_MIN'] = bess_params['SOC_MAX'] * 0.2
    bess_operation = bess_operation.reset_index()
    bess_operation = bess_operation.merge(bess_params,
                                        on='bess', how='right')
    return bess_operation

# COSTS

def export_costs_details(model: pyo.ConcreteModel,
                         save: bool = True,
                         output_dir: str = OUTPUT_DIR + 'Expansion/Costos/',
                         ) -> tuple[pd.DataFrame]:
    
    '''
    This function exports the costs of the expansion model to csv files. It considers the costs of the plants, lines,
    generation, unsupplied energy and the total monthly costs. It exports the present value, future value and the annual
    costs of the expansion model in different csv files.

    Parameters
    ----------
    model : pyomo.ConcreteModel
        The model that has been solved.
    save : bool
        A flag to save the results to a csv file.
    output_dir : str
        The path where the results will be saved.

    Returns
    -------
    tuple[pd.DataFrame]
        The present value, future value and annual costs of the expansion model.
    '''

    plants_investments_costs = component_to_df(model.expr_plants_investments_costs,
                                               var_name='Inversion Generacion',
                                               index_list=['year', 'month'])
    
    lines_investments_costs = component_to_df(model.expr_lines_investments_costs,
                                                var_name='Inversion Transmision',
                                                index_list=['year', 'month'])
    
    expansion_generation_costs = component_to_df(model.expr_expansion_generation_costs,
                                                  var_name='Costo Generacion',
                                                  index_list=['year', 'month'])

    unsupplied_energy_costs = component_to_df(model.expr_unsupplied_energy_costs,
                                                var_name='Falla',
                                                index_list=['year', 'month'])
    
    monthly_costs = component_to_df(model.expr_monthly_costs,
                                    var_name='Total',
                                    index_list=['year', 'month'])
    
    
    discount_fact = [discount_factor(model, year, month)
                       for (year, month) in model.SET_YEARS_MONTHS]

    costs_present_value = pd.concat([plants_investments_costs,
                                    lines_investments_costs,
                                    expansion_generation_costs,
                                    unsupplied_energy_costs,
                                    monthly_costs],
                                    axis=1)
    costs_future_value = costs_present_value.multiply(discount_fact,
                                                      axis=0)
    
    anual_present_costs = costs_present_value.groupby(level='year').sum()
    anual_present_costs.loc['Total'] = anual_present_costs.sum()
    
    if save==True:
        costs_present_value.to_csv(output_dir+'Costos_Expansion.csv',
                                   encoding='CP1252')
        
        costs_future_value.to_csv(output_dir+'Costos_Expansion_Fut.csv',
                                  encoding='CP1252')
        
        anual_present_costs.to_csv(output_dir+'Costos_Anual.csv',
                                  encoding='CP1252')


    return (costs_present_value, costs_future_value)

def export_uninodal_marginal_costs(model : pyo.ConcreteModel,
                          save: bool=True,
                          output_dir: str=OUTPUT_DIR+"Expansion/Costos/"
                          ) -> pd.DataFrame:
    '''
    This function exports the marginal costs of the model to a csv file for a LP unninodal model.

    Parameters
    ----------
    model : pyomo.ConcreteModel
        The model that has been solved.
    save : bool
        A flag to save the results to a csv file.
    output_dir : str
        The path where the results will be saved.

    Returns
    -------
    pd.DataFrame
        The marginal costs of the model.
    '''
    data = []

    for (year, month, hour) in model.SET_YEARS_MONTHS_TIME:
        
        energy_balance_const = model.const_uninodal_power_balance[year, month, hour]

        if energy_balance_const in model.dual:
            dual = model.dual[energy_balance_const]
            cmg = dual * discount_factor(model, year, month) / 1
            cmg_d = cmg / model.PARAM_DURATION[year, month, hour]

            data.append([year, month, hour, cmg, cmg_d])
    
    marginal_cost = pd.DataFrame(data, columns=['year', 'month', 'hour', 'CMg', 'CMg/D'])
    
    if save==True:
        marginal_cost.to_csv(output_dir+'CMg.csv', index=False, encoding='CP1252')
    
    return marginal_cost

def export_multinodal_marginal_costs(model: pyo.ConcreteModel,
                                     save: bool=True,
                                     output_dir: str=OUTPUT_DIR+"Expansion/Costos/"
                                    ) -> pd.DataFrame:
    '''
    This function exports the marginal costs of the model to a csv file for a LP multinodal model.

    Parameters
    ----------
    model : pyomo.ConcreteModel
        The model that has been solved.
    save : bool
        A flag to save the results to a csv file.
    output_dir : str
        The path where the results will be saved.

    Returns
    -------
    pd.DataFrame
        The marginal costs of the model.
    '''
    data = []
    for barra in model.SET_BUSES:
        for (year, month, hour) in model.SET_YEARS_MONTHS_TIME:
            energy_balance_const = model.const_multinodal_power_balance[year, month, hour, barra]

            if energy_balance_const in model.dual:
                dual = model.dual[energy_balance_const]
                cmg = dual * discount_factor(model, year, month) / 1
                cmg_d = cmg / model.PARAM_DURATION[year, month, hour]
                
                data.append([year, month, hour, barra, cmg, cmg_d])
    
    marginal_cost = pd.DataFrame(data, columns=['year', 'month', 'hour', 'barra', 'CMg', 'CMg/D'])
    
    if save:
        marginal_cost.to_csv(output_dir+'CMg.csv', index=False, encoding='CP1252')
    
    return marginal_cost

# LINES

def export_lines_flow(model: pyo.ConcreteModel,
                      save: bool=True,
                      output_dir: str=OUTPUT_DIR+"Expansion/"
                      ) -> pd.DataFrame:
    '''
    This function exports the flow results of the lines to a csv file.

    Parameters
    ----------
    model : pyomo.ConcreteModel
        The model that has been solved.
    save : bool
        A flag to save the results to a csv file.
    output_dir : str
        The path where the results will be saved.

    Returns
    -------
    pd.DataFrame
        The flow results of the lines
    '''
    lines_flow = get_lines_flow(model)
    lines_expansion = get_lines_expansion(model)
    lines_params = append_lines_params(model, lines_flow)
    lines_params = lines_params.reset_index()
    lines_flow = lines_flow.merge(lines_params, on="line", how="left")
    lines_flow = lines_flow.merge(lines_expansion, on=["line", "year", "month"], how="left")
    lines_flow = lines_flow.set_index(["line"])
    lines_flow = lines_flow.rename(columns={"NODO_ORIGEN": "from",
                                            "NODO_DESTINO": "to",
                                            "CAPACIDAD_OD": "capacity_OD",
                                            "CAPACIDAD_DO": "capacity_DO"})
    lines_flow = lines_flow[["from", "to", "section", 'year', 'month',
                            'hour', "capacity_OD","capacity_DO", "fl_D",
                            "fl_O", "loss_D", "loss_O", "instalment", "fixed"]]
    
    lines_expansion_resumen = get_lines_expansion_resumen(lines_flow)

    if save==True:
        lines_flow.to_csv(output_dir+'tranmision.csv',
                          encoding='CP1252')
        lines_expansion_resumen.to_csv(output_dir+'resumen_transmision.csv',
                                      encoding='CP1252')

def get_lines_flow(model: pyo.ConcreteModel) -> pd.DataFrame:
    '''
    This function gets the flow results of the lines from the variables
    var_fl_D and var_fl_O. Then, it concatenates with the losses of the lines
    to get the flow results of the lines.

    Parameters
    ----------
    model : pyomo.ConcreteModel
        The model that has been solved.

    Returns
    -------
    pd.DataFrame
        The flow results of the lines with the losses of the lines.
    '''
    
    destiny_flow = component_to_df( model.var_fl_D,
                                    'fl_D',
                                    LINES_FLOW_INDEX)
    origin_flow = component_to_df(  model.var_fl_O,
                                    'fl_O',
                                    LINES_FLOW_INDEX)
    lines_flow = pd.concat([destiny_flow, origin_flow], axis=1)
    
    destiny_loss = component_to_df( model.PARAM_DESTINATION_LINES_LOSSES,
                                    'loss_D',
                                    LINES_LOSSES_INDEX)
    origin_loss = component_to_df(  model.PARAM_ORIGIN_LINES_LOSSES,
                                    'loss_O',
                                    LINES_LOSSES_INDEX)
    lines_loss = pd.concat([destiny_loss, origin_loss], axis=1)
    
    lines_flow = lines_flow.reset_index()
    lines_flow = lines_flow.merge(lines_loss, on=['line', 'section'], how='right')
    
    return lines_flow
    
def append_lines_params(model: pyo.ConcreteModel,
                        lines_flow: pd.DataFrame) -> pd.DataFrame:
    '''
    This function appends the parameters of the lines to the flow results of the lines.

    Parameters
    ----------
    model : pyomo.ConcreteModel
        The model that has been solved.
    lines_flow : pd.DataFrame
        The flow results of the lines.

    Returns
    -------
    pd.DataFrame
        The flow results of the lines with the parameters of the lines.
    '''
    lines_param = component_to_df( model.PARAM_LINES_PARAMETERS,
                            var_name='value',
                            index_list=['Param','line']).loc[[  'NODO_ORIGEN',
                                                                'NODO_DESTINO',
                                                                'CAPACIDAD_OD',
                                                                'CAPACIDAD_DO']]

    lines_params = lines_param.unstack(level=0).droplevel(level=0, axis=1)

    return lines_params

def get_lines_expansion(model, installment_index = INSTALLMENT_INDEX):
    '''
    This function gets the expansion results of the lines from the installment variables and
    parameters. It merges the fixed and candidate lines to get the expansion results. Also, it
    creates a column called 'fixed' to distinguish between fixed and candidate lines and another column
    called 'instalment' wich details the values of the installment variable (var_xl) and merge it with the fixed lines.

    Parameters
    ----------
    model : pyomo.ConcreteModel
        The model that has been solved.
    installment_index : list
        The indexes of the installment results.

    Returns
    -------
    pd.DataFrame
        The expansion results of the lines.
    '''
    fixed_lines = component_to_df( model.PARAM_INSTALLMENTS_PARAMETERS,
                                    var_name='xl',
                                    index_list=installment_index)
    
    candidate_lines = component_to_df( model.var_xl,
                                        var_name='instalment',
                                        index_list=installment_index)
    if len(candidate_lines) != 0:
        candidate_lines['fixed'] = 0
        lines = pd.concat([fixed_lines, candidate_lines],axis=1)
        lines['fixed'] = lines['fixed'].fillna(1)
    else:
        lines = fixed_lines
        lines['fixed'] = 1

    lines.loc[(model.SET_FIXED_LINES, slice(None)), 'instalment'] = \
                lines.loc[(model.SET_FIXED_LINES, slice(None)), 'xl']
    
    lines.drop(columns='xl', inplace=True)
    lines = lines.dropna(subset=['instalment'])
    lines = lines.rename_axis(index={'plant': 'line'})

    return lines

def get_lines_expansion_resumen(lines_operation: pd.DataFrame):
    '''
    This function gets the summarized expansion results of the lines. The function detects the changes
    in the installment variable (var_xl) from 0 to 1, and gets the exact period when the line is expanded.

    Parameters
    ----------
    lines_operation : pd.DataFrame
        The operation results of the lines.

    Returns
    -------
    pd.DataFrame
        The summarized expansion results of the lines.
    '''
    lines_operation = lines_operation.reset_index()
    lines_operation = lines_operation.sort_values(by=['line', 'year', 'month'])

    def detectar_cambio(grupo):
        cambio = round(grupo['instalment'].diff()) == 1
        if round(grupo['instalment'].iloc[0]) == 1:
            cambio.iloc[0] = True
        return grupo[cambio]
    
    lines_expansion = lines_operation.groupby('line', group_keys=False).apply(detectar_cambio)
    lines_expansion = lines_expansion[['year', 'month', 'line', 'from', 'to', 'fixed']]
    lines_expansion = lines_expansion.drop_duplicates(subset=['year', 'month', 'line'])
    
    lines_expansion = lines_expansion.set_index(['year', 'month'])

    return lines_expansion