# Examples

Runnable recipes against the mpep.io API. Set `MPEP_API_KEY` first
([free key](https://mpep.io/keys)).

- **[`office_action.py`](./office_action.py)** — ground a §103 obviousness
  argument: search the manual, pull the governing section's authorities, and
  resolve the controlling case to its holding, every claim tied to a section
  number. `pip install mpep && python office_action.py`
