import ast
import csv
import itertools
import os
import re
import warnings
import pandas as pd
import numpy as np

from .unit import Quantity, Unit, DIMENSIONLESS_UNIT
from . import basic_units

_SUPERSCRIPT_TABLE = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻", "0123456789+-")
_SUPERSCRIPT_RE = re.compile(r"[⁺⁻]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+")

# A number written with a decimal comma ("0,1", "-2,5e-3"), optionally followed by a unit ("1,5 m").
_COMMA_DECIMAL_RE = re.compile(r"[-+]?\d+,\d+(?:[eE][-+]?\d+)?")
_COMMA_DECIMAL_CELL_RE = re.compile(r"\s*[-+]?\d+,\d+(?:[eE][-+]?\d+)?(?:\s+\S.*)?")
_DOT_DECIMAL_CELL_RE = re.compile(r"\s*[-+]?\d+\.\d+")

# Registro global de unidades adicionales aportadas por otros módulos (p. ej. physics_units, chemistry_units).
_EXTRA_UNITS = {}
_ACTIVE_LOADERS = []


def _extract_units_from_source(source):
    """Extrae pares {nombre_o_simbolo: Unit} desde un módulo, dict o iterable."""
    found = {}
    if isinstance(source, dict):
        items = source.items()
    elif hasattr(source, "__dict__"):
        items = vars(source).items()
    else:
        items = [(getattr(u, "symbol", None), u) for u in source]

    for name, obj in items:
        if isinstance(obj, Unit):
            if obj.symbol:
                found[obj.symbol] = obj
            if isinstance(name, str) and name:
                found.setdefault(name, obj)
    return found


def register_units(source):
    """Registra unidades (desde un módulo, dict o colección de Unit) para el parser de load_data."""
    new_units = _extract_units_from_source(source)
    if not new_units:
        return
    _EXTRA_UNITS.update(new_units)
    for loader in _ACTIVE_LOADERS:
        loader.add_units(new_units)


def _normalize_number(text):
    """'0,1' -> '0.1' (decimal comma). Any other text is returned unchanged."""
    if isinstance(text, str):
        stripped = text.strip()
        if _COMMA_DECIMAL_RE.fullmatch(stripped):
            return stripped.replace(",", ".")
    return text


def _sniff_text_format(filepath, kwargs):
    """Detects the field delimiter and the decimal separator of a text table.

    Only what the caller did NOT specify (``sep``/``delimiter``, ``decimal``) is detected, so explicit
    arguments always win. Returns a dict of extra ``pandas.read_csv`` keyword arguments (possibly empty).
    Any problem simply means "no detection": pandas defaults are used.
    """
    if not isinstance(filepath, (str, os.PathLike)):
        return {}
    need_sep = "sep" not in kwargs and "delimiter" not in kwargs
    need_dec = "decimal" not in kwargs
    if not (need_sep or need_dec):
        return {}

    try:
        skip = kwargs.get("skiprows", 0)
        skip = skip if isinstance(skip, int) else 0
        encoding = kwargs.get("encoding") or "utf-8-sig"
        with open(filepath, "r", encoding=encoding, errors="replace", newline="") as fh:
            raw = list(itertools.islice(fh, skip + 40))
        comment = kwargs.get("comment")
        lines = [ln for ln in raw[skip:]
                 if ln.strip() and not (comment and ln.lstrip().startswith(comment))]
        if len(lines) < 1:
            return {}

        found = kwargs.get("sep", kwargs.get("delimiter"))
        if need_sep:
            found, best_cols = None, 1
            for cand in (",", ";", "\t", "|"):
                try:
                    rows = list(csv.reader(lines, delimiter=cand))
                except csv.Error:
                    continue
                lengths = [len(r) for r in rows]
                mode = max(set(lengths), key=lengths.count)
                # The header must have the same number of fields as most rows.
                if mode > best_cols and lengths[0] == mode and lengths.count(mode) >= 0.8 * len(lengths):
                    found, best_cols = cand, mode

        result = {}
        if need_sep and found is not None and found != ",":
            result["sep"] = found

        if need_dec:
            sep = found if isinstance(found, str) and found else ","
            if sep != ",":
                comma_cells = dot_cells = 0
                for row in csv.reader(lines[1:], delimiter=sep):
                    for cell in row:
                        if _COMMA_DECIMAL_CELL_RE.fullmatch(cell):
                            comma_cells += 1
                        elif _DOT_DECIMAL_CELL_RE.match(cell):
                            dot_cells += 1
                if comma_cells > 0 and dot_cells == 0:
                    result["decimal"] = ","
        return result
    except Exception:
        return {}


class Loader:
    """Loads CSV/Excel files and automatically associates uncertainty columns."""

    def __init__(self):
        self.unit_registry = {}
        for attr_name in dir(basic_units):
            attr = getattr(basic_units, attr_name)
            if isinstance(attr, Unit):
                self.unit_registry[attr.symbol] = attr
                # Also allows using the unit's Python name.
                self.unit_registry.setdefault(attr_name, attr)

        # Incorpora unidades adicionales ya registradas previamente.
        self.unit_registry.update(_EXTRA_UNITS)
        self.sorted_symbols = sorted(self.unit_registry, key=len, reverse=True)
        _ACTIVE_LOADERS.append(self)

    def add_units(self, units_map):
        """Añade nuevas unidades en caliente al registro de este Loader."""
        if not units_map:
            return
        self.unit_registry.update(units_map)
        self.sorted_symbols = sorted(self.unit_registry, key=len, reverse=True)

    def _parse_unit_expression(self, expression):
        """Evaluates unit expressions without executing arbitrary code."""
        expr = expression.strip().replace("·", "*").replace("⋅", "*")
        # Unicode exponents (², ³, ⁻¹, ...) -> **n
        expr = _SUPERSCRIPT_RE.sub(lambda m: "**" + m.group(0).translate(_SUPERSCRIPT_TABLE), expr)
        expr = expr.replace("^", "**").replace(" ", "")
        if not expr:
            return None

        # Restricted AST: registered names, 1, multiplication, division, and powers.
        try:
            tree = ast.parse(expr, mode="eval")
        except SyntaxError:
            return None

        def evaluate(node):
            if isinstance(node, ast.Expression):
                return evaluate(node.body)
            if isinstance(node, ast.Name):
                return self.unit_registry.get(node.id)
            if isinstance(node, ast.Constant) and node.value == 1:
                return 1
            if isinstance(node, ast.BinOp):
                left, right = evaluate(node.left), evaluate(node.right)
                if left is None or right is None:
                    return None
                if isinstance(node.op, ast.Mult):
                    return left * right
                if isinstance(node.op, ast.Div):
                    if left == 1:
                        return 1 / right if isinstance(right, Unit) else None
                    return left / right
                if isinstance(node.op, ast.Pow) and isinstance(right, (int, float)):
                    return left ** right
            if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
                value = evaluate(node.operand)
                return -value if isinstance(value, (int, float)) else None
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
                return node.value
            return None

        result = evaluate(tree)
        return result if isinstance(result, Unit) else None

    def _find_unit_in_string(self, text):
        """Extracts units from names/cells: 'Time (s)', 'Velocity [m/s]', '2 m/s'."""
        if not isinstance(text, str):
            return None, text
        cleaned = text.strip()

        # Unit between delimiters. Tries from right to left to allow names
        # containing parentheses unrelated to units.
        for match in reversed(list(re.finditer(r"[\(\[\{]([^\)\]\}]+)[\)\]\}]", cleaned))):
            if match.group(0).startswith("[") and match.group(1).strip() == "1":
                # "[1]" is how a dimensionless quantity is written by Data.to_pandas
                unit = DIMENSIONLESS_UNIT
            else:
                unit = self._parse_unit_expression(match.group(1))
            if unit is not None:
                base = (cleaned[:match.start()] + cleaned[match.end():]).strip()
                return unit, base

        # Unit at the end separated by space: "velocity m/s" or "12 kg·m/s²".
        # Most common Unicode exponents are translated to powers.
        normalized = cleaned.replace("²", "**2").replace("³", "**3")
        for split in range(len(normalized) - 1, 0, -1):
            if not normalized[split].isspace():
                continue
            candidate = normalized[split:].strip()
            unit = self._parse_unit_expression(candidate)
            if unit is not None:
                return unit, normalized[:split].strip()
        return None, cleaned

    def _parse_error_column_name(self, col_name):
        """Returns (base_name, error_unit) if the column name represents an uncertainty."""
        cleaned = str(col_name).strip()
        suffix = r"(?:err|error|unc|uncertainty|uncert|sigma)"

        # Common case: time_err (s), time_error [ms], etc.
        match = re.match(
            rf"^(.*?)[\s_-]+{suffix}\s*(?:[\(\[\{{](.*?)[\)\]\}}])?$",
            cleaned, re.IGNORECASE
        )
        if match:
            base = match.group(1).strip()
            unit = self._parse_unit_expression(match.group(2)) if match.group(2) else None
            if unit is None:
                unit, base = self._find_unit_in_string(base)
            return base, unit

        # Also supports time (s)_err or time [s]_err.
        match = re.match(rf"^(.*?)[\s_-]+{suffix}$", cleaned, re.IGNORECASE)
        if match:
            base_with_unit = match.group(1).strip()
            unit, base = self._find_unit_in_string(base_with_unit)
            return base, unit

        # Forms time (err) and time [err].
        unit, base = self._find_unit_in_string(cleaned)
        for pattern in (rf"^(.*?)\s*\({suffix}\)$", rf"^(.*?)\s*\[{suffix}\]$"):
            match = re.match(pattern, base, re.IGNORECASE)
            if match:
                return match.group(1).strip(), unit
        return None, None

    def parse_column(self, col_name, series):
        clean_name = str(col_name).strip()
        detected_unit, base_name = self._find_unit_in_string(clean_name)
        if detected_unit is not None:
            clean_name = base_name

        values = []
        unit_from_cells = None
        all_numeric = True

        for value in series:
            if pd.isna(value):
                values.append(np.nan)
                continue
            if isinstance(value, (int, float, np.number)):
                values.append(float(value))
                continue
            if isinstance(value, str):
                cell_unit, numeric_text = self._find_unit_in_string(value)
                try:
                    # Also accepts decimal commas ("0,1"), typical of CSVs written by Spanish-locale Excel.
                    number = float(_normalize_number(numeric_text))
                except (TypeError, ValueError):
                    all_numeric = False
                    break
                if cell_unit is not None:
                    if unit_from_cells is None:
                        unit_from_cells = cell_unit
                    elif cell_unit.dimension != unit_from_cells.dimension:
                        raise ValueError(f"Incompatible units in column '{col_name}'.")
                    else:
                        number *= cell_unit.factor / unit_from_cells.factor
                values.append(number)
            else:
                all_numeric = False
                break

        if not all_numeric:
            return clean_name, series.to_numpy()

        unit = detected_unit or unit_from_cells
        arr = np.asarray(values, dtype=float)
        return clean_name, arr * unit if unit is not None else arr


def load_data(filepath, sheet_name=0, **kwargs):
    """Loads CSV/Excel, recognizes uncertainties, and returns a Data object.

    For text files the field delimiter (``,`` ``;`` tab ``|``) and the decimal separator (``.`` or ``,``)
    are detected automatically. Pass ``sep=``/``delimiter=`` and/or ``decimal=`` to override the detection.
    """
    path = str(filepath).lower()

    if path.endswith(".csv"):
        df = pd.read_csv(filepath, **{**_sniff_text_format(filepath, kwargs), **kwargs})
    elif path.endswith((".xls", ".xlsx", ".xlsm", ".xlsb")):
        df = pd.read_excel(filepath, sheet_name=sheet_name, **kwargs)
    else:
        try:
            df = pd.read_csv(filepath, **{**_sniff_text_format(filepath, kwargs), **kwargs})
        except Exception:
            df = pd.read_excel(filepath, sheet_name=sheet_name, **kwargs)

    if df.shape[1] == 1 and any(ch in str(df.columns[0]) for ch in ";\t|"):
        warnings.warn("load_data: the file was read as a single column; the delimiter is probably "
                      "wrong. Pass sep=';' (or the right one) explicitly.", stacklevel=2)

    return dataframe_to_data(df)


def dataframe_to_data(df):
    """Converts a pandas DataFrame into a Data object (same rules as load_data).

    Units are read from the headers ('Time (s)', 'v [m/s]', 'v [m·s⁻¹]') or from the cells
    ('2 m/s'), and columns such as 'x_err', 'x error (m)', 'x_unc' are attached as the
    uncertainty of 'x'.
    """
    from .data import Data

    loader = Loader()
    parsed = {}
    errors = {}
    original_to_clean = {}

    for original_name in df.columns:
        original_name = str(original_name)
        clean_name, parsed_data = loader.parse_column(original_name, df[original_name])
        parsed[original_name] = (clean_name, parsed_data)
        original_to_clean[original_name] = clean_name

    def error_target(original):
        """Clean name of the quantity this column is the uncertainty of (None: not an error column)."""
        base, error_unit = loader._parse_error_column_name(original)
        if base is None:
            return None, None
        # The quantity name might contain a unit in its own header.
        _, clean_base = loader._find_unit_in_string(base)
        return clean_base, error_unit

    # Names of the columns that are not (candidate) error columns.
    main_names = {clean for original, (clean, _) in parsed.items() if error_target(original)[0] is None}

    # First, identify the error columns. An "x_err" column without an "x" column is NOT an uncertainty
    # of anything: it is kept as a normal column instead of being silently discarded.
    def is_error_column(original):
        return error_target(original)[0] in main_names

    for original_name, (clean_name, values) in parsed.items():
        if not is_error_column(original_name):
            continue
        base_name, error_unit = error_target(original_name)
        errors[base_name] = (values, error_unit, original_name)

    data_dict = {}
    for original_name, (clean_name, values) in parsed.items():
        if is_error_column(original_name):
            continue

        error_entry = errors.get(clean_name)
        if error_entry is None:
            data_dict[clean_name] = values
            continue

        error_values, error_unit, error_col = error_entry
        if isinstance(error_values, Quantity):
            error_quantity = error_values
        elif error_unit is not None:
            error_quantity = Quantity(error_values, error_unit)
        else:
            error_quantity = None

        if isinstance(values, Quantity):
            if error_quantity is not None:
                converted_error = error_quantity.convert_to(values.unit)
                error_array = converted_error.value
            else:
                # If no unit was specified in the _err column, it is understood
                # to be expressed in the quantity's unit.
                error_array = np.asarray(error_values, dtype=float)
            data_dict[clean_name] = Quantity(values.value, values.unit, error_array)
        else:
            # If the main column doesn't declare a unit but _err does,
            # interpret both as being expressed in that unit.
            if error_quantity is not None:
                unit = error_quantity.unit
                error_array = error_quantity.value
            else:
                unit = getattr(basic_units, "counts", None)
                if unit is None:
                    raise ValueError(
                        f"Column '{error_col}' has uncertainty, but "
                        f"'{clean_name}' has no unit and basic_units.counts does not exist."
                    )
                error_array = np.asarray(error_values, dtype=float)
            data_dict[clean_name] = Quantity(values, unit, error_array)

    return Data(data_dict)