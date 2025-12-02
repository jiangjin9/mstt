"""
monitor_v2: next-generation monitoring core built for unifying
PyTorch / MindSpore monitor logic behind a single, clean abstraction.

This package is intentionally decoupled from the existing `core.simon`
so that we can:
  - keep production behaviour stable while iterating;
  - migrate mature logic from `pytorch/monitor` and `mindspore/monitor`
    in small, verifiable steps;
  - enforce clearer layering and better performance constraints.

High-level structure (to be implemented step by step):

  base.py
    - BaseMonitorV2: minimal shared monitor scaffold.

  framework.py
    - config loading / framework resolution / monitor registry.

  writer.py
    - CSV / TB writers reused or refined from simon.

  grad_weight.py
    - GradHookMonitorV2 + {PyTorch, MindSpore}WeightGradMonitorV2
      built around per-backward (micro-step) hooks.

  optimizer.py + optimizer_backends/*
    - OptimizerMonitorV2 + framework-specific backends that reuse
      proven logic from pytorch/monitor.* and mindspore/monitor.*.

Initially we will:
  1) wire a minimal pipeline (config → TrainerMonitorV2 → module/weight_grad),
  2) migrate weight-grad behaviour from existing monitors as backend logic,
  3) expand to optimizer and other monitors once behaviour/perf match.
"""

