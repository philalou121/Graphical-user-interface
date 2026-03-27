import subprocess
import json
import sys
import os

def run_command(command):
    result = subprocess.run(command, capture_output=True, text=True, shell=True)
    return result.stdout.strip()

print("sys.modules")
for module_name in sys.modules:
    print(module_name)

print("Python version:", sys.version)
print("\nConda version:", run_command("conda --version"))
print("\nPip version:", run_command("pip --version"))
print("\nConda list (bleak only):", run_command("conda list bleak"))
print("\nPip list (bleak only):", run_command("pip list | findstr bleak"))
print("\nConda config:")
print(run_command("conda config --show"))
print("\nConda info:")
print(run_command("conda info"))
print("\nActive environment:", os.environ.get('CONDA_DEFAULT_ENV', 'Not set'))
print("\nConda environments:")
envs = json.loads(run_command("conda env list --json"))
for env in envs['envs']:
    print(f"  {env}")
    print(f"    bleak version: {run_command(f'conda list -n {os.path.basename(env)} bleak')}")


