# Adverts.ie Live Data Acquisition Pipeline

This project collects recent classified listings from the Adverts.ie RSS feed and loads the cleaned listing data into a PostgreSQL database. It also preserves the original RSS response and downloads listing images for later use.

The pipeline was designed as an academic data engineering project and is intended to demonstrate data ingestion, transformation, storage, deduplication, and scheduled execution.

## Architecture

![High-level architecture diagram](adverts-rss-feed-pipeline.png)

The pipeline follows these stages:

1. **Scheduling**  
   The pipeline is run periodically, such as every few minutes with Cron, on a cloud VM.

2. **Ingestion**  
   `run_pipeline.py` uses Papermill to execute `notebook.ipynb` in a repeatable, non-interactive run. The notebook sends an HTTP request to the Adverts.ie RSS endpoint through a configured proxy.

3. **Raw storage**  
   The XML response is saved unchanged under `data/raw/YYYY/MM/DD/` with a timestamped filename. This provides an audit trail and supports reprocessing.

4. **Parsing and transformation**  
   Python XML parsing converts RSS `<item>` elements into listing records. BeautifulSoup extracts cleaned text from HTML descriptions, including optional condition and size values. Pandas represents the transformed records as a tabular dataset.

5. **Deduplication**  
   A listing's RSS `guid` is used as its unique identifier. Before insertion, the pipeline compares GUIDs with PostgreSQL and excludes listings that are already stored.

6. **Image acquisition**  
   For each new listing, the pipeline downloads the advertised image and stores it under `data/images/YYYY/MM/DD/`. The local image path and original image URL are saved with the listing metadata.

7. **Database loading**  
   SQLAlchemy with the PostgreSQL `psycopg2` driver inserts new records into PostgreSQL. The `listing` table uses `guid` as the primary key, providing a database-level guard against duplicate listings.

## Project Structure

| File or directory | Purpose |
|---|---|
| `notebook.ipynb` | Main ingestion, parsing, transformation, image download, and database workflow |
| `run_pipeline.py` | Executable entry point; runs the notebook with Papermill and logs failures |
| `adverts-rss-feed-pipeline.png` | High-level architecture diagram |
| `data/raw/` | Timestamped raw RSS XML snapshots |
| `data/images/` | Downloaded listing images |
| `requirements.txt` | Python dependencies |
| `logs/errors.log` | Runtime error log created by `run_pipeline.py` |
| `logs/runs.log` | Pipeline run history, including successful runs |

## Key Data

The PostgreSQL `listing` table contains:

- Ad identifier (`guid`)
- Title, price, county, area, condition, and size
- Original image URL and local image path
- RSS publication timestamp
- Database fetch timestamp

The GUID is the central deduplication key because one RSS listing may appear in several feed runs.

## Setup

Create and activate a Python virtual environment, then install the dependencies:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Set the following environment variables in a local `.env` file:

```env
PROXY_USER=
PROXY_PASSWORD=
PROXY_HOST=
PROXY_PORT=

DB_USER=
DB_PASSWORD=
DB_HOST=
DB_PORT=
DB_NAME=
```

For a remote PostgreSQL server, a connection or SSH tunnel must expose the database to the configured `DB_HOST` and `DB_PORT` before running the pipeline.

## Run

```powershell
python run_pipeline.py
```

The runner executes `notebook.ipynb` using Papermill.

### Logging and run status

- **Success:** Refer to `logs/runs.log` for the `Pipeline run succeeded` message.
- **Failure:** Refer to `logs/errors.log` for the exception traceback and `Notebook run failed` message.
- `logs/runs.log` also contains run-start and run-status log entries.

Both log files are created in the project-level `logs/` directory by `run_pipeline.py`. In a scheduled run, check `logs/errors.log` first if the pipeline stops unexpectedly, then use `logs/runs.log` to confirm the most recent successful execution.


## Presentation Summary

This project is a small end-to-end acquisition pipeline: RSS is the source, an HTTP request with proxy support is the ingestion mechanism, XML and HTML parsing are the transformation stage, and PostgreSQL is the structured system of record. Raw XML and images provide traceability and supporting media. GUID-based deduplication makes the pipeline repeatable, while scheduled notebook execution supports regular collection of new listings.

## Monitoring

Run these on the VM from the project folder (`~/adverts-data-acquisition`).

**Success log** (one line per successful run)
```bash
tail -n 20 logs/runs.log
tail -f logs/runs.log                      # follow live (Ctrl+C to stop)
grep -c "Pipeline run succeeded" logs/runs.log   # total successful runs
```

**Error log** (failures with the traceback)
```bash
tail -n 30 logs/errors.log
grep -c "Notebook run failed" logs/errors.log    # total failed runs
```

**Cron output** (shell-level problems, such as a wrong path)
```bash
tail -n 20 logs/cron.log
```

**Check that the cron job is installed**
```bash
crontab -l
```

**Check disk usage**
```bash
du -sh data logs
```

## Verifying data in the database

Run these on the VM. Connect with the values in `.env`:

```bash
psql -h localhost -U <DB_USER> -d <DB_NAME>
```

Useful psql commands: `\dt` (list tables), `\d listing` (show columns), `\x` (toggle one-column-per-line output), `\q` (quit).

**Total rows and latest save**
```sql
SELECT COUNT(*) AS total, MAX(fetched_at) AS last_saved FROM listing;
```

**Latest added listing**
```sql
SELECT guid, title, price, county, area, published_at, fetched_at
FROM listing
ORDER BY fetched_at DESC
LIMIT 1;
```

**Rows saved in the last hour**
```sql
SELECT COUNT(*) FROM listing WHERE fetched_at > now() - interval '1 hour';
```

**Duplicate check** (should return no rows)
```sql
SELECT guid, COUNT(*) FROM listing GROUP BY guid HAVING COUNT(*) > 1;
```

**Missing values per column**
```sql
SELECT
    COUNT(*) FILTER (WHERE title IS NULL)      AS no_title,
    COUNT(*) FILTER (WHERE price IS NULL)      AS no_price,
    COUNT(*) FILTER (WHERE county IS NULL)     AS no_county,
    COUNT(*) FILTER (WHERE image_path IS NULL) AS no_image
FROM listing;
```

**Listings per county**
```sql
SELECT county, COUNT(*) FROM listing GROUP BY county ORDER BY 2 DESC;
```

**Price sanity check**
```sql
SELECT MIN(price), MAX(price), ROUND(AVG(price), 2) FROM listing;
```

Above formatting has been done using AI. 