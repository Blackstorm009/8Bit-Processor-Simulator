"""
app.py - Streamlit entry point for the P01 8-bit processor simulator.

Run with:  streamlit run app.py

The page is organized as a four-step workflow in tabs:
  1. Edit & Assemble   - write or load a program, turn it into machine code
  2. Run & Results     - run it, watch the registers, read the final answer
  3. Memory & History  - look at memory cells and the step-by-step log
  4. Reference & Help  - instruction table and plain-English explanations

All processor, assembler and simulator logic lives in src/processor/.
"""
import streamlit as st

from src.components.code_editor import render_editor
from src.components.controls import render_controls
from src.components.dashboard import render_dashboard
from src.components.history_view import render_history
from src.components.machine_code import render_machine_code
from src.components.memory_view import render_memory
from src.components.results import render_results
from src.components.sidebar import instruction_reference_table, render_sidebar
from src.processor.simulator import Simulator

st.set_page_config(
    page_title="P01 · 8-bit Processor Simulator",
    page_icon="🖥️",
    layout="wide",
)

# Create the simulator once. Streamlit reruns this script on every click,
# so the object must live in session_state to keep its state between reruns.
if "sim" not in st.session_state:
    st.session_state["sim"] = Simulator()
sim: Simulator = st.session_state["sim"]

# ---------------------------------------------------------------- custom CSS theme
st.markdown(
    """
    <style>
    /* ===== P01 Professional Dark Theme ===== */

    /* Page background */
    .stApp {
        background-color: #0E1117;
    }

    /* Main content area */
    .main .block-container {
        padding-top: 1rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }

    /* Headings */
    h1, h2, h3, h4 {
        color: #FAFAFA;
        font-weight: 600;
    }

    h1 { font-size: 1.75rem; margin-bottom: 0.25rem; }
    h2 { font-size: 1.25rem; margin-top: 1.5rem; margin-bottom: 0.5rem; }
    h3 { font-size: 1.1rem; margin-top: 1.25rem; margin-bottom: 0.4rem; }

    /* Professional header card */
    .p01-header {
        background: linear-gradient(135deg, #1A1F2B 0%, #0E1117 100%);
        border: 1px solid #2A3040;
        border-radius: 12px;
        padding: 1.25rem 1.5rem;
        margin-bottom: 1.5rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.3);
    }
    .p01-title {
        margin: 0 0 0.25rem 0;
        font-size: 1.75rem;
        font-weight: 700;
        color: #FAFAFA;
        letter-spacing: -0.02em;
    }
    .p01-subtitle {
        margin: 0;
        color: #90A4AE;
        font-size: 0.95rem;
        font-weight: 400;
    }
    .p01-badges {
        display: flex;
        gap: 0.5rem;
        margin-top: 0.75rem;
        flex-wrap: wrap;
    }
    .p01-badge {
        background: #1E2535;
        border: 1px solid #2A3040;
        border-radius: 6px;
        padding: 0.25rem 0.75rem;
        font-size: 0.75rem;
        color: #B0BEC5;
        font-weight: 500;
    }
    .p01-badge.accent {
        background: #15202B;
        border-color: #4FC3F7;
        color: #4FC3F7;
    }

    /* Section cards */
    .p01-card {
        background: #1A1F2B;
        border: 1px solid #2A3040;
        border-radius: 10px;
        padding: 1.25rem;
        margin-bottom: 1rem;
    }
    .p01-card h3 {
        margin-top: 0;
        margin-bottom: 1rem;
        color: #FAFAFA;
        font-size: 1.1rem;
    }
    .p01-card-divider {
        height: 1px;
        background: #2A3040;
        margin: 1rem 0;
    }

    /* Status badges */
    .p01-status-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.5rem 1rem;
        border-radius: 8px;
        font-weight: 600;
        font-size: 0.9rem;
        margin-bottom: 0.75rem;
    }
    .p01-status-badge .dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        flex-shrink: 0;
    }
    .p01-status-ready   { background: #15202B; border: 1px solid #4FC3F7; color: #4FC3F7; }
    .p01-status-ready   .dot { background: #4FC3F7; box-shadow: 0 0 8px #4FC3F7; }
    .p01-status-running { background: #14281A; border: 1px solid #66BB6A; color: #66BB6A; }
    .p01-status-running .dot { background: #66BB6A; box-shadow: 0 0 8px #66BB6A; }
    .p01-status-paused  { background: #2D2510; border: 1px solid #FFA726; color: #FFA726; }
    .p01-status-paused  .dot { background: #FFA726; box-shadow: 0 0 8px #FFA726; }
    .p01-status-halted  { background: #14281A; border: 1px solid #66BB6A; color: #66BB6A; }
    .p01-status-halted  .dot { background: #66BB6A; box-shadow: 0 0 8px #66BB6A; }
    .p01-status-error   { background: #2D1515; border: 1px solid #EF5350; color: #EF5350; }
    .p01-status-error   .dot { background: #EF5350; box-shadow: 0 0 8px #EF5350; }
    .p01-status-empty   { background: #1E2535; border: 1px solid #78909C; color: #78909C; }
    .p01-status-empty   .dot { background: #78909C; }

    /* Metric cards */
    .p01-metric {
        background: #1E2535;
        border: 1px solid #2A3040;
        border-radius: 8px;
        padding: 0.75rem 1rem;
        text-align: center;
    }
    .p01-metric-value {
        font-size: 1.5rem;
        font-weight: 700;
        color: #FAFAFA;
        font-family: 'JetBrains Mono', 'Fira Code', monospace;
    }
    .p01-metric-label {
        font-size: 0.75rem;
        color: #90A4AE;
        margin-top: 0.25rem;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .p01-metric-caption {
        font-size: 0.7rem;
        color: #78909C;
        margin-top: 0.35rem;
        line-height: 1.3;
    }

    /* Results panel */
    .p01-results-panel {
        background: #1A1F2B;
        border: 1px solid #2A3040;
        border-radius: 10px;
        padding: 1.25rem;
    }
    .p01-result-item {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 0.6rem 0.85rem;
        border-radius: 6px;
        margin-bottom: 0.5rem;
        background: #1E2535;
        border: 1px solid #2A3040;
        transition: all 0.15s ease;
    }
    .p01-result-item.changed {
        border-color: #4FC3F7;
        background: #15202B;
    }
    .p01-result-item:last-child { margin-bottom: 0; }
    .p01-result-label {
        font-weight: 600;
        color: #FAFAFA;
        font-size: 0.9rem;
    }
    .p01-result-value {
        font-family: 'JetBrains Mono', 'Fira Code', monospace;
        font-size: 0.95rem;
        color: #4FC3F7;
        font-weight: 600;
    }
    .p01-result-detail {
        font-size: 0.75rem;
        color: #90A4AE;
    }
    .p01-result-item.changed .p01-result-detail {
        color: #66BB6A;
    }

    /* Button row caption */
    .p01-caption {
        font-size: 0.8rem;
        color: #90A4AE;
        margin-top: 0.5rem;
        text-align: center;
    }

    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 4px;
        background: #1A1F2B;
        border-radius: 8px;
        padding: 4px;
        border: 1px solid #2A3040;
    }
    .stTabs [data-baseweb="tab"] {
        background: transparent;
        border-radius: 6px;
        color: #90A4AE;
        font-weight: 500;
        padding: 0.5rem 1rem;
    }
    .stTabs [aria-selected="true"] {
        background: #1E2535;
        color: #4FC3F7;
        border: 1px solid #2A3040;
    }

    /* DataFrame styling */
    .stDataFrame {
        border: 1px solid #2A3040;
        border-radius: 8px;
        overflow: hidden;
    }

    /* Inputs */
    .stTextArea textarea {
        background: #1E2535 !important;
        border: 1px solid #2A3040 !important;
        color: #FAFAFA !important;
        border-radius: 8px !important;
    }
    .stSelectbox > div > div {
        background: #1E2535 !important;
        border: 1px solid #2A3040 !important;
        border-radius: 8px !important;
    }

    /* Buttons */
    .stButton > button {
        border-radius: 8px !important;
        font-weight: 500 !important;
        transition: all 0.15s ease !important;
    }
    .stButton > button[kind="primary"] {
        background: #4FC3F7 !important;
        border: none !important;
        color: #0E1117 !important;
    }
    .stButton > button[kind="primary"]:hover {
        background: #81D4FA !important;
    }
    .stButton > button[kind="secondary"] {
        background: #1E2535 !important;
        border: 1px solid #2A3040 !important;
        color: #FAFAFA !important;
    }
    .stButton > button[kind="secondary"]:hover {
        background: #2A3040 !important;
        border-color: #4FC3F7 !important;
    }
    .stButton > button:disabled {
        opacity: 0.4 !important;
    }

    /* Toast */
    .stToast {
        border-radius: 8px !important;
    }

    /* Progress bar */
    .stProgress > div > div > div {
        background: #4FC3F7 !important;
        border-radius: 4px !important;
    }

    /* Radio */
    .stRadio > div {
        gap: 1rem;
    }
    .stRadio label {
        color: #FAFAFA !important;
        font-weight: 500 !important;
    }

    /* Checkbox */
    .stCheckbox label {
        color: #FAFAFA !important;
    }

    /* Caption helper */
    .stCaption, .stMarkdown small {
        color: #90A4AE !important;
    }

    /* Info/Success/Warning/Error boxes */
    .stAlert {
        border-radius: 8px !important;
        border: none !important;
    }
    .stAlert[data-baseweb="notification"][kind="info"] {
        background: #15202B !important;
        border-left: 3px solid #4FC3F7 !important;
    }
    .stAlert[data-baseweb="notification"][kind="success"] {
        background: #14281A !important;
        border-left: 3px solid #66BB6A !important;
    }
    .stAlert[data-baseweb="notification"][kind="warning"] {
        background: #2D2510 !important;
        border-left: 3px solid #FFA726 !important;
    }
    .stAlert[data-baseweb="notification"][kind="error"] {
        background: #2D1515 !important;
        border-left: 3px solid #EF5350 !important;
    }

    /* Sidebar */
    .css-1d391kg, .css-1lcbmhc {
        background: #1A1F2B !important;
    }
    .stSidebar .stMarkdown h2, .stSidebar .stMarkdown h3 {
        color: #FAFAFA !important;
    }

    /* Expander */
    .stExpander {
        border: 1px solid #2A3040 !important;
        border-radius: 8px !important;
        background: #1E2535 !important;
    }
    .stExpander summary {
        color: #FAFAFA !important;
        font-weight: 600 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------- header
st.markdown(
    """
    <div class="p01-header">
      <h1 class="p01-title">P01 · 8-bit Processor Simulator</h1>
      <p class="p01-subtitle">Assembler &amp; Fetch-Decode-Execute Simulator</p>
      <div class="p01-badges">
        <span class="p01-badge">NUST Balochistan Campus</span>
        <span class="p01-badge">Computer Architecture &amp; Organization</span>
        <span class="p01-badge accent">Group 02</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

render_sidebar()

tab1, tab2, tab3, tab4 = st.tabs([
    "1 · Edit & Assemble",
    "2 · Run & Results",
    "3 · Memory & History",
    "4 · Reference & Help",
])

with tab1:
    render_editor(sim)
    render_machine_code(sim)

with tab2:
    render_controls(sim)
    render_dashboard(sim)
    render_results(sim)

with tab3:
    left, right = st.columns([1, 1])
    with left:
        render_memory(sim)
    with right:
        render_history(sim)

with tab4:
    st.subheader("Instruction reference")
    st.caption("Every opcode in the instruction set. Each instruction is two bytes: opcode, then operand.")
    st.dataframe(instruction_reference_table(), hide_index=True, height=420)

    st.subheader("How the processor works")
    st.markdown(
        """
        Every instruction takes one **cycle** of three micro-steps:

        1. **Fetch** — the processor reads the next two bytes from memory:
           the opcode (IR) and the operand (OPR), and moves forward (PC + 2).
        2. **Decode** — the opcode is looked up in the instruction table to
           find out what to do.
        3. **Execute** — the operation is performed on the accumulator,
           memory or the PC, and the flags are updated.

        The program stops when it reaches **HLT** or when the CPU meets an
        illegal opcode.
        """
    )

    st.subheader("The sample programs")
    st.markdown(
        """
        - **Addition** — takes two numbers from memory (5 and 3) and stores
          their sum, 8, in the label `result`.
        - **Multiplication by loop** — multiplies two numbers (4 and 6) by
          repeated addition, looping until the counter reaches 0. Answer: 24.
        - **Maximum of array** — scans five numbers and keeps the largest.
          For 12, 45, 7, 99, 23 the answer is 99.
        - **Sum of array** — adds the five numbers 10, 20, 30, 40, 50 using
          indexed addressing. Answer: 150.
        - **Count positive / negative** — looks at six signed numbers and
          counts the positive and negative ones (zero counts as neither).
          Answer: 3 positive, 2 negative.
        """
    )
