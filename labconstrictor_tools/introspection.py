"""Python signature -> portable JSON schema (protocol 1). Never calls the tool."""

import enum
import inspect
import math
import re
from typing import Annotated, Any, Literal, Union, cast, get_args, get_origin, get_type_hints

from . import types as T
from ._version import __version__
from .decorators import Tool, tools_in
from .features import FEATURES
from .protocol import RESERVED_INPUTS
from .structures import AppSchema, OutputSchema, ParamSchema, ToolSchema

PROTOCOL = 1
SCALARS = {str: "string", int: "integer", float: "float", bool: "boolean"}
OUTPUT_ONLY_MARKERS = (
    T.Name,
    T.Replace,
    T.ApplyTo,
)  # these describe a result: on an input they would be ignored
AXES_ON_INPUT = "parameter %r: Axes describes the dimensions of an Image or Labels input and this parameter is not one: remove it"
IMAGE_OUTPUT_TYPES = ("image", "labels")  # the output types an Axes hint describes


AXIS_LABELS = "TCZYXS"  # time, channel, z, y, x, samples (RGB): the labels tifffile and the hosts understand


class DeclarationError(Exception):
    """A tool's signature cannot be turned into a schema; the message names the parameter and what to change."""


def _check_axes(where: str, axes: Any) -> str:
    """`Axes("...")` is a string of distinct labels from T C Z Y X S, one per array dimension (docs/PROTOCOL.md, "Axes")."""
    if (
        not isinstance(axes, str)
        or not axes
        or len(set(axes)) != len(axes)
        or any(c not in AXIS_LABELS for c in axes)
    ):
        raise DeclarationError(
            "%s: Axes(%r) must be distinct axis labels from %s, one per dimension, e.g. 'YX' or 'ZYX'"
            % (where, axes, ", ".join(AXIS_LABELS))
        )
    return axes


def _docstring_args(doc: str | None) -> dict[str, str]:
    """Google-style 'Args:' section -> {name: text}."""
    out: dict[str, str] = {}
    sec, cur, base = False, None, None
    for line in inspect.cleandoc(doc or "").splitlines():
        s = line.strip()
        ind = len(line) - len(line.lstrip())
        if s.lower() in ("args:", "arguments:", "parameters:"):
            sec, base = True, None
            continue
        if not sec or not s:
            continue
        if ind == 0:
            sec = False
            continue
        if base is None:
            base = ind
        m = re.match(r"^(\w+)\s*(\([^)]*\))?\s*:\s*(.*)$", s)
        if ind <= base and m:
            cur = m.group(1)
            out[cur] = m.group(3)
        elif cur:
            out[cur] += " " + s
    return out


def _unwrap(ann: Any) -> tuple[Any, list[Any], bool]:
    """-> (base type, [metadata], optional?)"""
    meta: list[Any] = []
    optional = False
    while True:
        o = get_origin(ann)
        if o is Annotated:
            args = get_args(ann)
            ann, meta = args[0], meta + list(args[1:])
            continue
        if o in (Union, getattr(__import__("types"), "UnionType", Union)):
            a = [x for x in get_args(ann) if x is not type(None)]
            if len(a) != len(get_args(ann)) and len(a) == 1:
                ann, optional = a[0], True
                continue
        return ann, meta, optional


def _m(meta: list[Any], cls: type) -> Any:
    for x in meta:
        if isinstance(x, cls):
            return x
    return None


def _check_default(name: str, d: dict[str, Any]) -> None:
    """A default is passed to the tool as it is: it must be valid for the declared type (a host cannot be expected to catch it)."""
    if "default" not in d:
        return
    value, kind = d["default"], d["type"]
    ok = {
        "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
        "float": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v),
        "string": lambda v: isinstance(v, str),
        "boolean": lambda v: isinstance(v, bool),
        "choice": lambda v: any(type(v) is type(c) and v == c for c in d["choices"]),
    }.get(kind)
    if ok and not ok(value):
        raise DeclarationError(
            "parameter %r: default %r is not a valid %s%s"
            % (name, value, kind, " (choices %s)" % d["choices"] if kind == "choice" else "")
        )


def _param(name: str, p: inspect.Parameter, hint: Any, argdoc: dict[str, str]) -> ParamSchema:
    base, meta, optional = _unwrap(hint)
    d: dict[str, Any] = {
        "name": name,
        "label": (_m(meta, T.Label).value if _m(meta, T.Label) else name.replace("_", " ").capitalize()),
    }
    if name in RESERVED_INPUTS:
        raise DeclarationError(
            "parameter %r: this name is reserved for the protocol (reserved inputs: %s); rename the parameter"
            % (name, ", ".join(sorted(RESERVED_INPUTS)))
        )
    has_default = p.default is not inspect.Parameter.empty
    if optional and has_default and p.default is not None:
        raise DeclarationError(
            "parameter %r: Optional[...] with the default %r cannot be expressed (a host can only leave it at its default "
            "or unset). Use `= None` for 'unset', or drop Optional" % (name, p.default)
        )
    d["required"] = not (has_default or optional)
    if has_default and p.default is not None:
        d["default"] = p.default.value if isinstance(p.default, enum.Enum) else p.default
    _add_type_fields(d, name, p, hint, base, meta, has_default)
    _check_default(name, d)
    _check_number_hints(d, name, meta)
    if d["type"] in ("integer", "float"):
        _add_number_fields(d, name, meta)
    _add_display_fields(d, name, meta, argdoc)
    _add_widget_fields(d, name, meta)
    _add_dependency_fields(d, name, meta)
    if not d["required"] and "default" not in d:
        # "unset" is a real value (default None / Optional[...]): hosts must be able to leave it unset and then omit it
        d["nullable"] = True
    if d["type"] == "choice" and "default" not in d and d["required"]:
        d["default"] = d["choices"][0]
    return cast(ParamSchema, d)  # built key by key above; the TypedDict documents the result


def _add_type_fields(
    d: dict[str, Any],
    name: str,
    p: inspect.Parameter,
    hint: Any,
    base: Any,
    meta: list[Any],
    has_default: bool,
) -> None:
    """The parameter's `type` (and its image/choice specifics), from the annotation."""
    for marker in OUTPUT_ONLY_MARKERS:
        if _m(meta, marker):
            raise DeclarationError(
                "parameter %r: %s describes a result, not an input: put it on the return annotation or remove it"
                % (name, marker.__name__)
            )
    if base in T.INPUT_TYPES:
        d["type"] = T.INPUT_TYPES[base]
        if _m(meta, T.Axes):
            if d["type"] not in IMAGE_OUTPUT_TYPES:
                raise DeclarationError(AXES_ON_INPUT % name)
            d["axes"] = _check_axes("parameter %r" % name, _m(meta, T.Axes).value)
        if _m(meta, T.PickChannel) and _m(meta, T.PickChannel).value:
            if d["type"] != "image":
                raise DeclarationError("parameter %r: PickChannel applies to an Image input" % name)
            if d.get("axes") not in (None, "YX"):
                raise DeclarationError(
                    "parameter %r: PickChannel gives the tool a 2D channel, so Axes must be YX (or absent)"
                    % name
                )
            d["pick_channel"] = True
    elif _m(meta, T.Axes):
        raise DeclarationError(AXES_ON_INPUT % name)
    elif get_origin(base) is Literal:
        ch = list(get_args(base))
        d["type"] = "choice"
        d["choices"] = ch
    elif isinstance(base, type) and issubclass(base, enum.Enum):
        d["type"] = "choice"
        d["choices"] = [e.value for e in base]
        if has_default and isinstance(p.default, enum.Enum):
            d["default"] = p.default.value
    elif base is bool:
        d["type"] = "boolean"
    elif base in SCALARS:
        d["type"] = SCALARS[base]
    elif base is __import__("pathlib").Path:
        d["type"] = "file"
    else:
        raise DeclarationError("parameter %r: unsupported annotation %r" % (name, hint))


def _check_number_hints(d: dict[str, Any], name: str, meta: list[Any]) -> None:
    """Min / Max / PixelSizeOf say something about a number: on any other parameter they would be silently ignored, and a
    bound that is not a number or a Min above Max can never be satisfied, so each is refused with what to change.
    """
    if d["type"] not in ("integer", "float"):
        for marker in (T.Min, T.Max):
            if _m(meta, marker):
                raise DeclarationError(
                    "parameter %r: %s applies to an int or float parameter; this one is of type %s: remove it"
                    % (name, marker.__name__, d["type"])
                )
    if _m(meta, T.PixelSizeOf) and d["type"] != "float":
        raise DeclarationError(
            "parameter %r: PixelSizeOf applies to a float parameter (the calibration in um/px); this one is of type %s: remove it"
            % (name, d["type"])
        )
    bounds = {}
    for marker in (T.Min, T.Max):
        found = _m(meta, marker)
        if not found:
            continue
        bound = found.value
        if isinstance(bound, bool) or not isinstance(bound, (int, float)) or not math.isfinite(bound):
            raise DeclarationError(
                "parameter %r: %s(%r) must be a finite number" % (name, marker.__name__, bound)
            )
        bounds[marker.__name__] = bound
    if "Min" in bounds and "Max" in bounds and bounds["Min"] > bounds["Max"]:
        raise DeclarationError(
            "parameter %r: Min(%r) is above Max(%r), so no value is allowed: swap them or widen the range"
            % (name, bounds["Min"], bounds["Max"])
        )


def _add_number_fields(d: dict[str, Any], name: str, meta: list[Any]) -> None:
    """Min / Max / Unit / PixelSizeOf of a numeric parameter, checking the default against the bounds."""
    for key, cls in (("minimum", T.Min), ("maximum", T.Max)):
        if _m(meta, cls):
            d[key] = _m(meta, cls).value
    for k in ("minimum", "maximum"):
        if (
            k in d
            and "default" in d
            and ((k == "minimum" and d["default"] < d[k]) or (k == "maximum" and d["default"] > d[k]))
        ):
            raise DeclarationError("parameter %r: default %r violates %s %r" % (name, d["default"], k, d[k]))
    if _m(meta, T.Unit):
        d["unit"] = _m(meta, T.Unit).value
    if _m(meta, T.PixelSizeOf):
        d["pixel_size_of"] = _m(meta, T.PixelSizeOf).value


def _add_display_fields(d: dict[str, Any], name: str, meta: list[Any], argdoc: dict[str, str]) -> None:
    """Description and grouping hints: description, group, advanced, group_collapsed."""
    desc = _m(meta, T.Description).value if _m(meta, T.Description) else argdoc.get(name)
    if desc:
        d["description"] = desc
    if _m(meta, T.Group):
        d["group"] = _m(meta, T.Group).value
    if _m(meta, T.Advanced) and _m(meta, T.Advanced).value:
        d["advanced"] = True
    if _m(meta, T.Collapsed) and _m(meta, T.Collapsed).value:
        if "group" not in d:
            raise DeclarationError("parameter %r: Collapsed needs a Group" % name)
        d["group_collapsed"] = True


def _add_widget_fields(d: dict[str, Any], name: str, meta: list[Any]) -> None:
    """region_of, widget and clear_after_run, each validated against the parameter's type."""
    region = _m(meta, T.RegionOf)
    if region:
        if d["type"] != "labels" or d["required"]:
            raise DeclarationError(
                "parameter %r: RegionOf applies to an optional Labels input (Optional[Labels] = None)" % name
            )
        d["region_of"] = region.value
    wid = _m(meta, T.Widget)
    if wid:
        if wid.value == "slider":
            if d["type"] not in ("integer", "float") or "minimum" not in d or "maximum" not in d:
                raise DeclarationError(
                    "parameter %r: Widget('slider') needs a number with both Min and Max" % name
                )
        elif not (d["type"] == "choice" and 2 <= len(d["choices"]) <= 5):
            raise DeclarationError(
                "parameter %r: Widget('radio') needs a Literal or Enum with 2 to 5 options" % name
            )
        d["widget"] = wid.value
    if _m(meta, T.ClearAfterRun) and _m(meta, T.ClearAfterRun).value:
        d["clear_after_run"] = True
    if _m(meta, T.PickChannel) and _m(meta, T.PickChannel).value and "pick_channel" not in d:
        raise DeclarationError("parameter %r: PickChannel applies to an Image input" % name)


def _add_dependency_fields(d: dict[str, Any], name: str, meta: list[Any]) -> None:
    """choices_from and enabled_when: how this parameter depends on a tool or another parameter."""
    src = _m(meta, T.ChoicesFrom)
    if src:
        if d["type"] != "string":
            raise DeclarationError("parameter %r: ChoicesFrom only applies to a string parameter" % name)
        d["choices_from"] = {"tool": src.tool, "depends": src.depends, "field": src.field}
    when = _m(meta, T.EnabledWhen)
    if when:
        d["enabled_when"] = {"param": when.param, **({"equals": when.equals} if when.equals else {})}


_WINDOWS_DEVICE_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *("COM%d" % n for n in range(1, 10)),
    *("LPT%d" % n for n in range(1, 10)),
}


def _check_output_name(tool_id: str, index: int, name: Any) -> None:
    """An output name becomes a file name in the result folder (`<name>.tif`, `.csv`, `.geojson`): it must be one portable
    file name. No separators, drive letters, traversal, control characters, characters Windows refuses, a trailing dot or
    space, or a reserved device name (CON, NUL, COM1, ...). Documented in docs/PROTOCOL.md ("Output names").
    """
    where = "tool %r output %d: Name(%r)" % (tool_id, index, name)
    if not isinstance(name, str) or not name.strip():
        raise DeclarationError("%s must be non-empty text" % where)
    bad = sorted({c for c in name if c in '/\\:<>"|?*' or ord(c) < 32 or ord(c) == 127})
    if bad:
        raise DeclarationError(
            "%s is not a safe file name (it has %s): the name becomes a file in the result folder, so use letters, digits, "
            "spaces, '-' or '_' only" % (where, ", ".join(repr(c) for c in bad))
        )
    if name in (".", "..") or name != name.rstrip(" .") or name != name.lstrip():
        raise DeclarationError(
            "%s is not a safe file name (a name of dots, or one that starts with a space or ends with a space or dot)"
            % where
        )
    if name.split(".")[0].rstrip(" ").upper() in _WINDOWS_DEVICE_NAMES:
        raise DeclarationError("%s is a reserved Windows device name: choose another name" % where)


def _outputs(ret: Any, tool_id: str) -> list[OutputSchema]:
    if ret in (inspect.Signature.empty, None, type(None)):
        return []
    base, meta, _ = _unwrap(ret)
    items = [ret] if get_origin(base) is not tuple else list(get_args(base))
    outs: list[dict[str, Any]] = []
    for i, it in enumerate(items):
        b, m, _ = _unwrap(it)
        if b not in T.OUTPUT_TYPES:
            raise DeclarationError("tool %r output %d: unsupported return annotation %r" % (tool_id, i, it))
        o = {"name": _m(m, T.Name).value if _m(m, T.Name) else T.OUTPUT_TYPES[b], "type": T.OUTPUT_TYPES[b]}
        if _m(m, T.Name):
            _check_output_name(tool_id, i, o["name"])
        if _m(m, T.Replace) and _m(m, T.Replace).value:
            if o["type"] not in ("image", "labels", "table", "affine", "points", "shapes"):
                raise DeclarationError(
                    "tool %r output %d: Replace applies to an image, labels, table, points, shapes or affine output"
                    % (tool_id, i)
                )
            o["replace"] = True
        if _m(m, T.Axes):
            if o["type"] not in IMAGE_OUTPUT_TYPES:
                raise DeclarationError(
                    "tool %r output %d: Axes describes an image or labels output; this one is of type %s: remove it"
                    % (tool_id, i, o["type"])
                )
            o["axes"] = _check_axes("tool %r output %d" % (tool_id, i), _m(m, T.Axes).value)
        o["explicit_name"] = bool(_m(m, T.Name))
        a = _m(m, T.ApplyTo)
        if a:
            o["display"] = {"apply_to": a.source, **({"relative_to": a.target} if a.target else {})}
        outs.append(o)
    explicit = [o["name"] for o in outs if o.pop("explicit_name")]
    if len(set(explicit)) != len(explicit):
        duplicated = sorted({n for n in explicit if explicit.count(n) > 1})
        raise DeclarationError(
            "tool %r: two outputs are named %s: give each output its own Name(...)"
            % (tool_id, ", ".join(repr(n) for n in duplicated))
        )
    seen: dict[str, int] = {}
    for o in outs:  # unnamed outputs of the same type get a numeric suffix
        seen[o["name"]] = seen.get(o["name"], 0) + 1
        if seen[o["name"]] > 1:
            o["name"] += str(seen[o["name"]])
    names = [o["name"] for o in outs]
    if len(set(names)) != len(
        names
    ):  # an unnamed output's generated name ("image2") equals a name the author chose
        raise DeclarationError(
            "tool %r: duplicate output names %s: give the outputs different Name(...)s" % (tool_id, names)
        )
    return cast(list[OutputSchema], outs)


def describe_tool(t: Tool) -> ToolSchema:
    """Schema of one registered tool, or DeclarationError naming what is wrong with its signature."""
    fn = t.fn
    sig = inspect.signature(fn)
    try:
        hints = get_type_hints(fn, include_extras=True)
    except Exception as e:
        raise DeclarationError("tool %r: cannot resolve annotations (%s)" % (t.id, e)) from e
    argdoc = _docstring_args(fn.__doc__)
    ins: list[ParamSchema] = []
    for name, p in sig.parameters.items():
        if name not in hints:
            raise DeclarationError("tool %r: parameter %r has no type annotation" % (t.id, name))
        ins.append(_param(name, p, hints[name], argdoc))
    _check_input_references(t.id, ins)
    outs = _outputs(hints.get("return", inspect.Signature.empty), t.id)
    _check_output_references(t.id, ins, outs)
    desc = (inspect.getdoc(fn) or "").split("\n\n")[0].replace("\n", " ").strip()
    schema: ToolSchema = {"id": t.id, "label": t.label, "inputs": ins, "outputs": outs}
    if desc:
        schema["description"] = desc
    if not t.run_again:  # written only when False: a missing key is the default (the form comes back)
        schema["run_again"] = False
    return schema


def _check_input_references(tool_id: str, ins: list[ParamSchema]) -> None:
    """PixelSizeOf, RegionOf and EnabledWhen must name a suitable parameter of the same tool."""
    names = {i["name"] for i in ins}
    for i in ins:
        if "pixel_size_of" in i and i["pixel_size_of"] not in names:
            raise DeclarationError(
                "tool %r: PixelSizeOf(%r) names no parameter" % (tool_id, i["pixel_size_of"])
            )
    kinds = {i["name"]: i["type"] for i in ins}
    for i in ins:
        if "region_of" in i and kinds.get(i["region_of"]) != "image":
            raise DeclarationError(
                "tool %r: RegionOf(%r) on %r must name an Image parameter of the same tool"
                % (tool_id, i["region_of"], i["name"])
            )
    for i in ins:
        rule = i.get("enabled_when")
        if rule and rule["param"] not in names:
            raise DeclarationError(
                "tool %r: EnabledWhen(%r) on %r names no parameter" % (tool_id, rule["param"], i["name"])
            )
        if rule and rule["param"] == i["name"]:
            raise DeclarationError("tool %r: parameter %r cannot be enabled by itself" % (tool_id, i["name"]))


def _check_output_references(tool_id: str, ins: list[ParamSchema], outs: list[OutputSchema]) -> None:
    """An output's apply_to / relative_to must name a parameter of the same tool."""
    names = {i["name"] for i in ins}
    for o in outs:
        for k in ("apply_to", "relative_to"):
            if k in o.get("display", {}) and o["display"][k] not in names:
                raise DeclarationError(
                    "tool %r: output %r refers to unknown parameter %r"
                    % (tool_id, o["name"], o["display"][k])
                )


def describe_tools(
    module_name: str | None = None, application: str | None = None, version: str | None = None
) -> AppSchema:
    """Deterministic JSON-compatible schema for all tools declared by `module_name`."""
    ts = sorted(tools_in(module_name), key=lambda t: t.id)
    out: AppSchema = {
        "protocol": PROTOCOL,
        "tools_version": __version__,
        "features": sorted(FEATURES),
        "tools": [describe_tool(t) for t in ts],
    }
    _check_choice_sources(out["tools"])
    if application:
        out["application"] = application
    if version:
        out["version"] = version
    return out


def _check_choice_sources(tools: list[ToolSchema]) -> None:
    """ChoicesFrom must point at a tool of the app that can be called with the declared `depends` alone."""
    by_id = {t["id"]: t for t in tools}
    for t in tools:
        for p in t["inputs"]:
            src = p.get("choices_from")
            if not src:
                continue
            where = "tool %r parameter %r: ChoicesFrom(%r)" % (t["id"], p["name"], src["tool"])
            source = by_id.get(src["tool"])
            if source is None:
                raise DeclarationError("%s names no tool of this app" % where)
            if source["id"] == t["id"]:
                raise DeclarationError("%s cannot be the tool itself" % where)
            if not any(o["type"] == "values" for o in source["outputs"]):
                raise DeclarationError("%s: the source tool must return Scalars" % where)
            mine = {i["name"] for i in t["inputs"]}
            theirs = {i["name"]: i for i in source["inputs"]}
            for name in src["depends"]:
                if name not in mine or name not in theirs:
                    raise DeclarationError("%s: depends %r must be a parameter of both tools" % (where, name))
            for name, i in theirs.items():
                if name not in src["depends"] and i["required"]:
                    raise DeclarationError(
                        "%s: the source tool's required parameter %r is not in depends" % (where, name)
                    )


def inputs_without_description(schema: AppSchema) -> list[tuple[str, list[str]]]:
    """(tool id, its inputs that have no description), for each tool with at least one. A description is recommended for every
    input: hosts show it as the input's help (tooltip, ⓘ). `check` and `test` warn about these; they never fail for it (#147).
    """
    found = []
    for t in schema["tools"]:
        names = [p["name"] for p in t["inputs"] if not str(p.get("description", "")).strip()]
        if names:
            found.append((t["id"], names))
    return found


def missing_description_warning(tool_id: str, names: list[str]) -> str:
    """The one warning line for a tool whose inputs `names` have no description (said the same way by `check` and `test`)."""
    return 'tool %s: %d %s no description (%s): add Description("...") or an Args: entry in the docstring' % (
        tool_id,
        len(names),
        "input has" if len(names) == 1 else "inputs have",
        ", ".join(names),
    )
