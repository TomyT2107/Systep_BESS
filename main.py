'''
This code corresponds to the main code, this code is the one to be run to execute the optimization model.
'''
import os
import sys
import time
import pandas as pd
import pyomo.environ as pyo
from model.model_definition import create_model, run_solver

SRC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__)))
os.chdir(SRC_DIR) 

model = create_model()

#solver = 'amplxpress'    
solver = 'highs'  
run_solver(model, solver, False)  
   