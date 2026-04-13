from payroll_engine import calculate_payroll, load_employees, process_attendance


EMPLOYEES_FILE = "employees.csv"
ATTENDANCE_FILE = "attendance.csv"


def _get_data():
    employees = load_employees(EMPLOYEES_FILE)
    attendance_summary = process_attendance(employees, ATTENDANCE_FILE)
    return employees, attendance_summary


def test_invalid_employee_rejected():
    employees, attendance_summary = _get_data()
    assert "E009" not in employees
    assert len(attendance_summary) == len(employees)


def test_invalid_date_ignored():
    _, attendance_summary = _get_data()
    # E006 has one valid "P" and one invalid-date "P" that must be ignored.
    assert attendance_summary["E006"]["total_present_days"] == 1


def test_attendance_count():
    _, attendance_summary = _get_data()
    assert attendance_summary["E001"]["total_present_days"] == 1
    assert attendance_summary["E001"]["total_absent_days"] == 1
    assert attendance_summary["E004"]["total_present_days"] == 0
    assert attendance_summary["E004"]["total_absent_days"] == 2


def test_salary_deduction():
    employees, attendance_summary = _get_data()
    payroll_rows = calculate_payroll(employees, attendance_summary)
    payroll_by_id = {row["employee_id"]: row for row in payroll_rows}
    # E004 salary 55000, 2 absences -> 2 * (55000 / 30)
    assert payroll_by_id["E004"]["deductions"] == round(2 * (55000 / 30), 2)


def test_final_salary_calculation():
    employees, attendance_summary = _get_data()
    payroll_rows = calculate_payroll(employees, attendance_summary)
    payroll_by_id = {row["employee_id"]: row for row in payroll_rows}
    # E001 salary 50000, 1 absence -> final = 50000 - (50000/30)
    assert payroll_by_id["E001"]["final_salary"] == round(50000 - (50000 / 30), 2)
