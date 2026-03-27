import subprocess
import json
import os

def get_conda_list():
    os.system('conda list --json > conda_list.json')
    with open('conda_list.json', 'r') as f:
        return json.load(f)

def get_pip_list():
    result = subprocess.run(['pip', 'list', '--format=json'], capture_output=True, text=True)
    return json.loads(result.stdout)

conda_packages = {pkg['name'].lower(): pkg['version'] for pkg in get_conda_list()}
pip_packages = {pkg['name'].lower(): pkg['version'] for pkg in get_pip_list()}

print("Packages in both conda and pip:")
for pkg in set(conda_packages.keys()) & set(pip_packages.keys()):
    print(f"{pkg}: conda={conda_packages[pkg]}, pip={pip_packages[pkg]}")

print("\nPackages only in conda:")
for pkg in set(conda_packages.keys()) - set(pip_packages.keys()):
    print(f"{pkg}: {conda_packages[pkg]}")

print("\nPackages only in pip:")
for pkg in set(pip_packages.keys()) - set(conda_packages.keys()):
    print(f"{pkg}: {pip_packages[pkg]}")