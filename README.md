# Employee Attendance & Payroll Processing Engine

Python application to process employee attendance records and calculate payroll deductions based on absences.

## Objective

- Load employee and attendance data from CSV files
- Validate attendance records
  - Employee must exist
  - Date must be valid (`YYYY-MM-DD`)
- Calculate attendance totals
  - `total_present_days`
  - `total_absent_days`
- Apply payroll rules
  - Deduction per absent day = `monthly_salary / 30`
  - `final_salary = monthly_salary - deductions`
- Generate output reports

## Project Files

- `employees.csv` - Employee master data
- `attendance.csv` - Daily attendance records
- `payroll_engine.py` - Main processing engine
- `test_payroll_engine.py` - Unit tests

## Requirements

- Python 3.8+
- `pytest` for running tests
- pip install streamlit


Install pytest (if needed):

```bash
pip install pytest
```

## How to Run

From the project folder:

```bash
python payroll_engine.py
```

This generates:

- `payroll_report.csv`
- `attendance_summary.csv`

## Run Unit Tests

```bash
python -m pytest -q
```

Included tests:

- `test_invalid_employee_rejected`
- `test_invalid_date_ignored`
- `test_attendance_count`
- `test_salary_deduction`
- `test_final_salary_calculation`

## Run dashboard
```bash
streamlit run streamlit_app.py
```

## Output Format

### `attendance_summary.csv`

Columns:

- `employee_id`
- `employee_name`
- `department`
- `total_present_days`
- `total_absent_days`

### `payroll_report.csv`

Columns:

- `employee_id`
- `employee_name`
- `department`
- `monthly_salary`
- `total_absent_days`
- `deductions`
- `final_salary`
