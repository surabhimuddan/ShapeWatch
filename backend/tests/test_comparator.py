import pytest

from app.core.comparator import compare, report
from app.core.inference import infer_many


@pytest.mark.parametrize(("before","after","expected"), [
    ([{"id": 1}], [{"id": 1}], []),
    ([{"id": 1}], [{"id": 4.2}], []),
    ([{"a": {"child": False}}], [{"a": []}], [("a","structure_changed","high")]),
    ([[{"k": 1}]], [{}], [("(root)","structure_changed","high")]),
    ([{"a": {"id": 2}}], [{"a": False}], [("a","type_changed","high")]),
    ([True], [1], [("(root)","type_changed","high")]),
    ([1], [2, "2"], [("(root)","type_variant_added","medium")]),
    ([False], [None], [("(root)","null_introduced","medium")]),
    ([True, None], [None], []),
    ([{"user": {"id": 1}}], [{}], [("user","field_missing","high")]),
    ([{}, {"id": 1}], [{}], [("id","optional_field_absent","info")]),
    ([{}], [{"new": 1}], [("new","field_added","low")]),
    ([{"first": 1}], [{"n": 2}], [("first","field_missing","high"),("n","field_added","low"),
                                   ("first","possible_rename","info")]),
    ([{"x": 1}], [{"y": False}], [("x","field_missing","high"),("y","field_added","low")]),
    ([[{"id": 1}]], [[]], []),
    ([[{"id": 1}, None]], [[{"id": False}]], [("[].id","type_changed","high")]),
])
def test_rules(before, after, expected):
    findings = compare(infer_many(before), infer_many(after))
    assert [(f["path_display"],f["category"],f["severity"]) for f in findings] == expected


def test_presence_confidence_and_fingerprint():
    before = [{"user": {"a.b": 1}}, {"user": None}]
    after = [{"user": {}}]
    single = report(infer_many(before), infer_many(after))
    finding, = single["findings"]
    assert finding["path"] == ["user","a.b"]
    assert finding["baseline_samples"] == 2 and finding["presence_before"] == 1
    assert finding["confidence"] == "low" and "2 sample" in finding["explanation"]
    assert single["counts"]["high"] == 1 and single["status"] == "drift_detected"
    repeated, = compare(infer_many(before*2), infer_many(after))
    assert repeated["confidence"] == "normal"
    assert repeated["fingerprint"] == finding["fingerprint"]
    different, = compare(infer_many([{"user.a.b":1}]), infer_many([{}]))
    assert different["fingerprint"] != finding["fingerprint"]
