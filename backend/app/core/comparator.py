"""Compare structural evidence at corresponding positions in two trees."""
import hashlib
import json

from .paths import ITEMS, path_display, path_to_json
from .severity import LEVELS, SEVERITY
from .suggestions import suggestion

MIN_CONFIDENT_SAMPLES = 3


def compare(baseline, current):
    findings = []
    samples = baseline["samples"]

    def emit(path, category, old, new, presence, description):
        previous = sorted(old.get("types", {}))
        current_types = sorted(new.get("types", {}))
        segments = path_to_json(path)
        identity = json.dumps([segments, category, previous, current_types], separators=(",", ":"))
        display = path_display(path)
        low = samples < MIN_CONFIDENT_SAMPLES
        explanation = f"{display} {description}."
        if low:
            explanation += f" Low confidence: baseline contains {samples} sample(s)."
        findings.append(dict(
            path=segments, path_display=display, category=category, severity=SEVERITY[category],
            previous_types=previous, current_types=current_types, presence_before=presence,
            baseline_samples=samples, confidence="low" if low else "normal",
            explanation=explanation, suggestion=suggestion(category, previous, current_types),
            fingerprint=hashlib.sha256(identity.encode()).hexdigest(),
        ))

    def walk(path, old, new, presence):
        before, after = set(old["types"]), set(new["types"])
        left, right = before - {"null"}, after - {"null"}
        if {frozenset(before), frozenset(after)} == {frozenset(["array"]), frozenset(["object"])}:
            emit(path, "structure_changed", old, new, presence, "changed between object and array")
            return
        if left and right and left.isdisjoint(right):
            emit(path, "type_changed", old, new, presence,
                 f"changed from {', '.join(sorted(left))} to {', '.join(sorted(right))}")
            return
        if right - left and before:
            emit(path, "type_variant_added", old, new, presence, "gained a non-null type")
        if "null" in after - before:
            emit(path, "null_introduced", old, new, presence, "now includes null")
        if "object" in before & after:
            properties(path, old, new)
        if old.get("items") and new.get("items"):
            walk(path + (ITEMS,), old["items"], new["items"], 1.0)

    def properties(path, old, new):
        left, right = old["properties"], new["properties"]
        missing, added = left.keys() - right.keys(), right.keys() - left.keys()
        total = old["types"]["object"]
        for key in sorted(missing):
            ratio = left[key]["seen"] / total
            category = "field_missing" if ratio == 1 else "optional_field_absent"
            emit(path + (key,), category, left[key], {}, ratio,
                 f"is absent (present in {left[key]['seen']} of {total} baseline objects)")
        for key in sorted(added):
            emit(path + (key,), "field_added", {}, right[key], 0.0, "appeared for the first time")
        if len(missing) == len(added) == 1:
            source, target = next(iter(missing)), next(iter(added))
            if left[source]["types"].keys() == right[target]["types"].keys():
                emit(path + (source,), "possible_rename", left[source], right[target],
                     left[source]["seen"] / total, f"may have been renamed to {path_display(path + (target,))}")
        for key in sorted(left.keys() & right.keys()):
            walk(path + (key,), left[key], right[key], left[key]["seen"] / total)

    walk((), baseline["root"], current["root"], 1.0)
    return sorted(findings, key=lambda f: -LEVELS.index(f["severity"]))


def report(before, after):
    findings = compare(before, after)
    counts = dict.fromkeys(LEVELS, 0)
    for finding in findings:
        counts[finding["severity"]] += 1
    return dict(status="drift_detected" if findings else "no_drift", counts=counts,
                findings=findings, before=before, after=after)
