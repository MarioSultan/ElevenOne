# ElevenOne Explorer

**ElevenOne Explorer** is a temporary, click-driven interactive window designed to inspect, filter, summarize, and plot `Data` objects without writing boilerplate code. 

![Explorer window](https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/imgs/explorer.png)

It runs on a lightweight local web server bound to `127.0.0.1` (using only Python's standard library). Every request is protected by a random session token, nothing is written to disk, and **your original `Data` objects are never modified** (the explorer works on copies). Once you close the window, the temporary session disappears.

---

## Opening the Explorer

You can launch the explorer directly from any `Data` instance, or use the standalone `explore()` function to open one or multiple datasets at once.

### 1. From a `Data` instance (Recommended)
If you already have a `Data` object, simply call the `.explore()` method on it:

```python
import elevenone as eo

data = eo.Data({
    "time": [0, 1, 2, 3, 4],
    "position": [0.0, 2.1, 4.0, 6.2, 8.1],
    "group": ["A", "A", "B", "B", "B"]
})

# Opens the explorer window with 'data'
data.explore()
```

### 2. Using the `explore()` function
For more flexibility—such as opening multiple datasets, passing pandas DataFrames/dicts/file paths, or auto-discovering all `Data` variables in your notebook/script—import `explore` directly:

```python
from elevenone.explorer import explore

# Open a single dataset
explore(data)

# Open multiple datasets (names are taken from your variable names)
explore(d1, d2)

# Open multiple datasets with custom tab names
explore(run1=d1, run2=d2, baseline=df_pandas)

# Auto-discover and open every public Data object in your current notebook/script
explore()
```

### 3. Parameters & Options
Both `data.explore(**kwargs)` and `explore(..., **kwargs)` accept the following options:

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `inline` | `bool` | `False` | In Jupyter, embeds the explorer directly in the cell output (`IFrame`) instead of opening a separate window. |
| `window` | `bool` | `None` | Whether to open a window immediately. Defaults to `True` unless `inline=True`. |
| `height` | `int` | `860` | Height (in pixels) of the embedded view when `inline=True`. |
| `block` | `bool` | `None` | Waits until the window is closed before continuing execution. Defaults to `True` in plain scripts and `False` in IPython/Jupyter. |
| `port` | `int` | `0` | Port to listen on (`0` automatically picks a free port). Always bound to `127.0.0.1`. |
| `auto_close` | `bool` | `True` | Automatically stops the local server a few minutes after the window is closed or disconnected. |
| `inherit_namespace` | `bool` | `True` | Gives the built-in Python console access to the variables from the script/notebook that called `explore()`. |

#### Examples of Launch Options

```python
# Embed inline inside a Jupyter Notebook cell
data.explore(inline=True, height=700)

# Open in a specific port and keep it running without auto-closing
session = data.explore(port=8765, auto_close=False)
```

---

## Interface & Features

### Top Header Bar
* **Dataset Switcher:** Switch between all currently loaded datasets (shows row counts and an `·edited` badge if modified during the session).
* **Open File:** Click **Open file** (or drag and drop directly onto the window) to load `.csv`, `.tsv`, `.txt`, `.xlsx`, `.xls`, `.json`, or `.parquet` files as new datasets.
* **Full Screen & Close:** Toggle full-screen mode or safely shut down the session (click **Close** twice to confirm).

### Left Sidebar (Columns)
* **Search & Inspect:** Quickly filter columns by name. Each column displays a type badge (`#` numeric, `✓` boolean, `Aa` text), its active unit symbol, and a `±` indicator if it carries uncertainties.
* **Column Actions:** Hover or select a column to **rename** or **delete** it.
* **Detail Panel:** Clicking a column shows quick statistics (mean, std. dev., min, median, max, mean uncertainty, or top value counts for text columns) and shortcuts to **Use as X**, **Use as Y**, or **Sort**.
* **Reset Data:** Undo all filters, sorting, and column changes made in the explorer and restore the dataset to its original state.

### Main Work Area

#### 1. Table Tab
* **Sorting:** Click any column header to sort ascending or descending.
* **Row Filtering:** Enter boolean expressions using `Data.query()` syntax in the filter bar, then press **Enter** or click **Filter**:
  ```text
  (x > 3) & (y < 10)
  ```
* **New Column:** Click **New column** to compute a derived column using mathematical expressions, numpy/unit functions (`sin`, `cos`, `exp`, `log`, `sqrt`, etc.), and active units:
  ```text
  x**2 + y
  sqrt(x) * 2
  col("my column name") * 10
  ```
* **Pagination:** Navigate large tables with configurable page sizes (`25`, `50`, `100`, `200`, or `500` rows per page).

#### 2. Summary Tab
* Displays the total number of rows and columns (respecting any active row filter).
* Renders a full statistical summary table (`describe()`) for all numeric columns.
* Shows a color-coded **correlation matrix heatmap** (`corr()`) when two or more numeric columns are present.

#### 3. Plots Tab
Generate any plot supported by `Data` through a visual form instead of writing code:
* **Available Chart Types:** Lines (`plot`), Scatter (`scatter`), Error bars (`errorbar`), Bars (`bar`), Histogram (`hist`), Box plot (`boxplot`), Violin (`violin`), Pair plot (`pairplot`), Correlation (`corr_heatmap`), Fit (`fit_plot`), Residuals (`residual_plot`), Phase space (`phase_space`), Polar (`polar_plot`), Vector field (`vector_field`), 3D scatter (`scatter_3d`), 3D surface (`surface_3d`), and Energy levels (`energy_levels`).
* **Gallery:** Every time you click **Draw**, the generated plot is added to the gallery so you can compare multiple figures side by side.
* **Export & Reproducible Code:**
  * Click **Download** to save any plot as a PNG image.
  * Click **Code** to view and copy the exact Python snippet (including any active `.query()` filter) that reproduces the figure.

### Bottom Panel: Python Console
An interactive Python console is docked at the bottom (drag the accent bar above it to resize, or click the chevron icon to collapse/expand):
* Your currently active dataset is always available as `data` **and** by its own variable name.
* Pre-loaded with `np`, `pd`, `plt`, `Data`, `Quantity`, and (when `inherit_namespace=True`) variables from your calling script/notebook.
* **Keyboard Shortcuts:**
  * `Enter`: Run a single-line command (or add a newline inside an open block).
  * `Ctrl + Enter` (or `Cmd + Enter`): Run the code block.
  * `Up` / `Down` Arrows: Browse command history.
  * `Tab`: Insert 4 spaces.
* Any Matplotlib figures created in the console are rendered directly in the output area.
* If you create a new `Data` variable or reassign `data` in the console, the explorer automatically syncs it to the UI.

```python
# Quick console examples
data.describe()
data["position"].mean()
plt.plot(data["time"], data["position"], "o-")
filtered = data.query("time >= 1")   # automatically appears in the top dataset bar
```

---

## Programmatic Control (`Explorer` Session)

`explore()` returns an `Explorer` object that you can control from Python:

```python
session = data.explore(window=False)

# Print the local URL (includes the random session token)
print(session.url)

# Add another dataset dynamically while the explorer is running
session.add("experiment_2", other_data)

# Open the browser window manually
session.open()

# Block the script until the user closes the window
session.wait()

# Stop the server and restore previous matplotlib backend & Data style
session.stop()
```