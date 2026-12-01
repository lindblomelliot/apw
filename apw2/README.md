# Workshop: trading strategies

## What you need first

1. **Python 3.10 or newer:** https://www.python.org/downloads/
   Check your version by running `python3 --version` in a terminal.
2. **VS Code:** https://code.visualstudio.com/
3. The **Python** and **Jupyter** extensions in VS Code. Open Extensions (⇧⌘X), search for them by name and install them.

## Install (once)

Open a terminal in this folder and run:

```bash
bash setup.sh
```

The script:
- creates a virtual environment in `.venv`
- installs all required packages (numpy, pandas, polars, matplotlib and more)
- registers the Jupyter kernel **Trading workshop (.venv)**
- opens `trading.ipynb` in VS Code

## Run the notebook

Check that the top right corner of the notebook says **Trading workshop (.venv)**. If it doesn't, click there and select it. Then run the cells from top to bottom.

## Troubleshooting

- **"requires the ipykernel package":** the wrong kernel is selected. Select **Trading workshop (.venv)**.
- **"No Python 3.10 or newer found":** install Python from the link above and run `bash setup.sh` again.
- **Start over from scratch:** delete the `.venv` folder and run `bash setup.sh` again.
