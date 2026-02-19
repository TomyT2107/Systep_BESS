#%% Modelo de expansión y operación horaria

#Actualización Systep 2024 - I+D

#Archivo con restricciones lineales
#Este archivo contiene las restricciones lineales para el problema de optimización

#%%Librerias
import pyomo.environ as pyo
from utils.utils import *


def set_general_constraints(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Set of general constraint, either for expansion or operation mode.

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
    This function initializes linear constraints for various aspects of the
    model, such as demand satisfaction, sufficiency, capacity constraints,
    volume constraints, regulation constraints, etc.

    Returns
    -------
    model : pyo.ConcreteModel
        The Pyomo ConcreteModel instance with linear constraints set.
    '''

    if model.CONFIG['FLAG_UNINODAL'] == True:
        model.const_uninodal_power_balance = pyo.Constraint(
                        model.SET_YEARS_MONTHS_TIME,
                        rule=uninodal_power_balance)
        
    else:
        model.const_multinodal_power_balance = pyo.Constraint(
                        model.SET_YEARS_MONTHS_TIME,
                        model.SET_BUSES,
                        rule=multinodal_power_balance)
        
        model.const_destination_lines_max_power_limits = pyo.Constraint(
                        model.SET_LINES,
                        model.SET_TRANSMISSION_LOSSES_SECTIONS,
                        model.SET_YEARS_MONTHS_TIME,
                        rule=destination_lines_max_power_limits)
        
        model.const_origin_lines_max_power_limits = pyo.Constraint(
                        model.SET_LINES,
                        model.SET_TRANSMISSION_LOSSES_SECTIONS,
                        model.SET_YEARS_MONTHS_TIME,
                        rule=origin_lines_max_power_limits)

    if model.CONFIG["FLAG_MINTEC"] == False:

        model.const_expansion_plants_max_power_output = pyo.Constraint(
                                model.SET_PLANTS,
                                model.SET_YEARS_MONTHS_TIME,
                                rule=expansion_plants_max_power_output)
        
    model.const_failure_plants_max_power_output = pyo.Constraint(
                            model.SET_FAILURE_PLANTS,
                            model.SET_BUSES,
                            model.SET_YEARS_MONTHS_TIME,
                            rule=failure_plants_max_power_output)

    model.const_fuel_limited_plants_max_power_output = pyo.Constraint(
                            model.SET_PLANTS_WITH_FUEL_LIMITS,
                            model.SET_YEARS_MONTHS_TIME,
                            rule=fuel_limited_plants_max_power_output)
        
    model.const_bess_intramonth_state_of_charge_balance = pyo.Constraint(
                            model.SET_BESS,
                            model.SET_YEARS_MONTHS_TIME,
                            rule=bess_intramonth_state_of_charge_balance)

    model.const_bess_max_state_of_charge = pyo.Constraint(
                            model.SET_BESS,
                            model.SET_YEARS_MONTHS_TIME,
                            rule=bess_max_state_of_charge)
    
    model.const_bess_min_state_of_charge = pyo.Constraint(
                            model.SET_BESS,
                            model.SET_YEARS_MONTHS_TIME,
                            rule=bess_min_state_of_charge)

    model.const_bess_max_discharge = pyo.Constraint(
                            model.SET_BESS,
                            model.SET_YEARS_MONTHS_TIME,
                            rule=bess_max_discharge)
                            
    model.const_bess_max_charge = pyo.Constraint(
                            model.SET_BESS,
                            model.SET_YEARS_MONTHS_TIME,
                            rule=bess_max_charge)
    
    model.const_renewable_quotas = pyo.Constraint(
                        model.SET_YEARS,
                        rule=renewable_quotas)

    return model


# Rule for uninodal satisfied demand
def uninodal_power_balance(model: pyo.ConcreteModel,
                           year: int, month: int, time: int) -> pyo.Constraint:
    '''
    This rule enforces the uninodal power balance between demand and the sum of different
    energy sources, including generation from existing and expanded plants, BESS charge 
    and discharge, and unsupplied energy.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo model instance representing the optimization problem.
    year : int
        Year within the simulation period.
    month : int
        Month within the simulation period.
    time : int
        Time index within the simulation period (block, hour or representative hour).
    
    Returns
    -------
    pyo.Constraint
        A Pyomo constraint that ensures the uninodal power balance of the system.

    Equation
    ---------
    .. math::
        \\sum_{j\\in \\mathcal{J}} g_{j,a,m,t} +
        \\sum_{f\\in \\mathcal{F}}\\sum_{n\\in \\mathcal{N}} bo_{f,n,a,m,t} =
        \\sum_{n \\in \\mathcal{N}} D_{n,a,m,t} \\quad \\quad \\forall \\ (a,m,t) \\in \\mathcal{AMT}\\\\

    '''


    sum_generation = sum(model.var_g[plant, year, month, time]
                         for plant in model.SET_PLANTS)

    sum_unsupplied_energy = sum(model.var_bo[failure, bus, year, month, time]
                                for failure in model.SET_FAILURE_PLANTS
                                for bus in model.SET_BUSES)

    sum_bess_charge = sum(model.var_pc[bess, year, month, time]
                            for bess in model.SET_BESS)

    sum_bess_discharge = sum(model.var_pd[bess, year, month, time]
                             for bess in model.SET_BESS)

    sum_demand = sum(model.PARAM_DEMAND[bus, year, month, time]
                     for bus in model.SET_BUSES)

    return sum_demand == sum_generation + sum_bess_discharge - sum_bess_charge + sum_unsupplied_energy

# Rule for multinodal satisfied demand 
def multinodal_power_balance(model: pyo.ConcreteModel,
                             year: int, month: int, time: int, bus: int) -> pyo.Constraint:
    '''
    This rule enforces the multinodal power balance between demand and the sum of different
    energy sources, including generation from existing and expanded plants, BESS charge and
    discharge, and unsupplied energy.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo model instance representing the optimization problem.
    year : int
        Year within the simulation period.
    month : int
        Month within the simulation period.
    time : int
        Time index within the simulation period (block, hour or representative hour).
    bus : int
        Index representing a specific bus in the system.

    Returns
    -------
    pyo.Constraint
        A Pyomo constraint that ensures the multinodal power balance of the system.

    Equation
    ---------
    .. math::
        \\sum_{j\\in \\mathcal{J}(n)} g_{j,a,m,t} + 
        \\sum_{f\\in \\mathcal{F}} bo_{f,n,a,m,t} +
        \\sum_{l\\in \\mathcal{L^O}(n)}\\sum_{s\\in\\mathcal{S}} (FL_{l, s, a, m, t}^D(1-PERD_{l, s}^D) - FL_{l, s, a, m, t}^O) + 
        \\sum_{l\\in \\mathcal{L^D}(n)}\\sum_{s\\in\\mathcal{S}} (FL_{l, s, a, m, t}^O(1-PERD_{l, s}^O) - FL_{l, s, a, m, t}^D) 
        =
        D_{n,a,m,t}
        \\quad \\quad \\forall \\ (a,m,t) \\in \\mathcal{AMT},  \\forall n \\in \\mathcal{N} \\\\
    '''


    sum_generation = sum(model.var_g[plant, year, month, time]
                         for plant in model.SET_PLANTS_PER_BUS[bus])

    sum_unsupplied_energy = sum(model.var_bo[failure, bus, year, month, time]
                                for failure in model.SET_FAILURE_PLANTS)

    destiny_line_flows = sum(model.var_fl_D[line, section, year, month, time] * (1 - model.PARAM_DESTINATION_LINES_LOSSES[line, section]) - 
                             model.var_fl_O[line, section, year, month, time]
                             for section in model.SET_TRANSMISSION_LOSSES_SECTIONS 
                             for line in model.SET_ORIGIN_LINES_PER_BUS[bus])

    origin_line_flows = sum(model.var_fl_O[line, section, year, month, time] * (1 - model.PARAM_ORIGIN_LINES_LOSSES[line, section]) - 
                            model.var_fl_D[line, section, year, month, time]
                            for section in model.SET_TRANSMISSION_LOSSES_SECTIONS 
                            for line in model.SET_DESTINATION_LINES_PER_BUS[bus])

    sum_bess_charge = sum(model.var_pc[bess, year, month, time]
                          for bess in model.SET_BESS_PER_BUS[bus])

    sum_bess_discharge = sum(model.var_pd[bess, year, month, time]
                          for bess in model.SET_BESS_PER_BUS[bus])

    demand = model.PARAM_DEMAND[bus, year, month, time]

    return demand == sum_generation + sum_unsupplied_energy + destiny_line_flows + origin_line_flows + sum_bess_discharge - sum_bess_charge

# Rule for Max Power Outputs of Plants
def expansion_plants_max_power_output(model: pyo.ConcreteModel,
                                      plant: str, year: int, month: int, time: int) -> pyo.Constraint:
    '''
    This constraint ensures the maximum power output in expansion mode of plants 
    based on their dispatch factors for thermal plants or their renewable factors 
    for renewable plants.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo model instance representing the optimization problem.
    plant : str
        Index representing a specific plant.
    year : int
        Year within the simulation period.
    month : int
        Month within the simulation period.
    time : int
        Time index within the simulation period (block or representative hour).
    
    Returns
    -------
    pyo.Constraint
        A Pyomo constraint that ensures the maximum power output of the plant.
    
    Equation
    ---------
    .. note::
        - :math:`\\text{D_F}_{j}` corresponds to PARAM_PLANTS_PARAMETERS['FACTOR_DESPACHO', j] for plant :math:`j`.
        - :math:`\\text{P_I}_{j, a, m}` corresponds to PARAM_INSTALLMENTS_PARAMETERS[j, a, m] for plant :math:`j` in year :math:`a` and month :math:`m`.
        - :math:`\\text{R_F}_{j, m, t}` corresponds to PARAM_RENEWABLE_FACTOR[m, t, j] for plant :math:`j` in month :math:`m` and time :math:`t`.
    .. math::
        \\begin{align*}
        g_{j,a,m,t} \\leq xc_{j,a,m} \\cdot P^{max}_j \\cdot  \\text{R_F}_{j, m, t} \\quad \\quad
                \\forall \\ j \\in \\mathcal{J}_{ERNC-c},\\ \\forall \\ (a,m,t) \\in \\mathcal{AMT}\\\\
        g_{j,a,m,t} \\leq \\text{P_I}_{j, a, m} \\cdot P^{max}_j \\cdot  \\text{R_F}_{j, m, t} \\quad \\quad
                \\forall \\ j \\in \\mathcal{J}_{ERNC-f},\\ \\forall \\ (a,m,t) \\in \\mathcal{AMT}\\\\
        g_{j,a,m,t} \\leq xc_{j,a,m}  \\cdot P^{max}_j \\cdot \\text{D_F}_{j} \\quad \\quad
                \\forall \\ j \\in \\mathcal{J}_{term-c}  ,\\ \\forall \\ (a,m,t) \\in \\mathcal{AMT}\\\\
        g_{j,a,m,t} \\leq \\text{P_I}_{j, a, m} \\cdot P^{max}_j \\cdot \\text{D_F}_{j} \\quad \\quad
                \\forall \\ j \\in \\mathcal{J}_{term-f},\\ \\forall \\ (a,m,t) \\in \\mathcal{AMT}\\\\
        \\end{align*}
    '''

    p_max_plant = model.PARAM_PLANTS_PARAMETERS['POTENCIA', plant]

    if plant not in model.SET_ERNC_PLANTS:
        dispatch_factor = model.PARAM_PLANTS_PARAMETERS['FACTOR_DESPACHO', plant]
        if plant in model.SET_FIXED_THERMAL_PLANTS:
            maximum_power_output = p_max_plant * dispatch_factor * model.PARAM_INSTALLMENTS_PARAMETERS[plant, year, month]
        else:
            maximum_power_output = p_max_plant * dispatch_factor * model.var_xc[plant, year, month]

    else:
        renewable_factor = model.PARAM_RENEWABLE_FACTOR[month, time, plant]
        if plant in model.SET_FIXED_ERNC_PLANTS:
            maximum_power_output = p_max_plant * renewable_factor * model.PARAM_INSTALLMENTS_PARAMETERS[plant, year, month]
        else:
            maximum_power_output = p_max_plant * renewable_factor * model.var_xc[plant, year, month]

    return model.var_g[plant, year, month, time] <= maximum_power_output

# Rule for Max Power Outputs of Fuel Limited Thermal Plants
def fuel_limited_plants_max_power_output(model: pyo.ConcreteModel, plant: int, year: int, month: int, time: int)-> pyo.Constraint:
    '''
    This constraint ensures the maximum power output of fuel-limited thermal plants
    based on their fuel limits.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo model instance representing the optimization problem.
    plant : int
        Index representing a specific thermal plant.
    year : int
        Year within the simulation period.
    month : int
        Month within the simulation period.
    time: int 
        time within the simulation period (block, hour or representative hour).

    Returns
    -------
    pyo.Constraint
        A Pyomo constraint that ensures the maximum power output of the plant based on fuel limits.

    Equation
    ---------
    .. note::
        - :math:`\\text{P}^{max-fuel}_{j, a, m}` corresponds to PARAM_MAX_POWER_WITH_FUEL_LIMITS[j, a, m] for plant :math:`j`, year :math:`a` and month :math:`m`.

    .. math::
        g_{j,a,m,t} \\leq \\text{P}^{max-fuel}_{j, a, m} \\quad \\quad
                \\forall \\ j \\in \\mathcal{J}_{fuel},\\ \\forall \\ (a,m,t) \\in \\mathcal{AMT}\\\\

    '''


    if model.PARAM_MAX_POWER_WITH_FUEL_LIMITS[plant, year, month] != False:
        return model.var_g[plant, year, month, time] <= model.PARAM_MAX_POWER_WITH_FUEL_LIMITS[plant, year, month]
    else:
        return pyo.Constraint.Skip

# Rule for Intramonth State of Charge of BESS
def bess_intramonth_state_of_charge_balance(model: pyo.ConcreteModel,
                                            bess: str, year: int, month: int, time: int) -> pyo.Constraint:
    '''
    This constraint enforces the intramonthly battery balance for the battery
    energy storage system (BESS). It ensures that the state of charge (SOC) of
    the battery at the current hour is equal to the SOC at the previous hour,
    adjusted by the energy discharged and charged during the current hour.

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
        Time index within the simulation period (representative hour).
    
    Returns
    -------
    pyo.Constraint
        A Pyomo constraint that ensures the intramonthly battery balance of the BESS.
    
    Equation
    ---------
    .. note::
        - :math:`t_0` means the first hour of the representative day.
        - :math:`t_f` means the final hour of the representative day.
        - :math:`\\eta_{b}` corresponds to PARAM_BESS_PARAMETERS['EFICIENCIA', bess] for BESS :math:`b`.

    .. math::
        \\begin{align*}
        SOC_{b,a,m,t} &= SOC_{b,a,m,t-1} + pc_{b,a,m,t} \\cdot \\eta_{b} - \\frac{pd_{b,a,m,t}}{\\eta_{b}}
                      & \\forall~ b \\in \\mathcal{B},~ \\forall (a,m,t) \\in \\mathcal{AMT} ~|~ t \\neq t_0\\\\
        SOC_{b,a,m,t_0} &= SOC_{b,a,m,t_f} + pc_{b,a,m,t_0} \\cdot \\eta_{b} - \\frac{pd_{b,a,m,t_0}}{\\eta_{b}}
                        &\\forall~ b \\in \\mathcal{B},~ \\forall (a,m,t) \\in \\mathcal{AMT} ~|~ t = t_0\\\\
        \\end{align*}
    '''
    first_hour = min(h for m, h in model.SET_MONTHS_TIME if m == month)
    if time != first_hour:
        return model.var_soc[bess, year, month, time] == model.var_soc[bess, year, month, time - 1] - \
                                                     model.var_pd[bess, year, month, time] / model.PARAM_BESS_PARAMETERS['EFICIENCIA', bess] + \
                                                     model.var_pc[bess, year, month, time] * model.PARAM_BESS_PARAMETERS['EFICIENCIA', bess]

    else:
        last_hour = max(t for m, t in model.SET_MONTHS_TIME if m == month)
        return model.var_soc[bess, year, month, first_hour] == model.var_soc[bess, year, month, last_hour] - \
                                              model.var_pd[bess, year, month, first_hour] / model.PARAM_BESS_PARAMETERS['EFICIENCIA', bess] + \
                                              model.var_pc[bess, year, month, first_hour] * model.PARAM_BESS_PARAMETERS['EFICIENCIA', bess]

# Rule for Maximum Limits of BESS State of Charge
def bess_max_state_of_charge(model: pyo.ConcreteModel, bess: str, year: int, month: int, time: int) -> pyo.Constraint:
    '''
    This constraint enforces the maximum state of charge (SOC) of the battery
    energy storage system (BESS). It ensures that the SOC of the battery does
    not exceed the maximum storage capacity of the BESS.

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
        Time index within the simulation period (representative hour).

    Returns
    -------
    pyo.Constraint
        A Pyomo constraint that ensures the maximum state of charge of the BESS.
    
    Equation
    ---------
    .. note::
        - :math:`\\text{SOC}^{Max}_{b}` corresponds to PARAM_BESS_PARAMETERS['ALMACENAMIENTO', bess] for BESS :math:`b`.
        - :math:`\\text{P_I}_{b,a,m}` corresponds to PARAM_INSTALLMENTS_PARAMETERS[bess, year, month] for BESS :math:`b`, year :math:`a` and month :math:`m`.

    .. math::
        \\begin{align*}
        soc_{b,a,m,t} &\\leq \\text{SOC}^{Max}_{b} \\cdot \\text{P_I}_{b,a,m}
                        &\\forall \\ b \\in \\mathcal{B}_{fixed}~\\forall \\ (a,m,t) \\in \\mathcal{AMT} \\\\
        soc_{b,a,m,t} &\\leq \\text{SOC}^{Max}_{b} \\cdot xc_{b,a,m}
                        &\\forall \\ b \\in \\mathcal{B}_{candidate},~\\forall \\ (a,m,t) \\in \\mathcal{AMT} \\\\
        \\end{align*}
    '''


    if bess in model.SET_CANDIDATE_BESS:
        return model.var_soc[bess, year, month, time] <= model.PARAM_BESS_PARAMETERS['ALMACENAMIENTO', bess] * model.var_xc[bess, year, month]

    else:
        return model.var_soc[bess, year, month, time] <= model.PARAM_BESS_PARAMETERS['ALMACENAMIENTO', bess] * model.PARAM_INSTALLMENTS_PARAMETERS[bess, year, month]

# Rule for Minimum Limits of BESS State of Charge
def bess_min_state_of_charge(model: pyo.ConcreteModel, bess: str, year: int, month: int, time: int) -> pyo.Constraint:
    '''
    This constraint enforces the minimum state of charge (SOC) of the battery
    energy storage system (BESS). It ensures that the SOC of the battery does
    not fall below the minimum storage capacity of the BESS.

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
        Time index within the simulation period (representative hour).
    
    Returns
    -------
    pyo.Constraint
        A Pyomo constraint that ensures the minimum state of charge of the BESS.

    Equation
    ---------
    .. note::
        - :math:`\\text{SOC}^{Max}_{b}` corresponds to PARAM_BESS_PARAMETERS['ALMACENAMIENTO', bess] for BESS :math:`b`.
        - :math:`\\text{P_I}_{b,a,m}` corresponds to PARAM_INSTALLMENTS_PARAMETERS[bess, year, month] for BESS :math:`b`, year :math:`a` and month :math:`m`.

    .. math::
        \\begin{align*}
        soc_{b,a,m,t} &\\geq 0.2 \\cdot \\text{SOC}^{Max}_{b} \\cdot \\text{P_I}_{b,a,m}
                        &\\forall \\ b \\in \\mathcal{B}_{fixed},~\\forall \\ (a,m,t) \\in \\mathcal{AMT} \\\\
        soc_{b,a,m,t} &\\geq 0.2 \\cdot \\text{SOC}^{Max}_{b} \\cdot xc_{b,a,m}
                        &\\forall \\ b \\in \\mathcal{B}_{candidate},~\\forall \\ (a,m,t) \\in \\mathcal{AMT} \\\\
        \\end{align*}
        
    '''

    if bess in model.SET_CANDIDATE_BESS:
        return model.var_soc[bess, year, month, time] >= 0.2 * model.PARAM_BESS_PARAMETERS['ALMACENAMIENTO', bess] * model.var_xc[bess, year, month]

    else:
        return model.var_soc[bess, year, month, time] >= 0.2 * model.PARAM_BESS_PARAMETERS['ALMACENAMIENTO', bess] * model.PARAM_INSTALLMENTS_PARAMETERS[bess, year, month]

# Rule for Maximum Discharge Limits of BESS
def bess_max_discharge(model: pyo.ConcreteModel, bess: str, year: int, month: int, time: int) -> pyo.Constraint:
    '''
    This constraint enforces the maximum discharge limits of the battery
    energy storage system (BESS). It ensures that the power discharged by
    the BESS does not exceed the maximum discharge capacity of the BESS.
        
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
        Time index within the simulation period (representative hour).

    Returns
    -------
    pyo.Constraint
        A Pyomo constraint that ensures the maximum discharge limits of the BESS.

    Equation
    ---------
    .. note::
        - :math:`\\text{P}^{max}_{b}` corresponds to PARAM_BESS_PARAMETERS['POTENCIA', bess] for BESS :math:`b`.
        - :math:`\\text{P_I}_{b,a,m}` corresponds to PARAM_INSTALLMENTS_PARAMETERS[bess, year, month] for BESS :math:`b`, year :math:`a` and month :math:`m`.
    
    .. math::
        \\begin{align*}
        pd_{b,a,m,t} &\\leq \\text{P}^{max}_{b} \\cdot \\text{P_I}_{b,a,m} 
                        &\\forall \\ b \\in \\mathcal{B}_{candidate},~\\forall \\ (a,m,t) \\in \\mathcal{AMT} \\\\
        pd_{b,a,m,t} &\\leq \\text{P}^{max}_{b} \\cdot xc_{b,a,m}
                        &\\forall \\ b \\in \\mathcal{B}_{fixed},~\\forall \\ (a,m,t) \\in \\mathcal{AMT} \\\\
        \\end{align*}

    '''


    if bess in model.SET_CANDIDATE_BESS:
        return model.var_pd[bess, year, month, time] <= model.PARAM_BESS_PARAMETERS['POTENCIA', bess] * model.var_xc[bess, year, month] 

    else:
        return model.var_pd[bess, year, month, time] <= model.PARAM_BESS_PARAMETERS['POTENCIA', bess] * model.PARAM_INSTALLMENTS_PARAMETERS[bess, year, month]

# Rule for Maximum Discharge Limits of BESS
def bess_max_charge(model: pyo.ConcreteModel, bess: str, year: int, month: int, time: int) -> pyo.Constraint:
    '''
    This constraint enforces the maximum charge limits of the battery
    energy storage system (BESS). It ensures that the power charged by
    the BESS does not exceed the maximum charge capacity of the BESS.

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
        Time index within the simulation period (representative hour).

    Returns
    -------
    pyo.Constraint
        A Pyomo constraint that ensures the maximum charge limits of the BESS.

    Equation
    ---------
    .. note::
        - :math:`\\text{P}^{min}_{b}` corresponds to PARAM_BESS_PARAMETERS['POTENCIA', bess] for BESS :math:`b`.
        - :math:`\\text{P_I}_{b,a,m}` corresponds to PARAM_INSTALLMENTS_PARAMETERS[bess, year, month] for BESS :math:`b`, year :math:`a` and month :math:`m`.
    
    .. math::
        \\begin{align*}
        pc_{b,a,m,t} &\\leq \\text{P}^{min}_{b} \\cdot \\text{P_I}_{b,a,m}
                        &\\forall \\ b \\in \\mathcal{B}_{candidate},~\\forall \\ (a,m,t) \\in \\mathcal{AMT} \\\\
        pc_{b,a,m,t} &\\leq \\text{P}^{min}_{b} \\cdot xc_{b,a,m}
                        &\\forall \\ b \\in \\mathcal{B}_{fixed},~\\forall \\ (a,m,t) \\in \\mathcal{AMT} \\\\
        \\end{align*}
    '''

    if bess in model.SET_CANDIDATE_BESS:
        return model.var_pc[bess, year, month, time] <= model.PARAM_BESS_PARAMETERS['POTENCIA', bess] * model.var_xc[bess, year, month]

    else:
        return model.var_pc[bess, year, month, time] <= model.PARAM_BESS_PARAMETERS['POTENCIA', bess] * model.PARAM_INSTALLMENTS_PARAMETERS[bess, year, month]

# Rule for Max Power Outputs of Fault Plants
def failure_plants_max_power_output(model: pyo.ConcreteModel, fault_plant: str, bus: str, year: int, month: int, time: int) -> pyo.Constraint:
    '''
    This constraint enforces the maximum power output of fault plants.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo model instance representing the optimization problem.
    fault_plant : str
        Index representing a specific fault plant.
    bus : str
        Index representing a specific bus.
    year : int
        Year within the simulation period.
    month : int
        Month within the simulation period.
    time : int
        Time index within the simulation period (block, hour or representative hour).

    Returns
    -------
    pyo.Constraint 
        A Pyomo constraint that ensures the maximum power output of the fault plant.
    
    Equation
    ---------
    .. note::
        - :math:`\\text{P}^{max}_{f, n}` corresponds to PARAM_FAILURE_POWER_LIMIT[fault_plant, bus, year, month, time]
                for fault plant :math:`f`, bus :math:`n`, year :math:`a`, month :math:`m` and time :math:`t`.
        
    .. math::
        bo_{f,n,a,m,t} \\leq \\text{P}^{max}_{f, n} \\quad \\quad
                \\forall \\ f \\in \\mathcal{F},\\ \\forall \\ n \\in \\mathcal{N},\\ \\forall \\ (a,m,t) \\in \\mathcal{AMT}\\\\
    
    '''

    maximum_power_output = model.PARAM_FAILURE_POWER_LIMIT[fault_plant, bus, year, month, time]
    
    return model.var_bo[fault_plant, bus, year, month, time] <= maximum_power_output

# Rule for Max Flow for Destination Lines
def destination_lines_max_power_limits(model: pyo.ConcreteModel, line: str, section: int, year: int, month: int, time: int) -> pyo.Constraint:
    """
    This constraint enforces the maximum power flow capacity of the destination lines.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo model instance representing the optimization problem.
    line : str
        Index representing a specific line.
    section : int
        Index representing a specific section of the line.
    year : int
        Year within the simulation period.
    month : int
        Month within the simulation period.
    time : int
        Time index within the simulation period (block, hour or representative hour).
    
    Returns
    -------
    pyo.Constraint
        A Pyomo constraint that ensures the maximum power flow capacity of the destination lines.
    
    Equation
    ---------
    .. note::
        - :math:`\\text{PERD}_{l, s}^D` corresponds to PARAM_DESTINATION_LINES_LOSSES[line, section] for line :math:`l` and section :math:`s`.
        - :math:`\\text{P_I}_{l, a, m}` corresponds to PARAM_INSTALLMENTS_PARAMETERS[line, year, month] for line :math:`l`, year :math:`a` and month :math:`m`.
        - :math:`\\text{P}^{max}_{l, s}` corresponds to PARAM_DESTINATION_LINES_SECTIONS_CAPACITIES[line, section] for line :math:`l` and section :math:`s`.
        - :math:`M` is a large number.
    
    .. math::
        \\begin{align*}
        fl^{D}_{l, s, a, m, t} &\\leq \\text{P}^{max}_{l, s} \\cdot \\text{P_I}_{l, a, m} &
                \\forall \\ l \\in \\mathcal{L}^{Max} \\cup \\mathcal{L}_{fixed} ,\\ \\forall \\ s \\in \\mathcal{S},\\ \\forall \\ (a,m,t) \\in \\mathcal{AMT}\\\\
        fl^{D}_{l, s, a, m, t} &\\leq \\text{P}^{max}_{l, s}  \\cdot \\text{xl}_{l, a, m} &
                \\forall \\ l \\in \\mathcal{L}^{Max} \\cup \\mathcal{L}_{candidate},\\ \\forall \\ s \\in \\mathcal{S},\\ \\forall \\ (a,m,t) \\in \\mathcal{AMT}\\\\
        fl^{D}_{l, s, a, m, t} &\\leq M \\cdot \\text{P_I}_{l, a, m} &
                \\forall \\ l \\in \\mathcal{L}^{Inf} \\cup \\mathcal{L}_{fixed} ,\\ \\forall \\ s \\in \\mathcal{S},\\ \\forall \\ (a,m,t) \\in \\mathcal{AMT}\\\\
        fl^{D}_{l, s, a, m, t} &\\leq M \\cdot \\text{xl}_{l, a, m} &
                \\forall \\ l \\in \\mathcal{L}^{Inf} \\cup \\mathcal{L}_{candidate},\\ \\forall \\ s \\in \\mathcal{S},\\ \\forall \\ (a,m,t) \\in \\mathcal{AMT}\\\\
        \\end{align*}

    """

    if line in model.SET_LINES_WITH_POWER_LIMITS:
        if line in model.SET_CANDIDATE_LINES:
            return model.var_fl_D[line, section, year, month, time] <= model.PARAM_DESTINATION_LINES_SECTIONS_CAPACITIES[line, section] * model.var_xl[line, year, month]
        else:
            return model.var_fl_D[line, section, year, month, time] <= model.PARAM_DESTINATION_LINES_SECTIONS_CAPACITIES[line, section] * model.PARAM_INSTALLMENTS_PARAMETERS[line, year, month]
    else:
        if line in model.SET_CANDIDATE_LINES:
            return model.var_fl_D[line, section, year, month, time] <= (10 ** 6) * model.var_xl[line, year, month]
        else:
            return model.var_fl_D[line, section, year, month, time] <= (10 ** 6) * model.PARAM_INSTALLMENTS_PARAMETERS[line, year, month]

# Rule for Max Flow for Origin Lines
def origin_lines_max_power_limits(model: pyo.ConcreteModel, line: str, section: int, year: int, month: int, time: int) -> pyo.Constraint:
    '''
    This constraint enforces the maximum power flow capacity of the origin lines.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo model instance representing the optimization problem.
    line : str
        Index representing a specific line.
    section : int
        Index representing a specific section of the line.
    year : int
        Year within the simulation period.
    month : int
        Month within the simulation period.
    time : int
        Time index within the simulation period (block, hour or representative hour).
    
    Returns
    -------
    pyo.Constraint
        A Pyomo constraint that ensures the maximum power flow capacity of the origin lines.
    
    Equation
    ---------
    .. note::
        - :math:`\\text{PERD}_{l, s}^O` corresponds to PARAM_ORIGIN_LINES_LOSSES[line, section] for line :math:`l` and section :math:`s`.
        - :math:`\\text{P_I}_{l, a, m}` corresponds to PARAM_INSTALLMENTS_PARAMETERS[line, year, month] for line :math:`l`, year :math:`a` and month :math:`m`.
        - :math:`\\text{P}^{max}_{l, s}` corresponds to PARAM_ORIGIN_LINES_SECTIONS_CAPACITIES[line, section] for line :math:`l` and section :math:`s`.
        - :math:`M` is a large number.
    
    .. math::
        \\begin{align*}
        fl^{O}_{l, s, a, m, t} &\\leq \\text{P}^{max}_{l, s} \\cdot \\text{P_I}_{l, a, m} &
                \\forall \\ l \\in \\mathcal{L}^{Max} \\cup \\mathcal{L}_{fixed} ,\\ \\forall \\ s \\in \\mathcal{S},\\ \\forall \\ (a,m,t) \\in \\mathcal{AMT}\\\\
        fl^{O}_{l, s, a, m, t} &\\leq \\text{P}^{max}_{l, s}  \\cdot \\text{xl}_{l, a, m} &
                \\forall \\ l \\in \\mathcal{L}^{Max} \\cup \\mathcal{L}_{candidate},\\ \\forall \\ s \\in \\mathcal{S},\\ \\forall \\ (a,m,t) \\in \\mathcal{AMT}\\\\
        fl^{O}_{l, s, a, m, t} &\\leq M \\cdot \\text{P_I}_{l, a, m} &
                \\forall \\ l \\in \\mathcal{L}^{Inf} \\cup \\mathcal{L}_{fixed} ,\\ \\forall \\ s \\in \\mathcal{S},\\ \\forall \\ (a,m,t) \\in \\mathcal{AMT}\\\\
        fl^{O}_{l, s, a, m, t} &\\leq M \\cdot \\text{xl}_{l, a, m} &
                \\forall \\ l \\in \\mathcal{L}^{Inf} \\cup \\mathcal{L}_{candidate},\\ \\forall \\ s \\in \\mathcal{S},\\ \\forall \\ (a,m,t) \\in \\mathcal{AMT}\\\\
        \\end{align*}

    '''

    if line in model.SET_LINES_WITH_POWER_LIMITS:
        if line in model.SET_CANDIDATE_LINES:
            return model.var_fl_O[line, section, year, month, time] <= model.PARAM_ORIGIN_LINES_SECTIONS_CAPACITIES[line, section] * model.var_xl[line, year, month]
        else:
            return model.var_fl_O[line, section, year, month, time] <= model.PARAM_ORIGIN_LINES_SECTIONS_CAPACITIES[line, section] * model.PARAM_INSTALLMENTS_PARAMETERS[line, year, month]
    else:
        if line in model.SET_CANDIDATE_LINES:
            return model.var_fl_O[line, section, year, month, time] <= (10 ** 6) * model.var_xl[line, year, month]
        else:
            return model.var_fl_O[line, section, year, month, time] <= (10 ** 6) * model.PARAM_INSTALLMENTS_PARAMETERS[line, year, month]

# Rule for Renewable Quotas
def renewable_quotas(model: pyo.ConcreteModel, year: int) -> pyo.Constraint:
    '''
    This constraint enforces the renewable quotas for a specific year.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo model instance representing the optimization problem.
    year : int
        Year within the simulation period.  

    Returns
    -------
    pyo.Constraint
        A Pyomo constraint that ensures the renewable quotas for a specific year.

    Equation
    ---------
    .. note::
        - :math:`\\text{D}_{n,a,m,t}` corresponds to PARAM_DEMAND[bus, year, month, time] for bus :math:`n`,
                    year :math:`a`, month :math:`m` and time :math:`t`.
        - :math:`\\text{RQ}_{a}` corresponds to PARAM_RENEWABLE_QUOTA[year] for year :math:`a`.

    .. math::
        \\sum_{j\\in \\mathcal{J}_{ERNC}} \\sum_{(m,t)\\in \\mathcal{MT}} g_{j,a,m,t} \\geq \\text{RQ}_{a} \\cdot 
            \\sum_{n\\in \\mathcal{N}} \\sum_{(m,t)\\in \\mathcal{MT}} D_{n,a,m,t}
                \\quad \\quad \\forall \\ a \\in \\mathcal{A}\\\\  
    '''

    if model.PARAM_RENEWABLE_QUOTA[year] != False:
        renewable_generation = sum(model.var_g[plant, year, month, time]
                                    for plant in model.SET_ERNC_PLANTS
                                    for month, time in model.SET_MONTHS_TIME)

        renewable_quota = model.PARAM_RENEWABLE_QUOTA[year] * sum(model.PARAM_DEMAND[bar, year, month, time]
                                                            for bar in model.SET_BUSES
                                                            for month, time in model.SET_MONTHS_TIME)
        
        return renewable_generation >= renewable_quota
    
    else:
        return pyo.Constraint.Skip


