'''
In this file all input files and excel ranges are declarated
'''
import os

if "SPHINX_BUILD" not in os.environ:
    with open("study_case.txt", "r", encoding="utf-8") as archivo:
        contenido = archivo.read()
else:
    contenido = os.environ["STUDY_CASE"]

INPUT_DIR   = f'../{contenido}/Inputs/'
OUTPUT_DIR  = f'../{contenido}/Outputs/'

# Folders
PLANTS_FOLDER                               = 'input_dispatch/Centrales/'
FUELS_FOLDER                                = 'input_dispatch/Combustibles/'
DEMAND_FOLDER                               = 'input_external/Demanda/'
RENEWABLE_FOLDER                            = 'input_external/Recursos Naturales/'
OPERATION_FOLDER                            = 'Operacion/'
TRANSMISSION_FOLDER                         = 'input_dispatch/Transmision/' 

# Excel Files
CONFIG_FILE                                 = INPUT_DIR + OPERATION_FOLDER + 'config.xlsx'
THERMAL_PLANTS_FIXED_FILE                   = INPUT_DIR + PLANTS_FOLDER + 'Termicas/Fijas.xlsx'
THERMAL_PLANTS_CANDIDATE_FILE               = INPUT_DIR + PLANTS_FOLDER + 'Termicas/Candidatas.xlsx'
ERNC_PLANTS_FIXED_FILE                      = INPUT_DIR + PLANTS_FOLDER + 'ERNC/Fijas.xlsx'
ERNC_PLANTS_CANDIDATE_FILE                  = INPUT_DIR + PLANTS_FOLDER + 'ERNC/Candidatas.xlsx'
BESS_FIXED_FILE                             = INPUT_DIR + PLANTS_FOLDER + 'Almacenamiento/Fijas.xlsx'
BESS_CANDIDATE_FILE                         = INPUT_DIR + PLANTS_FOLDER + 'Almacenamiento/Candidatas.xlsx'
FAILURE_PLANTS_FILE                         = INPUT_DIR + PLANTS_FOLDER + 'Falla.xlsx'
FUELS_FILE                                  = INPUT_DIR + FUELS_FOLDER + 'Combustibles.xlsx'
LINES_FIXED_FILE                            = INPUT_DIR + TRANSMISSION_FOLDER + 'Fijas.xlsx'
LINES_CANDIDATE_FILE                        = INPUT_DIR + TRANSMISSION_FOLDER + 'Candidatas.xlsx'
DEMAND_BLOQUES_FILE                         = INPUT_DIR + DEMAND_FOLDER + 'Demanda_Bloques.xlsx'
DEMAND_HORARIA_REPRESENTATIVA_FILE          = INPUT_DIR + DEMAND_FOLDER + 'Demanda_Bloques.xlsx'
DEMAND_HORARIA_FILE                         = INPUT_DIR + DEMAND_FOLDER + 'Demanda_Horaria.xlsx'
BLOCK_ERNC_FILE                             = INPUT_DIR + RENEWABLE_FOLDER + 'PerfilERNC_EXP.xlsx'
HOURLY_ERNC_FILE                            = INPUT_DIR + RENEWABLE_FOLDER + 'PerfilERNC_OP.xlsx'

# Excel Sheets
THERMAL_PLANTS_TECHNICAL_SHEET              = 'Tecnico'
THERMAL_PLANTS_COSTS_SHEET                  = 'Costos'
THERMAL_PLANTS_INSTALMENT_SHEET             = 'Plazos'
THERMAL_PLANTS_MAINTENANCE_SHEET            = 'Mantenciones'
THERMAL_PLANTS_THERMAL_PERFORMANCE_SHEET    = 'Rendimientos térmicos'
THERMAL_PLANTS_FUEL_LIMITATIONS_SHEET       = 'Limitaciones Combustible'
ERNC_PLANTS_TECHNICAL_SHEET                 = 'Tecnico'
ERNC_PLANTS_COSTS_SHEET                     = 'Costos'
ERNC_PLANTS_INSTALMENT_SHEET                = 'Plazos'
ERNC_PLANTS_MAINTENANCE_SHEET               = 'Mantenciones'
BESS_TECHNICAL_SHEET                        = 'Tecnico'
BESS_COSTS_SHEET                            = 'Costos'
BESS_INSTALMENT_SHEET                       = 'Plazos'
FAILURE_PLANTS_SHEET                        = 'Falla'
FUELS_SCENARIO_SHEET                        = 'Combustibles'
LINES_TECHNICAL_SHEET                       = 'Tecnico'
LINES_INVESTMENTS_COSTS_SHEET               = 'Costos'
LINES_INSTALMENT_SHEET                      = 'Plazos'
DEMAND_BLOQUES_DEMAND_SHEET                 = 'Demanda'
DEMAND_BLOQUES_BLOQUES_SHEET                = 'Bloques'
DEMAND_HORARIA_REPRESENTATIVA_DEMAND_SHEET  = 'Demanda'
DEMAND_HORARIA_DEMAND_SHEET                 = 'Demanda'
BLOCK_SOLAR_FACTOR_SHEET                    = "Solar"
BLOCK_WIND_FACTOR_SHEET                     = "Eolico"
BLOCK_ROR_FACTOR_SHEET                      = 'Pasada'
HOURLY_SOLAR_FACTOR_SHEET                   = "Solar"
HOURLY_WIND_FACTOR_SHEET                    = "Eolico"
HOURLY_ROR_FACTOR_SHEET                     = 'Pasada'
CONFIG_PARAMETERS_SHEET                     = 'Config'
CONFIG_SETS_SHEET                           = 'Sets'
CONFIG_CONSTRAINTS_SHEET                    = 'Constraints'


# Parameters
THERMAL_PLANTS_TECHNICAL_PARAMS             = { 
                                            'FlagGral'      : 'FLAG_GRAL',
                                            'Barra'         : 'BARRA',
                                            'Potencia'      : 'POTENCIA',
                                            'MinTec'        : 'MINTEC',
                                            'FacDespacho'   : 'FACTOR_DESPACHO',
                                            'FlagLimPot'    : 'FLAG_LIM_POT',
                                        #   'Rampa'         : 'RAMPA',
                                        #  'Tprendido'     : 'TIEMPO_PRENDIDO',
                                        #   'Tapagado'      : 'TIEMPO_APAGADO',
                                            'Combusti'      : 'COMBUSTIBLE',
                                            'RenTermo'      : 'HR',
                                        #   'Femisiones'    : 'EMISIONES',
                                            'ResGiro'       : 'RES_GIRO',
                                            'FlagRendTer'   : 'FLAG_REND_TER'
                                            }

CANDIDATE_THERMAL_PLANTS_COSTS_PARAMS                 = {
                                            'Inversión'     : 'INVERSION', 
                                            'O&M Fijo'      : 'COMA_FIJO', 
                                            'O&M Variable'  : 'COMA_VARIABLE',
                                            'CosVar'        : 'COSVAR',
                                        #   'Partida'       : 'CPARTIDA', 
                                        #   'Detencion'     : 'CDETENCION', 
                                            'Vida útil'     : 'VIDA_UTIL', 
                                            'WACC': 'WACC'
                                            }

FIXED_THERMAL_PLANTS_COSTS_PARAMS                 = {
                                            'Inversión'     : 'INVERSION', 
                                            'O&M Fijo'      : 'COMA_FIJO', 
                                            'O&M Variable'  : 'COMA_VARIABLE',
                                            'CosVar'        : 'COSVAR',
                                        #   'Partida'       : 'CPARTIDA', 
                                        #   'Detencion'     : 'CDETENCION', 
                                            'Vida útil'     : 'VIDA_UTIL', 
                                            'WACC'          : 'WACC',
                                            'FlagInv'       : 'FLAG_INVERSION'
                                            }

THERMAL_PLANTS_INSTALMENT_PARAMS            = {
                                            'AñoEntrada' : 'ANO_ENTRADA',
                                            'MesEntrada' : 'MES_ENTRADA',
                                            'AñoSalida' : 'ANO_SALIDA',
                                            'MesSalida' : 'MES_SALIDA'
                                            }

THERMAL_PLANTS_MAINTENANCE_PARAMS           = {
                                            'NumMan'        : 'NUM_MAN',
                                            'Flag'          : 'FLAG_MAN', 
                                            'AñoInicio'     : 'ANO_INICIO',
                                            'AñoFin'        : 'ANO_FIN',
                                            'MesInicio'     : 'MES_INICIO',
                                            'MesFin'        : 'MES_FIN',
                                            'HoraInicio'    : 'HORA_INICIO',
                                            'HoraFin'       : 'HORA_FIN',
                                            'PRM'           : 'CAP_MAX'
                                            }

THERMAL_PLANTS_THERMAL_PERFORMANCE_PARAMS   = {
                                            'NumRendTer'    : 'NUM_REND_TER',
                                            'Potencia'      : 'POTENCIA',
                                            'RenTermo'      : 'REN_TERMO'
                                            }

THERMAL_PLANTS_FUEL_LIMITATIONS_PARAMS      ={
                                            'Escenario'     : 'ESCENARIO',
                                            'Año'           : 'ANO',
                                            'Mes'           : 'MES',
                                            'Pmax'          : 'PMAX'
                                            }

ERNC_PLANTS_TECHNICAL_PARAMS                = { 
                                            'FlagGral'      : 'FLAG_GRAL',
                                            'Barra'         : 'BARRA',
                                            'Potencia'      : 'POTENCIA',
                                            'MinTec'        : 'MINTEC',
                                            'FacDespacho'   : 'FACTOR_DESPACHO',
                                        #   'FlagLimPot'    : 'FLAG_LIM_POT',
                                        #   'Rampa'         : 'RAMPA',
                                        #   'Tprendido'     : 'TIEMPO_PRENDIDO',
                                        #   'Tapagado'      : 'TIEMPO_APAGADO',
                                            'ERNC'          : 'COMBUSTIBLE',
                                            'ID_ERNC'       : 'ID_ERNC',
                                            'RenTermo'      : 'HR',
                                        #   'Femisiones'    : 'EMISIONES',
                                            'ResGiro'       : 'RES_GIRO',
                                            'FlagRendTer'   : 'FLAG_REND_TER'
                                            }

CANDIDATE_ERNC_PLANTS_COSTS_PARAMS                    = {
                                            'Inversión'     : 'INVERSION', 
                                            'O&M Fijo'      : 'COMA_FIJO', 
                                            'O&M Variable'  : 'COMA_VARIABLE',
                                            'CosVar'        : 'COSVAR',
                                        #   'Partida'       : 'CPARTIDA', 
                                        #   'Detencion'     : 'CDETENCION', 
                                            'Vida útil'     : 'VIDA_UTIL', 
                                            'WACC'          : 'WACC'
                                            }

FIXED_ERNC_PLANTS_COSTS_PARAMS              = {
                                            'Inversión'     : 'INVERSION', 
                                            'O&M Fijo'      : 'COMA_FIJO', 
                                            'O&M Variable'  : 'COMA_VARIABLE',
                                            'CosVar'        : 'COSVAR',
                                        #   'Partida'       : 'CPARTIDA', 
                                        #   'Detencion'     : 'CDETENCION', 
                                            'Vida útil'     : 'VIDA_UTIL', 
                                            'WACC'          : 'WACC',
                                            'FlagInv'       : 'FLAG_INVERSION'
                                            }

ERNC_PLANTS_INSTALMENT_PARAMS               = {
                                            'AñoEntrada'    : 'ANO_ENTRADA',
                                            'MesEntrada'    : 'MES_ENTRADA',
                                            'AñoSalida'     : 'ANO_SALIDA',
                                            'MesSalida'     : 'MES_SALIDA'
                                            }

ERNC_PLANTS_MAINTENANCE_PARAMS              = {
                                            'NumMan'        : 'NUM_MAN',
                                            'Flag'          : 'FLAG_MAN', 
                                            'AñoInicio'     : 'ANO_INICIO',
                                            'AñoFin'        : 'ANO_FIN',
                                            'MesInicio'     : 'MES_INICIO',
                                            'MesFin'        : 'MES_FIN',
                                            'HoraInicio'    : 'HORA_INICIO',
                                            'HoraFin'       : 'HORA_FIN',
                                            'PRM'           : 'CAP_MAX'
                                            }

BESS_TECHNICAL_PARAMS                       = {
                                            'FlagGral'      : 'FLAG_GRAL',
                                            'Barra'         : 'BARRA',
                                            'Potencia'      : 'POTENCIA',
                                            'Almacenamiento': 'ALMACENAMIENTO',
                                            'Eficiencia'    : 'EFICIENCIA',
                                            'FlagReserva'   : 'FLAG_RESEVRA'
                                            }

CANDIDATE_BESS_COSTS_PARAMS                 = {
                                            'Inversión'     : 'INVERSION',
                                            'O&M Fijo'      : 'COMA_FIJO', 
                                            'O&M Variable'  : 'COMA_VARIABLE',
                                            'Costo Variable Adicional': 'COSVAR',
                                            'Vida útil'     : 'VIDA_UTIL', 
                                            'WACC'          : 'WACC'
                                            }

FIXED_BESS_COSTS_PARAMS                     = {
                                            'Inversión'     : 'INVERSION',
                                            'O&M Fijo'      : 'COMA_FIJO', 
                                            'O&M Variable'  : 'COMA_VARIABLE',
                                            'Costo Variable Adicional' : 'COSVAR',
                                            'Vida útil'     : 'VIDA_UTIL', 
                                            'WACC'          : 'WACC',
                                            'FlagInv'       : 'FLAG_INVERSION'
                                            }

BESS_INSTALMENT_PARAMS                      = {
                                            'AnoEntrada'    : 'ANO_ENTRADA',
                                            'MesEntrada'    : 'MES_ENTRADA',
                                            'AnoSalida'     : 'ANO_SALIDA',
                                            'MesSalida'     : 'MES_SALIDA'
                                            }

FAILURE_PLANTS_PARAMS                       = {
                                            'Profundidad'   : 'DEPTH',
                                            'CV'            :  'CV'
                                            }

LINES_TECHNICAL_PARAMS                      = {
                                            'Flag'          : 'FLAG_GRAL',
                                            'NodoOrigen'    : 'NODO_ORIGEN',
                                            'NodoDestino'   : 'NODO_DESTINO',
                                            'FlagCapacidad' : 'FLAG_CAPACIDAD',
                                            'CapacidadOD'   : 'CAPACIDAD_OD',
                                            'CapacidadDO'   : 'CAPACIDAD_DO',
                                            'Flag N-1'      : 'FLAG_N1',
                                            'CapacidadOD N-1': 'CAP_OD_N1',
                                            'CapacidadDO N-1': 'CAP_DO_N1',
                                            'Voltaje'       : 'VOLTAJE',
                                            'Resistencia'   : 'RESISTENCIA'
                                            }

FIXED_LINES_INVESTMENTS_COSTS_PARAMS         = { 
                                            'Inversión'     : 'INVERSION',
                                            'Vida útil'     : 'VIDA_UTIL',
                                            'O&M Fijo'      : 'COMA_FIJO',
                                            'WACC'          : 'WACC',
                                            'FlagInv'       : 'FLAG_INVERSION'
                                            }

CANDIDATE_LINES_INVESTMENTS_COSTS_PARAMS     = {
                                            'Inversión'     : 'INVERSION',
                                            'Vida útil'     : 'VIDA_UTIL', 
                                            'O&M Fijo'      : 'COMA_FIJO',
                                            'WACC'          : 'WACC'
                                            }

LINES_INSTALMENT_PARAMS                     = {
                                            'AñoEntrada': 'ANO_ENTRADA',
                                            'MesEntrada': 'MES_ENTRADA',
                                            'AñoSalida' : 'ANO_SALIDA',
                                            'MesSalida' : 'MES_SALIDA'
                                            }


# Rangos Lectura
FAILURE_PLANTS_SET_RANGE                    = 'A:A'
FUELS_PRICE_RANGE                           = 'B:E'
FUELS_SET_RANGE                             = 'D:D'
DEMAND_BLOQUES_RANGE                        = 'A:E'
DEMAND_BLOQUES_DURATION_RANGE               = 'A:D'
DEMAND_HORARIA_REPRESENTATIVA_RANGE         = 'A:E'
DEMAND_HORARIA_RANGE                        = 'A:E'


