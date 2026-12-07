import logging
from pathlib import Path
import papermill as pm

# Avoids overflowing the log files by trimming them to a maximum number of lines
def trim_log(path, max_lines=3000):
    file = Path(path)
    if file.exists():
        lines = file.read_text().splitlines()
        if len(lines) > max_lines:
            file.write_text("\n".join(lines[-max_lines:]) + "\n")


Path("logs").mkdir(exist_ok=True)
for log_file in ["logs/runs.log", "logs/errors.log", "logs/cron.log"]:
    trim_log(log_file)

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