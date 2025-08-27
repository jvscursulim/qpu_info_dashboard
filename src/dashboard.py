import io
import json

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from PIL import Image
from qiskit import qasm3
from qiskit.circuit import Instruction
from qiskit.transpiler import generate_preset_pass_manager
from qiskit.visualization import plot_histogram
from qiskit_ibm_runtime import QiskitRuntimeService
from st_link_analysis import st_link_analysis, NodeStyle, EdgeStyle

from utils import (
    accumulated_errors,
    initialize_session_variables,
    CURVE_STYLES,
    LAYOUTS,
)

st.set_page_config(
    page_title="Quantum Hardware Dashboard",
    page_icon=":desktop_computer:",
    layout="wide",
)

initialize_session_variables(session_state=st.session_state)

st.title(":atom_symbol: Quantum Hardware Dashboard :desktop_computer:")

tab1, tab2, tab3 = st.tabs(
    tabs=[
        ":desktop_computer: IBM Quantum QPUs",
        ":bar_chart: Job Results",
        ":computer: Quantum Circuit Error Analysis",
    ]
)

with tab1:
    st.header(body=":desktop_computer: IBM Quantum QPUs")

    with st.sidebar:
        token = st.text_input(
            label="API Token",
            value="" if st.session_state.token is None else st.session_state.token,
            type="password",
        )
        instance = st.text_input(
            label="Instance CRN",
            value=(
                ""
                if st.session_state.instance is None
                else st.session_state.instance
            ),
            type="password",
        )

        submit_button = st.button(label="Submit")
        if submit_button:
            st.session_state.token = token
            st.session_state.instance = instance
            st.session_state.service = QiskitRuntimeService(
                channel="ibm_cloud", instance=instance, token=token
            )
        st.divider()
        st.write("Create an account for free")
        st.page_link(
            "https://quantum.cloud.ibm.com/",
            label=":atom_symbol: IBM Quantum Platform :eye: 🐝 Ⓜ️",
        )
        st.divider()

    if not st.session_state.service is None:

        col1, col2 = st.columns(2)
        with col1:
            available_qpus = [qpu.name for qpu in st.session_state.service.backends()]
            qpu_name = st.selectbox(label="Available QPUs", options=available_qpus)
            qpu = st.session_state.service.backend(name=qpu_name)
            properties = qpu.properties()
            df = pd.DataFrame(
                data=[i for i in range(qpu.num_qubits)], columns=["qubit"]
            )
            basis_gates = [
                instruction
                for instruction in qpu.operations
                if isinstance(instruction, Instruction)
            ]
            one_qubit_gates = [
                instruction.name
                for instruction in qpu.operations
                if instruction.num_qubits == 1
            ]
            two_qubits_gates = [
                instruction.name
                for instruction in qpu.operations
                if instruction.num_qubits == 2
            ]
            t1_times = [qpu.qubit_properties(i).t1 * 1e6 for i in range(qpu.num_qubits)]
            df["t1_times"] = t1_times
            t2_times = [qpu.qubit_properties(i).t2 * 1e6 for i in range(qpu.num_qubits)]
            df["t2_times"] = t2_times
            readout_errors = [
                properties.readout_error(i) for i in range(qpu.num_qubits)
            ]
            df["readout_error"] = readout_errors
            for gate in qpu.basis_gates:
                if gate not in two_qubits_gates:
                    df[f"{gate}_error"] = [
                        properties.gate_error(gate=gate, qubits=[i])
                        for i in range(qpu.num_qubits)
                    ]
            df_2q = pd.DataFrame(
                data=[
                    [
                        f"p_{qubits[0]}_{qubits[1]}",
                        properties.gate_error(gate=two_qubits_gates[0], qubits=qubits),
                    ]
                    for qubits in qpu.coupling_map
                ],
                columns=["pair", "two_qubit_gate_error"],
            )

        with col2:
            st.header(f"Selected QPU: {qpu_name}")
            with st.expander(label="Basis gates"):
                st.markdown(body=f"{qpu.basis_gates}")
            col3, col4, col5 = st.columns(3)
            with col3:
                st.metric(label="Qubits", value=qpu.num_qubits)
                st.metric(
                    label="Mean readout error",
                    value=np.mean(readout_errors).round(5),
                    delta=np.std(readout_errors).round(5),
                    delta_color="off",
                )
            with col4:
                st.metric(
                    label="mean T1 (microsseconds)",
                    value=np.mean(t1_times).round(2),
                    delta=np.std(t1_times).round(2),
                    delta_color="off",
                )
                st.metric(
                    label="Mean x error",
                    value=np.mean(df.x_error.values).round(5),
                    delta=np.std(df.x_error.values).round(5),
                    delta_color="off",
                )
            with col5:
                st.metric(
                    label="mean T2 (microsseconds)",
                    value=np.mean(t2_times).round(2),
                    delta=np.std(t2_times).round(2),
                    delta_color="off",
                )
                st.metric(
                    label=f"Mean {two_qubits_gates[0]} error",
                    value=np.mean(df_2q.two_qubit_gate_error.values).round(5),
                    delta=np.std(df_2q.two_qubit_gate_error.values).round(5),
                    delta_color="off",
                )

        elements = {
            "nodes": [],
        }

        for i in range(qpu.num_qubits):
            qubit_info = {"data": {}}
            qubit_info["data"]["id"] = f"Qubit {i}"
            qubit_info["data"]["label"] = "QUBIT"
            qubit_info["data"]["T1 (microsseconds)"] = qpu.qubit_properties(i).t1 * 1e6
            qubit_info["data"]["T2 (microsseconds)"] = qpu.qubit_properties(i).t2 * 1e6
            qubit_info["data"]["readout error"] = properties.readout_error(i)
            qubit_info["data"]["x error"] = properties.gate_error(gate="x", qubits=[i])
            qubit_info["data"]["sx error"] = properties.gate_error(
                gate="sx", qubits=[i]
            )
            qubit_info["data"]["rz error"] = properties.gate_error(
                gate="rz", qubits=[i]
            )
            qubit_info["data"]["id error"] = properties.gate_error(
                gate="id", qubits=[i]
            )
            elements["nodes"].append(qubit_info)

        elements["edges"] = [
            {
                "data": {
                    "id": f"Connection - {qubits[0]} - {qubits[1]}",
                    "label": "CONNECTION",
                    "source": f"Qubit {qubits[0]}",
                    "target": f"Qubit {qubits[1]}",
                    f"{two_qubits_gates[0]} error": properties.gate_error(
                        gate=two_qubits_gates[0], qubits=qubits
                    ),
                }
            }
            for qubits in qpu.coupling_map
        ]

        with col1:
            st.header(body=":art: Coupling map style")
            col6, col7 = st.columns(2)
            with col6:
                node_color = st.color_picker(label="Node color", value="#FF7F3E")
                curve_style = st.selectbox(
                    label="Edge curve style", options=CURVE_STYLES, index=2
                )
            with col7:
                edge_color = st.color_picker(label="Edge color", value="#FFFFFF")
                layout = st.selectbox(label="Layout", options=LAYOUTS, index=6)
            node_styles = [
                NodeStyle(label="QUBIT", color=node_color, caption="id", icon=None)
            ]
            edge_styles = [
                EdgeStyle(
                    label="CONNECTION",
                    color=edge_color,
                    caption=None,
                    directed=False,
                    curve_style=curve_style,
                )
            ]
        with st.expander(label="Coupling Map"):
            st_link_analysis(
                elements=elements,
                layout=layout,
                node_styles=node_styles,
                edge_styles=edge_styles,
            )
        with st.expander(label="Plots"):
            info_selected = st.selectbox(
                label="Info",
                options=df.columns.to_list()[1:] + ["two_qubit_gate_error"],
            )
            if info_selected != "two_qubit_gate_error":
                fig = px.bar(
                    data_frame=df, x="qubit", y=info_selected, color=info_selected
                )
                fig.add_hline(
                    y=df[info_selected].mean(), line_dash="dash", line_color="red"
                )
            else:
                fig = px.bar(
                    data_frame=df_2q, x="pair", y=info_selected, color=info_selected
                )
                fig.add_hline(
                    y=df_2q[info_selected].mean(), line_dash="dash", line_color="red"
                )
            st.plotly_chart(figure_or_data=fig)
            st.info(body=f"The red dashed line represents the {info_selected} mean")
        with st.expander(label="Qubits info"):
            st.dataframe(data=df)
        with st.expander(label="Two qubit gate info"):
            st.dataframe(data=df_2q)

    else:
        st.warning(
            body="You need to provide your credentials to see QPU information", icon="⚠️"
        )

with tab2:
    st.header(body=":bar_chart: Job Results")

    col8, col9 = st.columns(2)
    if not st.session_state.service is None:

        with col8:
            available_qpus = [qpu.name for qpu in st.session_state.service.backends()]
            qpu_name = st.selectbox("QPU", available_qpus)
            jobs_list = [
                f"{job.primitive_id} - {job.job_id()}"
                for job in st.session_state.service.jobs(backend_name=qpu_name)
            ]
            jobs_dict = {
                f"{job.primitive_id} - {job.job_id()}": job
                for job in st.session_state.service.jobs(backend_name=qpu_name)
            }

            if len(jobs_list) > 0:
                selected_job = st.selectbox(label="Job", options=jobs_list)

                if jobs_dict[selected_job].primitive_id == "sampler":
                    sampler_job_result = st.session_state.service.job(
                        jobs_dict[selected_job].job_id()
                    ).result()
                    idx = st.selectbox(
                        label="Index",
                        options=[i for i in range(len(sampler_job_result))],
                    )
                    key = st.selectbox(
                        label="Measurements key",
                        options=sampler_job_result[idx].data.keys(),
                    )
                    counts = sampler_job_result[idx].data[key].get_counts()
                    num_shots = sampler_job_result[idx].data[key].num_shots
                    st.metric(label="Experiment shots", value=num_shots)
                elif selected_job.primitive_id == "estimator":
                    estimator_job_result = st.session_state.service.job(
                        jobs_dict[selected_job].job_id()
                    ).result()
                    col5, col6, col7 = st.columns(3)
                    with col5:
                        st.metric(
                            label="Expectation value",
                            value=estimator_job_result[0].data.evs,
                        )
                    with col6:
                        st.metric(
                            label="Standard deviation",
                            value=estimator_job_result[0].data.stds,
                        )
                    with col7:
                        st.metric(
                            label="Experiment shots",
                            value=estimator_job_result[0].metadata["shots"],
                        )
                with col9:
                    if jobs_dict[selected_job].primitive_id == "sampler" == "sampler":
                        st.header(body="Histogram")
                        st.pyplot(plot_histogram(data=counts, bar_labels=False))

            else:
                with col8:
                    st.warning(
                        body=f"There aren't job results available for {qpu_name}",
                        icon="⚠️",
                    )
    else:
        st.warning(
            body="You need to provide your credentials to see QPU information", icon="⚠️"
        )

with tab3:
    st.header(body=":computer: Quantum Circuit Error Analysis")

    if not st.session_state.service is None:

        col10, col11 = st.columns(2)

        with col10:
            available_qpus = [qpu.name for qpu in st.session_state.service.backends()]
            qpu_name = st.selectbox(label="Backend", options=available_qpus)
            backend = st.session_state.service.backend(name=qpu_name)
            optimization_level = st.number_input(
                label="Optimization level", min_value=0, max_value=3
            )
        with col11:
            layout_method = st.selectbox(
                label="Layout method", options=["trivial", "dense", "sabre"]
            )
            routing_method = st.selectbox(
                label="Routing method", options=["basic", "lookahead", "sabre", "none"]
            )
        initial_layout = None
        apply_custom_layout = st.toggle(label="Custom layout")
        if apply_custom_layout:
            initial_layout = st.multiselect(
                label="Qubits", options=[*range(qpu.num_qubits)]
            )

        file = st.file_uploader(label="Quantum Circuit QASM", type="json")

        if file is not None:
            qasm_str = json.load(file)
            qc = qasm3.loads(qasm_str)
            pm = generate_preset_pass_manager(
                backend=backend,
                optimization_level=optimization_level,
                initial_layout=initial_layout,
                layout_method=layout_method,
                routing_method=routing_method,
            )

            qc_transpiled = pm.run(qc)
            df_results = accumulated_errors(backend=backend, circuit=qc_transpiled)

            with st.expander("Quantum Circuit Image"):
                try:
                    buf = io.BytesIO()
                    fig = qc.draw(output="mpl", style="clifford")
                    fig.savefig(buf)
                    buf.seek(0)
                    img = Image.open(buf)
                    st.image(image=img)
                    buf = io.BytesIO()
                    fig = qc_transpiled.draw(output="mpl", style="clifford")
                    fig.savefig(buf)
                    buf.seek(0)
                    img = Image.open(buf)
                    st.image(image=img)
                except ValueError as _e:
                    st.error(body=_e)

            with st.expander("Quantum Circuit QASM Code"):
                st.code(qasm_str)

            with st.expander(label="Transpiled circuit metrics"):
                col12, col13, col14 = st.columns(3)
                col12.metric(label="Number of qubits", value=qc_transpiled.num_qubits)
                col13.metric(label="Depth", value=qc_transpiled.depth())
                col14.metric(label="Size", value=qc_transpiled.size())
                count_ops_dict = dict(qc_transpiled.count_ops())
                for idx, key in enumerate(count_ops_dict.keys()):
                    if idx % 3 == 0:
                        col12.metric(label=f"{key} count", value=count_ops_dict[key])
                    elif idx % 3 == 1:
                        col13.metric(label=f"{key} count", value=count_ops_dict[key])
                    elif idx % 3 == 2:
                        col14.metric(label=f"{key} count", value=count_ops_dict[key])
                st.divider()
                st.dataframe(df_results)

            with st.expander(label="Quantum Circuit Errors Plots"):
                col15, col16 = st.columns(2)
                with col15:
                    fig1 = px.bar(
                        data_frame=df_results,
                        y=[
                            "acc_two_qubit_error",
                            "acc_single_qubit_error",
                            "acc_readout_error",
                        ],
                        labels={
                            "index": "Quantum Circuit Index",
                            "value": "Total Accumalted Error",
                        },
                    )
                    st.plotly_chart(figure_or_data=fig1)
                with col16:
                    fig2 = px.bar(
                        data_frame=df_results,
                        y=[
                            "single_qubit_gate_count",
                            "two_qubit_gate_count",
                        ],
                        labels={
                            "index": "Quantum Circuit Index",
                            "value": "Total Gate Count",
                        },
                    )
                    st.plotly_chart(figure_or_data=fig2)
    else:
        st.warning(
            body="You need to provide your credentials to see QPU information", icon="⚠️"
        )
