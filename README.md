# ⚡ N-Way Set-Associative CPU Cache Simulator

A configurable N-way set-associative CPU cache simulator with Least Recently Used (LRU) replacement written in C++, paired with a Python synthetic memory-trace generator and an interactive Streamlit web frontend.

---

## Features

- **C++17 Cache Engine (`cache.hpp`, `cache.cpp`, `main.cpp`)**
  - Configurable number of sets, associativity (ways), and block size in bytes.
  - 64-bit address decoding into `[ tag | set index | block offset ]`.
  - Per-set LRU replacement policy.
  - Fast CLI execution with hit/miss statistics.
- **Synthetic Trace Generator (`generate_trace.py`)**
  - Generates 64-byte-aligned hex memory traces with a realistic mix of:
    - **60%** hot working-set accesses (temporal locality / LRU behavior)
    - **25%** sequential-ish scans (spatial locality)
    - **15%** random noise across a wider address range (eviction pressure)
- **Interactive Streamlit Frontend (`app.py`)**
  - Configure cache geometry with power-of-two guardrails.
  - Generate synthetic traces on the fly or upload custom `.trace` files.
  - View Hit/Miss KPIs, interactive Plotly charts, and trace previews.
  - Run automated **Parameter Sweeps** across set counts and associativities.

---

## Project Structure

```text
cache-simulator/
├── app.py               # Streamlit web frontend
├── cache.hpp            # Cache, CacheLine, and CacheStats declarations
├── cache.cpp            # Cache decoding and LRU simulation logic
├── main.cpp             # CLI entry point
├── generate_trace.py    # Synthetic hex trace generator
├── requirements.txt     # Python dependencies for Streamlit
├── packages.txt         # System dependencies (g++) for Streamlit Cloud
└── README.md            # Project documentation
```

---

## Quick Start (Local)

### Prerequisites
- A C++17-compatible compiler (`g++` or `clang++`)
- Python 3.9+

### 1. Run the Streamlit Web App (Recommended)

Install Python dependencies and launch the app (it automatically compiles `cache_sim` on first run):

```bash
pip install -r requirements.txt
streamlit run app.py
```

### 2. Run via Command Line (CLI)

Compile the C++ simulator:

```bash
g++ -O2 -std=c++17 main.cpp cache.cpp -o cache_sim
```

Generate a sample trace:

```bash
mkdir -p traces
python3 generate_trace.py --out traces/sample.trace --n 5000 --seed 42
```

Run the simulator:

```bash
./cache_sim traces/sample.trace [numSets] [associativity] [blockSizeBytes]
```

**Example:**
```bash
./cache_sim traces/sample.trace 64 4 64
```

**Sample Output:**
```text
--- 64 sets, 4-way, 64B blocks ---
Accesses:  5000
Hits:      3842
Misses:    1158
Hit rate:  76.84%
```

---

## Trace File Format

Trace files are plain text files containing one hexadecimal memory address per line (empty lines are ignored):

```text
0x00400000
0x00400040
0x10010000
```

---

## Architecture & Constraints

- **Address Breakdown:**
  - `offsetBits = log2(blockSizeBytes)`
  - `indexBits = log2(numSets)`
  - `tag = (address >> offsetBits) >> indexBits`
- **Power-of-Two Requirement:** Both `numSets` and `blockSizeBytes` must be powers of two; otherwise, the simulator throws `std::invalid_argument`.

---

## Deploying to Streamlit Community Cloud

1. Push all project files to a GitHub repository (add `cache_sim` to `.gitignore` so the binary is compiled natively on Linux).
2. Ensure `packages.txt` contains `g++` and `requirements.txt` lists `streamlit`, `pandas`, and `plotly`.
3. Go to [share.streamlit.io](https://share.streamlit.io), select your repository, set the main file path to `app.py`, and click **Deploy**.
