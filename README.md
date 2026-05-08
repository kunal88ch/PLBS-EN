# Priority-Aware Student Model Placement in Edge Networks (PLBS-EN)

This repository contains the simulation code for the Master's Thesis Project: "Priority-Aware Student Model Placement in Edge Networks". It evaluates the demand-weighted greedy placement (ACF-SMP), load-balanced routing (LBR), and priority-aware scheduling (PSA) algorithms.

## Prerequisites

- Python 3.8+ (Recommended)

## Installation

1. **Clone the repository:**
   ```bash
   git clone <your-repository-url>
   cd <repository-directory>
   ```

2. **Create a virtual environment (optional but recommended):**
   ```bash
   # On Windows:
   python -m venv venv
   venv\Scripts\activate

   # On macOS/Linux:
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install the required dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

## Running the Simulations

You can run the various Python scripts provided in the repository to generate simulations, graphs, and results. Some key entry points include:

- **Scenario 1 Sweep (Fixed Nodes):**
  Runs multiple network iterations to compare the proposed method with baselines in terms of cost and waiting time under fixed node count.
  ```bash
  python scenario1_sweep.py
  ```

- **Scenario 2 Sweep (Variable Nodes):**
  Runs simulations under varying numbers of edge nodes (e.g., 20, 40, 60, 80).
  ```bash
  python scenario2_sweep.py
  ```

- **Full Simulation Output:**
  Produces a detailed trace of the algorithms processing requests.
  ```bash
  python simulation_full.py
  ```

- **Demo Walkthrough:**
  Provides a step-by-step trace showing placement, routing, and scheduling decisions.
  ```bash
  python demo_walkthrough.py
  ```

The generated graphs (e.g., cost improvements, priority wait times) will be saved in the directory (mostly in the `images/` directory or root, depending on the script run).
