import logging
from pathlib import Path
import papermill as pm

Path("logs").mkdir(exist_ok=True)
logging.basicConfig(
    filename="logs/errors.log",
    level=logging.ERROR,
    format="%(asctime)s %(levelname)s %(message)s",
)

try:
    pm.execute_notebook("notebook.ipynb", "/tmp/notebook_run.ipynb")
except Exception:
    logging.exception("Notebook run failed")