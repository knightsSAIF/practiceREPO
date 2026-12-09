from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
from decimal import Decimal
from db import get_connection
from mysql.connector import Error

app = FastAPI(title="Employee Management API")


# ==========================================
# PYDANTIC MODELS
# ==========================================

# Used for INSERT
class Employee(BaseModel):
    empid: int
    name: str
    designation: str
    salary: Decimal = Field(ge=0)


# Used for PUT (full update)
class EmployeeUpdate(BaseModel):
    name: str
    designation: str
    salary: Decimal = Field(ge=0)


# Used for PATCH (partial update)
class EmployeePatch(BaseModel):
    name: Optional[str] = None
    designation: Optional[str] = None
    salary: Optional[Decimal] = Field(default=None, ge=0)


# ==========================================
# 1. HOME
# ==========================================

@app.get("/")
def home():
    return {"message": "Employee Management API is running"}


# ==========================================
# 2. INSERT EMPLOYEE
# ==========================================

@app.post("/employees")
def create_employee(employee: Employee):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        query = """
            INSERT INTO employee
            (empid, name, designation, salary)
            VALUES (%s, %s, %s, %s)
        """

        values = (
            employee.empid,
            employee.name,
            employee.designation,
            employee.salary
        )

        cursor.execute(query, values)
        connection.commit()

        return {
            "message": "Employee inserted successfully",
            "empid": employee.empid
        }

    except Error as e:
        if connection:
            connection.rollback()

        if e.errno == 1062:
            raise HTTPException(
                status_code=409,
                detail="Employee ID already exists"
            )

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ==========================================
# 3. GET ALL EMPLOYEES
# ==========================================

@app.get("/employees")
def get_all_employees():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("SELECT * FROM employee ORDER BY empid")

        employees = cursor.fetchall()

        return {
            "total_employees": len(employees),
            "employees": employees
        }

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ==========================================
# 4. GET EMPLOYEE BY ID
# ==========================================

@app.get("/employees/{empid}")
def get_employee(empid: int):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        query = "SELECT * FROM employee WHERE empid = %s"

        cursor.execute(query, (empid,))

        employee = cursor.fetchone()

        if employee is None:
            raise HTTPException(
                status_code=404,
                detail="Employee not found"
            )

        return employee

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ==========================================
# 5. PUT - FULL UPDATE
# ==========================================

@app.put("/employees/{empid}")
def update_employee(empid: int, employee: EmployeeUpdate):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            "SELECT empid FROM employee WHERE empid = %s",
            (empid,)
        )

        if cursor.fetchone() is None:
            raise HTTPException(
                status_code=404,
                detail="Employee not found"
            )

        query = """
            UPDATE employee
            SET name = %s,
                designation = %s,
                salary = %s
            WHERE empid = %s
        """

        values = (
            employee.name,
            employee.designation,
            employee.salary,
            empid
        )

        cursor.execute(query, values)
        connection.commit()

        return {
            "message": "Employee updated successfully",
            "empid": empid
        }

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ==========================================
# 6. PATCH - PARTIAL UPDATE
# ==========================================

@app.patch("/employees/{empid}")
def patch_employee(empid: int, employee: EmployeePatch):

    connection = None
    cursor = None

    try:
        # Get only fields supplied by the user
        update_data = employee.model_dump(exclude_unset=True)

        if not update_data:
            raise HTTPException(
                status_code=400,
                detail="No fields provided for update"
            )

        # Prevent NULL values
        if any(value is None for value in update_data.values()):
            raise HTTPException(
                status_code=422,
                detail="Updated fields cannot be null"
            )

        connection = get_connection()
        cursor = connection.cursor()

        # Check whether employee exists
        cursor.execute(
            "SELECT empid FROM employee WHERE empid = %s",
            (empid,)
        )

        if cursor.fetchone() is None:
            raise HTTPException(
                status_code=404,
                detail="Employee not found"
            )

        # Dynamically generate SET clause
        set_clause = ", ".join(
            f"{field} = %s"
            for field in update_data.keys()
        )

        query = f"""
            UPDATE employee
            SET {set_clause}
            WHERE empid = %s
        """

        values = list(update_data.values())
        values.append(empid)

        cursor.execute(query, tuple(values))
        connection.commit()

        return {
            "message": "Employee partially updated",
            "empid": empid,
            "updated_fields": update_data
        }

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ==========================================
# 7. DELETE EMPLOYEE BY ID
# ==========================================

@app.delete("/employees/{empid}")
def delete_employee(empid: int):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        query = "DELETE FROM employee WHERE empid = %s"

        cursor.execute(query, (empid,))

        if cursor.rowcount == 0:
            connection.rollback()
            raise HTTPException(
                status_code=404,
                detail="Employee not found"
            )

        connection.commit()

        return {
            "message": "Employee deleted successfully",
            "empid": empid
        }

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ==========================================
# 8. DELETE ALL EMPLOYEES
# ==========================================

@app.delete("/employees")
def delete_all_employees(confirm: bool = False):

    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="Set confirm=true to delete all employees"
        )

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("DELETE FROM employee")

        deleted_count = cursor.rowcount

        connection.commit()

        return {
            "message": "All employees deleted successfully",
            "deleted_count": deleted_count
        }

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()