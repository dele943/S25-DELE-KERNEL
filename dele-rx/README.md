# DELE RX Kernel Studio

Unified development project for Samsung Galaxy S25 SM-S931B (PA1Q), firmware BYI3, with the existing DELE RX B05 kernel as the reference.

## Architecture

One Android control application, one versioned capability manifest, independent kernel and userspace components, and a common diagnostics and rollback layer.

- [Project manifest and all profiles](project.json)
- [Existing Charge Engine host policy prototype](../charge-icl/policy_model.c)
- [Charge Engine preflight CI](../.github/workflows/charge-icl-preflight.yml)

The existing prototype remains in its current path so the working development history and CI references are preserved. New components are to be placed under this project directory; source migration is a separate, tested change.

## Development order

| Stage | Components |
|---|---|
| Charge preflight | Direct ICL cap-only model, runtime readback and compatibility tests |
| B06 | Adaptive Scheduler, DeepSleep Engine |
| B07 | Smart Memory, Storage Accelerator |
| B08 | Gaming Engine, Predictive Thermal |
| B09 | Charge Engine and Race X / GNSS Telemetry |
| B10 | Self-Tuning Engine |

These are development milestones, not released features. The current integration is a manifest and architecture only.

## Common application controls

Stock, Endurance, Balanced, Dynamic, Performance, Gaming and Telemetry are separate from the eight charge profiles. Default is Stock. Each control needs capability detection, readback, a verified rollback and independent regression tests. Unsupported or unknown controls must remain unavailable.

Keep stock charging and thermal protections. Never force a module to load, bypass USB current negotiation, increase unsupported frequencies, or automatically flash a device. Initial ICL support is limited to validated conventional 5 V wired charging. PPS/direct charging requires separate qualification.

## Release criteria

Every module must pass its own host tests, compile and applicable ABI checks, then device-level verification and rollback checks. No source-only change is represented as an installed or flashable release.
