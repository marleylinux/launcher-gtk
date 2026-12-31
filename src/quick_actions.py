"""Safe quick actions for inline math evaluation and command launching."""
import ast
import math
import operator
import os
import shlex
import shutil

_MAX_EXPR_LENGTH = 256
_MAX_AST_NODES = 64
_MAX_EXPONENT = 1000
_MAX_INT_BITS = 4096

_CONSTANTS: dict[str, float] = {
    "pi": math.pi,
    "e": math.e,
}

_BINARY_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
}

_UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _safe_log(*args: int | float) -> float:
    if len(args) == 1:
        return math.log(args[0])
    if len(args) == 2:
        return math.log(args[0], args[1])
    raise ValueError("log expects one or two arguments")


def _safe_round(*args: int | float) -> int | float:
    if len(args) == 1:
        return round(args[0])
    if len(args) == 2:
        ndigits = args[1]
        if not isinstance(ndigits, int) or isinstance(ndigits, bool):
            raise ValueError("round precision must be an integer")
        if abs(ndigits) > 15:
            raise ValueError("round precision out of range")
        return round(args[0], ndigits)
    raise ValueError("round expects one or two arguments")


_FUNCTIONS = {
    "sqrt": (math.sqrt, 1, 1),
    "sin": (math.sin, 1, 1),
    "cos": (math.cos, 1, 1),
    "tan": (math.tan, 1, 1),
    "abs": (abs, 1, 1),
    "round": (_safe_round, 1, 2),
    "log": (_safe_log, 1, 2),
    "log10": (math.log10, 1, 1),
}


def _safe_pow(left: int | float, right: int | float) -> int | float:
    if abs(right) > _MAX_EXPONENT:
        raise ValueError("Exponent out of safe range")
    if left == 0 and right < 0:
        raise ZeroDivisionError("Zero cannot be raised to a negative power")
    if isinstance(left, int) and isinstance(right, int) and right > 0:
        if left != 0 and abs(left).bit_length() * right > _MAX_INT_BITS:
            raise ValueError("Power result exceeds safe size")
    elif isinstance(left, float) or isinstance(right, float):
        if left != 0 and right > 0:
            est = right * math.log10(abs(left))
            if est > 300:
                raise OverflowError("Power result exceeds float range")
    res = left ** right
    if isinstance(res, complex):
        raise ValueError("Complex numbers are not supported")
    return res


def _eval_node(node: ast.AST) -> int | float:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)

    if isinstance(node, ast.Constant):
        val = node.value
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            raise ValueError("Unsupported constant")
        return val

    if isinstance(node, ast.Name):
        key = node.id.lower()
        if key in _CONSTANTS:
            return _CONSTANTS[key]
        raise ValueError(f"Unknown symbol: {node.id}")

    if isinstance(node, ast.UnaryOp):
        op_fn = _UNARY_OPS.get(type(node.op))
        if op_fn is None:
            raise ValueError("Unsupported unary operator")
        return op_fn(_eval_node(node.operand))

    if isinstance(node, ast.BinOp):
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if isinstance(node.op, ast.Pow):
            return _safe_pow(left, right)
        op_fn = _BINARY_OPS.get(type(node.op))
        if op_fn is None:
            raise ValueError("Unsupported binary operator")
        return op_fn(left, right)

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.keywords:
            raise ValueError("Unsupported function call")
        entry = _FUNCTIONS.get(node.func.id.lower())
        if entry is None:
            raise ValueError(f"Unknown function: {node.func.id}")
        fn, min_args, max_args = entry
        if not (min_args <= len(node.args) <= max_args):
            raise ValueError("Invalid argument count")
        args = [_eval_node(arg) for arg in node.args]
        return fn(*args)

    raise ValueError(f"Unsupported expression node: {type(node).__name__}")


def _format_number(value: int | float) -> str | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if isinstance(value, int):
        if abs(value).bit_length() > _MAX_INT_BITS:
            return None
        return str(value)
    if not math.isfinite(value):
        return None
    if abs(value) < 1e-12:
        return "0"
    if abs(value) >= 1e15 or abs(value) < 1e-6:
        return f"{value:.6g}"
    if value.is_integer():
        return str(int(value))
    text = f"{value:.6f}".rstrip("0").rstrip(".")
    if text in ("", "-0"):
        return "0"
    return text


def evaluate_math(query: str) -> str | None:
    """Safely evaluate a math expression using Python AST without eval."""
    raw = (query or "").strip()
    if not raw:
        return None

    explicit = raw.startswith("=")
    expr = raw[1:].strip() if explicit else raw
    if not expr or len(expr) > _MAX_EXPR_LENGTH:
        return None

    try:
        tree = ast.parse(expr, mode="eval")
    except (SyntaxError, ValueError):
        return None

    node_count = 0
    has_op_or_call = False
    for node in ast.walk(tree):
        node_count += 1
        if node_count > _MAX_AST_NODES:
            return None
        if isinstance(node, (ast.BinOp, ast.Call)):
            has_op_or_call = True

    if not explicit and not has_op_or_call:
        return None

    try:
        result = _eval_node(tree)
        return _format_number(result)
    except (ValueError, TypeError, ZeroDivisionError, OverflowError, ArithmeticError):
        return None


def parse_run_command(query: str) -> tuple[str, list[str], bool] | None:
    """Parse an explicit run command prefixed with '>' or '>>' into display text, argv, and terminal flag."""
    raw = (query or "").strip()
    if not raw.startswith(">"):
        return None
    if raw.startswith(">>"):
        in_terminal = True
        body = raw[2:].strip()
    else:
        in_terminal = False
        body = raw[1:].strip()
    if not body:
        return None
    try:
        argv = shlex.split(body)
    except ValueError:
        return None
    if not argv:
        return None
    expanded = [os.path.expanduser(tok) for tok in argv]
    return (body, expanded, in_terminal)


def can_run_direct_command(query: str) -> list[str] | None:
    """Return argv if query is a runnable command found on PATH."""
    raw = (query or "").strip()
    if not raw or raw.startswith(">") or raw.startswith("="):
        return None
    try:
        argv = shlex.split(raw)
    except ValueError:
        return None
    if not argv:
        return None
    cmd0 = os.path.expanduser(argv[0])
    if shutil.which(cmd0):
        return [cmd0] + [os.path.expanduser(tok) for tok in argv[1:]]
    return None
