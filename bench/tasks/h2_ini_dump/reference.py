def _value(v):
    if v == "" or any(c in v for c in ';#"\\\n\t') or v != v.strip(" "):
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t") + '"'
    return v


def dump_ini(data):
    blocks = []
    if data.get(""):
        blocks.append("".join(f"{k} = {_value(v)}\n" for k, v in data[""].items()))
    for name, sec in data.items():
        if name == "":
            continue
        blocks.append(f"[{name}]\n" + "".join(f"{k} = {_value(v)}\n" for k, v in sec.items()))
    return "\n".join(blocks)
