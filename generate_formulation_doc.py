"""
generate_formulation_doc.py
===========================
Creates a detailed Word document (.docx) that explains exactly how the
MTP project implements every step of the mathematical problem formulation —
with real code snippets, worked numeric examples, and annotated equations.

Run:  python generate_formulation_doc.py
Out:  Problem_Formulation_Explained.docx
"""

from docx import Document
from docx.shared import Pt, RGBColor, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import os

doc = Document()

# ─── Page margins ─────────────────────────────────────────────────────────────
section = doc.sections[0]
section.page_width  = Inches(8.5)
section.page_height = Inches(11)
section.left_margin   = Inches(1.0)
section.right_margin  = Inches(1.0)
section.top_margin    = Inches(1.0)
section.bottom_margin = Inches(1.0)

# ─── Colour constants ─────────────────────────────────────────────────────────
NAVY   = RGBColor(0x0D, 0x1B, 0x4B)
CYAN   = RGBColor(0x00, 0x7A, 0xCC)
DARK   = RGBColor(0x1A, 0x1A, 0x2E)
GRAY   = RGBColor(0x55, 0x55, 0x55)
BLACK  = RGBColor(0x00, 0x00, 0x00)
GREEN  = RGBColor(0x14, 0x6B, 0x3A)
RED    = RGBColor(0x8B, 0x00, 0x00)

# ─── Helper functions ─────────────────────────────────────────────────────────
def h1(text):
    p = doc.add_heading(text, level=1)
    p.runs[0].font.color.rgb = NAVY
    p.runs[0].font.size = Pt(18)
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after  = Pt(4)
    return p

def h2(text):
    p = doc.add_heading(text, level=2)
    p.runs[0].font.color.rgb = CYAN
    p.runs[0].font.size = Pt(14)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after  = Pt(3)
    return p

def h3(text):
    p = doc.add_heading(text, level=3)
    p.runs[0].font.color.rgb = DARK
    p.runs[0].font.size = Pt(12)
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after  = Pt(2)
    return p

def body(text, bold=False, color=None):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name = "Calibri"
    run.font.size = Pt(11)
    run.font.bold = bold
    if color:
        run.font.color.rgb = color
    p.paragraph_format.space_after = Pt(4)
    return p

def formula(text):
    """Display a math formula in a styled paragraph."""
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.5)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after  = Pt(6)
    run = p.add_run(text)
    run.font.name = "Courier New"
    run.font.size = Pt(11.5)
    run.font.bold = True
    run.font.color.rgb = DARK
    return p

def code_block(lines):
    """Add a shaded 'code' paragraph for each line."""
    for line in lines:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent   = Inches(0.4)
        p.paragraph_format.space_before  = Pt(0)
        p.paragraph_format.space_after   = Pt(0)
        run = p.add_run(line)
        run.font.name = "Courier New"
        run.font.size = Pt(10)
        run.font.color.rgb = GREEN
        # add grey background via paragraph shading
        pPr = p._p.get_or_add_pPr()
        shd = OxmlElement('w:shd')
        shd.set(qn('w:val'), 'clear')
        shd.set(qn('w:color'), 'auto')
        shd.set(qn('w:fill'), 'F2F2F2')
        pPr.append(shd)

def example_box(text):
    """Add a callout-style paragraph for worked examples."""
    p = doc.add_paragraph()
    p.paragraph_format.left_indent  = Inches(0.5)
    p.paragraph_format.right_indent = Inches(0.3)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after  = Pt(6)
    run = p.add_run("EXAMPLE: " + text)
    run.font.name = "Calibri"
    run.font.size = Pt(10.5)
    run.font.italic = True
    run.font.color.rgb = RED
    # light border left via XML (simple)
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    left = OxmlElement('w:left')
    left.set(qn('w:val'), 'single')
    left.set(qn('w:sz'), '12')
    left.set(qn('w:space'), '12')
    left.set(qn('w:color'), 'CC0000')
    pBdr.append(left)
    pPr.append(pBdr)

def bullet(text):
    p = doc.add_paragraph(style='List Bullet')
    run = p.add_run(text)
    run.font.name = "Calibri"
    run.font.size = Pt(11)
    p.paragraph_format.space_after = Pt(2)

def note(text):
    p = doc.add_paragraph()
    run = p.add_run("NOTE: " + text)
    run.font.name = "Calibri"
    run.font.size = Pt(10)
    run.font.italic = True
    run.font.color.rgb = GRAY
    p.paragraph_format.left_indent = Inches(0.3)
    p.paragraph_format.space_after = Pt(4)

def divider():
    doc.add_paragraph("─" * 75)

# ══════════════════════════════════════════════════════════════════════════════
#  COVER / TITLE
# ══════════════════════════════════════════════════════════════════════════════
title_p = doc.add_paragraph()
title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = title_p.add_run("Problem Formulation — Step-by-Step Explanation\n")
r.font.name = "Calibri"
r.font.size = Pt(22)
r.font.bold = True
r.font.color.rgb = NAVY

sub_p = doc.add_paragraph()
sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
sr = sub_p.add_run(
    "How the MTP Project Calculates Each Step:\n"
    "From Network Construction to Final Access Cost\n\n"
    "Project: A Cost-Optimization Approach of Placing Student Models in Edge Networks\n"
    "Published: IEEE WCCCT 2025  |  DOI: 10.1109/WCCCT65447.2025.11027982"
)
sr.font.name = "Calibri"
sr.font.size = Pt(12)
sr.font.italic = True
sr.font.color.rgb = GRAY

doc.add_page_break()

# ══════════════════════════════════════════════════════════════════════════════
#  SECTION 0: OVERVIEW
# ══════════════════════════════════════════════════════════════════════════════
h1("Overview")
body(
    "This document walks through every step of the mathematical problem formulation "
    "and shows exactly which lines of Python code implement it. "
    "By the end you will understand how a cost number on the final bar chart is computed "
    "from first principles — starting from the random graph, through request modelling, "
    "the ACF-SMP greedy algorithm, and the final expected access cost."
)
body("The calculation chain is:")
for step in [
    "Step 1 — Build the Edge Network Graph",
    "Step 2 — Assign the Teacher Node",
    "Step 3 — Model Request Demand per Node (Priority Weights)",
    "Step 4 — Compute Node Demand Weight w(u)",
    "Step 5 — Shortest-Path Distances via Dijkstra",
    "Step 6 — DAC Score per Candidate Node",
    "Step 7 — Greedy Gain Calculation (ACF-SMP Selection)",
    "Step 8 — Final Expected Access Cost C(S)",
    "Step 9 — Priority-Aware Scheduling & Wait Time",
    "Step 10 — Cost Improvement Calculation",
]:
    bullet(step)

doc.add_page_break()

# ══════════════════════════════════════════════════════════════════════════════
#  STEP 1: NETWORK GRAPH
# ══════════════════════════════════════════════════════════════════════════════
h1("Step 1 — Build the Edge Network Graph")

h2("Mathematical Definition")
body("The network is modelled as an undirected weighted graph:")
formula("G = (V, E, W)")
body("where:")
bullet("V = {v₀, v₁, …, v_{N-1}}  — N edge nodes (e.g. N = 20, 40, 60, 80)")
bullet("E ⊆ V × V                 — set of communication links")
bullet("W : E → ℝ⁺               — link weight (communication cost / latency)")
bullet("Each edge weight w(u,v) ∈ [1, 20] (random integer)")

h2("Implementation — network_env.py")
body("The code uses the Erdős-Rényi random graph model to create G:")
code_block([
    "# network_env.py  — class EdgeNetwork",
    "",
    "def _create_random_mesh_topology(self, prob):",
    "    while True:",
    "        G = nx.erdos_renyi_graph(self.num_nodes, prob)  # random mesh",
    "        if nx.is_connected(G):                           # keep only connected graphs",
    "            break",
    "",
    "    for i in G.nodes():",
    "        G.nodes[i]['compute_power'] = random.randint(10, 20)  # node attribute",
    "",
    "    for u, v in G.edges():",
    "        G.edges[u, v]['weight'] = random.randint(1, 20)       # link cost",
    "",
    "    return G",
])
note(
    "During experiments the connectivity probability is set to min(0.5, 12/N) so that "
    "larger networks stay mesh-like but not over-connected."
)

example_box(
    "N=20 nodes, connectivity_prob=min(0.5,12/20)=0.5. The code generates an Erdos-Renyi "
    "graph, checks it is connected, then assigns random link weights in [1,20]. "
    "For N=80 the probability drops to 0.15 (= 12/80)."
)

# ══════════════════════════════════════════════════════════════════════════════
#  STEP 2: TEACHER NODE
# ══════════════════════════════════════════════════════════════════════════════
h1("Step 2 — Assign the Teacher Model Node")

h2("Mathematical Definition")
body(
    "A single high-accuracy Teacher model is deployed at a fixed node T ∈ V. "
    "The Teacher is always reachable but typically incurs a higher access cost due to "
    "its remote (centralised) location."
)
formula("T ∈ V   (one fixed node, excluded from student placement)")

h2("Implementation")
code_block([
    "# scenario1_sweep.py — inside run_one(N, k, seed)",
    "",
    "teacher_node = random.randint(0, N - 1)   # random node chosen as teacher",
    "",
    "# During algorithms, teacher is always excluded from candidate list:",
    "candidates = [n for n in nodes if n != teacher_node]",
])
note(
    "The teacher node is chosen randomly per simulation run so that results are "
    "not biased towards any particular graph position."
)

# ══════════════════════════════════════════════════════════════════════════════
#  STEP 3: REQUEST MODEL
# ══════════════════════════════════════════════════════════════════════════════
h1("Step 3 — Request Demand Model and Priority Tiers")

h2("Mathematical Definition")
body(
    "Each non-teacher node u ∈ V\\{T} generates inference requests from IoT devices. "
    "Requests are classified into Q = 5 subscription tiers:"
)
formula("Tiers = { Diamond, Platinum, Gold, Silver, Free }")
body("Each tier carries a priority weight p(t):")

rows = [
    ("Diamond",  "p = 5", "CRITICAL  (served first)"),
    ("Platinum", "p = 4", "ULTRA_HIGH"),
    ("Gold",     "p = 3", "HIGH"),
    ("Silver",   "p = 2", "MEDIUM"),
    ("Free",     "p = 1", "LOW  (served last)"),
]
table = doc.add_table(rows=1, cols=3)
table.style = 'Table Grid'
hdr = table.rows[0].cells
hdr[0].text = "Tier"
hdr[1].text = "Priority Weight p(t)"
hdr[2].text = "Service Level"
for hcell in hdr:
    for run in hcell.paragraphs[0].runs:
        run.font.bold = True
for tier, pw, sl in rows:
    r = table.add_row().cells
    r[0].text = tier; r[1].text = pw; r[2].text = sl
doc.add_paragraph()   # spacing

h2("Two Workload Scenarios")
h3("Scenario 1 — Fixed Load")
formula("r(u, t) = 4  for every node u and every tier t  (total 20 req/node)")
body("All nodes generate exactly 4 requests per tier, giving a uniform, balanced workload.")

h3("Scenario 2 — Variable Load")
formula("r_total(u) ~ Uniform[10, 20]  (different per node)")
body(
    "The total request count for node u is drawn from U[10,20]. "
    "The requests are then split evenly across tiers; any remainder is given to "
    "higher-priority tiers first."
)

h2("Implementation — scenario1_sweep.py")
code_block([
    "PRIORITY_MAP = {",
    "    'Diamond':  {'priority_level': 1, 'weight': 5},",
    "    'Platinum': {'priority_level': 2, 'weight': 4},",
    "    'Gold':     {'priority_level': 3, 'weight': 3},",
    "    'Silver':   {'priority_level': 4, 'weight': 2},",
    "    'Free':     {'priority_level': 5, 'weight': 1},",
    "}",
    "",
    "FIXED_REQUESTS  = 20          # Scenario 1",
    "REQUESTS_PER_TIER = 20 // 5  # = 4  requests per tier",
])
note(
    "The insurance.csv dataset assigns each real-world record to a tier based on "
    "age, BMI, smoker status, and charge amount. These real user profiles provide "
    "realistic query sizes (data_size_kb) used later in the scheduler."
)

# ══════════════════════════════════════════════════════════════════════════════
#  STEP 4: NODE DEMAND WEIGHT
# ══════════════════════════════════════════════════════════════════════════════
h1("Step 4 — Node Demand Weight w(u)")

h2("Mathematical Definition")
body(
    "The priority-weighted demand of node u aggregates all its requests across tiers, "
    "giving higher-priority tiers more influence in placement decisions:"
)
formula("w(u) = Σ_{t ∈ Tiers}  p(t) × r(u, t)           … (Equation 1)")

body("Expanding for Scenario 1 (4 requests per tier per node):")
formula("w(u) = 5×4 + 4×4 + 3×4 + 2×4 + 1×4 = 20+16+12+8+4 = 60")

h2("Implementation — scenario1_sweep.py")
code_block([
    "# Inside run_one(N, k, seed):",
    "",
    "base_weight = sum(PRIORITY_MAP[t]['weight'] * REQUESTS_PER_TIER",
    "                  for t in SUBSCRIPTION_ORDER)   # = 60 for Scenario 1",
    "",
    "# Poisson-noised weight gives each node a slightly different pull:",
    "node_weights = {",
    "    n: max(10, int(np.random.poisson(base_weight)))",
    "    for n in range(N)",
    "}",
    "# Result: node_weights[n] ≈ 60  (varies slightly due to Poisson noise)",
])

example_box(
    "For N=20, Scenario 1: every node gets w(u) drawn from Poisson(60). "
    "One run might give: {0:58, 1:63, 2:61, 3:55, …}. "
    "A node with w=63 pulls student models slightly closer than one with w=55."
)

note(
    "In custom_run.py the user can directly supply REQUESTS_PER_NODE = {node_id: count} "
    "where count is the raw number (no tier breakdown). This simpler form is used "
    "for debugging and demonstration."
)

# ══════════════════════════════════════════════════════════════════════════════
#  STEP 5: SHORTEST PATH DISTANCES (DIJKSTRA)
# ══════════════════════════════════════════════════════════════════════════════
h1("Step 5 — Shortest-Path Distance d(u, v) via Dijkstra")

h2("Mathematical Definition")
formula("d(u, v) = cost of shortest weighted path from node u to node v in G")
body(
    "This is the key network distance metric. All cost calculations use this "
    "shortest-path distance, not Euclidean or hop-count distance."
)

h2("Implementation — algorithms.py")
body("Distances are pre-computed once for all candidates before the greedy loop:")
code_block([
    "# algorithms.py — run_acf_smp()",
    "",
    "# 1. All distances FROM teacher to every node:",
    "teacher_paths = dict(nx.single_source_dijkstra_path_length(",
    "                         G, teacher_node, weight='weight'))",
    "",
    "# 2. All distances FROM every candidate c TO every user u:",
    "cand_dist = {}",
    "for c in candidates:",
    "    paths = dict(nx.single_source_dijkstra_path_length(G, c, weight='weight'))",
    "    cand_dist[c] = paths",
    "# cand_dist[c][u] = d(c, u)",
])
note(
    "nx.single_source_dijkstra_path_length runs one Dijkstra from each source node. "
    "For N=80 this is 80 Dijkstra calls — O(N × (N+E) log N) total pre-computation."
)

example_box(
    "Suppose G has 20 nodes. After Dijkstra from teacher node 7: "
    "{0:45, 1:30, 2:18, 3:61, …, 19:27}. "
    "And from candidate node 3: cand_dist[3] = {0:12, 1:8, 2:15, …}. "
    "These distances feed directly into the gain formula."
)

# ══════════════════════════════════════════════════════════════════════════════
#  STEP 6: DAC SCORE
# ══════════════════════════════════════════════════════════════════════════════
h1("Step 6 — DAC Score: Weighted Distance of a Candidate Node")

h2("Mathematical Definition")
body(
    "The DAC (Demand-weighted Access Cost) score for candidate node m measures how "
    "costly it would be if ALL traffic went directly to m:"
)
formula("DAC(m) = Σ_{u ∈ V\\{T}}  w(u) × d(m, u)           … (Equation 2)")
body("A low DAC means m is centrally located relative to demand — a good placement choice.")

h2("Implementation — algorithms.py")
code_block([
    "# algorithms.py — calculate_dac()",
    "",
    "def calculate_dac(self, node, request_weights=None, exclude_nodes=None):",
    "    G = self.network.graph",
    "    path_lengths = nx.single_source_dijkstra_path_length(G, node, weight='weight')",
    "    total_dac = 0",
    "    for target, length in path_lengths.items():",
    "        if target in exclude_nodes: continue        # skip teacher",
    "        if target not in request_weights: continue  # only demand nodes",
    "        weight = request_weights[target]            # w(u)",
    "        total_dac += length * weight               # d(m,u) × w(u)",
    "    return total_dac",
])

example_box(
    "N=5 toy example. request_weights = {1:60, 2:60, 3:60, 4:60}, teacher=0. "
    "For candidate m=2: distances are d(2,1)=8, d(2,3)=5, d(2,4)=12. "
    "DAC(2) = 60×8 + 60×5 + 60×12 = 480+300+720 = 1500. "
    "If DAC(3)=1200 and DAC(2)=1500, node 3 is the better first placement."
)

note(
    "The DAC score is used in custom_run.py to show the user the sorted candidate "
    "table. The ACF-SMP algorithm itself uses the GAIN metric below, which is "
    "a marginal improvement version of DAC."
)

# ══════════════════════════════════════════════════════════════════════════════
#  STEP 7: ACF-SMP GAIN & GREEDY SELECTION
# ══════════════════════════════════════════════════════════════════════════════
h1("Step 7 — Greedy Gain Calculation and ACF-SMP Node Selection")

h2("Mathematical Definition")
body(
    "ACF-SMP places k student models one at a time. In each round r, it evaluates "
    "every remaining candidate c and computes the marginal cost reduction (GAIN) "
    "that would result from adding c to the current student set S:"
)
formula("gain(c) = α × Σ_u  w(u) × max(0,  d_old(u) − d(u, c))   … (Equation 3)")
body("where:")
bullet("α = 0.8  — fraction of traffic that goes to the nearest student model")
bullet("d_old(u) = current best distance from user u to any already-placed student")
bullet("          (= d(u, T) in Round 1, because no students are placed yet)")
bullet("d(u, c)  = Dijkstra distance from user u to candidate c")
bullet("max(0, …) ensures we only count reductions, not increases")
body("The algorithm selects:")
formula("c* = argmax_c  gain(c)     then  S ← S ∪ {c*}")
body("After selecting c*, d_old(u) is updated:")
formula("d_old(u) ← min( d_old(u),  d(u, c*) )   ∀u")
body("This is repeated k times to produce the final student placement set S.")

h2("Implementation — algorithms.py  run_acf_smp()")
code_block([
    "# Initialise: no students placed yet → d_old = infinity",
    "current_best_dist = {u: float('inf') for u in user_nodes}",
    "",
    "selected  = []",
    "remaining = set(candidates)",
    "",
    "for _ in range(k):                              # one round per student",
    "    best_candidate, best_gain = None, -inf",
    "",
    "    for c in remaining:                         # try every candidate",
    "        gain = 0.0",
    "        for u in user_nodes:",
    "            new_d = cand_dist[c].get(u, inf)    # d(u, c)",
    "            old_d = current_best_dist[u]",
    "            if old_d == inf:                     # first round: use teacher dist",
    "                old_d = teacher_paths.get(u, 0)",
    "            if new_d < current_best_dist[u]:     # only if c is closer",
    "                gain += get_w(u) * rate * (old_d - new_d)   # Equation 3",
    "",
    "        if gain > best_gain:",
    "            best_gain, best_candidate = gain, c",
    "",
    "    # Commit the winner",
    "    for u in user_nodes:",
    "        d_new = cand_dist[best_candidate].get(u, inf)",
    "        if d_new < current_best_dist[u]:",
    "            current_best_dist[u] = d_new        # update d_old",
    "",
    "    selected.append(best_candidate)",
    "    remaining.remove(best_candidate)",
])

example_box(
    "ROUND 1 (first student, N=5, α=0.8): d_old(u)=d(u,Teacher) for all u. "
    "gain(m=2) = 0.8×[60×max(0,45−8) + 60×max(0,30−5) + …] ← big reduction. "
    "gain(m=4) = 0.8×[60×max(0,45−38) + …] ← smaller reduction. "
    "m=2 has highest gain → c*=2 selected. "
    "ROUND 2: d_old updates, e.g. d_old(1) = min(inf, d(1,2)) = 8. "
    "Repeat until k students selected."
)

# ══════════════════════════════════════════════════════════════════════════════
#  STEP 8: FINAL TOTAL ACCESS COST
# ══════════════════════════════════════════════════════════════════════════════
h1("Step 8 — Final Expected Access Cost C(S)")

h2("Mathematical Definition")
body("After placement S = {s₁, s₂, …, sₖ} is determined, the total cost is:")
formula("cost(u, S) = w(u) × [ α × d(u, s*(u))  +  (1-α) × d(u, T) ]   … (Equation 4)")
formula("C(S) = Σ_{u ∈ V\\{T}}  cost(u, S)                               … (Equation 5)")
body("where:")
bullet("s*(u) = argmin_{s ∈ S} d(u, s)  — nearest student to user u")
bullet("α = 0.8   → 80% of traffic routed to student, 20% falls back to teacher")
bullet("The teacher term (1-α)×d(u,T) accounts for requests the student cannot satisfy")

h2("Implementation — algorithms.py  calculate_total_cost()")
code_block([
    "def calculate_total_cost(self, student_models, teacher_node, rate, request_weights):",
    "    G = self.network.graph",
    "    total_cost = 0",
    "",
    "    teacher_paths = nx.single_source_dijkstra_path_length(G, teacher_node, weight='weight')",
    "",
    "    for user in G.nodes():",
    "        dist_teacher = teacher_paths[user]            # d(u, T)",
    "",
    "        dist_student = float('inf')",
    "        for student in student_models:                # find nearest student s*(u)",
    "            d = nx.shortest_path_length(G, user, student, weight='weight')",
    "            if d < dist_student:",
    "                dist_student = d",
    "",
    "        # Equation 4: expected cost per unit demand",
    "        expected_cost = dist_student * rate + dist_teacher * (1 - rate)",
    "",
    "        # Apply demand weight w(u)",
    "        weight = request_weights.get(user, 1) if request_weights else 1",
    "        total_cost += expected_cost * weight          # Equation 5",
    "",
    "    return total_cost",
])

example_box(
    "User node u=1, nearest student s*=2, d(1,2)=8. Teacher T=0, d(1,0)=45. "
    "α=0.8, w(1)=60. "
    "cost(1,S) = 60 × [0.8×8 + 0.2×45] = 60 × [6.4 + 9.0] = 60 × 15.4 = 924. "
    "Repeat for all nodes, sum them → C(S)."
)

# ══════════════════════════════════════════════════════════════════════════════
#  STEP 9: PRIORITY SCHEDULER
# ══════════════════════════════════════════════════════════════════════════════
h1("Step 9 — Priority-Aware Scheduling and Wait Time (PSA)")

h2("Mathematical Definition")
body(
    "After placement, each student model node runs a Priority Scheduler (PSA). "
    "Requests within the same model are served in tier order:"
)
formula("Process order: Diamond → Platinum → Gold → Silver → Free")
formula("wait(r) = start_time(r) − arrival_time(r)           … (Equation 6)")
formula("W(t) = (1/|R_t|) × Σ_{r ∈ R_t}  wait(r)            … (Equation 7)")
body("Property guaranteed by PSA: W(Diamond) < W(Platinum) < W(Gold) < W(Silver) < W(Free)")

h2("Implementation — priority_scheduler.py")
code_block([
    "class Request:",
    "    def __lt__(self, other):                    # min-heap comparison",
    "        return self.priority_level < other.priority_level  # lower=higher urgency",
    "",
    "class PriorityScheduler:",
    "    PROCESSING_RATE_KB_PER_SEC = 500            # model capacity",
    "",
    "    def process_all(self):",
    "        current_time = 0.0",
    "        while self.queue:",
    "            req = heapq.heappop(self.queue)     # get highest-priority request",
    "            req.start_time  = max(current_time, req.arrival_time)",
    "            processing_time = req.data_size_kb / 500  # time to process",
    "            req.finish_time = req.start_time + processing_time",
    "            current_time    = req.finish_time",
    "            self.processed.append(req)",
    "",
    "    def get_stats(self):",
    "        # Returns: { tier: {'count': n, 'avg_wait_sec': x} }",
    "        for req in self.processed:",
    "            tier_stats[req.subscription]['total_wait'] += req.wait_time()",
    "        # avg_wait = total_wait / count   (Equation 7)",
])

example_box(
    "3 requests arrive at model node: Diamond(d_size=80KB, arrival=0.0), "
    "Free(d_size=50KB, arrival=0.01), Gold(d_size=60KB, arrival=0.02). "
    "Priority order → Diamond served first. "
    "Diamond: start=0.0, process=0.16s, finish=0.16s, wait=0.0s. "
    "Gold: start=0.16, process=0.12s, wait=0.16-0.02=0.14s. "
    "Free: start=0.28, process=0.10s, wait=0.28-0.01=0.27s. "
    "Result: W(Diamond)=0.0 < W(Gold)=0.14 < W(Free)=0.27. Priority guarantee holds."
)

# ══════════════════════════════════════════════════════════════════════════════
#  STEP 10: IMPROVEMENT METRIC
# ══════════════════════════════════════════════════════════════════════════════
h1("Step 10 — Cost Improvement Calculation")

h2("Mathematical Definition")
body(
    "To compare ACF-SMP against the Random baseline (R-SMP), the percentage "
    "improvement in total expected access cost is computed:"
)
formula("Improvement(%) = (C_Random − C_ACF) / C_Random × 100   … (Equation 8)")
body("A positive value means ACF-SMP is cheaper than random placement.")

h2("Implementation — scenario1_sweep.py")
code_block([
    "# After averaging over RUNS_PER_COMBO = 50 simulation runs:",
    "",
    "avg_acf = np.mean(run_acf)          # average C(S_ACF) over 50 runs",
    "avg_rnd = np.mean(run_rnd)          # average C(S_Random) over 50 runs",
    "improv  = ((avg_rnd - avg_acf) / avg_rnd) * 100   # Equation 8",
    "",
    "# This 'improv' value is printed in the console and annotated on the bar chart.",
])

example_box(
    "N=40, k=6, one experiment: "
    "avg_acf=34,210  avg_rnd=42,580. "
    "Improvement = (42580-34210)/42580 × 100 = 8370/42580 × 100 ≈ 19.7%. "
    "This means ACF-SMP reduced average client access cost by ~19.7% vs random placement."
)

# ══════════════════════════════════════════════════════════════════════════════
#  SECTION: FULL CALCULATION CHAIN SUMMARY
# ══════════════════════════════════════════════════════════════════════════════
doc.add_page_break()
h1("Full Calculation Chain — Summary Table")

body(
    "The table below shows, for each step, the equation used, "
    "the file that implements it, and the variable/function name in code."
)

col_names = ["Step", "What is computed", "Formula", "Code location", "Key variable"]
data_rows = [
    ("1", "Network graph",           "G = (V, E, W)",                     "network_env.py",      "EdgeNetwork.graph"),
    ("2", "Teacher node",            "T ∈ V",                              "scenario1_sweep.py",  "teacher_node"),
    ("3", "Request counts",          "r(u,t) per tier",                    "scenario1_sweep.py",  "REQUESTS_PER_TIER, tier_pool"),
    ("4", "Node demand weight",      "w(u) = Σ p(t)·r(u,t)",              "scenario1_sweep.py",  "node_weights[n]"),
    ("5", "Dijkstra distances",      "d(u,v) = shortest path",             "algorithms.py",       "cand_dist, teacher_paths"),
    ("6", "DAC score",               "DAC(m) = Σ w(u)·d(m,u)",            "algorithms.py",       "calculate_dac()"),
    ("7", "Greedy gain & selection", "gain(c) = α·Σ w(u)·max(0,Δd)",      "algorithms.py",       "run_acf_smp()"),
    ("8", "Total access cost",       "C(S) = Σ w(u)·[α·d_s+(1-α)·d_T]",  "algorithms.py",       "calculate_total_cost()"),
    ("9", "PSA wait times",          "W(t) = mean wait in tier t",         "priority_scheduler.py","PriorityScheduler.process_all()"),
    ("10","Cost improvement",        "(C_rnd−C_acf)/C_rnd×100",            "scenario1_sweep.py",  "improv"),
]

tbl = doc.add_table(rows=1, cols=5)
tbl.style = 'Table Grid'
hdr_cells = tbl.rows[0].cells
for i, col in enumerate(col_names):
    hdr_cells[i].text = col
    for run in hdr_cells[i].paragraphs[0].runs:
        run.font.bold = True
        run.font.size = Pt(10)

for row_data in data_rows:
    r = tbl.add_row().cells
    for i, val in enumerate(row_data):
        r[i].text = val
        for run in r[i].paragraphs[0].runs:
            run.font.size = Pt(9.5)

doc.add_paragraph()

# ══════════════════════════════════════════════════════════════════════════════
#  SECTION: NOTATION REFERENCE
# ══════════════════════════════════════════════════════════════════════════════
h1("Notation Reference")

notations = [
    ("G = (V, E, W)", "Edge network graph"),
    ("N",             "Number of nodes |V|"),
    ("T",             "Teacher model node"),
    ("S",             "Set of placed student models, |S| = k"),
    ("k",             "Number of student models to place"),
    ("d(u, v)",       "Dijkstra shortest-path distance from u to v"),
    ("w(u)",          "Priority-weighted demand of node u"),
    ("r(u, t)",       "Requests from node u in tier t"),
    ("p(t)",          "Priority weight of tier t"),
    ("α",             "Traffic split to student model (= 0.8)"),
    ("s*(u)",         "Nearest student to node u"),
    ("d_old(u)",      "Current best student distance from u (before this round)"),
    ("gain(c)",       "Marginal cost reduction from placing student at c"),
    ("cost(u, S)",    "Expected access cost for node u given placement S"),
    ("C(S)",          "Total expected access cost for placement S"),
    ("W(t)",          "Average wait time for tier t in priority scheduler"),
]

nt = doc.add_table(rows=1, cols=2)
nt.style = 'Table Grid'
nt.rows[0].cells[0].text = "Symbol"
nt.rows[0].cells[1].text = "Definition"
for hcell in nt.rows[0].cells:
    for run in hcell.paragraphs[0].runs:
        run.font.bold = True
for sym, defn in notations:
    r = nt.add_row().cells
    r[0].text = sym; r[1].text = defn
    r[0].paragraphs[0].runs[0].font.name = "Courier New"
    r[0].paragraphs[0].runs[0].font.size = Pt(10)

doc.add_paragraph()

# ══════════════════════════════════════════════════════════════════════════════
#  SAVE
# ══════════════════════════════════════════════════════════════════════════════
out_path = os.path.join(os.path.dirname(__file__), "Problem_Formulation_Explained.docx")
doc.save(out_path)
print("Saved: " + out_path)
