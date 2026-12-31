import json
import math
import re


def check(condition, message):
    if not condition:
        raise ValueError(message)


def exact(obj, keys, label):
    check(isinstance(obj, dict) and set(obj) == set(keys.split()),
          f"{label}字段应为 {keys}")
    return obj


def text(value):
    check(isinstance(value, str) and 0 < len(value.strip()) <= 600 and
          not any(ord(c)<32 or 0xd800 <= ord(c) <= 0xdfff for c in value), "请填写完整文本，每项不超过 600 字")
    return value.strip()


def tag(v):
    check(re.fullmatch(r"[\w.-]{1,96}", text(v)) and v == v.strip(), "编号请用文字、数字、横线、点或下划线")
    return v


def number(v):
    check(type(v) in (int, float) and abs(v) < 1e15 and math.isfinite(v), "每个数值须有效且绝对值小于 10¹⁵")
    return v


def loads(raw):
    def unique(pairs):
        obj = dict(pairs)
        check(len(obj) == len(pairs), "输入含有重复字段")
        return obj
    return json.loads(raw, object_pairs_hook=unique, parse_constant=lambda _: check(False, "无效数值"))
