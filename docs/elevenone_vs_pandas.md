# ElevenOne and Pandas: A Comparison of Data Handling

## 1. Purpose and scope

[Pandas](https://pandas.pydata.org) is a general-purpose library for tabular data analysis. [ElevenOne](https://elevenone.readthedocs.io) is a scientific library for physical quantities, units, uncertainties, data and visualisation. This document compares their data handling features only, centred on the Pandas `DataFrame` and the ElevenOne `Data` class.

ElevenOne is not a replacement for Pandas. It depends on Pandas and adds a layer for physical measurements.

## 2. Feature comparison

| Task | Pandas | ElevenOne (`Data`) |
|---|---|---|
| Create a table | `pd.DataFrame(...)` | `Data({...})`, `Data.from_pandas(...)` |
| Load CSV or Excel | `read_csv()`, `read_excel()` | `eo.load_data()`, which also detects units and uncertainty columns |
| Select columns and rows | `df["x"]`, `loc`, `iloc` | `data["x"]`, slicing, `head()`, `tail()` |
| Add, rename, delete columns | Assignment, `rename()`, `del`, `drop()` | Assignment, `rename()`, `del` |
| Column arithmetic | Numerical only | Derives units and propagates uncertainties |
| Incompatible units | Not detected | Adding incompatible dimensions raises an error |
| Unit conversion | Manual factors | `data["x"].to(unit)` |
| Uncertainties (1σ) | Managed manually | `set_error()`, propagated in calculations |
| Filtering | `query()`, boolean masks | `query()`, unit-aware boolean masks |
| Sort, sample, deduplicate | `sort_values()`, `sample()`, `drop_duplicates()` | Methods of the same names |
| Statistics | `describe()`, `mean()`, `std()`, `var()`, etc. | Similar methods; aggregations keep units and uncertainties |
| Correlation | `corr()` | `corr()`, returning a Pandas DataFrame |
| Grouping and pivoting | `groupby()`, `pivot_table()` | Under development |
| Combining tables | `merge()`, `join()`, `concat()` | Under development |
| Missing values | `isna()`, `fillna()`, `dropna()` | Under development |
| Time series | `resample()`, `rolling()` | Under development |
| Export | `to_csv()`, `to_excel()` and many other formats | `to_csv()`, `to_excel()`, `to_pandas()` |

## 3. Why ElevenOne is useful

In Pandas, a column of numbers carries no physical meaning by default. Units are usually recorded in column names, and uncertainties in separate columns that the user must propagate by hand. ElevenOne treats both as part of the data, which reduces the risk of conversion and propagation errors.

```python
import elevenone as eo
from elevenone import Data
from elevenone.basic_units import m, s

data = Data({"Distance": [10.0, 20.0, 30.0] * m,
             "Time": [2.0, 4.0, 5.0] * s})
data.set_error("Distance", 0.1)
data.set_error("Time", 0.05)

data["Speed"] = data["Distance"] / data["Time"]  # m·s⁻¹, with uncertainties
```

The equivalent Pandas code would compute the values with one expression, but the unit and the propagated uncertainty would require additional code. Extensions such as `pint-pandas` add unit support to Pandas and are a relevant alternative when uncertainty handling is not required.

## 4. Recommended use cases

ElevenOne is well suited to:

- **Laboratory work and teaching**, where measurements have units and 1σ errors.
- **Experimental data ingestion**, where CSV or Excel headers already state units and uncertainties.
- **Calculations with derived quantities**, such as speed, resistance or kinetic energy.
- **Analysis and reporting of physical data**, using its plotting, curve fitting and report generation tools.

Pandas remains preferable for business or general-purpose data, data cleaning, grouping, joins, time series and large integration workflows. The two can be combined: prepare the data in Pandas and then use ElevenOne for the physical analysis.

## 5. Limitations to consider

- **`query()` ignores units.** Thresholds refer to the unit in which the column is currently stored. For example, after converting a distance from metres to kilometres, `query("Distance > 15")` means 15 km. A mask such as `data[data["Distance"] > 15 * m]` is safer.
- **Maturity.** ElevenOne has not yet reached version 1.0, so its interface may change. Pinning the version is advisable.
