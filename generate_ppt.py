"""
generate_ppt.py
Generates a professional PowerPoint presentation for the MTP project:
"A Cost-Optimization Approach of Placing Student Models in Edge Networks"

Run:  python generate_ppt.py
Output: MTP_Presentation.pptx
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
import os

# ─── Colour Palette ──────────────────────────────────────────────────────────
DARK_BG    = RGBColor(0x0D, 0x1B, 0x2A)   # very dark navy
ACCENT     = RGBColor(0x00, 0xB4, 0xD8)   # vivid cyan
ACCENT2    = RGBColor(0x90, 0xE0, 0xEF)   # light cyan
WHITE      = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT_GRAY = RGBColor(0xCC, 0xD6, 0xE0)
GOLD       = RGBColor(0xFF, 0xC3, 0x00)
GREEN      = RGBColor(0x2E, 0xCC, 0x71)
CARD_BG    = RGBColor(0x16, 0x2A, 0x3E)   # slightly lighter than DARK_BG

IMG_DIR = os.path.join(os.path.dirname(__file__), "images")

# ─── Helper Functions ─────────────────────────────────────────────────────────
def add_filled_rect(slide, l, t, w, h, color):
    shape = slide.shapes.add_shape(1, Inches(l), Inches(t), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    return shape

def add_text_box(slide, text, l, t, w, h, font_size, color=WHITE,
                  bold=False, italic=False, align=PP_ALIGN.LEFT, wrap=True):
    txb = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    txb.word_wrap = wrap
    tf = txb.text_frame
    tf.word_wrap = wrap
    para = tf.paragraphs[0]
    para.alignment = align
    run = para.add_run()
    run.text = text
    run.font.size = Pt(font_size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.italic = italic
    run.font.name = "Calibri"
    return txb

def set_slide_bg(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color

def add_image_safe(slide, path, l, t, w, h):
    """Add image if file exists, else add a placeholder box."""
    if os.path.exists(path):
        slide.shapes.add_picture(path, Inches(l), Inches(t), Inches(w), Inches(h))
    else:
        box = add_filled_rect(slide, l, t, w, h, CARD_BG)
        add_text_box(slide, f"[Image: {os.path.basename(path)}]",
                     l+0.1, t+h/2-0.2, w-0.2, 0.4, 9, LIGHT_GRAY,
                     align=PP_ALIGN.CENTER)

def add_section_header(slide, title):
    """Accent bar + big title for section slides."""
    add_filled_rect(slide, 0, 0, 10, 7.5, DARK_BG)
    add_filled_rect(slide, 0, 2.8, 10, 0.08, ACCENT)           # horizontal rule
    add_text_box(slide, title, 0.5, 2.2, 9, 1.0, 44, ACCENT,
                 bold=True, align=PP_ALIGN.CENTER)
    add_filled_rect(slide, 4.5, 0.3, 0.06, 6.9, ACCENT2)       # vertical accent bar (decorative)

def slide_bg_with_header(slide, title, subtitle=None):
    """Dark background + top cyan bar + title."""
    set_slide_bg(slide, DARK_BG)
    add_filled_rect(slide, 0, 0, 10, 1.1, ACCENT)
    add_text_box(slide, title, 0.3, 0.15, 9.4, 0.8, 22, DARK_BG,
                 bold=True, align=PP_ALIGN.LEFT)
    if subtitle:
        add_text_box(slide, subtitle, 0.3, 1.2, 9.4, 0.4, 13, ACCENT2,
                     align=PP_ALIGN.LEFT)

def bullet_items(slide, items, l, t, w, fs=14, color=LIGHT_GRAY,
                 bullet_char="▶ ", spacing_after=6):
    """Add a list of bullet items as separate text boxes stacked vertically."""
    line_h = (fs * 1.6) / 72       # approx inches per line
    for i, item in enumerate(items):
        text = f"{bullet_char}{item}"
        txb = slide.shapes.add_textbox(
            Inches(l), Inches(t + i * line_h * 1.35),
            Inches(w), Inches(line_h * 2))
        txb.word_wrap = True
        tf = txb.text_frame
        tf.word_wrap = True
        para = tf.paragraphs[0]
        run = para.add_run()
        run.text = text
        run.font.size = Pt(fs)
        run.font.color.rgb = color
        run.font.name = "Calibri"

def card(slide, l, t, w, h, heading, body_lines, head_color=ACCENT, body_color=LIGHT_GRAY):
    add_filled_rect(slide, l, t, w, h, CARD_BG)
    add_filled_rect(slide, l, t, w, 0.04, head_color)           # top accent line
    add_text_box(slide, heading, l+0.15, t+0.1, w-0.3, 0.4, 13,
                 head_color, bold=True)
    bullet_items(slide, body_lines, l+0.15, t+0.55, w-0.3, fs=11,
                 color=body_color, bullet_char="• ")


# ─── Build Presentation ──────────────────────────────────────────────────────
prs = Presentation()
prs.slide_width  = Inches(10)
prs.slide_height = Inches(7.5)

blank_layout = prs.slide_layouts[6]   # blank

# ════════════════════════════════════════════════════════════════════
# SLIDE 1 — Title
# ════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
set_slide_bg(s, DARK_BG)
add_filled_rect(s, 0, 0, 10, 0.06, ACCENT)        # top stripe
add_filled_rect(s, 0, 7.44, 10, 0.06, ACCENT)     # bottom stripe

# big title
add_text_box(s, "Cost-Optimization Approach of", 0.6, 1.1, 8.8, 0.7,
             28, ACCENT2, bold=True, align=PP_ALIGN.CENTER)
add_text_box(s, "Placing Student Models in Edge Networks",
             0.6, 1.75, 8.8, 0.7, 28, WHITE, bold=True, align=PP_ALIGN.CENTER)

add_filled_rect(s, 2.5, 2.55, 5, 0.05, ACCENT)   # divider

add_text_box(s, "Priority-Aware Placement with ACF-SMP Algorithm",
             0.6, 2.7, 8.8, 0.5, 16, ACCENT, align=PP_ALIGN.CENTER)

add_text_box(s, "MTP Presentation  •  2025–26\n"
                "Presented to: Department of Computer Science & Engineering",
             0.6, 5.8, 8.8, 0.7, 12, LIGHT_GRAY, align=PP_ALIGN.CENTER)

# decorative circles
for x, y, r, col in [(0.6, 6.5, 0.25, ACCENT), (9.1, 1.0, 0.18, ACCENT2),
                      (0.4, 1.3, 0.12, ACCENT2)]:
    from pptx.util import Pt as _Pt
    sh = s.shapes.add_shape(9, Inches(x-r), Inches(y-r), Inches(2*r), Inches(2*r))
    sh.fill.solid(); sh.fill.fore_color.rgb = col
    sh.line.fill.background()

# Conference tag
add_filled_rect(s, 3.2, 4.35, 3.6, 0.55, CARD_BG)
add_text_box(s, "8th WCCCT 2025  |  Published: IEEE",
             3.3, 4.42, 3.5, 0.4, 11, GOLD, bold=True, align=PP_ALIGN.CENTER)

# ════════════════════════════════════════════════════════════════════
# SLIDE 2 — Agenda
# ════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
slide_bg_with_header(s, "Agenda")

agenda_items = [
    ("01", "Introduction & Motivation"),
    ("02", "System Model & Problem Formulation"),
    ("03", "Proposed Algorithm: ACF-SMP"),
    ("04", "Extensions: Load Balancing & Priority Scheduling"),
    ("05", "Experimental Setup & Scenarios"),
    ("06", "Results & Analysis"),
    ("07", "Conclusion & Future Work"),
]
col_w = 4.4
for i, (num, title) in enumerate(agenda_items):
    row, col = divmod(i, 2)
    lx = 0.4 + col * (col_w + 0.8)
    ty = 1.65 + row * 1.5
    if i == 6:          # last item centred
        lx = 0.4 + (col_w + 0.8) / 2
    add_filled_rect(s, lx, ty, col_w, 1.15, CARD_BG)
    add_filled_rect(s, lx, ty, 0.55, 1.15, ACCENT)
    add_text_box(s, num, lx+0.04, ty+0.3, 0.5, 0.55, 18, DARK_BG, bold=True,
                 align=PP_ALIGN.CENTER)
    add_text_box(s, title, lx+0.65, ty+0.32, col_w-0.75, 0.6, 14, WHITE)


# ════════════════════════════════════════════════════════════════════
# SLIDE 3 — Introduction & Motivation
# ════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
slide_bg_with_header(s, "Introduction & Motivation",
                     "Why place student models at the edge?")

add_text_box(s, "The AI Deployment Challenge", 0.4, 1.65, 9.2, 0.4,
             16, GOLD, bold=True)

points = [
    "Large Language Models (LLMs) like ChatGPT are resource-intensive — infeasible on edge nodes",
    "Knowledge Distillation compresses LLMs into lightweight Student models for edge deployment",
    "In city-scale edge networks, clients are geographically distributed → access cost varies by placement",
    "A Teacher model (full LLM) remains centralised; Student models serve most local requests",
    "Challenge: WHERE to place k student models to MINIMISE total expected client access cost?",
]
bullet_items(s, points, 0.4, 2.15, 9.2, fs=13, color=LIGHT_GRAY,
             bullet_char="▸ ", spacing_after=4)

add_filled_rect(s, 0.4, 6.6, 9.2, 0.55, CARD_BG)
add_text_box(s, "This work formalises SMP-EN (Student Model Placement in Edge Networks), proves its "
                "NP-hardness, and proposes an efficient greedy algorithm — ACF-SMP.",
             0.55, 6.68, 9.0, 0.4, 11, ACCENT2, align=PP_ALIGN.LEFT)


# ════════════════════════════════════════════════════════════════════
# SLIDE 4 — Knowledge Distillation (image-based)
# ════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
slide_bg_with_header(s, "Knowledge Distillation",
                     "From large teacher to lightweight student models")

add_image_safe(s, os.path.join(IMG_DIR, "knowledge_distillation.png"),
               0.4, 1.45, 5.5, 5.6)

add_text_box(s, "How it works:", 6.2, 1.55, 3.5, 0.4, 14, ACCENT, bold=True)
kd = [
    "Teacher (LLM) trained at high temp T",
    "Soft labels from softmax guide the student",
    "Student loss = distillation loss + task loss",
    "Student: fewer params, domain-specific",
    "Can handle most queries efficiently",
    "Unsatisfied queries fall back to Teacher",
]
bullet_items(s, kd, 6.2, 2.05, 3.55, fs=12, color=LIGHT_GRAY,
             bullet_char="● ", spacing_after=3)

add_filled_rect(s, 6.2, 5.75, 3.55, 0.72, CARD_BG)
add_text_box(s, "α = 0.8 → 80% traffic to student\n"
                "(1-α) = 0.2 → 20% to teacher",
             6.35, 5.82, 3.3, 0.58, 12, GOLD)


# ════════════════════════════════════════════════════════════════════
# SLIDE 5 — System Model
# ════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
slide_bg_with_header(s, "System Model",
                     "Edge network modelled as a weighted graph G = (V, E, W)")

add_image_safe(s, os.path.join(IMG_DIR, "system_architecture.png"),
               0.4, 1.45, 5.2, 5.6)

add_text_box(s, "Network Components:", 5.85, 1.55, 3.9, 0.4, 14, ACCENT, bold=True)
nc = [
    "G = (V, E, W) — Erdős-Rényi random mesh",
    "N edge nodes (V)",
    "Random links, weight w(u,v) ∈ [1, 20]",
    "1 Teacher model at fixed central node T",
    "k Student models at selected edge nodes S",
    "d(u,v) = Dijkstra shortest-path cost",
]
bullet_items(s, nc, 5.85, 2.05, 3.9, fs=12, color=LIGHT_GRAY, bullet_char="● ")

card(s, 5.85, 4.8, 3.9, 1.6,
     "Priority Tiers (QoS SLA)",
     ["Diamond (P1) → weight 5",
      "Platinum (P2) → weight 4",
      "Gold (P3) → weight 3",
      "Silver (P4) → weight 2",
      "Free (P5)  → weight 1"],
     head_color=GOLD)


# ════════════════════════════════════════════════════════════════════
# SLIDE 6 — Problem Formulation
# ════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
slide_bg_with_header(s, "Problem Formulation",
                     "SMP-EN: Student Model Placement in Edge Networks")

# Three formula cards
formulas = [
    ("Node Demand Weight  w(u)",
     "w(u) = Σ_t  p(t) · r(u, t)",
     "p(t) = priority weight of tier t\nr(u,t) = requests from node u in tier t"),
    ("Expected Access Cost  cost(u, S)",
     "cost(u,S) = w(u)·[α·d(u,s*(u)) + (1-α)·d(u,T)]",
     "s*(u) = nearest student to u\nα = 0.8  (traffic split)"),
    ("Optimisation Objective",
     "S* = argmin  Σ_u  cost(u, S)\n     |S| = k, S ⊆ V\\{T}",
     "NP-Hard — exponential search space\nC(N-1, k) candidate subsets"),
]

for i, (hd, eq, note) in enumerate(formulas):
    tx = 0.3 + i * 3.25
    add_filled_rect(s, tx, 1.6, 3.1, 2.8, CARD_BG)
    add_filled_rect(s, tx, 1.6, 3.1, 0.05, ACCENT)
    add_text_box(s, hd, tx+0.1, 1.68, 2.9, 0.4, 12, ACCENT, bold=True)
    add_text_box(s, eq, tx+0.1, 2.2, 2.9, 0.7, 12, WHITE, bold=False)
    add_filled_rect(s, tx+0.1, 3.0, 2.9, 0.05, ACCENT2)
    add_text_box(s, note, tx+0.1, 3.1, 2.9, 0.6, 10, LIGHT_GRAY, italic=True)

add_filled_rect(s, 0.3, 4.65, 9.4, 0.06, ACCENT2)

add_text_box(s, "Why NP-Hard?", 0.4, 4.82, 9.2, 0.35, 14, GOLD, bold=True)
add_text_box(s,
    "Evaluating all C(N-1, k) placements is computationally infeasible for large N and k.  "
    "For N=80, k=12 this is over 10²⁰ combinations — requires an efficient greedy approximation.",
    0.4, 5.25, 9.2, 0.6, 12, LIGHT_GRAY, wrap=True)


# ════════════════════════════════════════════════════════════════════
# SLIDE 7 — ACF-SMP Algorithm
# ════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
slide_bg_with_header(s, "Proposed Algorithm: ACF-SMP",
                     "Average-Cost-First Student Model Placement — Greedy Approach")

# pseudocode block
add_filled_rect(s, 0.4, 1.5, 5.5, 5.5, CARD_BG)
add_filled_rect(s, 0.4, 1.5, 5.5, 0.45, ACCENT)
add_text_box(s, "Algorithm: ACF-SMP", 0.55, 1.55, 5.2, 0.35, 13,
             DARK_BG, bold=True)

pseudo = (
    "Input:  G=(V,E,W), T, k, demands w(u), α\n"
    "Output: S = set of k student-model nodes\n\n"
    "1.  S ← ∅\n"
    "2.  d_old(u) ← d(u, T)  ∀u ∈ V\\{T}   // init: all go to teacher\n"
    "3.  Repeat k times:\n"
    "      For each candidate c ∈ V\\(S∪{T}):\n"
    "        gain(c) = α · Σ_u w(u)·max(0, d_old(u) - d(u,c))\n"
    "      c* ← argmax_c gain(c)\n"
    "      S ← S ∪ {c*}\n"
    "      d_old(u) ← min(d_old(u), d(u,c*))  ∀u\n"
    "4.  Return S\n\n"
    "Complexity:  O(k · |V|²) per instance"
)
txb = s.shapes.add_textbox(Inches(0.5), Inches(2.05), Inches(5.3), Inches(4.8))
txb.word_wrap = True
tf = txb.text_frame
tf.word_wrap = True
p = tf.paragraphs[0]
run = p.add_run()
run.text = pseudo
run.font.size = Pt(10.5)
run.font.color.rgb = LIGHT_GRAY
run.font.name = "Courier New"

# side cards
card(s, 6.15, 1.5, 3.55, 2.15,
     "Gain Function (Core Idea)",
     ["Greedy marginal gain per candidate",
      "Selects node that maximally reduces cost",
      "Demand-weighted: high-traffic nodes pull students closer",
      "α controls traffic split to student"],
     head_color=ACCENT)

card(s, 6.15, 3.85, 3.55, 1.65,
     "Key Properties",
     ["Adapts to any request distribution",
      "No retraining required",
      "15–30% cost reduction vs random placement",
      "Scales to large networks (N=80, k=12)"],
     head_color=GREEN)

add_filled_rect(s, 6.15, 5.7, 3.55, 0.75, CARD_BG)
add_text_box(s, "DAC Score:   DAC(m) = Σ_u w(u) · d(m, u)\n"
                "Node with lowest DAC = best placement candidate",
             6.3, 5.78, 3.3, 0.6, 10.5, GOLD)


# ════════════════════════════════════════════════════════════════════
# SLIDE 8 — Load-Balanced Routing (LBR) Extension
# ════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
slide_bg_with_header(s, "Extension 1: Load-Balanced Routing (LBR)",
                     "Preventing overloaded student models with adaptive re-routing")

add_image_safe(s, os.path.join(IMG_DIR, "plbsen_framework_flow.png"),
               0.4, 1.45, 5.2, 5.5)

add_text_box(s, "Problem without LBR:", 5.85, 1.55, 3.9, 0.35, 14, GOLD, bold=True)
bullet_items(s, [
    "All requests route to nearest student → hot-spot overload",
    "Queue builds up at highly-central student nodes",
], 5.85, 2.0, 3.9, fs=12, color=LIGHT_GRAY, bullet_char="⚠ ")

add_text_box(s, "LBR Solution:", 5.85, 2.85, 3.9, 0.35, 14, ACCENT, bold=True)
card(s, 5.85, 3.25, 3.9, 3.2,
     "Algorithm",
     ["1. Route u → nearest student s* (default)",
      "2. Compute load L(s) = total requests at s",
      "3. Threshold θ = ⌊(avg_load × 1.3)⌋",
      "4. If L(s) > θ: redirect u to next-nearest\n    uncongested student s'",
      "Trade-off: slightly longer path, no overload"],
     head_color=ACCENT)


# ════════════════════════════════════════════════════════════════════
# SLIDE 9 — Priority-Aware Scheduling (PSA)
# ════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
slide_bg_with_header(s, "Extension 2: Priority-Aware Scheduling (PSA)",
                     "Higher-priority tiers are served first at every student model")

add_image_safe(s, os.path.join(IMG_DIR, "priority_scheduling_diagram.png"),
               0.4, 1.45, 5.2, 5.5)

add_text_box(s, "Priority Queue (min-heap):", 5.85, 1.55, 3.9, 0.35, 14,
             ACCENT, bold=True)
tiers = [
    ("Diamond  P1", GOLD,       5.85, 2.05, "→ served FIRST (critical)"),
    ("Platinum P2", ACCENT,     5.85, 2.6,  "→ ultra-high priority"),
    ("Gold     P3", GREEN,      5.85, 3.15, "→ high priority"),
    ("Silver   P4", LIGHT_GRAY, 5.85, 3.7,  "→ medium priority"),
    ("Free     P5", RGBColor(0x88,0x88,0x88), 5.85, 4.25, "→ served LAST"),
]
for tier_name, col, lx, ty, note in tiers:
    add_filled_rect(s, lx, ty, 1.35, 0.38, CARD_BG)
    add_filled_rect(s, lx, ty, 0.06, 0.38, col)
    add_text_box(s, tier_name, lx+0.13, ty+0.05, 1.2, 0.28, 11, col, bold=True)
    add_text_box(s, note, lx+1.5, ty+0.08, 2.3, 0.25, 11, LIGHT_GRAY)

add_filled_rect(s, 5.85, 4.85, 3.9, 1.55, CARD_BG)
add_text_box(s, "Wait-Time Guarantee:",
             6.0, 4.9, 3.7, 0.35, 12, GOLD, bold=True)
add_text_box(s, "W(Diamond) < W(Platinum) < W(Gold)\n"
                "         < W(Silver) < W(Free)\n\n"
                "Ties within same level → FCFS",
             6.0, 5.3, 3.7, 0.9, 11, LIGHT_GRAY)


# ════════════════════════════════════════════════════════════════════
# SLIDE 10 — Baseline Algorithms
# ════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
slide_bg_with_header(s, "Baseline Algorithms for Comparison",
                     "ACF-SMP is compared against two standard baselines")

baselines = [
    ("CPF-SMP", ACCENT, "Compute-Power-First",
     ["Rank all nodes by compute_power attribute",
      "Select top-k nodes as student locations",
      "No demand-awareness whatsoever",
      "Ignores actual request distribution",
      "Fast but suboptimal for heterogeneous load"]),
    ("R-SMP", GOLD, "Random Placement",
     ["Randomly select k nodes from V\\{T}",
      "Average over 50 independent runs",
      "Provides a stable lower-performance bound",
      "Expected to yield highest access cost",
      "Used as the primary comparison baseline"]),
    ("ACF-SMP", GREEN, "Proposed (Ours)",
     ["Greedy demand-aware placement",
      "Maximises marginal gain per round",
      "Priority-weighted node demand w(u)",
      "Consistently lowest access cost",
      "15–30% improvement over R-SMP"]),
]

for i, (name, col, subtitle, pts) in enumerate(baselines):
    lx = 0.3 + i * 3.2
    add_filled_rect(s, lx, 1.6, 3.05, 5.5, CARD_BG)
    add_filled_rect(s, lx, 1.6, 3.05, 0.06, col)
    add_text_box(s, name, lx+0.15, 1.68, 2.8, 0.45, 18, col, bold=True)
    add_text_box(s, subtitle, lx+0.15, 2.15, 2.8, 0.35, 12, LIGHT_GRAY, italic=True)
    add_filled_rect(s, lx+0.15, 2.55, 2.7, 0.04, col)
    bullet_items(s, pts, lx+0.15, 2.7, 2.75, fs=11.5, color=LIGHT_GRAY,
                 bullet_char="▸ ")


# ════════════════════════════════════════════════════════════════════
# SLIDE 11 — Experimental Setup
# ════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
slide_bg_with_header(s, "Experimental Setup",
                     "Simulation parameters and network configurations")

params = [
    ("Network Topology",  ["Erdős-Rényi random graph", "Connectivity prob: min(0.5, 12/N)", "Link weights: uniform [1, 20]"]),
    ("Network Sizes (N)", ["N = 20, 40, 60, 80 nodes", "Coverage: small to city-scale", "50 simulation runs per (N,k)"]),
    ("Student Models (k)",["k = 3, 6, 9, 12 placements", "α = 0.8 traffic split", "Dijkstra shortest-path costs"]),
    ("Request Model",     ["Scenario 1: Fixed 20 req/node", "Scenario 2: Variable 10–20 req/node", "5 priority tiers, balanced split"]),
]

for i, (hd, pts) in enumerate(params):
    row, col = divmod(i, 2)
    card(s, 0.3 + col*4.85, 1.6 + row*2.75, 4.6, 2.55, hd, pts)

add_filled_rect(s, 0.3, 7.05, 9.4, 0.32, CARD_BG)
add_text_box(s, "Seed = 42  |  Random baseline averaged over 50 runs for statistical stability  |  acyclic shortest-path via Dijkstra",
             0.4, 7.07, 9.2, 0.28, 10, LIGHT_GRAY, align=PP_ALIGN.CENTER)


# ════════════════════════════════════════════════════════════════════
# SLIDE 12 — Two Scenarios
# ════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
slide_bg_with_header(s, "Simulation Scenarios",
                     "Two distinct workload patterns to validate generality")

for col_i, (sc_num, sc_title, sc_color, sc_pts, sc_usecase) in enumerate([
    ("Scenario 1", "Fixed Load", ACCENT, [
        "Each node generates exactly 20 requests",
        "4 requests per priority tier (balanced)",
        "Node weight w(u) ≈ 60 (equal for all nodes)",
        "No spatial demand variation",
        "Tests algorithmic placement quality in uniform settings",
    ], "Uniform workload — classroom / office deployment"),
    ("Scenario 2", "Variable Load", GOLD, [
        "Each node: random 10–20 requests",
        "Remainder assigned to higher-priority tiers first",
        "Node weights differ per node",
        "High-traffic nodes pull students closer",
        "Tests ACF-SMP under realistic heterogeneous demand",
    ], "Heterogeneous workload — real-world city deployment"),
]):
    lx = 0.3 + col_i * 4.95
    add_filled_rect(s, lx, 1.5, 4.6, 5.7, CARD_BG)
    add_filled_rect(s, lx, 1.5, 4.6, 0.06, sc_color)
    add_text_box(s, sc_num, lx+0.18, 1.62, 4.4, 0.4, 14, sc_color, bold=True)
    add_text_box(s, sc_title, lx+0.18, 2.05, 4.4, 0.4, 22, WHITE, bold=True)
    add_filled_rect(s, lx+0.18, 2.52, 4.2, 0.04, sc_color)
    bullet_items(s, sc_pts, lx+0.18, 2.65, 4.25, fs=12, color=LIGHT_GRAY,
                 bullet_char="▸ ")
    add_filled_rect(s, lx+0.18, 6.65, 4.2, 0.4, RGBColor(0x0A,0x22,0x34))
    add_text_box(s, sc_usecase, lx+0.22, 6.7, 4.1, 0.32, 10.5, sc_color, italic=True)


# ════════════════════════════════════════════════════════════════════
# SLIDE 13 — Results: Cost Comparison (Scenario 1)
# ════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
slide_bg_with_header(s, "Results: Cost Comparison — Scenario 1 (Fixed Load)",
                     "PLBS-EN (Proposed) vs CPF-SMP vs R-SMP across all network sizes")

for idx, n in enumerate([20, 40, 60, 80]):
    col = idx % 2
    row = idx // 2
    lx = 0.3 + col * 4.85
    ty = 1.5 + row * 2.95
    add_image_safe(s, os.path.join(IMG_DIR, f"scenario1_cost_N{n}.png"),
                   lx, ty, 4.6, 2.8)
    add_text_box(s, f"N = {n} nodes", lx, ty+2.65, 4.6, 0.25, 10,
                 LIGHT_GRAY, align=PP_ALIGN.CENTER)


# ════════════════════════════════════════════════════════════════════
# SLIDE 14 — Results: Cost Comparison (Scenario 2)
# ════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
slide_bg_with_header(s, "Results: Cost Comparison — Scenario 2 (Variable Load)",
                     "PLBS-EN (Proposed) vs CPF-SMP vs R-SMP — heterogeneous demand")

for idx, n in enumerate([20, 40, 60, 80]):
    col = idx % 2
    row = idx // 2
    lx = 0.3 + col * 4.85
    ty = 1.5 + row * 2.95
    add_image_safe(s, os.path.join(IMG_DIR, f"scenario2_cost_N{n}.png"),
                   lx, ty, 4.6, 2.8)
    add_text_box(s, f"N = {n} nodes", lx, ty+2.65, 4.6, 0.25, 10,
                 LIGHT_GRAY, align=PP_ALIGN.CENTER)


# ════════════════════════════════════════════════════════════════════
# SLIDE 15 — Results: Priority Wait Times
# ════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
slide_bg_with_header(s, "Results: Priority-Aware Wait Times",
                     "PSA ensures Diamond users are served substantially faster than Free-tier")

# 2 images side by side
add_image_safe(s, os.path.join(IMG_DIR, "scenario1_priority_N20.png"),
               0.3, 1.5, 4.6, 4.0)
add_image_safe(s, os.path.join(IMG_DIR, "scenario2_priority_N20.png"),
               5.1, 1.5, 4.6, 4.0)

add_text_box(s, "Scenario 1 — N=20 (Fixed Load)", 0.3, 5.55, 4.6, 0.3, 10,
             ACCENT2, align=PP_ALIGN.CENTER)
add_text_box(s, "Scenario 2 — N=20 (Variable Load)", 5.1, 5.55, 4.6, 0.3, 10,
             GOLD, align=PP_ALIGN.CENTER)

add_filled_rect(s, 0.3, 6.0, 9.4, 0.9, CARD_BG)
add_text_box(s,
    "PSA Result:  W(Diamond) << W(Free)  in both scenarios\n"
    "Diamond users experience minimal queuing delay; Free-tier users absorb the surplus queue.\n"
    "Priority ordering W(Diamond) < W(Platinum) < W(Gold) < W(Silver) < W(Free) is strictly maintained.",
    0.45, 6.05, 9.15, 0.82, 11, LIGHT_GRAY)


# ════════════════════════════════════════════════════════════════════
# SLIDE 16 — Results: Cost Improvement Summary
# ════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
slide_bg_with_header(s, "Cost Improvement Summary",
                     "ACF-SMP vs Random Placement (R-SMP) — percentage improvement")

add_image_safe(s, os.path.join(IMG_DIR, "compare_cost_improvement.png"),
               0.4, 1.45, 5.5, 5.5)

add_text_box(s, "Key Findings:", 6.15, 1.55, 3.6, 0.4, 14, ACCENT, bold=True)
findings = [
    "15–30% cost reduction over random placement",
    "Improvement grows with larger k (more students)",
    "Consistent gains across N = 20, 40, 60, 80",
    "Variable load (Sc 2) shows slightly higher gains",
    "CPF-SMP performs between R-SMP and ACF-SMP",
    "ACF-SMP is robust to network size changes",
]
bullet_items(s, findings, 6.15, 2.05, 3.55, fs=12, color=LIGHT_GRAY, bullet_char="✓ ")

add_filled_rect(s, 6.15, 5.7, 3.6, 1.3, CARD_BG)
add_text_box(s, "Why ACF-SMP wins:", 6.3, 5.78, 3.4, 0.35, 12, GOLD, bold=True)
add_text_box(s, "Demand-driven greedy selection ensures students\n"
                "are placed near high-traffic, high-priority nodes\n"
                "— minimising weighted access cost globally.",
             6.3, 6.15, 3.4, 0.75, 10.5, LIGHT_GRAY)


# ════════════════════════════════════════════════════════════════════
# SLIDE 17 — Compare Priority Wait Across Scenarios
# ════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
slide_bg_with_header(s, "Priority Wait-Time Comparison",
                     "Cross-scenario analysis of average wait times per subscription tier")

add_image_safe(s, os.path.join(IMG_DIR, "compare_priority_wait.png"),
               0.8, 1.5, 8.4, 5.5)

add_text_box(s, "Tier ordering preserved in all configurations. "
                "Load balancing further reduces congestion at high-demand student nodes.",
             0.8, 7.1, 8.4, 0.35, 11, ACCENT2, align=PP_ALIGN.CENTER)


# ════════════════════════════════════════════════════════════════════
# SLIDE 18 — Conclusion
# ════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
slide_bg_with_header(s, "Conclusion",
                     "Summary of contributions and verified outcomes")

contrib = [
    ("Problem Formalised", ACCENT,
     ["Defined SMP-EN as a combinatorial optimisation problem",
      "Proved NP-hardness — exact solution is computationally intractable"]),
    ("Algorithm Proposed", GREEN,
     ["ACF-SMP: greedy demand-aware placement",
      "O(k·|V|²) complexity, practical for real networks"]),
    ("Extensions Implemented", GOLD,
     ["LBR: load-balanced routing prevents hot-spot overload",
      "PSA: priority queue scheduling guarantees tier ordering"]),
    ("Experimental Validation", ACCENT2,
     ["15–30% cost reduction over random placement",
      "Priority guarantee W(Diamond) << W(Free) verified"]),
]

for i, (hd, col, pts) in enumerate(contrib):
    row, _col = divmod(i, 2)
    lx = 0.3 + _col * 4.85
    ty = 1.55 + row * 2.65
    add_filled_rect(s, lx, ty, 4.6, 2.45, CARD_BG)
    add_filled_rect(s, lx, ty, 0.07, 2.45, col)
    add_text_box(s, hd, lx+0.2, ty+0.12, 4.2, 0.4, 13, col, bold=True)
    bullet_items(s, pts, lx+0.2, ty+0.58, 4.15, fs=11.5, color=LIGHT_GRAY,
                 bullet_char="▸ ")


# ════════════════════════════════════════════════════════════════════
# SLIDE 19 — Future Work
# ════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
slide_bg_with_header(s, "Future Work",
                     "Open research directions to extend this work")

fw = [
    ("Dynamic Placement", ACCENT,
     "Adapt student model locations dynamically as request distributions change over time (online algorithm)."),
    ("Heterogeneous Models", GREEN,
     "Consider multiple distinct student models with varying accuracy/latency trade-offs per domain."),
    ("Real-World Datasets", GOLD,
     "Validate on real network topologies (ISP logs, 5G traces) and real LLM inference metrics."),
    ("Energy Optimization", ACCENT2,
     "Extend the objective to jointly minimise access cost and energy consumption at edge nodes."),
    ("Federated Learning", RGBColor(0xFF, 0x6B, 0x6B),
     "Combine student model placement with federated distillation across distributed edge clusters."),
]

for i, (hd, col, text) in enumerate(fw):
    ty = 1.55 + i * 1.12
    add_filled_rect(s, 0.4, ty, 9.2, 0.95, CARD_BG)
    add_filled_rect(s, 0.4, ty, 0.07, 0.95, col)
    add_text_box(s, hd, 0.6, ty+0.05, 2.5, 0.35, 13, col, bold=True)
    add_text_box(s, text, 3.2, ty+0.1, 6.2, 0.7, 11.5, LIGHT_GRAY, wrap=True)


# ════════════════════════════════════════════════════════════════════
# SLIDE 20 — Thank You
# ════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(blank_layout)
set_slide_bg(s, DARK_BG)
add_filled_rect(s, 0, 0, 10, 0.06, ACCENT)
add_filled_rect(s, 0, 7.44, 10, 0.06, ACCENT)

add_text_box(s, "Thank You", 0.5, 2.3, 9, 1.1, 56, ACCENT,
             bold=True, align=PP_ALIGN.CENTER)
add_filled_rect(s, 3.5, 3.55, 3, 0.06, ACCENT2)
add_text_box(s, "Questions & Discussion", 0.5, 3.72, 9, 0.55, 20, WHITE,
             align=PP_ALIGN.CENTER)

add_text_box(s, "A Cost-Optimization Approach of Placing Student Models in Edge Networks",
             0.5, 5.5, 9, 0.4, 12, LIGHT_GRAY, align=PP_ALIGN.CENTER, italic=True)
add_text_box(s, "Published: 8th WCCCT 2025  |  IEEE  |  DOI: 10.1109/WCCCT65447.2025.11027982",
             0.5, 6.05, 9, 0.35, 11, ACCENT2, align=PP_ALIGN.CENTER)

# ─── Save ────────────────────────────────────────────────────────────────────
out_path = os.path.join(os.path.dirname(__file__), "MTP_Presentation.pptx")
prs.save(out_path)
print(f"✅  Presentation saved to: {out_path}")
print(f"    Slides: {len(prs.slides)}")
