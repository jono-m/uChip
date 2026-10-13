"""Undo and redo of chip edits, by snapshots of the chip.

A snapshot holds the chip's element lists and a copy of each element's fields. The elements
themselves are kept (not copied), so restoring writes values back into the same objects and
anything that refers to them (selection, canvas widgets, compiled programs, parameter values that
point at a valve or program) stays valid.

Each undo step is a (before, after) pair of snapshots. Undoing a step only reverts what that step
changed: the lists whose membership or order changed, and the element fields (and, for dicts such as
parameter values, the keys) that differ between before and after.

A step is an edit made by the user: begin() snapshots the chip before the edit changes it, and end() records
the step from there to the chip as it is then. Changes made outside of an edit (for example by running
programs) are never part of a step, and undoing leaves them alone.
"""
from dataclasses import dataclass, field, fields
from typing import Any, Dict, List, Optional, Tuple

from backend.chip import Chip

ELEMENT_LISTS = ("valves", "texts", "images", "programs")
HISTORY_LIMIT = 200

# {list name: [(element, {field name: value})]}, plus "scripts": [Script].
Snapshot = Dict[str, list]
Step = Tuple[Snapshot, Snapshot]

_MISSING = object()


def _copy_value(value: Any) -> Any:
    """Copies lists and dicts so later edits can't change a snapshot. Elements are kept by reference."""
    if isinstance(value, list):
        return [_copy_value(v) for v in value]
    if isinstance(value, dict):
        return {k: _copy_value(v) for k, v in value.items()}
    return value


def take_snapshot(chip: Chip) -> Snapshot:
    snapshot = {name: [(e, {f.name: _copy_value(getattr(e, f.name)) for f in fields(e)})
                       for e in getattr(chip, name)] for name in ELEMENT_LISTS}
    snapshot["scripts"] = list(chip.scripts)
    return snapshot


def _merge(current: Any, old: Any, new: Any) -> Any:
    """[current] with the change from [old] to [new] applied, keeping anything else in [current]."""
    if old == new:
        return current
    if isinstance(current, dict) and isinstance(old, dict) and isinstance(new, dict):
        merged = {}
        for key in [*current, *(k for k in new if k not in current)]:
            value = _merge(current.get(key, _MISSING), old.get(key, _MISSING), new.get(key, _MISSING))
            if value is not _MISSING:
                merged[key] = value
        return merged
    return _copy_value(new)


def apply_change(chip: Chip, old: Snapshot, new: Snapshot):
    """Applies the change from snapshot [old] to snapshot [new] to [chip]."""
    for name in ELEMENT_LISTS:
        old_fields = dict(old[name])
        new_elements = [e for e, _ in new[name]]
        if [e for e, _ in old[name]] != new_elements:
            setattr(chip, name, new_elements)
        for element, values in new[name]:
            before = old_fields.get(element)
            for key, value in values.items():
                if before is None:
                    setattr(element, key, _copy_value(value))
                else:
                    merged = _merge(getattr(element, key), before[key], value)
                    if merged is not getattr(element, key):
                        setattr(element, key, merged)
    if old["scripts"] != new["scripts"]:
        chip.scripts = list(new["scripts"])


@dataclass(eq=False)
class History:
    undo_steps: List[Step] = field(default_factory=list)
    redo_steps: List[Step] = field(default_factory=list)
    # The chip from before the edit in progress, or None if there is none.
    edit_start: Optional[Snapshot] = None

    def reset(self):
        self.undo_steps.clear()
        self.redo_steps.clear()
        self.edit_start = None

    def begin(self, snapshot: Snapshot):
        """Starts an edit from [snapshot], unless one is already in progress (then it continues it)."""
        if self.edit_start is None:
            self.edit_start = snapshot

    def end(self, snapshot: Snapshot) -> bool:
        """Ends the edit in progress at [snapshot], adding a step if it changed anything. Returns whether one
        was added."""
        before, self.edit_start = self.edit_start, None
        if before is None or before == snapshot:
            return False
        self.undo_steps.append((before, snapshot))
        del self.undo_steps[:-HISTORY_LIMIT]
        self.redo_steps.clear()
        return True

    def pop_undo(self) -> Optional[Step]:
        if not self.undo_steps:
            return None
        step = self.undo_steps.pop()
        self.redo_steps.append(step)
        return step

    def pop_redo(self) -> Optional[Step]:
        if not self.redo_steps:
            return None
        step = self.redo_steps.pop()
        self.undo_steps.append(step)
        return step
