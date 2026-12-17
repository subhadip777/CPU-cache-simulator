import re
import subprocess
import tempfile
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from generate_trace import generate

st.set_page_config(page_title="CPU Cache Simulator", page_icon="⚡", layout="wide")

APP_DIR = Path(__file__).resolve().parent
BINARY_PATH = Path("/tmp/cache_sim")


@st.cache_resource
def compile_simulator() -> str:
    """Compile the C++ simulator once per container lifecycle."""
    if not BINARY_PATH.exists():
        result = subprocess.run(
            ["g++", "-O2", "-std=c++17", "main.cpp", "cache.cpp", "-o", str(BINARY_PATH)],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise RuntimeError(f"Compilation failed:\n{result.stderr}")
    return str(BINARY_PATH)


def run_simulation(binary: str, trace_path: str, num_sets: int, assoc: int, block_size: int) -> dict:
    """Invoke the C++ binary and parse its stdout."""
    proc = subprocess.run(
        [binary, trace_path, str(num_sets), str(assoc), str(block_size)],
        capture_output=True,
        text=True,
        check=True,
    )
    out = proc.stdout
    accesses = int(re.search(r"Accesses:\s+(\d+)", out).group(1))
    hits = int(re.search(r"Hits:\s+(\d+)", out).group(1))
    misses = int(re.search(r"Misses:\s+(\d+)", out).group(1))
    hit_rate = float(re.search(r"Hit rate:\s+([\d.]+)%", out).group(1))
    return {
        "accesses": accesses,
        "hits": hits,
        "misses": misses,
        "hit_rate": hit_rate,
        "miss_rate": 100.0 - hit_rate,
    }


# --- Compile C++ backend ---
try:
    sim_binary = compile_simulator()
except Exception as e:
    st.error(str(e))
    st.stop()

# --- Header ---
st.title("⚡ N-Way Set-Associative Cache Simulator")
st.caption("C++ LRU cache engine with interactive workload generation and parameter sweeps.")

# --- Sidebar Controls ---
with st.sidebar:
    st.header("Cache Architecture")
    num_sets = st.select_slider("Number of Sets", options=[1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024], value=64)
    associativity = st.select_slider("Associativity (Ways)", options=[1, 2, 4, 8, 16, 32], value=4)
    block_size = st.select_slider("Block Size (Bytes)", options=[16, 32, 64, 128, 256], value=64)

    total_bytes = num_sets * associativity * block_size
    st.info(f"**Total Cache Capacity:** {total_bytes / 1024:.2f} KB ({total_bytes:,} B)")

    st.divider()
    st.header("Memory Trace")
    trace_mode = st.radio("Trace Source", ["Synthetic Generator", "Upload .trace File"])

    trace_text = None
    if trace_mode == "Synthetic Generator":
        n_accesses = st.slider("Number of Accesses", 500, 50000, 5000, step=500)
        seed = st.number_input("Random Seed", value=42, step=1)
        trace_text = "\n".join(generate(n_accesses, int(seed))) + "\n"
    else:
        uploaded = st.file_uploader("Upload hex trace (one address per line)", type=["trace", "txt"])
        if uploaded:
            trace_text = uploaded.read().decode("utf-8")

if not trace_text:
    st.warning("Upload a trace file or switch to the Synthetic Generator to run a simulation.")
    st.stop()

# Write trace to a temp file for the C++ CLI
with tempfile.NamedTemporaryFile("w", suffix=".trace", delete=False) as tmp:
    tmp.write(trace_text)
    tmp_path = tmp.name

tab_single, tab_sweep = st.tabs(["Single Run Analysis", "Parameter Sweep"])

# --- Tab 1: Single Run ---
with tab_single:
    stats = run_simulation(sim_binary, tmp_path, num_sets, associativity, block_size)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Hit Rate", f"{stats['hit_rate']:.2f}%")
    c2.metric("Miss Rate", f"{stats['miss_rate']:.2f}%")
    c3.metric("Hits", f"{stats['hits']:,}")
    c4.metric("Misses", f"{stats['misses']:,}")

    col_chart, col_preview = st.columns([2, 1])
    with col_chart:
        fig = px.pie(
            names=["Hits", "Misses"],
            values=[stats["hits"], stats["misses"]],
            hole=0.55,
            color_discrete_sequence=["#00CC96", "#EF553B"],
            title="Hit vs. Miss Breakdown",
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_preview:
        st.subheader("Trace Preview")
        preview_lines = trace_text.splitlines()[:15]
        st.code("\n".join(preview_lines), language="text")

# --- Tab 2: Parameter Sweep ---
with tab_sweep:
    st.write("Compare hit rates across associativities while holding block size constant.")
    if st.button("Run Sweep", type="primary"):
        rows = []
        set_options = [8, 16, 32, 64, 128]
        way_options = [1, 2, 4, 8, 16]
        with st.spinner("Running C++ simulations..."):
            for s in set_options:
                for w in way_options:
                    res = run_simulation(sim_binary, tmp_path, s, w, block_size)
                    rows.append({
                        "Sets": s,
                        "Associativity": f"{w}-way",
                        "Cache Size (KB)": (s * w * block_size) / 1024,
                        "Hit Rate (%)": res["hit_rate"],
                    })
        df = pd.DataFrame(rows)
        fig_sweep = px.line(
            df,
            x="Sets",
            y="Hit Rate (%)",
            color="Associativity",
            markers=True,
            log_x=True,
            title=f"Hit Rate vs. Number of Sets ({block_size}B Blocks)",
        )
        st.plotly_chart(fig_sweep, use_container_width=True)
        st.dataframe(df, use_container_width=True)