<<<<<<< HEAD
# WATCHVALUE - Intelligent Watch Resale Price Estimation

Streamlit + MySQL (PyMySQL) + Pandas + Plotly. Prices are shown in Indian Rupees.
Every result is an **estimated value from a transparent depreciation formula - not a trained ML model and not a guaranteed selling price.**

## Features
| Page | What it does |
|---|---|
| Dashboard | Hero section, totals, average/highest resale value, recent estimations, brand stats, monthly activity (all from MySQL) |
| Estimate Watch | Validated form, **automatic age from purchase date** (`date.today()`), formula breakdown, Plotly comparison, saved to MySQL |
| History | Search by brand/model, filter by condition/date/record type, sort by estimated price, view details, delete |
| Compare | Two saved records side by side with chart |
| Analytics | Brand-wise price, condition-wise value, original vs resale, monthly trend, average depreciation |
| Admin | Login, all records, edit/delete records, manage brands (add / edit factor / deactivate / delete), statistics, change password |

## Requirements
* Python 3.10+
* MySQL 8.0+ running locally (or reachable over the network)

## Install
```bash
cd WATCHVALUE
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Configure the database
Credentials live only in `config.py` (read from environment variables, nothing is hardcoded elsewhere):

```bash
export WV_DB_HOST=localhost
export WV_DB_PORT=3306
export WV_DB_USER=root
export WV_DB_PASSWORD='your-mysql-password'     # Windows PowerShell: $env:WV_DB_PASSWORD='...'
```
(or edit the defaults in `config.py`). You do **not** need to create anything by hand: on first start the app creates
`watchvalue_db`, all tables (`database/schema.sql`), the admin user, the default brands and the reference records.
You can also run the schema manually: `mysql -u root -p < database/schema.sql`.

## Run
```bash
streamlit run app.py
```
Open http://localhost:8501.

**Admin login (first run):** `admin` / `admin123` - change it in *Admin > Account*.

## Reference vs your own data
Sample data is clearly separated by the `record_source` column:
* `REFERENCE` - 13 real watch models (Titan, Casio, Seiko, Fossil, Timex, Citizen) with list prices collected from public
  Indian retail pages in Dec 2026 (Flipkart, Titan/Fossil India, dealer and price-list pages). The **age and condition of these
  watches are assumed** for demonstration, and two prices (Timex, Citizen) are approximations converted from USD at INR 85/USD.
  They appear with a "Reference" badge and can be filtered out with the *Data shown* switch.
* `USER` - estimations you enter through the app ("Your estimate" badge).

There is no free live API for second-hand watch prices, so reference prices are a snapshot, not a live feed.

## The estimation formula (`utils/price_calculator.py`)
```
resale = price x age_retention(age, category) x brand_factor x condition_factor x box_factor x invoice_factor
```
* age retention: first-year drop (Analog 20 %, Digital 22 %, Smartwatch 30 %, Automatic 18 %), then yearly decay (12 / 15 / 25 / 9 %), floor 15 %
* brand factor: stored per brand in `watch_brands` (editable in Admin)
* condition: Excellent 1.00, Good 0.88, Fair 0.72, Poor 0.50
* original box x1.04, original invoice x1.03
* result is capped at the original price and never below 5 % of it

## Project structure
```
app.py  config.py  database.py  requirements.txt
modules/   dashboard, estimator, history, comparison, analytics, admin   (UI pages)
utils/     price_calculator, date_calculator, security, seed_data, ui, common
database/  schema.sql
assets/    logo.png, watch_images/   (uploaded photos)
tests/     run_checks.py
```

## Verify your installation
```bash
python tests/run_checks.py
```
Runs 40+ checks: DB connection, date and price calculations, insert/read/update/delete, SQL-injection safety,
form validation, page rendering, admin login. It only touches records it creates itself.

## Notes
* Deleting a reference record is only possible from the Admin dashboard.
* Uploaded images are stored in `assets/watch_images/` and only the relative path is saved in MySQL.
* Brand "Other" is kept as a catch-all with a lower brand factor.
=======
# Watchvalue_python
>>>>>>> efde21233d9f30effc730e545992c1c9ad2ee595
