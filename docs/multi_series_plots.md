# Multi-series plots in `Data`

Draw several curves in one chart, or split the rows of a table into categories (groups), with the same vocabulary in every plot method.

![Multi-series plots Example](https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/multiple_plots.png)

Without lists and without `by`, every method behaves exactly as before.

## 1. The three ideas

| Idea | How | Result |
|---|---|---|
| **Several columns** | `y=["a", "b"]` (and optionally `x=["u", "v"]`) | One series per column, shared legend and axes |
| **Groups by category** | `by="col"` or `by=["col1", "col2"]` | One series per distinct value (or combination) |
| **Both** | `y=["a", "b"], by="col"` | One series per column × group, labelled `a · group` |

Colours, legend and axis labels are handled for you:

- Axis labels are combined: columns sharing a unit give `a, b [m]`.
- A legend appears automatically when something is labelled (`legend="auto"`).
- A single series keeps the original look (primary colour, no legend).

## 2. Common parameters

| Parameter | Type | Default | Meaning |
|---|---|---|---|
| `x`, `y` | `str` or `list[str]` | – | Columns. A list in one of them is broadcast against a single column in the other. Two lists must have the same length (pairs `(x_i, y_i)`). |
| `by` | `str` or `list[str]` | `None` | Column(s) that define the groups. Several columns are joined as `"v1 · v2"`. |
| `groups` | `list` | `None` | Order and subset of the groups. Values of the column; with several `by` columns pass tuples (`("Cu", "A")`) or the joined label (`"Cu · A"`). Unknown groups raise `ValueError`. |
| `palette` | `list`, `dict`, `str` | `None` | List of colours (cycled), `{group_label: colour}`, or a matplotlib colormap name (`"viridis"`). |
| `color` | `str`, `list`, `dict` | `None` | Single series: its colour. With several series it behaves like `palette` (list or dict). |
| `legend` | `"auto"`, `True`, `False` | `"auto"` | Show the legend. `"auto"` shows it if any series has a label. |
| `legend_loc` | `str` | `"best"` | Matplotlib legend location (`polar_plot` uses `"upper right"`). |
| `marker` | `str` or `list[str]` | `"o"` | A list is cycled over the series (useful for black-and-white printing). |

**Group order.** A single numeric `by` column is sorted ascending; anything else keeps the order of first appearance, unless `groups` is given.

**Default colours.** Groups get a gradient from the style's primary to its secondary colour (three groups: primary, intermediate, secondary). Change it with `Data.set_palette([...])`, and restore it with `Data.set_palette()`.

## 3. Which methods support it

| Method | Several columns | `by` | What you get |
|---|:-:|:-:|---|
| `plot` | ✓ | ✓ | Overlaid curves. Area fill only if there is a single curve (`fill_area=None`). |
| `scatter` | ✓ | ✓ | Coloured point clouds; `fit=True` draws one linear fit per series. |
| `errorbar` | ✓ | ✓ | Error bars in the colour of each series. `yerr`/`xerr` can be one column or a list. |
| `bar` | ✓ | ✓ | Grouped bars per value of `x`; `stacked=True` stacks them. |
| `hist` | ✓ | ✓ | Translucent overlaid histograms with common bin edges; `density=True` normalises. |
| `boxplot` | ✓ (`columns`) | ✓ | One box per group inside each column. |
| `violin` | ✓ (`columns`) | ✓ | One violin per group inside each column (groups need ≥ 2 points). |
| `phase_space` | ✓ | ✓ | One trajectory per series, each with its own error halo. |
| `polar_plot` | ✓ (`r`) | ✓ | Curves, points, bars, or rose diagrams (`r=None`) per group. |
| `pairplot` | – | ✓ | Points and histograms coloured by group. |
| `scatter_3d` | – | ✓ | One colour per group. |
| `residual_plot`, `fit_plot`, `vector_field`, `energy_levels`, `surface_3d` | – | – | Unchanged. |

## 4. Examples

The examples use a table with columns `T` (K), `R` (Ω, with uncertainty), `V`, `material` (Cu/Al/Fe) and `lote` (A/B).

### Several columns, one chart

```python
fig, ax = d.plot("T", ["R", "V"])                  # shared x
fig, ax = d.plot(["T1", "T2"], ["R1", "R2"])       # (x, y) pairs
```

### One curve per category

```python
fig, ax = d.plot("T", "R", by="material")
fig, ax = d.scatter("T", "R", by="material", fit=True)   # one fit per material
```

### Combine columns and groups

```python
fig, ax = d.plot("T", ["R", "V"], by="lote")       # labels: "R · A", "R · B", "V · A", ...
fig, ax = d.plot("T", "R", by=["material", "lote"])  # labels: "Cu · A", "Cu · B", ...
```

### Control order and colours

```python
d.scatter("T", "R", by="material",
          groups=["Fe", "Cu"],                         # only these, in this order
          palette={"Fe": "#d35400", "Cu": "#16a085"},  # explicit colours
          marker=["^", "o"],                           # cycled over the groups
          legend_loc="upper left")

d.plot("T", "R", by=["material", "lote"], palette="viridis")  # colormap
```

### Error bars

```python
d.errorbar("T", "R", by="lote")                    # uses the uncertainty stored in R
d.errorbar("T", ["R", "V"], yerr=["sR", "sV"])     # one error column per y
```

### Bars (categories on `x`)

```python
d.bar("Tbin", "R", by="material")                  # grouped side by side
d.bar("Tbin", "R", by="lote", stacked=True)        # stacked
```

With several series `x` is treated as categories (equally spaced slots), not as numeric positions.

### Distributions

```python
d.hist("g", by="observer", bins=18)                # same bin edges for every group
d.hist(["g1", "g2"], density=True)
d.boxplot(["g", "T"], by="observer")
d.violin(["g"], by="L")
d.pairplot(["L", "T", "g"], by="observer")
```

### Trajectories and angles

```python
d.phase_space("x", "v", by="regime")               # one trajectory + error halo per group
d.polar_plot("angle", "I", by="polarizer", close=True, fill_area=True, sort_theta=True)
d.polar_plot("angle", by="polarizer", bins=18)     # rose diagram per group
```

### 3D

```python
d.scatter_3d("x", "y", "z", by="class")
```

### Using the groups outside plots

```python
parts = d.groupby("material")      # {"Cu": Data, "Al": Data, "Fe": Data}
for name, sub in parts.items():
    print(name, len(sub))
```

`groupby` accepts the same `by` and `groups` arguments as the plots.

### Drawing on your own axes

Every method still accepts `ax=`, so you can place multi-series charts in a subplot grid:

```python
import matplotlib.pyplot as plt
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.5))
d.scatter("T", "R", by="material", ax=a1)
d.hist("R", by="lote", ax=a2)
```

## 5. Notes and limits

- `fill_area` in `plot` defaults to `None`: filled for one curve, not filled for several. Pass `True` to force it.
- `markersize` in `plot` and `phase_space` accepts a number. `True` keeps the automatic size.
- Grouped bars assume one row per (category, series). Repeated rows with the same `x` in a series are drawn on top of each other.
- As in the single-series plots, series with more than 25 points hide their error bars in `plot` and `scatter`, and `errorbar` draws them without caps.
- `fit_plot` and `residual_plot` do not take `by`. Use `groupby` and call them per group.
