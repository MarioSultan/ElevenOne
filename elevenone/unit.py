from .dimension import *
import numpy as np
from fractions import Fraction

_basic_symbols = ["m", "kg", "s", "A", "K", "mol", "cd", "rad"]


def _format_exponent(sym, exp):
    """``sym`` raised to ``exp``: superscripts for integers (2.0 -> ²), ^(p/q) for fractions."""
    frac = Fraction(float(exp)).limit_denominator(1000)
    if frac == 1:
        return sym
    if frac.denominator == 1:
        return sym + str(frac.numerator).translate(str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻"))
    return f"{sym}^({frac})"


def _format_dimension_symbol(dim_list):
    pos_parts = []
    neg_parts = []
    for sym, exp in zip(_basic_symbols, dim_list):
        if abs(exp) < 1e-9:
            continue
        part = _format_exponent(sym, exp)
        
        if exp > 0:
            pos_parts.append(part)
        else:
            neg_parts.append(part)
            
    all_parts = pos_parts + neg_parts
    if not all_parts:
        return "1"
    return "·".join(all_parts)


def _compose(dimension, factor, *terms):
    """Builds the unit resulting from ``terms``, given as (unit, exponent) pairs."""
    parts = {}
    for unit, n in terms:
        for sym, exp in unit.parts.items():
            parts[sym] = parts.get(sym, 0) + exp * n
    parts = {sym: exp for sym, exp in parts.items() if abs(exp) > 1e-9}

    # Coherent SI units (factor 1): base-unit symbol, as before
    if np.isclose(factor, 1.0, rtol=1e-12, atol=0.0):
        return Unit(dimension, None, factor)

    out = []
    for sym, exp in sorted(parts.items(), key=lambda kv: kv[1] < 0):
        if abs(exp - 1) > 1e-9 and any(c in sym for c in "/·^ ⁰¹²³⁴⁵⁶⁷⁸⁹"):
            sym = f"({sym})"
        out.append(_format_exponent(sym, exp))
    unit = Unit(dimension, "·".join(out) or f"{factor:g}", factor)
    unit.parts = parts
    return unit


class Unit:
    __array_priority__ = 1000

    def __init__(self, dimension: Dimension, symbol: str = None, factor: float = 1.0,
                 offset: float = 0.0, linear: bool = True):
        self.dimension = dimension
        if symbol is None:
            self.symbol = _format_dimension_symbol(dimension.dimension)
        else:
            self.symbol = symbol
        self.factor = factor
        self.offset = offset
        self.linear = linear
        self.parts = {} if self.symbol == "1" else {self.symbol: 1}

    def __str__(self):
        return self.symbol

    def __repr__(self):
        return f"Unit({self.symbol!r})"

    def __mul__(self, other):
        if isinstance(other, Unit):
            new_dim = self.dimension * other.dimension
            return _compose(new_dim, self.factor * other.factor, (self, 1), (other, 1))
        if isinstance(other, (int, float, np.number, np.ndarray, list, tuple)):
            return Quantity(other, self)

    def __rmul__(self, other):
        if isinstance(other, (int, float, np.number, np.ndarray, list, tuple)):
            return Quantity(other, self)

    def __truediv__(self, other):
        if isinstance(other, Unit):
            new_dim = self.dimension / other.dimension
            return _compose(new_dim, self.factor / other.factor, (self, 1), (other, -1))

    def __rtruediv__(self, other):
        if isinstance(other, (int, float, np.number, np.ndarray, list, tuple)) and np.all(np.asarray(other) == 1):
            new_dim = DIMENSIONLESS / self.dimension
            return _compose(new_dim, 1 / self.factor, (self, -1))

    def __pow__(self, n):
        new_dim = self.dimension ** n
        return _compose(new_dim, self.factor ** n, (self, n))


# Standard predefined units for mathematical operations
RADIAN = Unit(ANGULAR, "rad", 1.0)
DIMENSIONLESS_UNIT = Unit(DIMENSIONLESS, "1", 1.0)


# ------------------------------------------------------------------------------
# Global unit scheme hook (installed by unit_scheme.set_scheme)
# ------------------------------------------------------------------------------
# None (the default) means "no scheme": every quantity is displayed in the unit it
# carries, exactly as before. Schemes only affect presentation, never arithmetic.
_scheme_hook = None


def _error_decimals(error, digits):
    """Decimal place that keeps ``digits`` significant figures of ``error`` (None if unusable)."""
    if not np.isfinite(error) or error <= 0:
        return None
    exponent = int(f"{error:.{digits - 1}e}".split("e")[1])
    return digits - 1 - exponent


def _scheme_view(q):
    """Returns ``q`` expressed in the active unit scheme (``q`` itself if none is active)."""
    hook = _scheme_hook
    return q if hook is None else hook(q)


class Quantity:
    """Physical quantity with standard uncertainty (1 sigma)."""
    __array_priority__ = 1000

    def __init__(self, value, unit: Unit, error=None):
        self.value = np.asarray(value)
        self.unit = unit

        if isinstance(error, Quantity):
            error = error.convert_to(unit).value
        if error is None:
            self.error = np.zeros_like(self.value, dtype=float)
        else:
            self.error = np.broadcast_to(np.asarray(error, dtype=float), self.value.shape).copy()

    @property
    def magnitude(self):
        return self.value

    @property
    def units(self):
        return self.unit

    def set_error(self, error):
        """Easily modifies the quantity's error."""
        if isinstance(error, Quantity):
            error = error.convert_to(self.unit).value
        if error is None:
            self.error = np.zeros_like(self.value, dtype=float)
        else:
            self.error = np.broadcast_to(np.asarray(error, dtype=float), self.value.shape).copy()
        return self

    def __str__(self):
        q = _scheme_view(self)
        if np.any(q.error != 0):
            return f"({q.value} ± {q.error}) {q.unit.symbol}"
        return f"{q.value} {q.unit.symbol}"

    def __repr__(self):
        q = _scheme_view(self)
        return f"Quantity({q.value!r}, {q.unit!r}, error={q.error!r})"

    def __format__(self, spec):
        """``f"{q:.2f}"`` formats value and error; ``f"{q:u}"`` or ``f"{q:2u}"`` rounds both
        to 1 (or 2) significant figures of the error, keeping trailing zeros."""
        if not spec:
            return str(self)
        q = _scheme_view(self)
        by_error = spec.endswith("u")
        digits = int(spec[:-1] or 1) if by_error else None

        def one(v, e):
            if by_error:
                d = _error_decimals(e, digits)
                if d is None:
                    return f"{v}"
                v, e = np.round(v, d), np.round(e, d)
                text_v, text_e = f"{v:.{max(d, 0)}f}", f"{e:.{max(d, 0)}f}"
            else:
                text_v, text_e = format(v, spec), format(e, spec)
            return f"({text_v} ± {text_e})" if e != 0 else text_v

        if q.value.ndim == 0:
            body = one(q.value.item(), q.error.item())
        else:
            body = "[" + ", ".join(one(v, e) for v, e in zip(q.value.flat, q.error.flat)) + "]"
        return f"{body} {q.unit.symbol}"

    # ---- Rounding (for presentation: do not round intermediate results) ----

    def round(self, decimals=0):
        """Rounds value and error to a number of decimal places."""
        return Quantity(np.round(self.value, decimals), self.unit, np.round(self.error, decimals))

    def __round__(self, ndigits=None):
        return self.round(0 if ndigits is None else ndigits)

    def round_to_error(self, digits=1):
        """Rounds the error to ``digits`` significant figures and the value to the same place.
        Entries without error are left unchanged."""
        if digits < 1:
            raise ValueError("digits must be at least 1.")
        value = np.array(self.value, dtype=float)
        error = np.array(self.error, dtype=float)
        for i in np.ndindex(value.shape):
            d = _error_decimals(error[i], digits)
            if d is not None:
                value[i] = np.round(value[i], d)
                error[i] = np.round(error[i], d)
        return Quantity(value, self.unit, error)

    # ---- Laboratory statistics ----

    @property
    def relative_error(self):
        """error / |value| (multiply by 100 for a percentage)."""
        with np.errstate(divide="ignore", invalid="ignore"):
            return self.error / np.abs(self.value)

    def median(self):
        """Median of the values (its error is the median of the errors)."""
        return Quantity(np.median(self.value), self.unit, np.median(self.error))

    def sem(self):
        """Standard error of the mean from the scatter of the data (ddof=1)."""
        if self.value.size < 2:
            raise ValueError("At least two measurements are needed.")
        return Quantity(np.std(self.value, ddof=1) / np.sqrt(self.value.size), self.unit)

    def mean_total(self):
        """Mean whose error adds in quadrature the propagated errors and the standard error."""
        mean = self.mean()
        return Quantity(mean.value, self.unit, np.hypot(mean.error, self.sem().value))

    def weighted_mean(self):
        """Mean weighted by 1/error². All errors must be positive."""
        if np.any(self.error <= 0):
            raise ValueError("All errors must be positive.")
        w = 1.0 / self.error**2
        return Quantity(np.sum(w * self.value) / np.sum(w), self.unit, np.sqrt(1.0 / np.sum(w)))

    def __array__(self, dtype=None, copy=None):
        arr = np.asarray(self.value, dtype=dtype)
        return arr.copy() if copy else arr

    def __len__(self):
        return len(self.value)

    def __getitem__(self, key):
        return Quantity(self.value[key], self.unit, self.error[key])

    def __iter__(self):
        for i in range(len(self.value)):
            yield Quantity(self.value[i], self.unit, self.error[i])

    @staticmethod
    def _as_array(value):
        return np.asarray(value)

    def convert_to(self, target_unit: Unit):
        if self.unit.dimension != target_unit.dimension:
            raise ValueError(f"Cannot convert units of different dimensions: {self.unit.dimension} vs {target_unit.dimension}.")
        base_value = self.value * self.unit.factor + self.unit.offset
        target_value = (base_value - target_unit.offset) / target_unit.factor
        target_error = self.error * abs(self.unit.factor / target_unit.factor)
        return Quantity(target_value, target_unit, target_error)

    to = convert_to

    def to_scheme(self, scheme=None):
        """Returns this quantity expressed in a unit scheme (default: the active one).

        Without any scheme the quantity itself is returned.
        """
        from .unit_scheme import convert_to_scheme
        return convert_to_scheme(self, scheme)

    def _coerce_additive(self, other):
        if not isinstance(other, Quantity):
            raise TypeError("Addition and subtraction require another Quantity with compatible units.")
        return other.convert_to(self.unit)

    def __add__(self, other):
        other = self._coerce_additive(other)
        return Quantity(self.value + other.value, self.unit,
                        np.sqrt(self.error**2 + other.error**2))

    def __radd__(self, other):
        if np.isscalar(other) and other == 0:
            return self
        return self.__add__(other)

    def __sub__(self, other):
        other = self._coerce_additive(other)
        return Quantity(self.value - other.value, self.unit,
                        np.sqrt(self.error**2 + other.error**2))

    def __rsub__(self, other):
        if isinstance(other, Quantity):
            return other.__sub__(self)
        raise TypeError("Subtraction requires quantities with compatible units.")

    def __neg__(self):
        return Quantity(-self.value, self.unit, self.error)

    def __pos__(self):
        return self

    def __abs__(self):
        return Quantity(np.abs(self.value), self.unit, self.error)

    def __mul__(self, other):
        if isinstance(other, Quantity):
            val = self.value * other.value
            err = np.sqrt((other.value * self.error)**2 + (self.value * other.error)**2)
            return Quantity(val, self.unit * other.unit, err)
        if isinstance(other, Unit):
            return Quantity(self.value, self.unit * other, self.error)
        arr = np.asarray(other)
        return Quantity(self.value * arr, self.unit, np.abs(arr) * self.error)

    def __rmul__(self, other):
        return self.__mul__(other)

    def __truediv__(self, other):
        if isinstance(other, Quantity):
            val = self.value / other.value
            with np.errstate(divide="ignore", invalid="ignore"):
                err = np.sqrt((self.error / other.value)**2 +
                              (self.value * other.error / other.value**2)**2)
            return Quantity(val, self.unit / other.unit, err)
        if isinstance(other, Unit):
            return Quantity(self.value, self.unit / other, self.error)
        arr = np.asarray(other)
        return Quantity(self.value / arr, self.unit, self.error / np.abs(arr))

    def __rtruediv__(self, other):
        if isinstance(other, Quantity):
            return other.__truediv__(self)
        if isinstance(other, Unit):
            val = 1 / self.value
            with np.errstate(divide="ignore", invalid="ignore"):
                err = np.abs(1 / self.value**2) * self.error
            return Quantity(val, other / self.unit, err)
        arr = np.asarray(other)
        val = arr / self.value
        with np.errstate(divide="ignore", invalid="ignore"):
            err = np.abs(arr / self.value**2) * self.error
        inv_unit = self.unit ** -1
        return Quantity(val, inv_unit, err)

    def __pow__(self, n):
        val = self.value ** n
        with np.errstate(divide="ignore", invalid="ignore"):
            err = np.abs(n * self.value ** (n - 1)) * self.error
        return Quantity(val, self.unit ** n, np.nan_to_num(err, nan=0.0, posinf=0.0))

    def sum(self, *args, **kwargs):
        err = np.sqrt(np.sum(self.error**2, *args, **kwargs))
        return Quantity(np.sum(self.value, *args, **kwargs), self.unit, err)

    def mean(self, *args, **kwargs):
        axis = kwargs.get("axis", args[0] if args else None)
        count = self.value.size if axis is None else self.value.shape[axis]
        err = np.sqrt(np.sum(self.error**2, axis=axis, **{k: v for k, v in kwargs.items() if k != "axis"})) / max(count, 1)
        return Quantity(np.mean(self.value, *args, **kwargs), self.unit, err)

    def min(self, *args, **kwargs):
        idx = np.argmin(self.value, axis=kwargs.get("axis", None))
        return Quantity(np.min(self.value, *args, **kwargs), self.unit,
                        np.take_along_axis(self.error, np.expand_dims(idx, kwargs.get("axis", 0)),
                                           axis=kwargs.get("axis", 0)).squeeze() if kwargs.get("axis", None) is not None else self.error.flat[idx])

    def max(self, *args, **kwargs):
        idx = np.argmax(self.value, axis=kwargs.get("axis", None))
        return Quantity(np.max(self.value, *args, **kwargs), self.unit,
                        np.take_along_axis(self.error, np.expand_dims(idx, kwargs.get("axis", 0)),
                                           axis=kwargs.get("axis", 0)).squeeze() if kwargs.get("axis", None) is not None else self.error.flat[idx])

    def std(self, *args, **kwargs):
        axis = kwargs.get("axis", args[0] if args else None)
        mean = np.mean(self.value, axis=axis, keepdims=True)
        std = np.std(self.value, *args, **kwargs)
        n = self.value.size if axis is None else self.value.shape[axis]
        denom = np.maximum(np.abs(std) * max(n, 1), np.finfo(float).eps)
        err = np.sqrt(np.sum(((self.value - mean) * self.error)**2, axis=axis)) / denom
        return Quantity(std, self.unit, err)

    def var(self, *args, **kwargs):
        axis = kwargs.get("axis", args[0] if args else None)
        mean = np.mean(self.value, axis=axis, keepdims=True)
        n = self.value.size if axis is None else self.value.shape[axis]
        denom = max(n, 1)
        err = np.sqrt(np.sum((2 * (self.value - mean) * self.error)**2, axis=axis)) / denom
        return Quantity(np.var(self.value, *args, **kwargs), self.unit ** 2, err)

    def __lt__(self, other):
        return self.value < self._coerce_additive(other).value

    def __le__(self, other):
        return self.value <= self._coerce_additive(other).value

    def __gt__(self, other):
        return self.value > self._coerce_additive(other).value

    def __ge__(self, other):
        return self.value >= self._coerce_additive(other).value

    def __eq__(self, other):
        if not isinstance(other, Quantity):
            return False
        try:
            return np.array_equal(self.value, other.convert_to(self.unit).value)
        except (ValueError, TypeError):
            return False


# ==============================================================================
# MATHEMATICAL FUNCTIONS WITH DIMENSION VALIDATION AND ERROR PROPAGATION
# ==============================================================================

def _ensure_angular(x: Quantity) -> Quantity:
    """Validates that input x has ANGULAR dimension and converts to radians."""
    if not isinstance(x, Quantity):
        raise TypeError("Argument must be a Quantity.")
    if x.unit.dimension != ANGULAR:
        raise ValueError(f"Argument must have ANGULAR dimension, got {x.unit.dimension}.")
    return x.convert_to(RADIAN)


def _ensure_dimensionless(x: Quantity) -> Quantity:
    """Validates that input x is DIMENSIONLESS."""
    if not isinstance(x, Quantity):
        raise TypeError("Argument must be a Quantity.")
    if x.unit.dimension != DIMENSIONLESS:
        raise ValueError(f"Argument must be DIMENSIONLESS, got {x.unit.dimension}.")
    return x.convert_to(DIMENSIONLESS_UNIT)


# ------------------------------------------------------------------------------
# Trigonometric Functions (Require ANGULAR dimension, return DIMENSIONLESS)
# ------------------------------------------------------------------------------

def sin(x: Quantity) -> Quantity:
    rad = _ensure_angular(x)
    val = np.sin(rad.value)
    err = np.abs(np.cos(rad.value)) * rad.error
    return Quantity(val, DIMENSIONLESS_UNIT, err)


def cos(x: Quantity) -> Quantity:
    rad = _ensure_angular(x)
    val = np.cos(rad.value)
    err = np.abs(np.sin(rad.value)) * rad.error
    return Quantity(val, DIMENSIONLESS_UNIT, err)


def tan(x: Quantity) -> Quantity:
    rad = _ensure_angular(x)
    val = np.tan(rad.value)
    with np.errstate(divide="ignore", invalid="ignore"):
        err = np.abs(1.0 / np.cos(rad.value)**2) * rad.error
    return Quantity(val, DIMENSIONLESS_UNIT, np.nan_to_num(err, nan=0.0, posinf=0.0))


# ------------------------------------------------------------------------------
# Inverse Trigonometric Functions (Require DIMENSIONLESS, return ANGULAR in radians)
# ------------------------------------------------------------------------------

def asin(x: Quantity) -> Quantity:
    q = _ensure_dimensionless(x)
    val = np.arcsin(q.value)
    with np.errstate(divide="ignore", invalid="ignore"):
        err = (1.0 / np.sqrt(1.0 - q.value**2)) * q.error
    return Quantity(val, RADIAN, np.nan_to_num(err, nan=0.0, posinf=0.0))


def acos(x: Quantity) -> Quantity:
    q = _ensure_dimensionless(x)
    val = np.arccos(q.value)
    with np.errstate(divide="ignore", invalid="ignore"):
        err = (1.0 / np.sqrt(1.0 - q.value**2)) * q.error
    return Quantity(val, RADIAN, np.nan_to_num(err, nan=0.0, posinf=0.0))


def atan(x: Quantity) -> Quantity:
    q = _ensure_dimensionless(x)
    val = np.arctan(q.value)
    err = (1.0 / (1.0 + q.value**2)) * q.error
    return Quantity(val, RADIAN, err)


def atan2(y: Quantity, x: Quantity) -> Quantity:
    if not isinstance(y, Quantity) or not isinstance(x, Quantity):
        raise TypeError("Both arguments for atan2 must be Quantity objects.")
    if y.unit.dimension != x.unit.dimension:
        raise ValueError("Arguments for atan2 must have matching dimensions.")
    x_conv = x.convert_to(y.unit)
    val = np.arctan2(y.value, x_conv.value)
    denom = y.value**2 + x_conv.value**2
    with np.errstate(divide="ignore", invalid="ignore"):
        err = np.sqrt((x_conv.value * y.error)**2 + (y.value * x_conv.error)**2) / denom
    return Quantity(val, RADIAN, np.nan_to_num(err, nan=0.0, posinf=0.0))


# ------------------------------------------------------------------------------
# Hyperbolic Functions (Require DIMENSIONLESS or ANGULAR, return DIMENSIONLESS)
# ------------------------------------------------------------------------------

def sinh(x: Quantity) -> Quantity:
    q = _ensure_dimensionless(x) if x.unit.dimension == DIMENSIONLESS else _ensure_angular(x)
    val = np.sinh(q.value)
    err = np.abs(np.cosh(q.value)) * q.error
    return Quantity(val, DIMENSIONLESS_UNIT, err)


def cosh(x: Quantity) -> Quantity:
    q = _ensure_dimensionless(x) if x.unit.dimension == DIMENSIONLESS else _ensure_angular(x)
    val = np.cosh(q.value)
    err = np.abs(np.sinh(q.value)) * q.error
    return Quantity(val, DIMENSIONLESS_UNIT, err)


def tanh(x: Quantity) -> Quantity:
    q = _ensure_dimensionless(x) if x.unit.dimension == DIMENSIONLESS else _ensure_angular(x)
    val = np.tanh(q.value)
    err = (1.0 / np.cosh(q.value)**2) * q.error
    return Quantity(val, DIMENSIONLESS_UNIT, err)


# ------------------------------------------------------------------------------
# Exponential and Logarithmic Functions (Require DIMENSIONLESS, return DIMENSIONLESS)
# ------------------------------------------------------------------------------

def exp(x: Quantity) -> Quantity:
    q = _ensure_dimensionless(x)
    val = np.exp(q.value)
    err = val * q.error
    return Quantity(val, DIMENSIONLESS_UNIT, err)


def log(x: Quantity) -> Quantity:
    q = _ensure_dimensionless(x)
    val = np.log(q.value)
    with np.errstate(divide="ignore", invalid="ignore"):
        err = (1.0 / np.abs(q.value)) * q.error
    return Quantity(val, DIMENSIONLESS_UNIT, np.nan_to_num(err, nan=0.0, posinf=0.0))


def log10(x: Quantity) -> Quantity:
    q = _ensure_dimensionless(x)
    val = np.log10(q.value)
    with np.errstate(divide="ignore", invalid="ignore"):
        err = (1.0 / (np.abs(q.value) * np.log(10))) * q.error
    return Quantity(val, DIMENSIONLESS_UNIT, np.nan_to_num(err, nan=0.0, posinf=0.0))


def log2(x: Quantity) -> Quantity:
    q = _ensure_dimensionless(x)
    val = np.log2(q.value)
    with np.errstate(divide="ignore", invalid="ignore"):
        err = (1.0 / (np.abs(q.value) * np.log(2))) * q.error
    return Quantity(val, DIMENSIONLESS_UNIT, np.nan_to_num(err, nan=0.0, posinf=0.0))


# ------------------------------------------------------------------------------
# Roots and Power Functions (Accept any dimension)
# ------------------------------------------------------------------------------

def sqrt(x: Quantity) -> Quantity:
    if not isinstance(x, Quantity):
        raise TypeError("Argument must be a Quantity.")
    val = np.sqrt(x.value)
    with np.errstate(divide="ignore", invalid="ignore"):
        err = (0.5 / np.sqrt(x.value)) * x.error
    return Quantity(val, x.unit ** 0.5, np.nan_to_num(err, nan=0.0, posinf=0.0))


def cbrt(x: Quantity) -> Quantity:
    if not isinstance(x, Quantity):
        raise TypeError("Argument must be a Quantity.")
    val = np.cbrt(x.value)
    with np.errstate(divide="ignore", invalid="ignore"):
        err = (1.0 / (3.0 * np.cbrt(x.value)**2)) * x.error
    return Quantity(val, x.unit ** (1.0 / 3.0), np.nan_to_num(err, nan=0.0, posinf=0.0))
