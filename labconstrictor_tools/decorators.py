"""@tool registration. Registration only records the function; nothing scientific runs or is imported."""

from collections.abc import Callable
from typing import Any, cast

_REGISTRY: dict[str, "Tool"] = {}


class Tool:
    """One registered function; `module` is kept so a module's tools can be dropped together (`forget_module`)."""

    def __init__(self, fn: Callable[..., Any], id: str, label: str, run_again: bool = True) -> None:
        self.fn, self.id, self.label, self.module = fn, id, label, fn.__module__
        self.run_again = run_again


def tool(
    label: str | Callable[..., Any] | None = None, *, id: str | None = None, run_again: bool = True
) -> Any:
    """@tool("Calculate Track Metrics")   or   @tool()   (label defaults to the function name).

    ``run_again=False``: a host whose form closes for a run (Fiji) does not bring the form back after a successful run,
    for a tool a person seldom runs twice in a row, such as a long training.
    """
    if not isinstance(run_again, bool):
        raise TypeError("@tool(run_again=...) takes True or False, got %r" % (run_again,))
    if callable(label) and id is None:  # bare @tool
        fn, label = label, None
        return _register(fn, None, None)

    def deco(fn: Callable[..., Any]) -> Callable[..., Any]:
        # `label` is text here: a callable label took the bare-@tool branch above
        return _register(fn, cast("str | None", label), id, run_again)

    return deco


def _register(
    fn: Callable[..., Any], label: str | None, id: str | None, run_again: bool = True
) -> Callable[..., Any]:
    tid = id or fn.__name__
    if (
        tid in _REGISTRY
        and _REGISTRY[tid].fn is not fn
        and (_REGISTRY[tid].module, _REGISTRY[tid].fn.__qualname__) != (fn.__module__, fn.__qualname__)
    ):
        raise ValueError("duplicate tool id %r (already declared in %s)" % (tid, _REGISTRY[tid].module))
    _REGISTRY[tid] = Tool(fn, tid, label or fn.__name__.replace("_", " ").capitalize(), run_again)
    fn.__lc_tool__ = _REGISTRY[tid]  # type: ignore[attr-defined]  # functions accept new attributes; notebook.ToolForm reads it back
    return fn


def tools_in(module_name: str | None = None) -> list[Tool]:
    return [t for t in _REGISTRY.values() if module_name is None or t.module == module_name]


def clear() -> None:
    _REGISTRY.clear()


def forget_module(module_name: str) -> None:
    """Drop the registrations of one module (temporary modules created while checking notebook cells)."""
    for tid in [t.id for t in tools_in(module_name)]:
        del _REGISTRY[tid]
