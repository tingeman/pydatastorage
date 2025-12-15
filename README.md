# pydatastorage

Package for storing georelated time series and time-lapse data in HDF5 files. Includes helpers for Electrical Resistivity Tomography (ERT) datasets and a templated project layout for parsing and persisting incoming data files.

## Installation

Create and activate a virtual environment (recommended) and install from the project root.

```bash
python -m pip install .
```

Editable/development install (reflects live code changes):

```bash
python -m pip install -e .
```

Build distributables (PEP 517):

```bash
python -m pip install --upgrade build
python -m build
```

Conda environment (Python 3.12, recommended on Windows):

```bash
conda env create -f environment_py312.yml
conda activate boreholes_py312
# optional: update an existing env
# conda env update -f environment_py312.yml --prune
python -m pip install -e .
```

Pip/venv alternative:

```bash
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -e .
```

## Quickstart

1) Generate a new project from the built-in template:

```bash
python - <<"PY"
from pydatastorage import setup_project
setup_project("./my_datastorage_project")
PY
```

This copies the template, including `settings.xml`, parsers, scripts, and data folders. Adjust paths and metadata inside the generated `settings.xml` to match your environment.

2) Place XML definition files in the `xmldefdir` specified by your `settings.xml`. These files describe datasets and associated parsers.


CLI runner (added to each generated project):

```bash
# Process all definitions in the project (from project root)
python template_project/dstore.py -a

# List available helper scripts
python template_project/dstore.py --list-scripts

# Scaffold another project
python template_project/dstore.py -n ./another_project
```

Key flags
- `-a/--auto_process` run the automatic ingestion pipeline.
- `-n/--new_project <path>` scaffold a new project at the given path.
- `-c/--call <script>` run a script from the project or built-in scripts directory (passes remaining args through).
- `--list-scripts` show callable scripts.

## Working with scripts

The template and package include a `scripts/` directory. You can list available scripts and run them by name; user project scripts take precedence over built-in ones.

```bash
python - <<"PY"
from pydatastorage import list_scripts, run_script
project_path = "./my_datastorage_project"
print(list_scripts(project_path))
run_script("example_script", project_path, args=["--help"])
PY
```

## Project structure (template)

- `settings.xml` — core configuration (paths, data directories, parser locations).
- `data_files/` — source data to ingest.
- `h5_files/` — produced HDF5 stores.
- `parsers/` — custom parser implementations for your data sources.
- `scripts/` — utility scripts runnable via `run_script`.
- `xml_definitions/` — dataset definition XML files consumed by `run_auto_process`.

## Support

Issues and feature requests are welcome via the repository tracker. For licensing, see the GNU GPL included with the project.
