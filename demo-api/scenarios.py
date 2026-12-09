from itertools import count
from typing import Literal

Scenario = Literal[
    "original",
    "missing_field",
    "added_field",
    "type_change",
    "null_value",
    "renamed_field",
    "nested_change",
    "array_item_change",
    "object_to_array",
]
sequence = count(1)


def sample(resource, id, scenario):
    serial = next(sequence)
    name = f"Sample {serial}"
    record = {"id": id, "name": name}
    if resource == "users":
        number, nested, array = "age", "profile", "roles"
        record.update(
            age=18 + serial % 60, profile={"label": name}, roles=[{"label": "reader"}]
        )
    elif resource == "products":
        number, nested, array = "price", "supplier", "options"
        record.update(
            price=serial + 0.95,
            supplier={"label": name},
            options=[{"label": "standard"}],
        )
    else:
        number, nested, array = "total", "customer", "items"
        record.update(
            total=serial + 0.95,
            customer={"label": name},
            items=[{"label": "book", "price": serial + 0.95}],
        )
    if scenario == "missing_field":
        del record["name"]
    elif scenario == "added_field":
        record["available"] = True
    elif scenario == "type_change":
        record[number] = str(record[number])
    elif scenario == "null_value":
        record["name"] = None
    elif scenario == "renamed_field":
        record["display_name"] = record.pop("name")
    elif scenario == "nested_change":
        record[nested]["label"] = serial
    elif scenario == "array_item_change":
        record[array][0]["label"] = serial
    elif scenario == "object_to_array":
        return [record]
    return record
