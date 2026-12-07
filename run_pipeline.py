import logging
from pathlib import Path
import papermill as pm

Path("logs").mkdir(exist_ok=True)

errors_log = logging.FileHandler("logs/errors.log")
errors_log.setLevel(logging.ERROR)
runs_log = logging.FileHandler("logs/runs.log")
runs_log.setLevel(logging.INFO)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[errors_log, runs_log],
)

try:
    pm.execute_notebook("notebook.ipynb", "/tmp/notebook_run.ipynb")
    logging.info("Pipeline run succeeded")
except Exception:
    logging.exception("Notebook run failed")