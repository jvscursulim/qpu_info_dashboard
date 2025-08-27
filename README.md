# Quantum Processor Unit Information Dashboard

## Description

A dashboard to visualize some information about the availables QPUs on IBM Quantum Platform. This dashboard allows the user to recover the results of experiments done using IBM QPUs and also has a tool where the user can upload a JSON file with the QASM code of a quantum circuit, with that the tool will be able to create a `QuantumCircuit` object and extract some useful information about the quantum circuit, for instance: total gate count, number of qubits, total accumulated errors, etc.

## Prerequisites

* python==3.11
* An account on IBM Quantum Platform (You can create an account for free in [IBM Quantum Platform](https://quantum.cloud.ibm.com/))

## How to install

1. Clone this repository
```bash
git clone https://github.com/jvscursulim/qpu_info_dashboard.git
```

2. Create a python virtual environment
```bash
python -m venv env
```

3. Install `pipenv`
```bash
pip install pipenv
```

4. Install python libraries
```bash
pipenv install
```

## How to use

[Video Demo](https://youtu.be/RgM7H891Sus)

1. Go to `src` folder
```bash
cd qpu_info_dashboard/src
```

2. Use the following command
```bash
streamlit run dashboard.py
```

