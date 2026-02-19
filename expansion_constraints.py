#Actualización Systep 2024 - I+D

#Archivo con restricciones lineales
#Este archivo contiene las restricciones lineales para el problema de optimización

flag_baterias_sino = True
#%%Librerias
from time import time
from xml.parsers.expat import model
import pyomo.environ as pyo
from utils.utils import *

################# Set Constraints #################
def set_expansion_constraints(model: pyo.ConcreteModel) -> pyo.ConcreteModel:

    '''
    Set expansion model constraints.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo ConcreteModel instance.

    Returns
    -------
    model : pyo.ConcreteModel
        The Pyomo ConcreteModel instance with linear constraints set.

    Notes
    -----
    - This function sets the following constraints:
        - Candidate plants or BESS installation scheduling constraints.
        - Candidate lines installation scheduling constraints.

    Examples
    --------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model = generate_sets(model)
    >>> model = set_parameters(model)
    >>> model = generate_params_dependent_sets(model)
    >>> model = set_expansion_constraints(model)
    '''


    model.const_installation_scheduling_conditions = pyo.Constraint(
                                    model.SET_CANDIDATE_PLANTS | model.SET_CANDIDATE_BESS,
                                    model.SET_YEARS_MONTHS,   
                                    rule=installation_scheduling_conditions)
    
    if model.CONFIG['FLAG_UNINODAL'] == False:
        model.const_lines_installation_schedulling_conditions = pyo.Constraint(
                                        model.SET_CANDIDATE_LINES,
                                        model.SET_YEARS_MONTHS,   
                                        rule=lines_installation_scheduling_conditions)
        
    # Flags
    flag_reserva_demanda = int(model.CONFIG['FLAG_RESERVA_DEMANDA']) == 1
    flag_reserva_ernc = int(model.CONFIG['FLAG_RESERVA_CONJUNTA_N_1_ERNC']) == 1
    flag_reserva_global = int(model.CONFIG['FLAG_RESERVA_CONJUNTA_GLOBAL_N_1']) == 1

    # Si cualquiera de las 3 flgas está activa se activa minima y maxima
    if flag_reserva_demanda or flag_reserva_ernc or flag_reserva_global:

        model.const_reserva_minima_N1 = pyo.Constraint(
            model.SET_THERMAL_PLANTS,
            model.SET_YEARS_MONTHS_TIME,
            rule=reserva_minima_rule
        )

        model.const_reserva_maxima_N1 = pyo.Constraint(
            model.SET_THERMAL_PLANTS,
            model.SET_YEARS_MONTHS_TIME,
            rule=reserva_maxima_rule
        )

    # Siempre se puede activar la reserva de demanda
    if flag_reserva_demanda:
        model.const_reserva_demanda = pyo.Constraint(
            model.SET_YEARS_MONTHS_TIME,
            rule=reserva_demanda_rule
        )

    if flag_reserva_global:
        model.const_reserva_conjunta_global_N_1 = pyo.Constraint(
            model.SET_PLANTS | model.SET_BESS,
            model.SET_YEARS_MONTHS_TIME,
            rule=reserva_conjunta_global_N_1_rule
        )

    elif flag_reserva_ernc:
        model.const_reserva_conjunta_N_1_ERNC = pyo.Constraint(
            model.SET_ERNC_PLANTS,
            model.SET_YEARS_MONTHS_TIME,
            rule=reserva_conjunta_N_1_ERNC_rule
        )
    
    #bess

    model.const_bess_reserva_maxima = pyo.Constraint(
        model.SET_BESS,
        model.SET_YEARS_MONTHS_TIME,
        rule=bess_reserva_maxima_rule
    )

    model.const_reserva_bess_energy_availability = pyo.Constraint(
        model.SET_BESS,
        model.SET_YEARS_MONTHS_TIME,
        rule=reserva_bess_energy_availability_rule
    ) 
   
    return model

################# Plant Installation Scheduling Constraints #################
def installation_scheduling_conditions(model: pyo.ConcreteModel, plant: str,
                                            year: int, month: int,
                                            ) -> pyo.Constraint:
    '''
    This rule defines the constraints for the installation scheduling of candidate plants and bess.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo ConcreteModel instance.
    plant : str
        The candidate plant or BESS.
    year : int
        The year of the period.
    month : int
        The month of the period.

    Returns
    -------
    pyo.Constraint
        The Pyomo Constraint instance.

    Equations
    ---------
    .. note::
        - :math:`(a, m)^{*}` means the previous period :math:`(a, m)~\\in~\\mathcal{AM}`.
        - :math:`\\text{P_I}_{j, a, m}` corresponds to PARAM_INSTALLMENTS_PARAMETERS for plant :math:`j` in period :math:`(a, m)`.
        - :math:`a_0` is the initial year of the planning horizon.
        - :math:`m_0` is the initial month of the planning horizon.
        - :math:`\\mathcal{J\\_B}_{\\text{candidate}}` is equivalent to :math:`\\mathcal{J}_{\\text{candidate}} \\cup \\mathcal{B}_{\\text{candidate}}`.
    .. math::
        \\begin{align*}
        xc_{j, a, m} &= 0 &\\forall j \\in \\mathcal{J\\_B}_{\\text{candidate}},\\
                           \\forall (a,m) \\in \\mathcal{AM} &~|~ &\\text{P_I}_{j, a, m} = 0 \\\\
        xc_{j, a, m} &\\geq xc_{j, (a, m)^{*}} &\\forall j \\in \\mathcal{J\\_B}_{\\text{candidate}},\\
                                                \\forall (a,m) \\in \\mathcal{AM} &~|~ (a,m) \\neq (a_0,m_0) ~ \\land &\\text{P_I}_{j, a, m} = 1\\\\
        \\end{align*}
    '''

    if model.PARAM_INSTALLMENTS_PARAMETERS[plant, year, month] == 0:
        return model.var_xc[plant, year, month] == 0

    else:
        if year == model.CONFIG['ANO_INICIO'] and month == model.CONFIG['MES_INICIO']:
            return pyo.Constraint.Skip
        else:
            previous_period_year = get_previous_period(year, month)['year']
            previous_period_month = get_previous_period(year, month)['month']
            return model.var_xc[plant, year, month] >= model.var_xc[plant, previous_period_year, previous_period_month]

################# Line Installation Scheduling Constraints #################
def lines_installation_scheduling_conditions(model: pyo.ConcreteModel, line: str,
                                            year: int, month: int,
                                            ) -> pyo.Constraint:
    '''
    This rule defines the constraints for the installation scheduling of candidate lines.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo ConcreteModel instance.
    line : str
        The candidate line.
    year : int
        The year of the period.
    month : int
        The month of the period.

    Returns
    -------
    pyo.Constraint
        The Pyomo Constraint instance.

    Equations
    ---------
    .. note::
        - :math:`(a, m)^{*}` means the previous period :math:`(a, m)~\\in~\\mathcal{AM}`.
        - :math:`\\text{P_I}_{l, a, m}` corresponds to PARAM_INSTALLMENTS_PARAMETERS for line :math:`l` in period :math:`(a, m)`.
        - :math:`a_0` is the initial year of the planning horizon.
        - :math:`m_0` is the initial month of the planning horizon.
    .. math::
        \\begin{align*}
        xl_{l, a, m} &= 0 &\\forall l \\in \\mathcal{L}_{\\text{candidate}}, \\forall (a,m) \\in \\mathcal{AM}& ~|~ &\\text{P_I}_{l, a, m} = 0\\\\
        xl_{l, a, m} &\\geq xl_{l, (a, m)^{*}} &\\forall l \\in \\mathcal{L}_{\\text{candidate}},\\
                                                \\forall (a,m) \\in \\mathcal{AM}& ~|~ (a,m) \\neq (a_0,m_0) ~ \\land &\\text{P_I}_{l, a, m} = 1\\\\
        \\end{align*}
    '''
    if model.PARAM_INSTALLMENTS_PARAMETERS[line, year, month] == 0:
        return model.var_xl[line, year, month] == 0

    else:
        if year == model.CONFIG['ANO_INICIO'] and month == model.CONFIG['MES_INICIO']:
            return pyo.Constraint.Skip
        else:
            previous_period_year = get_previous_period(year, month)['year']
            previous_period_month = get_previous_period(year, month)['month']
            return model.var_xl[line, year, month] >= model.var_xl[line, previous_period_year, previous_period_month]
 
################# Reserve Constraints #################
def reserva_minima_rule(model: pyo.ConcreteModel, plant: str,
                                            year: int, month: int, time: int
                                            ) -> pyo.Constraint:
    '''
    This constraint ensures that the assigned reserve (gr) for a thermal plant 
    does not exceed the difference between its maximum power and its minimum technical limit,
    considering whether the plant is installed or not.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo model instance representing the optimization problem.
    plant : str
        Index representing a specific thermal plant.
    year : int
        Year within the simulation period.
    month : int
        Month within the simulation period.
    time : int
        Time index within the simulation period.
    
    Returns
    -------
    pyo.Constraint
        A Pyomo constraint that enforces the minimum reserve limit.
    
    Equation
    ---------
    .. note::
        - :math:`P^{max}_{j}` corresponds to PARAM_PLANTS_PARAMETERS['POTENCIA', j].
        - :math:`P^{min}_{j}` corresponds to PARAM_PLANTS_PARAMETERS['MINTEC', j].
        - :math:`P\\_I_{j, a, m}` corresponds to PARAM_INSTALLMENTS_PARAMETERS[j, a, m].

    .. math::
        \\begin{align*}
        P^{max}_{j} \\cdot xc_{j,a,m} - P^{min}_{j} \\cdot xc_{j,a,m} \\geq gr_{j,a,m,t} 
        \\quad \\forall j \\in \mathcal{J}_{termo-c}, \\forall (a,m,t) \\in \\mathcal{AMT} \\\\
        
        P^{max}_{j} \\cdot P\\_I_{j,a,m} - P^{min}_{j} \\cdot P\\_I_{j,a,m} \\geq gr_{j,a,m,t} 
        \\quad \\forall j \\in \\mathcal{J}_{termo-f}, \\forall (a,m,t) \\in \\mathcal{AMT}\\\\
        \\end{align*}
    '''
    
    p_max = model.PARAM_PLANTS_PARAMETERS['POTENCIA', plant]
    p_min = model.PARAM_PLANTS_PARAMETERS['MINTEC', plant]

    if plant in model.SET_FIXED_THERMAL_PLANTS:
        status = model.PARAM_INSTALLMENTS_PARAMETERS[plant, year, month]
        return (p_max * status) - (p_min * status) >= model.var_gr[plant, year, month, time]

    else:
        status = model.var_xc[plant, year, month]
        return (p_max * status) - (p_min * status) >= model.var_gr[plant, year, month, time]

def reserva_maxima_rule(model: pyo.ConcreteModel, plant: str,
                                            year: int, month: int, time: int
                                            ) -> pyo.Constraint:
    '''
    This constraint ensures that the assigned reserve (gr) plus the current generation (g)
    does not exceed the maximum capacity of the thermal plant. This represents the 
    physical limit of the unit (Headroom).

    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo model instance representing the optimization problem.
    plant : str
        Index representing a specific thermal plant.
    year : int
        Year within the simulation period.
    month : int
        Month within the simulation period.
    time : int
        Time index within the simulation period.
    
    Returns
    -------
    pyo.Constraint
        A Pyomo constraint that enforces the maximum reserve limit.
    
    Equation
    ---------
    .. note::
        - :math:`P^{max}_{j}` corresponds to PARAM_PLANTS_PARAMETERS['POTENCIA', j].
        - :math:`P\\_I_{j, a, m}` corresponds to PARAM_INSTALLMENTS_PARAMETERS[j, a, m].

    .. math::
        \\begin{align*} 
        P^{max}_{j} \\cdot xc_{j,a,m} - g_{j,a,m,t} \\geq gr_{j,a,m,t} 
        \\quad \\forall j \\in \\mathcal{J}_{termo-c}, \\forall (a,m,t) \\in \\mathcal{AMT} \\\\
        
        P^{max}_{j} \\cdot P\\_I_{j,a,m} - g_{j,a,m,t} \\geq gr_{j,a,m,t} 
        \\quad \\forall j \\in \\mathcal{J}_{termo-f}, \\forall (a,m,t) \\in \\mathcal{AMT}
        \\end{align*}
    '''
    p_max = model.PARAM_PLANTS_PARAMETERS['POTENCIA', plant]

    if plant in model.SET_FIXED_THERMAL_PLANTS:
        status = model.PARAM_INSTALLMENTS_PARAMETERS[plant, year, month]
        return (p_max * status) - model.var_g[plant, year, month, time] >= model.var_gr[plant, year, month, time]

    else:
        status = model.var_xc[plant, year, month]
        return (p_max * status) - model.var_g[plant, year, month, time] >= model.var_gr[plant, year, month, time]

def reserva_bess_energy_availability_rule(model: pyo.ConcreteModel, bess: str,
                                    year: int, month: int, time: int) -> pyo.Constraint:

    '''
    Ensures that the energy available in the BESS is sufficient to provide the assigned reserve.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo model instance representing the optimization problem.
    bess : str
        Index representing a specific BESS.
    year : int
        Year within the simulation period.
    month : int 
        Month within the simulation period.
    time : int  
        Time index within the simulation period.
    
    Returns
    -------
    pyo.Constraint
        A Pyomo constraint that enforces the energy availability for BESS to provide reserve.

    Equations
    ---------   
    .. note::
        - :math:`dt_{res}` corresponds to CONFIG['BESS_RESERVE_TIME']
        - :math:`\\eta` corresponds to PARAM_BESS_PARAMETERS['EFICIENCIA', b].   
        - :math:`E^{max}_{b}` corresponds to PARAM_BESS_PARAMETERS['ALMACENAMIENTO', b].    
        - :math:`P\\_I_{b, a, m}` corresponds to PARAM_INSTALLMENTS_PARAMETERS[b, a, m]. 
        - :math:`soc_{b,a,m,t}` corresponds to var_soc for BESS :math:`b` at time :math:`(a,m,t)`. 

    .. math::
        \\begin{align*}
        \\frac{gr_{b,a,m,t} \\cdot dt_{res}}{\\eta} &\\leq soc_{b,a,m,t} - 0.2 \\cdot E^{max}_{b} \\cdot xc_{b,a,m} \\\\
        &\\quad \\forall b \\in \\mathcal{B}, \\forall (a,m,t) \\in \\mathcal{AMT}
        \\end{align*}
    '''
    
    
    dt_res= int(model.CONFIG['BESS_RESERVE_TIME'])  
    eta = model.PARAM_BESS_PARAMETERS['EFICIENCIA', bess]
    emax = model.PARAM_BESS_PARAMETERS['ALMACENAMIENTO', bess]

    if bess in model.SET_FIXED_BESS:
        status = model.PARAM_INSTALLMENTS_PARAMETERS[bess, year, month]
    else:
        status = model.var_xc[bess, year, month]
    
    soc_min= 0.2 * emax * status

    return (model.var_gr[bess, year, month, time] * dt_res) / eta <= model.var_soc[bess, year, month, time] - soc_min

def bess_reserva_maxima_rule(model: pyo.ConcreteModel,
                            bess: str,
                            year: int, month: int, time: int) -> pyo.Constraint:
    
    '''
    This constraint ensures that the assigned reserve (gr) for a BESS 
    does not exceed the difference between its maximum power and its current discharge, 
    considering whether the BESS is installed or not.
    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo model instance representing the optimization problem.
    bess : str
        Index representing a specific BESS.
    year : int
        Year within the simulation period.
    month : int
        Month within the simulation period.
    time : int
        Time index within the simulation period.
    Returns
    -------
    pyo.Constraint
        A Pyomo constraint that enforces the maximum reserve limit for BESS.
    Equation
    ---------
    .. note::
        - :math:`P^{max}_{b}` corresponds to PARAM_BESS_PARAMETERS['POTENCIA', b].
        - :math:`P\\_I_{b, a, m}` corresponds to PARAM_INSTALLMENTS_PARAMETERS[b, a, m].
    .. math::
        \\begin{align*}
        P^{max}_{b} \\cdot xc_{b,a,m} - pd_{b,a,m,t} \\geq gr_{b,a,m,t}
        \\quad \\forall b \\in \\mathcal{B}, \\forall (a,m,t) \\in \\mathcal{AMT} \\\\
        P^{max}_{b} \\cdot P\\_I_{b,a,m} - pd_{b,a,m,t} \\geq gr_{b,a,m,t}
        \\quad \\forall b \\in \\mathcal{B}, \\forall (a,m,t) \\in \\mathcal{AMT}\\\\
        \\end{align*}
    '''
    p_max = model.PARAM_BESS_PARAMETERS['POTENCIA', bess]

    if bess in model.SET_CANDIDATE_BESS:
        status = model.var_xc[bess, year, month]          

    else:
        status = model.PARAM_INSTALLMENTS_PARAMETERS[bess, year, month]  # 0/1 fijo

    # gr <= Pmax*status - pd
    return model.var_gr[bess, year, month, time] <= p_max * status - model.var_pd[bess, year, month, time]

def total_reserve(model: pyo.ConcreteModel, 
                    year: int, month: int, time: int) -> pyo.Expression:
    
    '''
    This function calculates the total reserve provided by all thermal plants and BESS at a given time step.
    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo model instance representing the optimization problem.
    year : int
        Year within the simulation period.
    month : int 
        Month within the simulation period.
    time : int
        Time index within the simulation period.
    Returns
    -------
    pyo.Expression
        A Pyomo expression representing the total reserve at the specified time step.
    Equation
    ---------
    .. note::
        - :math:`gr_{k,a,m,t}` corresponds to var_gr for thermal plant :math:`k` at time :math:`(a,m,t)`.
        - :math:`gr_{b,a,m,t}` corresponds to var_gr for BESS :math:`b` at time :math:`(a,m,t)`.                
        at time :math:`(a,m,t)`.
    .. math::
        \\begin{align*}
        \\text{Total Reserve}_{a,m,t} = \\sum_{k \\in \\mathcal{J}_{termo}} gr_{k,a,m,t} + \\sum_{b \\in \\mathcal{B}} gr_{b,a,m,t}
        \\quad \\forall (a,m,t) \\in \\mathcal{AMT}
        \\end{align*}
    '''
    
    total_thermal_reserve = sum(
        model.var_gr[thermal_plant, year, month, time]
        for thermal_plant in model.SET_THERMAL_PLANTS
    )

    total_bess_reserve = sum(
        model.var_gr[bess, year, month, time]
        for bess in model.SET_BESS
    )

    return total_thermal_reserve + total_bess_reserve



def reserva_conjunta_N_1_ERNC_rule(model: pyo.ConcreteModel, ernc_plant:str, year: int, month: int, time: int) -> pyo.Constraint:

    '''
    This constraint enforces the "Joint Reserve" (N-1 for Renewables).
    It ensures that the TOTAL reserve provided by ALL thermal plants and BESS is sufficient
    to cover the loss of generation from the specific renewable plant (j) being evaluated.
    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo model instance representing the optimization problem.
    ernc_plant : str
        Index representing a specific renewable plant (ERNC).
    year : int
        Year within the simulation period.
    month : int
        Month within the simulation period.
    time : int 
        Time index within the simulation period.
    Returns
    -------
    pyo.Constraint
        A Pyomo constraint that enforces the joint reserve requirement for the specified renewable plant.
    Equation
    ---------
    .. note::
        - :math:`gr_{k,a,m,t}` corresponds to var_gr for thermal plant
        - :math:`g_{j,a,m,t}` corresponds to var_g for renewable plant :math:`j` at time :math:`(a,m,t)`.
    .. math::
        \\begin{align*}
        \\sum_{k \\in \\mathcal{J}_{termo}} gr_{k,a,m,t} + \\sum_{b \\in \\mathcal{B}} gr_{b,a,m,t} \\geq g_{j,a,m,t}
        \\quad \\forall j \\in \\mathcal{J}_{eolico} \\cup \\mathcal{J}_{solar}\\\\
        \\end{align*}
    '''

    # flag_baterias_sino = True
    
    # if flag_baterias_sino == False:
    #     total_thermal_reserve = sum(model.var_gr[thermal_plant, year, month, time] for thermal_plant in model.SET_THERMAL_PLANTS)

    #     ernc_generation_loss = model.var_g[ernc_plant, year, month, time]

    #     return total_thermal_reserve >= ernc_generation_loss
    
    # else:

    return total_reserve(model, year, month, time) >= model.var_g[ernc_plant, year, month, time]
    

def reserva_demanda_rule(model: pyo.ConcreteModel,
                         year: int, month: int, time: int) -> pyo.Constraint:
    '''
    This constraint ensures that the TOTAL reserve provided by ALL thermal plants and BESS 
    meets a minimum percentage of the total installed system capacity.
    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo model instance representing the optimization problem.
    year : int
        Year within the simulation period.
    month : int
        Month within the simulation period.
    time : int  
        Time index within the simulation period.
    Returns
    -------
    pyo.Constraint
        A Pyomo constraint that enforces the minimum reserve requirement based on total installed capacity.
    Equation
    ---------
    .. note::
        - :math:`P^{max}_{j}` corresponds to PARAM_PLANTS_PARAMETERS['POTENCIA', j].
        - :math:`P\_I_{j, a, m}` corresponds to PARAM_INSTALLMENTS_PARAMETERS[j, a, m].
    .. math::
        \sum_{k \in \mathcal{J}_{termo}} gr_{k,a,m,t} + \sum_{b \in \mathcal{B}} gr_{b,a,m,t} \geq
        0.1 \cdot \text{Total Installed Capacity}_{a,m}
    '''

    #flag_baterias_sino = True

    capacity_fixed_plants = sum(
        model.PARAM_PLANTS_PARAMETERS['POTENCIA', plant] * model.PARAM_INSTALLMENTS_PARAMETERS[plant, year, month]
        for plant in model.SET_FIXED_PLANTS
    )

    capacity_candidate_plants = sum(
        model.PARAM_PLANTS_PARAMETERS['POTENCIA', plant] * model.var_xc[plant, year, month]
        for plant in model.SET_CANDIDATE_PLANTS
    )

    total_system_capacity = (
        capacity_fixed_plants
        + capacity_candidate_plants
    ) 

    # # Caso sin baterías en la reserva (solo térmicas aportan var_gr)
    # if flag_baterias_sino == False:
    #     total_thermal_reserve = sum(
    #         model.var_gr[thermal, year, month, time]
    #         for thermal in model.SET_THERMAL_PLANTS
    #     )
    #     return total_thermal_reserve >= 0.10 * (capacity_fixed_plants + capacity_candidate_plants)
    # else:

    #     # Caso con baterías: reserva total (térmicas + BESS)
    return total_reserve(model, year, month, time) >= 0.10 * total_system_capacity


def reserva_conjunta_global_N_1_rule(model: pyo.ConcreteModel,
                                     unit: str,
                                     year: int, month: int, time: int) -> pyo.Constraint:
    '''
    Joint reserve (global N-1): total reserve from thermal plants and BESS must cover the loss of any
    single generating unit (thermal or ERNC) at each time step.
    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo model instance representing the optimization problem.
    unit : str
        Index representing a specific generating unit (thermal or renewable).
    year : int
        Year within the simulation period.
    month : int
        Month within the simulation period.
    time : int
        Time index within the simulation period.
    Returns
    -------
    pyo.Constraint
        A Pyomo constraint that enforces the global joint reserve requirement.
    Equation
    ---------
    .. note::
        - :math:`gr_{k,a,m,t}` corresponds to var_gr for thermal plant
        - :math:`g_{j,a,m,t}` corresponds to var_g for plant :math:`j` at time :math:`(a,m,t)`.
    .. math::
        \\begin{align*}
        \\sum_{k \\in \\mathcal{J}_{termo}} gr_{k,a,m,t} + \\sum_{b \\in \\mathcal{B}} gr_{b,a,m,t} \\geq g_{j,a,m,t} 
        \\quad \\forall j \\in \\mathcal{J} \\cup \\mathcal{B}
        \\end{align*}
    '''

    # flag_baterias_sino = True

    # if not flag_baterias_sino:
    #     if unit not in model.SET_PLANTS:
    #         return pyo.Constraint.Skip
    #     total_thermal_reserve = sum(
    #         model.var_gr[thermal, year, month, time]
    #         for thermal in model.SET_THERMAL_PLANTS
    #     )
    #     return total_thermal_reserve >= model.var_g[unit, year, month, time]

    if unit in model.SET_PLANTS:
        loss = model.var_g[unit, year, month, time]
    elif unit in model.SET_BESS:
        loss = model.var_pd[unit, year, month, time]
    else:
        return pyo.Constraint.Skip

    return total_reserve(model, year, month, time) >= loss
       


    
# def reserva_conjunta_N_1_ERNC_rule(model: pyo.ConcreteModel, ernc_plant:str, year: int, month: int, time: int) -> pyo.Constraint:
#     '''
#     This constraint enforces the "Joint Reserve" (N-1 for Renewables).
#     It ensures that the TOTAL reserve provided by ALL thermal plants and BESS is sufficient
#     to cover the loss of generation from the specific renewable plant (j) being evaluated.

#     Equation
#     ---------
#     .. math::
#         \sum_{k \in \mathcal{J}_{termo}} gr_{k,a,m,t} + \sum_{b \in \mathcal{B}} gr_{b,a,m,t} \geq g_{j,a,m,t} 
#         \quad \forall j \in \mathcal{J}_{eolico} \cup \mathcal{J}_{solar}
#     '''

    #return total_reserve(model, year, month, time) >= model.var_g[ernc_plant, year, month, time]
    
# def reserva_demanda_rule(model: pyo.ConcreteModel, year: int, month: int, time: int) -> pyo.Constraint:

#     '''
#     This constraint ensures that the TOTAL reserve provided by ALL thermal plants and BESS
#     meets a minimum percentage of the total installed system capacity.
#     Equation 
#     ---------
#     .. math::
#         \sum_{k \in \mathcal{J}_{termo}} gr_{k,a,m,t} + \sum_{b \in \mathcal{B}} gr_{b,a,m,t} \geq 
#         0.1 \cdot \text{Total Installed Capacity}_{a,m} 
#     '''

#     capacity_fixed = sum(model.PARAM_PLANTS_PARAMETERS['POTENCIA', plant] * model.PARAM_INSTALLMENTS_PARAMETERS[plant, year, month]
#                         for plant in model.SET_FIXED_PLANTS)
    
#     capacity_candidate = sum(model.PARAM_PLANTS_PARAMETERS['POTENCIA', plant] * model.var_xc[plant, year, month]
#                             for plant in model.SET_CANDIDATE_PLANTS)   
    
#     total_systmem_capacity = capacity_fixed + capacity_candidate

#     return total_reserve(model, year, month, time) >= total_systmem_capacity * 0.1
    
    
# def reserva_conjunta_global_N_1_rule(model: pyo.ConcreteModel, plant: str,
#                                     year: int, month: int, time: int) -> pyo.Constraint:
#     """
#     Joint reserve (global N-1): total reserve from thermal plants and BESS must cover the loss of any
#     single generating unit (thermal or ERNC) at each time step.

#     Equation:
#         sum_{k in SET_THERMAL_PLANTS} gr[k,a,m,t] + sum_{b in SET_BESS} gr[b,a,m,t] >= g[plant,a,m,t]   for all plant in SET_PLANTS
#     """

#     return total_reserve(model, year, month, time) >= model.var_g[plant, year, month, time] 










   












            