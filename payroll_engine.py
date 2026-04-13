import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class Employee:
    employee_id: str
    employee_name: str
    department: str
    monthly_salary: float


def load_employees(file_path: str) -> Dict[str, Employee]:
    employees: Dict[str, Employee] = {}
    with open(file_path, mode="r", newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            employee = Employee(
                employee_id=row["employee_id"],
                employee_name=row["employee_name"],
                department=row["department"],
                monthly_salary=float(row["monthly_salary"]),
            )
            employees[employee.employee_id] = employee
    return employees


def _is_valid_date(date_str: str) -> bool:
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def process_attendance(
    employees: Dict[str, Employee], attendance_file_path: str
) -> Dict[str, Dict[str, int]]:
    summary = {
        employee_id: {"total_present_days": 0, "total_absent_days": 0}
        for employee_id in employees
    }

    with open(attendance_file_path, mode="r", newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            employee_id = row["employee_id"]
            date_value = row["date"]
            status = row["status"]

            if employee_id not in employees:
                continue
            if not _is_valid_date(date_value):
                continue

            if status == "P":
                summary[employee_id]["total_present_days"] += 1
            elif status == "A":
                summary[employee_id]["total_absent_days"] += 1

    return summary


def calculate_payroll(
    employees: Dict[str, Employee], attendance_summary: Dict[str, Dict[str, int]]
) -> List[Dict[str, float]]:
    payroll_rows: List[Dict[str, float]] = []
    for employee_id, employee in employees.items():
        absent_days = attendance_summary[employee_id]["total_absent_days"]
        deduction_per_day = employee.monthly_salary / 30
        total_deductions = absent_days * deduction_per_day
        final_salary = employee.monthly_salary - total_deductions

        payroll_rows.append(
            {
                "employee_id": employee.employee_id,
                "employee_name": employee.employee_name,
                "department": employee.department,
                "monthly_salary": round(employee.monthly_salary, 2),
                "total_absent_days": absent_days,
                "deductions": round(total_deductions, 2),
                "final_salary": round(final_salary, 2),
            }
        )
    return payroll_rows


def write_attendance_summary(
    output_path: str, employees: Dict[str, Employee], attendance_summary: Dict[str, Dict[str, int]]
) -> None:
    fieldnames = [
        "employee_id",
        "employee_name",
        "department",
        "total_present_days",
        "total_absent_days",
    ]
    with open(output_path, mode="w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        for employee_id, employee in employees.items():
            row = {
                "employee_id": employee.employee_id,
                "employee_name": employee.employee_name,
                "department": employee.department,
                "total_present_days": attendance_summary[employee_id]["total_present_days"],
                "total_absent_days": attendance_summary[employee_id]["total_absent_days"],
            }
            writer.writerow(row)


def write_payroll_report(output_path: str, payroll_rows: List[Dict[str, float]]) -> None:
    fieldnames = [
        "employee_id",
        "employee_name",
        "department",
        "monthly_salary",
        "total_absent_days",
        "deductions",
        "final_salary",
    ]
    with open(output_path, mode="w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(payroll_rows)


def generate_reports(
    employees_path: str,
    attendance_path: str,
    payroll_output_path: str = "payroll_report.csv",
    attendance_output_path: str = "attendance_summary.csv",
) -> Tuple[Dict[str, Dict[str, int]], List[Dict[str, float]]]:
    employees = load_employees(employees_path)
    attendance_summary = process_attendance(employees, attendance_path)
    payroll_rows = calculate_payroll(employees, attendance_summary)
    write_attendance_summary(attendance_output_path, employees, attendance_summary)
    write_payroll_report(payroll_output_path, payroll_rows)
    return attendance_summary, payroll_rows


if __name__ == "__main__":
    workspace = Path(__file__).resolve().parent
    generate_reports(
        employees_path=str(workspace / "employees.csv"),
        attendance_path=str(workspace / "attendance.csv"),
        payroll_output_path=str(workspace / "payroll_report.csv"),
        attendance_output_path=str(workspace / "attendance_summary.csv"),
    )
