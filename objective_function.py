'''
    En este archivo se definen las reglas para el cálculo de la función objetivo del modelo de optimización.
'''
#%%Librerias
import pyomo.environ as pyo
from utils.utils import *

#Declaration of objective function
def set_objective_function(model: pyo.ConcreteModel):
    '''
    Rule for setting the objective function of the optimization model.

    Parameters
    ----------
    model : ConcreteModel
        The Pyomo ConcreteModel instance.

    Returns
    -------
    model : ConcreteModel
        The Pyomo ConcreteModel instance with the objective function expression.

    Equation
    --------
    .. note::
        - :math:`\\text{MC}_{a, m}`: corresponds to monthly_costs[year, month] for year :math:`a` and month :math:`m`.
 
    .. math::
        \\begin{align*}
        &\\text{Uninodal Expansion with Blocks:}& & \\min_{\\mathbf{xc,\\ g,\\ bo}}  &f(\\mathbf{xc,\\ g,\\ bo}) \\\\
        &\\text{Uninodal Expansion with Representative Days:}& & \\min_{\\mathbf{xc,\\ g,\\ bo,\\ pd,\\ pc,\\ soc}}  &f(\\mathbf{xc,\\ g,\\ bo,\\ pd,\\ pc,\\ soc}) \\\\
        &\\text{Multinodal Expansion with Blocks:}& & \\min_{\\mathbf{xc,\\ g,\\ bo,\\ fl^{D},\\ fl^{O},\\ xl}} &f(\\mathbf{xc,\\ g,\\ bo,\\ fl^{D},\\ fl^{O},\\ xl}) \\\\
        &\\text{Multinodal Expansion with Representative Days:}& & \\min_{\\mathbf{xc,\\ g,\\ bo,\\ fl^{D},\\ fl^{O},\\ xl,\\ pd,\\ pc,\\ soc}} &f(\\mathbf{xc,\\ g,\\ bo,\\ fl^{D},\\ fl^{O},\\ xl,\\ pd,\\ pc,\\ soc}) \\\\
        \\end{align*}
    
    Notes
    -----
    This rule initializes several expressions representing different cost components:
    
    - 'plants_investments_costs' for the monthly investment costs of plants.
    - 'expansion_generation_costs' for the monthly generation costs in expansion.
    - 'unsupplied_energy_costs' for the costs related to unsupplied energy.
    - 'lines_investments_costs' for the monthly investment costs of transmission lines.
    - 'monthly_costs' which sums all the above cost components for each year and month.
    
    After initializing these expressions, the rule sets the objective function of the model
    to minimize the total cost over all years and months, as calculated by the 'objective_function'.
    '''


    model.expr_plants_investments_costs = pyo.Expression(
                                    model.SET_YEARS_MONTHS,
                                    initialize=plants_investments_costs)
    
    model.expr_expansion_generation_costs = pyo.Expression(
                                    model.SET_YEARS_MONTHS,
                                    initialize=expansion_generation_costs)

    model.expr_unsupplied_energy_costs = pyo.Expression(
                                model.SET_YEARS_MONTHS,
                                initialize=unsupplied_energy_costs)
    
    model.expr_lines_investments_costs = pyo.Expression(
                                    model.SET_YEARS_MONTHS,
                                    initialize=lines_investments_costs)

    model.expr_bess_investments_costs = pyo.Expression(
                                    model.SET_YEARS_MONTHS,
                                    initialize=bess_investments_costs)
    
    model.expr_bess_operation_costs = pyo.Expression(
                                    model.SET_YEARS_MONTHS,
                                    initialize=bess_operation_costs)

    model.expr_monthly_costs = pyo.Expression(
                    model.SET_YEARS_MONTHS,
                    initialize=monthly_costs)

    model.objective = pyo.Objective(rule=objective_function, sense=pyo.minimize)
    
    return model

# Plants Investments Costs
def plants_investments_costs(model: pyo.ConcreteModel, year: int, month: int):
    '''
    Rule for calculating the monthly investment costs for plants.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo ConcreteModel instance.
    year : int
        Index representing a specific year.
    month : int
        Index representing a specific month.

    Returns
    -------
    investment_monthly_cost : float
        Total monthly investment costs for the specified year and month.

    Equation
    ---------

    .. note::
        - :math:`\\text{P_I}_{j, year, month}` corresponds to PARAM_INSTALLMENTS_PARAMETERS for plant :math:`j` in year :math:`year` and month :math:`month`.
        - :math:`\\text{FLG}`
        - :math:`\\text{INV}_{j}`: corresponds to PARAM_PLANTS_PARAMETERS['INVERSION', j] of plant :math:`j`.
        - :math:`\\text{O&M_F}_{j}`: corresponds to PARAM_PLANTS_PARAMETERS['COMA_FIJO', j] of plant :math:`j`.
        - :math:`\\text{WACC}_{j}`: corresponds to PARAM_PLANTS_PARAMETERS['WACC', j] of plant :math:`j`.
        - :math:`\\text{U}_{j}`: corresponds to PARAM_PLANTS_PARAMETERS['VIDA_UTIL', j] of plant :math:`j`.
        - :math:`\\text{MIC}_j`: corresponds to (:math:`\\text{O&M_F}_{j}` + :math:`\\text{INV}_{j}` *  anual_flow_value(WACC, U)) / 12 of plant :math:`j`.
        - :math:`\\text{Discount}_{year, month}`: corresponds to discount_factor(model, a, m) for year :math:`year` and month :math:`month`.
        
    .. math::
        \\text{Plants Monthly Investment Costs}_{year,month} =  \\sum_{j\\in J_{candidate}} \\frac{xc_{j,year,month} \\cdot MIC_j}{Discount_{year,month}}
                                                                + \\sum_{j\\in J_{fixed}} \\frac{P_I{j,year,month} \\cdot MIC_j}{Discount_{year,month}}
        
    Notes
    -----
    This rule calculates the monthly investment costs for plant installations.
    It first calculates the annual investment costs for both fixed and candidate 
    plants based on their capital cost, fixed cost, and WACC (Weighted Average 
    Cost of Capital). Then, it transforms the annual investment costs into monthly 
    payments and discounts them based on the current year and month.
    The costs are summed for both fixed plants and candidate plants, considering 
    their respective installation parameters and decision variables.
    '''

    investment_monthly_cost = 0
    for plant in model.SET_FIXED_PLANTS:
        if model.PARAM_PLANTS_PARAMETERS['FLAG_INVERSION', plant] != 0:

            investment = model.PARAM_PLANTS_PARAMETERS['INVERSION', plant]
            fixed_coma = model.PARAM_PLANTS_PARAMETERS['COMA_FIJO', plant]
            wacc = model.PARAM_PLANTS_PARAMETERS['WACC', plant]
            lifespan = model.PARAM_PLANTS_PARAMETERS['VIDA_UTIL', plant]
            monthly_fixed_costs = (fixed_coma + investment * anual_flow_value(wacc, lifespan))/12

            investment_monthly_cost += model.PARAM_INSTALLMENTS_PARAMETERS[plant, year, month] * monthly_fixed_costs / discount_factor(model, year, month)

    for plant in model.SET_CANDIDATE_PLANTS:

        investment = model.PARAM_PLANTS_PARAMETERS['INVERSION', plant]
        fixed_coma = model.PARAM_PLANTS_PARAMETERS['COMA_FIJO', plant]
        wacc = model.PARAM_PLANTS_PARAMETERS['WACC', plant]
        lifespan = model.PARAM_PLANTS_PARAMETERS['VIDA_UTIL', plant]
        monthly_fixed_costs = (fixed_coma + investment * anual_flow_value(wacc, lifespan))/12

        investment_monthly_cost += model.var_xc[plant, year, month] * monthly_fixed_costs / discount_factor(model, year, month)

    return investment_monthly_cost

# Generation Costs
def expansion_generation_costs(model: pyo.ConcreteModel, year: int, month: int):
    '''
    Rule for calculating the total monthly generation costs in the expansion mode.

    Parameters
    ----------
    model : ConcreteModel
        The Pyomo ConcreteModel instance.
    year : int
        Index representing a specific year.
    month : int
        Index representing a specific month.

    Returns
    -------
    generation_monthly_cost : float
        Total generation costs for the specified year and month.

    Equation
    ---------

    .. note::
        - :math:`\\text{CVT}_{j}`: corresponds to PARAM_PLANTS_TOTAL_VARIABLE_GENERATION_COSTS[j, a, m] of plant :math:`j`.
        - :math:`\\text{Discount}_{year, month}`: corresponds to discount_factor(model, a, m) for year :math:`year` and month :math:`month`.

    .. math::
        \\text{Plants Monthly Generation Costs}_{year, month} =  \\sum_{j\\in J}   \\sum_{(m,t)\\in\\mathcal{MT}~|~m=month}
                                    \\frac{g_{j, year, month} \\cdot CVT_j}{Discount_{year, month}}

    Notes
    -----
    This rule calculates the total monthly generation costs for the expansion mode, 
    based on the generation costs for each plant. The costs are computed by multiplying 
    the duration of each block by the corresponding generation cost factor 'CVT' for 
    the plant and the generated power 'g'. The result is then divided by the discount 
    factor for the specified year and month to account for the time value of money. 
    The total monthly generation cost is the sum of these individual costs for all 
    plants and time blocks in the specified month.
    '''


    generation_monthly_cost = 0
    for plant in model.SET_PLANTS:

        generation_monthly_cost += sum(model.PARAM_DURATION[year, month, time] * 
                                    model.PARAM_PLANTS_TOTAL_VARIABLE_GENERATION_COSTS[plant, year, month] * 
                                    model.var_g[plant, year, month, time] / discount_factor(model, year, month)
                                    for time in [t for m, t in model.SET_MONTHS_TIME if m == month])
        
    return generation_monthly_cost

# Unsuplied Demand Costs
def unsupplied_energy_costs(model: pyo.ConcreteModel, year: int, month: int):
    '''
    Rule for calculating the costs of unsupplied energy due 
    to failures in different buses.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo ConcreteModel instance.
    year : int
        Index representing a specific year.
    month : int
        Index representing a specific month.

    Returns
    -------
    unsupplied_energy_cost : float
        Total costs associated with unsupplied energy for 
        the specified year and month.

    Equation
    ---------

    .. note::
        - :math:`\\text{FVC}`: corresponds to PARAM_FAILURE_VARIABLE_COST[failure] of failure :math:`f`.
        
    .. math::
        \\text{Monthly Unsupplied Energy Costs}_{year, month} =  \\sum_{f\\in F} \\sum_{n\\in N} \\sum_{(m,t)\\in\\mathcal{MT}~|~m=month}
                                            \\frac{\\text{bo}_{f,n,year,month,t} \\cdot FVC}{Discount_{year, month}}

    Notes
    -----
    This rule calculates the total costs associated with 
    unsupplied energy, which are caused by failures in 
    different buses. The cost is calculated based 
    on the duration of each failure block, the cost per 
    unit of unsupplied energy 'C_F_CV', and the amount of 
    unsupplied energy 'bo'. The costs are discounted based 
    on the current year and month using the discount factor 
    function. The calculation is performed for all failure 
    plants, buses, and blocks corresponding to the 
    specified month.
    '''


    return sum(model.PARAM_DURATION[year, month, time] * 
            model.PARAM_FAILURE_VARIABLE_COST[failure] * 
            model.var_bo[failure, bar, year, month, time] / discount_factor(model, year, month)
            for failure in model.SET_FAILURE_PLANTS
            for bar in model.SET_BUSES
            for time in [t for m, t in model.SET_MONTHS_TIME if m == month])

# Line Investments Costs
def lines_investments_costs(model: pyo.ConcreteModel, year: int, month: int):
    '''
    Rule for calculating the monthly investment costs for transmission lines.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo ConcreteModel instance.
    year : int
        Index representing a specific year.
    month : int
        Index representing a specific month.

    Returns
    -------
    investment_monthly_cost : float
        Total monthly investment costs for the transmission 
        lines in the specified year and month.

    Equation
    ---------

    .. note::
        - :math:`\\text{INV}_{l}`: corresponds to PARAM_LINES_PARAMETERS['INVERSION', l] of line :math:`l`.
        - :math:`\\text{WACC}_{l}`: corresponds to PARAM_LINES_PARAMETERS['WACC', l] of line :math:`l`.
        - :math:`\\text{U}_{l}`: corresponds to PARAM_LINES_PARAMETERS['VIDA_UTIL', l] of line :math:`l`.
        - :math:`\\text{MIC}_l`: corresponds to (:math:`\\text{INV}_{l}` *  anual_flow_value(WACC, U)) / 12 of line :math:`l`.
        - :math:`\\text{Discount}_{year, month}`: corresponds to discount_factor(model, a, m) for year :math:`year` and month :math:`month`.

    .. math::
        \\text{Lines Investment Monthly Costs}_{year, month} =  \\sum_{l\\in L_{candidate}} \\frac{xl_{l,year,month} \\cdot MIC_l}{Discount_{year,month}}

    Notes
    -----
    This rule calculates the total monthly investment costs 
    for plant installations based on the investment cost, 
    WACC (Weighted Average Cost of Capital), and lifespan of 
    the plants. The costs are calculated using the 'anual_flow_value' 
    function to compute the annual flow of investment and then 
    dividing it by 12 to convert to monthly costs. These monthly 
    costs are then adjusted by the corresponding discount factor 
    for the specified year and month. The calculation is performed 
    for both fixed and candidate plants, considering their respective 
    installation parameters decision variables.
    '''


    investment_monthly_cost = 0

    if model.CONFIG['FLAG_UNINODAL'] == False:
        for line in model.SET_FIXED_LINES:
            if model.PARAM_LINES_PARAMETERS['FLAG_INVERSION', line] != 0:
                investment = model.PARAM_LINES_PARAMETERS['INVERSION', line]
                fixed_coma = model.PARAM_LINES_PARAMETERS['COMA_FIJO', line]
                wacc = model.PARAM_LINES_PARAMETERS['WACC', line]
                lifespan = model.PARAM_LINES_PARAMETERS['VIDA_UTIL', line]
                monthly_fixed_costs = (fixed_coma + investment * anual_flow_value(wacc, lifespan))/12

                investment_monthly_cost += model.PARAM_INSTALLMENTS_PARAMETERS[line, year, month] * monthly_fixed_costs / discount_factor(model, year, month)
        
        for line in model.SET_CANDIDATE_LINES:

            investment = model.PARAM_LINES_PARAMETERS['INVERSION', line]
            fixed_coma = model.PARAM_LINES_PARAMETERS['COMA_FIJO', line]
            wacc = model.PARAM_LINES_PARAMETERS['WACC', line]
            lifespan = model.PARAM_LINES_PARAMETERS['VIDA_UTIL', line]
            monthly_fixed_costs = (fixed_coma + investment * anual_flow_value(wacc, lifespan))/12

            investment_monthly_cost += model.var_xl[line, year, month] * monthly_fixed_costs / discount_factor(model, year, month)

    return investment_monthly_cost

# Bess Investments Costs
def bess_investments_costs(model: pyo.ConcreteModel, year: int, month: int):
    '''
    Rule for calculating the monthly investment costs for batteries.

    Parameters
    ----------
    model : pyo.ConcreteModel
        The Pyomo ConcreteModel instance.
    year : int
        Index representing a specific year.
    month : int
        Index representing a specific month.

    Returns
    -------
    investment_monthly_cost : float
        Total monthly investment costs for the batteries in the specified year and month.

    Equation
    ---------

    .. note::
        - :math:`\\text{INV}_{b}`: corresponds to PARAM_BESS_PARAMETERS['INVERSION', b] of battery :math:`b`.
        - :math:`\\text{O&M_F}_{b}`: corresponds to PARAM_BESS_PARAMETERS['COMA_FIJO', b] of battery :math:`b`.
        - :math:`\\text{WACC}_{b}`: corresponds to PARAM_BESS_PARAMETERS['WACC', b] of battery :math:`b`.
        - :math:`\\text{U}_{b}`: corresponds to PARAM_BESS_PARAMETERS['VIDA_UTIL', b] of battery :math:`b`.
        - :math:`\\text{MIC}_b`: corresponds to (:math:`\\text{O&M_F}_{b}` + :math:`\\text{INV}_{b}` *  anual_flow_value(WACC, U)) / 12 of battery :math:`b`.
        - :math:`\\text{Discount}_{year, month}`: corresponds to discount_factor(model, a, m) for year :math:`year` and month :math:`month`.

    .. math::
        \\text{BESS Monthly Investment Costs}_{year, month} =  \\sum_{b\\in B_{candidate}} \\frac{xc_{b,year,month} \\cdot MIC_b}{Discount_{year,month}}

    Notes
    -----
    This rule calculates the total monthly investment costs for batteries based on the investment cost, 
    WACC (Weighted Average Cost of Capital), and lifespan of the batteries. The costs are calculated using 
    the 'anual_flow_value' function to compute the annual flow of investment and then dividing it by 12 to 
    convert to monthly costs. These monthly costs are then adjusted by the corresponding discount factor for 
    the specified year and month. The calculation is performed for both fixed and candidate batteries, considering 
    their respective installation parameters and decision variables.
    '''

    investment_monthly_cost = 0

    for bess in model.SET_FIXED_BESS:

        if model.PARAM_BESS_PARAMETERS['FLAG_INVERSION', bess] != 0:
            investment = model.PARAM_BESS_PARAMETERS['INVERSION', bess]
            fixed_coma = model.PARAM_BESS_PARAMETERS['COMA_FIJO', bess]
            wacc = model.PARAM_BESS_PARAMETERS['WACC', bess]
            lifespan = model.PARAM_BESS_PARAMETERS['VIDA_UTIL', bess]
            monthly_fixed_costs = (fixed_coma + investment * anual_flow_value(wacc, lifespan))/12

            investment_monthly_cost += model.PARAM_INSTALLMENTS_PARAMETERS[bess, year, month] * monthly_fixed_costs / discount_factor(model, year, month)

    for bess in model.SET_CANDIDATE_BESS:

        investment = model.PARAM_BESS_PARAMETERS['INVERSION', bess]
        fixed_coma = model.PARAM_BESS_PARAMETERS['COMA_FIJO', bess]
        wacc = model.PARAM_BESS_PARAMETERS['WACC', bess]
        lifespan = model.PARAM_BESS_PARAMETERS['VIDA_UTIL', bess]
        monthly_fixed_costs = (fixed_coma + investment * anual_flow_value(wacc, lifespan))/12

        investment_monthly_cost += model.var_xc[bess, year, month] * monthly_fixed_costs / discount_factor(model, year, month)

    return investment_monthly_cost

def bess_operation_costs(model: pyo.ConcreteModel, year: int, month: int):
    '''
    Rule for calculating the monthly operation costs for batteries.

    Parameters
    ----------
    model : ConcreteModel
        The Pyomo ConcreteModel instance.
    year : int
        Index representing a specific year.
    month : int
        Index representing a specific month.

    Returns
    -------
    operation_monthly_cost : float
        Total monthly operation costs for the batteries in the specified year and month.

    Equation
    ---------

    .. note::
        - :math:`\\text{CVT}_{b}`: corresponds to PARAM_BESS_PARAMETERS['COMA_VARIABLE', b] of battery :math:`b`.
        - :math:`\\text{Discount}_{year, month}`: corresponds to discount_factor(model, a, m) for year :math:`year` and month :math:`month`.

    .. math::
        \\text{BESS Monthly Operation Costs}_{year, month} =  \\sum_{b\\in B}   \\sum_{(m,t)\\in\\mathcal{MT}~|~m=month}
                                            \\frac{(pc_{b,year,month,t} + pd_{b,year,month,t}) \\cdot CVT_b}{Discount_{year, month}}

    Notes
    -----
    This rule calculates the total monthly operation costs of BESS for the expansion mode,
    based on the operation costs for each BESS. The costs are computed by multiplying the
    duration of each block by the corresponding variable operation and maintenence costs 
    for the BESS and the discharged and consumed power, 'pc' and 'pd'. The result is then divided by the
    discount factor for the specified year and month to account for the time value of money.
    The total monthly operation cost is the sum of these individual costs for all BESS and time blocks in the specified month.

    '''

    operation_monthly_cost = 0
    for bess in model.SET_BESS:

        operation_monthly_cost += sum(model.PARAM_DURATION[year, month, time] * model.PARAM_BESS_PARAMETERS['COMA_VARIABLE', bess] *\
                                    (model.var_pc[bess, year, month, time] + model.var_pd[bess, year, month, time]) / discount_factor(model, year, month)
                                    for time in [t for m, t in model.SET_MONTHS_TIME if m == month])
        
    return operation_monthly_cost


# Monthly costs objective function
def monthly_costs(model: pyo.ConcreteModel, year: int, month: int):
    '''
    Rule for calculating the total monthly costs, which includes 
    the sum of plant investment costs, unsupplied energy costs, 
    expansion generation costs, and line investment costs.

    Parameters
    ----------
    model : ConcreteModel
        The Pyomo ConcreteModel instance.
    year : int
        Index representing a specific year.
    month : int
        Index representing a specific month.

    Returns
    -------
    total_monthly_costs : float
        Total monthly costs for the specified year and month.

    Equation
    --------

    .. math::
        \\begin{align*}
        &\\text{Uninodal Expansion with Blocks:}& &\\text{MC}_{a, m}
                    &= \\sum_{(a, m)  \\in \\mathcal{AM}} \\text{Plants Monthly Investment Costs}_{a,m} + \\text{Plants Monthly Generation Costs}_{a,m} + \\text{Monthly Unsupplied Energy Costs}_{a,m} \\\\
        &\\text{Uninodal Expansion with Representative Days:}& &\\text{MC}_{a, m}
                    &=\\sum_{(a, m)  \\in \\mathcal{AM}} \\text{Plants Monthly Investment Costs}_{a,m} + \\text{Plants Monthly Generation Costs}_{a,m} + \\text{Monthly Unsupplied Energy Costs}_{a,m} + \\text{BESS Monthly Investment Costs}_{a,m} + \\text{BESS Monthly Operation Costs}_{a,m} \\\\
        &\\text{Multinodal Expansion with Blocks:}& &\\text{MC}_{a, m}
                    &=\\sum_{(a, m)  \\in \\mathcal{AM}} \\text{Plants Monthly Investment Costs}_{a,m} + \\text{Plants Monthly Generation Costs}_{a,m} + \\text{Monthly Unsupplied Energy Costs}_{a,m} + \\text{Lines Investment Monthly Costs}_{a,m} \\\\
        &\\text{Multinodal Expansion with Representative Days:}& &\\text{MC}_{a, m}
                    &=\\sum_{(a, m)  \\in \\mathcal{AM}} \\text{Plants Monthly Investment Costs}_{a,m} + \\text{Plants Monthly Generation Costs}_{a,m} + \\text{Monthly Unsupplied Energy Costs}_{a,m} + \\text{Lines Investment Monthly Costs}_{a,m} + \\text{BESS Monthly Investment Costs}_{a,m} + \\text{BESS Monthly Operation Costs}_{a,m} \\\\
        \\end{align*}

    Notes
    -----
    This rule calculates the total monthly costs by summing up 
    the various cost components: plant investment costs, unsupplied 
    energy costs, expansion generation costs, and line investment 
    costs. Each of these costs is retrieved from the respective 
    rules for plant investments, unsupplied energy, generation 
    expansion, and line investments. 
    '''

    return model.expr_plants_investments_costs[year, month] +  model.expr_unsupplied_energy_costs[year, month] +\
        model.expr_expansion_generation_costs[year, month] + model.expr_lines_investments_costs[year, month] +\
        model.expr_bess_investments_costs[year, month] + model.expr_bess_operation_costs[year, month]

# Total costs objective function
def objective_function(model: pyo.ConcreteModel):
    '''
    Rule for calculating the total cost over all considered months and years.

    Parameters
    ----------
    model : ConcreteModel
        The Pyomo ConcreteModel instance.

    Returns
    -------
    total_cost : float
        Total cost for the specified years and months.

    Equation
    --------

    .. math::
        \\begin{align*}
        &\\text{Uninodal Expansion with Blocks:}& &f(\\textbf{xc, g, bo})
                    &= \\sum_{(a, m)  \\in \\mathcal{AM}} \\text{MC}_{a, m} \\\\
        &\\text{Uninodal Expansion with Representative Days:}& &f(\\mathbf{xc, g, bo, pd, pc, soc}) 
                    &=\\sum_{(a, m)  \\in \\mathcal{AM}} \\text{MC}_{a, m} \\\\
        &\\text{Multinodal Expansion with Blocks:}& &f(\\mathbf{xc, g, bo, fl^{D}, fl^{O}, xl})
                    &=\\sum_{(a, m)  \\in \\mathcal{AM}} \\text{MC}_{a, m} \\\\
        &\\text{Multinodal Expansion with Representative Days:}& &f(\\mathbf{xc, g, bo, fl^{D}, fl^{O}, xl, pd, pc, soc})
                    &=\\sum_{(a, m)  \\in \\mathcal{AM}} \\text{MC}_{a, m} \\\\
        \\end{align*}

    Notes
    -----
    This rule calculates the total cost by summing the monthly costs 
    for each year and month in the specified period (defined by the 'ANOS_MESES' set). 
    It aggregates the costs from the monthly cost function, which includes 
    plant investment costs, unsupplied energy costs, expansion generation 
    costs, and line investment costs. The result represents the total cost 
    over all the months and years considered in the optimization.
    '''

    return sum(model.expr_monthly_costs[year,month] for year, month in model.SET_YEARS_MONTHS)
