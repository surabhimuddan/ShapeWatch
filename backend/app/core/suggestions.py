GENERAL = {
    "structure_changed": "Check whether consumers iterate or access named properties.",
    "type_changed": "Review operations that expect the previous type.",
    "type_variant_added": "Handle each observed type before using the value.",
    "null_introduced": "Guard against null before accessing this value.",
    "field_missing": "Check required field access and upstream changes.",
    "optional_field_absent": "Keep the existing fallback for this optional field.",
    "field_added": "Check strict decoders for unknown fields.",
    "possible_rename": "Confirm the mapping with the API owner before updating callers.",
}
SPECIFIC = {("type_changed", ("number",), ("string",)):
            'Check arithmetic and sorting. In JavaScript, "20" + 1 gives "201".'}


def suggestion(category, previous, current):
    return SPECIFIC.get((category, tuple(previous), tuple(current)), GENERAL[category])
