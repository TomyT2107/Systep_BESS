import time
import pandas as pd
import re
import numpy as np
import pyomo.environ as pyo
from model.input_reading_params import *
from model.config_reading import set_model_config
from model.sets_declaration import generate_sets, generate_params_dependent_sets
from model.parameters import set_parameters
from model.decision_variables import generate_decision_variables
from model.general_constraints import set_general_constraints
from model.expansion_constraints import set_expansion_constraints
from model.objective_function import set_objective_function
from model.output_writing import export_results, export_cmg
import datetime

SOLVER_PATH_DICT={'highs': '../solvers/Highs/highs',
                  'cbc': '../solvers/cbc/cbc',
                  'amplxpress': 'C:/xpressmp9.4.2/bin/amplxpress'}

model_mip = True
t_create = 0
t_solve_mip = 0
t_solve_lp = 0
t_export = 0
current_date = ''
solver = ''
path_mip = ''  
path_lp = ''

def create_model() -> pyo.ConcreteModel:
    '''
    This function creates the model with all the necessary parameters, sets, decision variables,
    constraints and objective function.
    After creared all variables, the function checks if the model is MIP or LP.

    Parameters:
    -----------
    None

    Returns:
    --------
    model: pyo.ConcreteModel
        The model with all the necessary parameters, sets, decision variables,
        constraints and objective function.
    
    Example:
    --------
    >>> model = create_model()
    '''
    global t_create, model_mip

    t_start = time.time()
    print('\n\nCreating model...\n')
    model = pyo.ConcreteModel()
    print('- set model config')
    model = set_model_config(model, CONFIG_FILE)
    print('- set indexes')
    model = generate_sets(model)
    print('- set parameters')
    model = set_parameters(model)
    print('- set dependent parameters')
    model = generate_params_dependent_sets(model)
    print('- set decision variables')
    model = generate_decision_variables(model)
    print('- set general constraints')
    model = set_general_constraints(model)
    if not model.CONFIG['FLAG_EX_OP']:
        print('- set expansion constraints')
        model = set_expansion_constraints(model)
    print('- set objective function')
    model = set_objective_function(model)
    t_create = time.time() - t_start
    print(f'Model create time: {t_create}\n')

    # Check if the model is MIP or LP
    var = 0
    if not model.CONFIG['FLAG_UNINODAL']:
        var += len(model.var_xl)
    var += len(model.var_xc)
    if var != 0:
        print(f'Model is MIP with {var} binary variables')
        model_mip = True
    else:
        print('Model is LP')
        model_mip = False

    return model

def run_solver(model: pyo.ConcreteModel, solver_set = 'amplxpress', cmg_enable = True):
    '''
    This function solves the model using the solver defined in the parameter solver_set.
    The function also exports the results to the output files. 
    The function work differently if the model is MIP or LP. Because of the marginal costs, that
    can only be calculated in a LP model.

    Parameters:
    -----------
    model: pyo.ConcreteModel
        The model with all the necessary parameters, sets, decision variables,
        constraints and objective function.
    solver_set: str
        The solver to be used to solve the model. The default is 'amplxpress'.
    cmg_enable: bool
        If True, the function calculates the marginal costs and exports the results to the output files.
        The default is True.
    
    Returns:
    --------
    None

    Notes:
    ------
    - The Output Logfile name is defined by the current date and time.
    - If the model is MIP, the function solves the MIP, the fixes all binary variable to work
      them as parameters, and then solve the LP model.
    - If the model is LP, the function solves only the LP.

    Example:
    --------
    >>> model = create_model()
    >>> run_solver(model, solver_set='amplxpress', cmg_enable=True)
    '''
    global t_create, t_solve_mip, t_solve_lp, t_export
    global path_mip, path_lp, current_date, solver, model_mip
    
    solver = solver_set
    current_date = datetime.datetime.now().strftime('%Y-%m-%d_%Hh%Mm%Ss')
    path_mip = OUTPUT_DIR + f"Expansion/Log/log_{current_date}_MIP.log"
    path_lp = OUTPUT_DIR + f"Expansion/Log/log_{current_date}_LP.log"

    opt = pyo.SolverFactory(solver, executable=SOLVER_PATH_DICT[solver])
    opt = options_config(model, opt)

    if model_mip:
        opt, results_mip = solve_mip(model, opt)
    else:
        opt, results_lp = solve_lp(model, opt)
    objective_value, best_bound, gap = get_optimality_gap(model, path_mip)

    t_start = time.time()
    export_results(model)
    t_export += time.time() - t_start

    if cmg_enable and model_mip:
        model.var_xc.fix()
        model.var_xl.fix()
        opt, results_lp = solve_lp(model, opt)

    print(f'\nObjective function: {objective_value} USD')
    print(f'Best bound        : {best_bound} USD')
    print(f'Optimality GAP    : {gap} %')
    print(f'Model create time : {t_create} s')
    print(f'MIP solve time    : {t_solve_mip} s')
    if cmg_enable:
        print(f'LP solve time     : {t_solve_lp} s')
    print(f'Export time       : {t_export} s')
    print(f'Total time        : {t_solve_mip + t_export + t_solve_lp + t_create} s')

    write_results_log(objective_value, best_bound, gap)
    write_times_log(cmg_enable)                                                                             

def solve_mip(model, opt):
    '''
    This function solves the MIP model and exports the results to the output files.

    Parameters:
    -----------
    model: pyo.ConcreteModel
        The model with all the necessary parameters, sets, decision variables,
        constraints and objective function.
    opt: pyo.SolverFactory
        The solver to be used to solve the model.
    
    Returns:
    --------
    opt: pyo.SolverFactory
        The solver to be used to solve the model.
    '''
    global t_solve_mip, path_mip

    print('\nSolving MIP...')
    opt.options["LOGFILE"] = path_mip 
    t_start = time.time()
    results_mip = opt.solve(model, tee=True)
    t_solve_mip = time.time() - t_start

    return opt, results_mip

def solve_lp(model, opt):
    '''
    This function solves the LP model and exports the results to the output files.

    Parameters:
    -----------
    model: pyo.ConcreteModel
        The model with all the necessary parameters, sets, decision variables,
        constraints and objective function.
    opt: pyo.SolverFactory
        The solver to be used to solve the model.

    Returns:
    --------
    opt: pyo.SolverFactory
        The solver to be used to solve the model.
    '''
    global t_solve_lp, t_export, path_lp

    print('\nSolving LP...')
    model.dual = pyo.Suffix(direction=pyo.Suffix.IMPORT)
    opt.options["LOGFILE"] = path_lp
    t_start = time.time()
    results_lp = opt.solve(model, tee=True)
    t_solve_lp = time.time() - t_start

    t_start = time.time()
    export_cmg(model)
    t_export += time.time() - t_start

    return opt, results_lp

def options_config(model: pyo.ConcreteModel, opt):
    '''
    This function sets the options for the chosen solver.

    Parameters:
    -----------
    model: pyo.ConcreteModel
        The model with all the necessary parameters, sets, decision variables,
        constraints and objective function.
    opt: pyo.SolverFactory
        The solver to be used to solve the model.

    Returns:
    --------
    opt: pyo.SolverFactory
        The solver to be used to solve the model.
    '''
    global solver

    if solver == 'amplxpress':
        opt.options['mipTol'] = 5e-4
        opt.options['miprelcutoff'] = 1e-12
        opt.options['mipRelStop'] = model.CONFIG['GAP_MIP']      # GAP
    elif solver == 'highs':
        opt.options['mip_abs_gap'] = 5e-4
        opt.options['mip_rel_gap'] = model.CONFIG['GAP_MIP']
        opt.options['outlev'] = 1
        opt.options['chk:prec'] = 16
        opt.options['bestbound'] = 1
        #opt.options['return_gap'] = 1
    return opt
        
def get_optimality_gap(model, path: str):
    '''
    This function reads the output file of the solver and gets the final MIP objective value,
    the final MIP bound and the optimality gap.

    Parameters:
    -----------
    model: pyo.ConcreteModel
        The model with all the necessary parameters, sets, decision variables,
        constraints and objective function.

    Returns:
    --------
    final_mip_objective: float
        The final MIP objective value.
    final_mip_bound: float
        The final MIP best bound.
    gap: float
        The optimality gap.
    '''
    global solver, model_mip
    if solver == 'amplxpress':
        if model_mip:
            with open(path, "r") as file:
                for line in file:
                    if "Final MIP objective" in line:
                        matches = re.findall(r"[-+]?\d*\.\d+e[+-]?\d+", line)
                        final_mip_objective = float(matches[0])
                    elif "Final MIP bound" in line:
                        matches = re.findall(r"[-+]?\d*\.\d+e[+-]?\d+", line)
                        final_mip_bound = float(matches[0])
            gap = 100 * abs(final_mip_bound - final_mip_objective) / final_mip_bound
            gap = np.format_float_scientific(gap)
        else:
            final_mip_objective = pyo.value(model.objective)
            final_mip_bound = pyo.value(model.objective)
            gap = 0

    elif solver == 'highs':
        if model_mip:
            final_mip_objective = pyo.value(model.objective)
            with open(path, "r") as file:
                for line in file:
                    if "  Dual bound        " in line:
                        final_mip_bound = line[20:-1]
                    elif '  Gap               ' in line:
                        gap = line[20:-1]
            gap += f"-> {np.format_float_scientific(100 * abs(float(final_mip_bound) - final_mip_objective) / float(final_mip_bound))}"
        else:
            final_mip_objective = pyo.value(model.objective)
            final_mip_bound = pyo.value(model.objective)
            gap = 0
        
    else:
        return (0, 0, 0)
    
    return final_mip_objective, final_mip_bound, gap
    
def write_log(path: str, data: float, description: str):
    '''
    This function write a new line in the output log file.
    '''
    with open(path, "a") as file:
        file.write(f'\n{description}{data}')

def write_results_log(objective_value = 0, best_bound = 0, gap = 0):
    '''
    This function writes the final results in the output log file. Writes the objective value,
    the best bound and the optimality gap.
    '''
    global path_mip, path_lp, model_mip
    if model_mip:
        path = path_mip
    else:
        path = path_lp

    write_log(path, f'{objective_value} USD',
                'Objective function       : ')
    write_log(path, f'{best_bound} USD',
                'Best bound               : ')
    write_log(path, f'{gap} %',
                'Optimality GAP           : ')

def write_times_log(cmg_enable):
    '''
    This function writes the times of the model creation time, MIP solve time, LP solve time
    and export time in the output log file.
    '''
    global t_create, t_solve_mip, t_solve_lp, t_export
    global path_mip, path_lp, model_mip

    if model_mip:
        path = path_mip
    else:
        path = path_lp

    write_log(path, f'{t_create} s',
              'Model create time        : ')
    if model_mip:
        write_log(path, f'{t_solve_mip} s',
                'MIP solve time           : ')
        if cmg_enable:
            write_log(path_lp, f'{t_solve_lp} s',
                  'LP solve time            : ')
            write_log(path_mip, f'{t_solve_lp} s',
                  'LP solve time            : ')
    else:
        write_log(path, f'{t_solve_lp} s',
                'LP solve time            : ')        
    write_log(path, f'{t_export} s',
              'Export time              : ')
    write_log(path,
              f'{t_solve_mip + t_export + t_solve_lp + t_create} s',
              'Total time               : ')
