import pandas as pd

from qiskit.circuit import QuantumCircuit
from qiskit_ibm_runtime import QiskitRuntimeService


def accumulated_errors(
    backend: QiskitRuntimeService.backend, circuit: QuantumCircuit
) -> pd.DataFrame:
    """Compute the accumulated gate and readout errors for a given circuit on a specific backend."""

    properties = backend.properties()
    single_qubit_gate_count = 0
    acc_single_qubit_error = 0
    two_qubit_gate_count = 0
    acc_two_qubit_error = 0
    acc_readout_error = 0

    for gate in dict(circuit.count_ops()).keys():
        if gate != "barrier":
            for circuit_instruction in circuit.get_instructions(name=gate):
                if circuit_instruction.operation.num_qubits == 1:
                    qubit_index = circuit_instruction.qubits[0]._index
                    if gate == "measure":
                        acc_readout_error += properties.readout_error(qubit_index)
                    single_qubit_gate_count += 1
                    acc_single_qubit_error += properties.gate_error(
                        gate="x", qubits=qubit_index
                    )
                elif circuit_instruction.operation.num_qubits == 2:
                    two_qubit_gate_count += 1
                    pair = [q._index for q in circuit_instruction.qubits]
                    acc_two_qubit_error += properties.gate_error(
                        gate=gate, qubits=tuple(pair)
                    )

    acc_total_error = acc_two_qubit_error + acc_single_qubit_error + acc_readout_error
    results = [
        [
            acc_total_error,
            acc_two_qubit_error,
            acc_single_qubit_error,
            acc_readout_error,
            single_qubit_gate_count,
            two_qubit_gate_count,
        ]
    ]
    columns = [
        "acc_total_error",
        "acc_two_qubit_error",
        "acc_single_qubit_error",
        "acc_readout_error",
        "single_qubit_gate_count",
        "two_qubit_gate_count",
    ]
    df_results = pd.DataFrame(data=results, columns=columns)

    return df_results
