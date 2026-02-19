'''
acá se definen las variables de desición
'''
import pyomo.environ as pyo

def generate_decision_variables(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    '''
    Declares the decision variables for either the expansion or operation
    optimization models., depending on the configuration parameters.

    Parameters
    ----------
    model : pyo.ConcreteModel
        Pyomo optimization model.
    
    Returns
    -------
    model : pyo.ConcreteModel
        The updated optimization model with the declared decision variables.
    
    Notes
    -----
    - The function calls the set_common_decision_variables function to declare
      the common decision variables for both models.

    Examples
    --------
    >>> model = pyo.ConcreteModel()
    >>> model = model.set_model_config(model, CONFIG_FILE)
    >>> model = model.generate_sets(model)
    >>> model = set_parameters(model)
    >>> model = generate_param_dependent_sets(model)
    >>> model = generate_decision_variables(model)

    '''


    model = set_common_decision_variables(model)

    return model

def set_common_decision_variables(model: pyo.ConcreteModel) -> pyo.ConcreteModel:
    
    '''
    Declares the common decision variables for both the expansion and operation 
    optimization models.

    Parameters
    ----------
    model : pyo.ConcreteModel
        Pyomo optimization model.

    Returns
    -------
    model : pyo.ConcreteModel
        The updated optimization model with the declared decision variables.

    Notes
    -----
    - Variables are defined over multiple dimensions including plants,
      years, months, times, buses, etc.
    - The model includes variables for generation, system failures, 
      transmission power flows, installation of candidate plants, etc.

    Examples
    --------
    >>> model = pyo.ConcreteModel()
    >>> model = set_model_config(model, CONFIG_FILE)
    >>> model.SET_PLANTS = ['Plant_A', 'Plant_B']
    >>> model.SET_YEARS_MONTHS_TIME = [(2025, 1, 1), (2025, 1, 2)]
    >>> updated_model = set_common_decision_variables(model)
    >>> print(updated_model.exist_gen['Plant_A', 2025, 1, 1])
    '''

    # Generación de centrales
    model.var_g = pyo.Var(model.SET_PLANTS,
                      model.SET_YEARS_MONTHS_TIME,
                      domain=pyo.NonNegativeReals)

    # Generación centrales de falla
    model.var_bo = pyo.Var(model.SET_FAILURE_PLANTS,
                       model.SET_BUSES,
                       model.SET_YEARS_MONTHS_TIME,
                       domain=pyo.NonNegativeReals)
    
    if model.CONFIG['FLAG_UNINODAL'] == False:
        
        # Variable de elección de instalación de líneas    
        model.var_xl = pyo.Var(model.SET_CANDIDATE_LINES,
                       model.SET_YEARS_MONTHS,
                       domain=pyo.Binary)

        # Flujo líneas destino
        model.var_fl_D = pyo.Var(model.SET_LINES,
                            model.SET_TRANSMISSION_LOSSES_SECTIONS,
                            model.SET_YEARS_MONTHS_TIME,
                            domain = pyo.NonNegativeReals)
        
        # Flujo líneas origen
        model.var_fl_O = pyo.Var(model.SET_LINES,
                            model.SET_TRANSMISSION_LOSSES_SECTIONS,
                            model.SET_YEARS_MONTHS_TIME,
                            domain = pyo.NonNegativeReals)
    
    # Variable de elección de instalación de centrales
    model.var_xc = pyo.Var(model.SET_CANDIDATE_PLANTS | model.SET_CANDIDATE_BESS,
                       model.SET_YEARS_MONTHS,
                       domain=pyo.Binary)
    
    # Variable de descarga de la bateria
    model.var_pd = pyo.Var(model.SET_BESS,
                        model.SET_YEARS_MONTHS_TIME,
                        domain=pyo.NonNegativeReals)
    
    # Variable de carga de la bateria
    model.var_pc = pyo.Var(model.SET_BESS, 
                        model.SET_YEARS_MONTHS_TIME,
                        domain=pyo.NonNegativeReals)

    # Variable de estado de carga de la bateria
    model.var_soc = pyo.Var(model.SET_BESS,
                        model.SET_YEARS_MONTHS_TIME,
                        domain=pyo.NonNegativeReals)
    
    # Variable de generación de reserva 
    model.var_gr = pyo.Var(model.SET_THERMAL_PLANTS | model.SET_BESS,
                        model.SET_YEARS_MONTHS_TIME,
                        domain=pyo.NonNegativeReals)
    return model

