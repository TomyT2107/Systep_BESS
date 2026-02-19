import os
import sys
import subprocess
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class Step:
    name: str
    script: str                 # nombre del .py a ejecutar (en el mismo folder que este main)
    expected_outputs: List[str] # rutas relativas (desde este main) que deberían existir al terminar


def _abs_path(base_dir: str, rel_path: str) -> str:
    return os.path.normpath(os.path.join(base_dir, rel_path))


def run_step(step: Step, base_dir: str) -> dict:
    script_path = _abs_path(base_dir, step.script)

    if not os.path.isfile(script_path):
        return {
            "name": step.name,
            "script": step.script,
            "returncode": None,
            "stdout": "",
            "stderr": f"No existe el script: {script_path}",
            "created": [],
            "missing": step.expected_outputs,
        }

    # Ejecuta el script con el mismo Python que corre este main
    proc = subprocess.run(
        [sys.executable, script_path],
        cwd=base_dir,
        capture_output=True,
        text=True
    )

    created = []
    missing = []
    for out_rel in step.expected_outputs:
        out_abs = _abs_path(base_dir, out_rel)
        if os.path.exists(out_abs):
            created.append(out_abs)
        else:
            missing.append(out_abs)

    return {
        "name": step.name,
        "script": step.script,
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "created": created,
        "missing": missing,
    }


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))

    # Orden sugerido:
    # - Copias / insumos primero (Combustibles, Fallas, Perfil)
    # - Generación de Excels de Centrales/Transmisión/Operación
    # - Demanda y Expansion (dependen de inputs/results)
    steps: List[Step] = [
        Step(
            name="Combustibles -> Copia Excel",
            script="Data_a_Combustibles.py",
            expected_outputs=[os.path.join("..", "Input_Operacion_FICO", "Combustibles", "Combustibles.xlsx")]
        ),
        Step(
            name="Fallas -> Copia Excel",
            script="Data_a_Operacion_Falla.py",
            expected_outputs=[os.path.join("..", "Input_Operacion_FICO", "Centrales", "Fallas.xlsx")]
        ),
        Step(
            name="Perfil ERNC OP -> Copia Excel",
            script="Data_a_Operacion_PERFIL_ERNC_OP.py",
            expected_outputs=[os.path.join("..", "Input_Operacion_FICO", "Recursos Naturales", "PerfilERNC_OP.xlsx")]
        ),
        Step(
            name="ESS -> Genera Excel",
            script="Data_a_Operacion_ESS.py",
            # Nota: tu script escribe en Input_Operacion_Fico (Fico). Verificamos ambas variantes por robustez.
            expected_outputs=[
                os.path.join("..", "Input_Operacion_Fico", "Centrales", "ESS.xlsx"),
                os.path.join("..", "Input_Operacion_FICO", "Centrales", "ESS.xlsx"),
            ]
        ),
        Step(
            name="Térmicas/ERNC -> Genera Excel",
            script="Data_a_Operacion_Term.py",
            expected_outputs=[os.path.join("..", "Input_Operacion_FICO", "Centrales", "Termicas.xlsx")]
        ),
        Step(
            name="Transmisión -> Genera Excel",
            script="Data_a_Operacion_Trans.py",
            expected_outputs=[os.path.join("..", "Input_Operacion_FICO", "Transmision", "Transmision.xlsx")]
        ),
        Step(
            name="Operación -> Genera Excel",
            script="Data_a_Operacion_Operacion.py",
            expected_outputs=[os.path.join("..", "Input_Operacion_FICO", "Operacion", "Operacion.xlsx")]
        ),
        Step(
            name="Demanda Horaria -> Genera CSV",
            script="Data_a_Operacion_Demanda.py",
            expected_outputs=[os.path.join("..", "Input_Operacion_FICO", "Demanda", "Demanda_Horaria.csv")]
        ),
        Step(
            name="Plan Expansión -> Genera CSV",
            script="Data_a_Operacion_Expansion.py",
            expected_outputs=[os.path.join("..", "Input_Operacion_FICO", "Plan Expansion", "Expansion.csv")]
        ),
    ]

    print("=== Ejecutando pipeline (uno por uno) ===\n")
    results = []

    for i, step in enumerate(steps, start=1):
        print(f"[{i}/{len(steps)}] Ejecutando: {step.name} ({step.script})")
        r = run_step(step, base_dir)
        results.append(r)

        if r["returncode"] == 0 and r["missing"] == []:
            # Caso perfecto: script OK y salidas OK
            for p in r["created"]:
                print(f"  [OK] Creado: {p}")
        else:
            # Si returncode != 0 o faltan outputs esperados
            if r["returncode"] not in (0, None):
                print(f"  [FAIL] El script terminó con código: {r['returncode']}")
            if r["missing"]:
                for p in r["missing"]:
                    print(f"  [FAIL] No se encontró salida esperada: {p}")
            if r["stderr"]:
                print("  --- stderr ---")
                print(r["stderr"].rstrip())
                print("  -------------")
        print()

    # Resumen final
    ok = [r for r in results if r["returncode"] == 0 and not r["missing"]]
    fail = [r for r in results if not (r["returncode"] == 0 and not r["missing"])]

    print("=== RESUMEN ===")
    print(f"OK  : {len(ok)} / {len(results)}")
    print(f"FAIL: {len(fail)} / {len(results)}\n")

    if fail:
        print("Fallaron o no generaron todos los outputs esperados:")
        for r in fail:
            print(f"- {r['name']} ({r['script']}) | returncode={r['returncode']}")
            for m in r["missing"]:
                print(f"    missing: {m}")

    # Código de salida útil para automatización
    sys.exit(0 if len(fail) == 0 else 1)


if __name__ == "__main__":
    main()