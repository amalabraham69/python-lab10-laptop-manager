"""Streamlit CRUD application for the Laptop Specifications Database."""

import csv
import os
import re
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st


# Keep the database and CSV beside this file so the project runs locally
# and can also be deployed as a single GitHub repository.
PROJECT_FOLDER = Path(__file__).resolve().parent
SQLITE_FILE = PROJECT_FOLDER / "laptop_specs.db"
CSV_FILE = PROJECT_FOLDER / "laptop_price_selected_columns.csv"


# -------------------------------------------------------------------
# Database connection and setup
# -------------------------------------------------------------------

def get_mysql_secret(name, default=""):
    """Read an optional MySQL setting from Streamlit secrets."""
    try:
        return st.secrets.get("mysql", {}).get(name, default)
    except Exception:
        return os.getenv(f"MYSQL_{name.upper()}", default)


def connect_database(database_choice, mysql_settings):
    """Open a DB-API connection to SQLite or MySQL."""
    if database_choice == "SQLite":
        connection = sqlite3.connect(SQLITE_FILE)
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    import mysql.connector

    database_name = mysql_settings["database"]
    # A database name is an SQL identifier, so accept only safe characters.
    if not re.fullmatch(r"[A-Za-z0-9_]+", database_name):
        raise ValueError("Database name can contain only letters, numbers and underscores.")

    # Connect to the MySQL server first and create the selected database
    # when it does not already exist.
    connection = mysql.connector.connect(
        host=mysql_settings["host"],
        user=mysql_settings["user"],
        password=mysql_settings["password"],
    )
    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{database_name}`")
        cursor.execute(f"USE `{database_name}`")
        return connection
    except Exception:
        connection.close()
        raise
    finally:
        if cursor is not None:
            cursor.close()


def create_tables(connection, database_choice):
    """Create the two related tables if they do not already exist."""
    cursor = connection.cursor()

    try:
        if database_choice == "SQLite":
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS laptops (
                    laptop_id INTEGER PRIMARY KEY,
                    company TEXT NOT NULL,
                    product TEXT NOT NULL,
                    type_name TEXT NOT NULL,
                    inches REAL NOT NULL,
                    screen_resolution TEXT NOT NULL
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS laptop_specs (
                    laptop_id INTEGER PRIMARY KEY,
                    cpu TEXT NOT NULL,
                    ram TEXT NOT NULL,
                    memory TEXT NOT NULL,
                    gpu TEXT NOT NULL,
                    FOREIGN KEY (laptop_id) REFERENCES laptops(laptop_id)
                        ON DELETE CASCADE
                )
            """)
        else:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS laptops (
                    laptop_id INT PRIMARY KEY,
                    company VARCHAR(50) NOT NULL,
                    product VARCHAR(150) NOT NULL,
                    type_name VARCHAR(50) NOT NULL,
                    inches DECIMAL(4,1) NOT NULL,
                    screen_resolution VARCHAR(100) NOT NULL
                ) ENGINE=InnoDB
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS laptop_specs (
                    laptop_id INT PRIMARY KEY,
                    cpu VARCHAR(150) NOT NULL,
                    ram VARCHAR(20) NOT NULL,
                    memory VARCHAR(100) NOT NULL,
                    gpu VARCHAR(150) NOT NULL,
                    FOREIGN KEY (laptop_id) REFERENCES laptops(laptop_id)
                        ON DELETE CASCADE
                ) ENGINE=InnoDB
            """)

        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()


def load_sample_data(connection, database_choice):
    """Load the supplied dataset only when the selected database is empty."""
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT COUNT(*) FROM laptops")
        record_count = cursor.fetchone()[0]

        if record_count > 0 or not CSV_FILE.exists():
            return 0

        marker = "?" if database_choice == "SQLite" else "%s"
        with open(CSV_FILE, "r", newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))

        laptop_rows = []
        specs_rows = []

        for row in rows:
            laptop_rows.append((
                int(row["laptop_ID"]), row["Company"], row["Product"],
                row["TypeName"], float(row["Inches"]), row["ScreenResolution"],
            ))
            specs_rows.append((
                int(row["laptop_ID"]), row["Cpu"], row["Ram"],
                row["Memory"], row["Gpu"],
            ))

        laptop_marks = ", ".join([marker] * 6)
        specs_marks = ", ".join([marker] * 5)

        try:
            cursor.executemany(
                f"INSERT INTO laptops VALUES ({laptop_marks})", laptop_rows
            )
            cursor.executemany(
                f"INSERT INTO laptop_specs VALUES ({specs_marks})", specs_rows
            )
            connection.commit()
        except Exception:
            connection.rollback()
            raise

        return len(rows)
    finally:
        cursor.close()


# -------------------------------------------------------------------
# Database operations
# -------------------------------------------------------------------

RECORD_QUERY = """
    SELECT l.laptop_id, l.company, l.product, l.type_name, l.inches,
           l.screen_resolution, s.cpu, s.ram, s.memory, s.gpu
    FROM laptops AS l
    JOIN laptop_specs AS s ON l.laptop_id = s.laptop_id
"""

RECORD_COLUMNS = [
    "Laptop ID", "Company", "Product", "Type", "Screen Size",
    "Screen Resolution", "CPU", "RAM", "Memory", "GPU"
]


def get_all_records(cursor):
    cursor.execute(RECORD_QUERY + " ORDER BY l.laptop_id")
    return cursor.fetchall()


def get_record_by_id(cursor, marker, laptop_id):
    cursor.execute(RECORD_QUERY + f" WHERE l.laptop_id = {marker}", (laptop_id,))
    return cursor.fetchone()


def get_record_ids(cursor):
    cursor.execute("SELECT laptop_id FROM laptops ORDER BY laptop_id")
    return [row[0] for row in cursor.fetchall()]


def insert_laptop(connection, database_choice, laptop, specifications):
    marker = "?" if database_choice == "SQLite" else "%s"
    cursor = connection.cursor()

    try:
        cursor.execute(
            f"INSERT INTO laptops VALUES ({', '.join([marker] * 6)})",
            laptop,
        )
        cursor.execute(
            f"INSERT INTO laptop_specs VALUES ({', '.join([marker] * 5)})",
            specifications,
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()


def update_laptop(connection, database_choice, laptop, specifications):
    marker = "?" if database_choice == "SQLite" else "%s"
    cursor = connection.cursor()

    try:
        cursor.execute(
            f"""UPDATE laptops
                SET company = {marker}, product = {marker}, type_name = {marker},
                    inches = {marker}, screen_resolution = {marker}
                WHERE laptop_id = {marker}""",
            laptop[1:] + (laptop[0],),
        )
        cursor.execute(
            f"""UPDATE laptop_specs
                SET cpu = {marker}, ram = {marker}, memory = {marker}, gpu = {marker}
                WHERE laptop_id = {marker}""",
            specifications[1:] + (specifications[0],),
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()


def delete_laptop(connection, database_choice, laptop_id):
    marker = "?" if database_choice == "SQLite" else "%s"
    cursor = connection.cursor()

    try:
        cursor.execute(f"DELETE FROM laptops WHERE laptop_id = {marker}", (laptop_id,))
        deleted = cursor.rowcount > 0
        connection.commit()
        return deleted
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()


def validate_laptop(laptop_id, company, product, type_name, inches,
                    screen_resolution, cpu, ram, memory, gpu):
    """Return an error message when a required value is invalid."""
    text_values = [
        company, product, type_name, screen_resolution,
        cpu, ram, memory, gpu
    ]
    if any(not value.strip() for value in text_values):
        return "Please fill in all fields."
    if laptop_id <= 0:
        return "Laptop ID must be a positive number."
    if inches <= 0:
        return "Screen size must be greater than zero."
    return ""


# -------------------------------------------------------------------
# Streamlit interface
# -------------------------------------------------------------------

st.set_page_config(page_title="Laptop Specifications Manager", page_icon="💻", layout="wide")
st.title("Laptop Specifications Manager")
st.caption("Manage laptop details and hardware specifications using SQLite or MySQL.")

with st.sidebar:
    st.header("Database Connection")
    database_choice = st.selectbox("Select database", ["SQLite", "MySQL"])

    mysql_settings = {}
    if database_choice == "SQLite":
        st.caption("Using the included laptop_specs.db file.")
    else:
        mysql_settings = {
            "host": st.text_input("MySQL host", value=get_mysql_secret("host", "localhost")),
            "user": st.text_input("MySQL username", value=get_mysql_secret("user", "root")),
            "password": st.text_input(
                "MySQL password", value=get_mysql_secret("password", ""), type="password"
            ),
            "database": st.text_input(
                "MySQL database", value=get_mysql_secret("database", "laptop_db")
            ),
        }
        st.caption("MySQL settings can also be stored in Streamlit secrets.")


connection = None
cursor = None

try:
    connection = connect_database(database_choice, mysql_settings)
    create_tables(connection, database_choice)
    inserted_count = load_sample_data(connection, database_choice)
    cursor = connection.cursor()

    st.success(f"Connected to {database_choice}")
    if inserted_count:
        st.info(f"Loaded {inserted_count} laptop records from the supplied CSV dataset.")

    cursor.execute("SELECT COUNT(*) FROM laptops")
    total_laptops = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(DISTINCT company) FROM laptops")
    total_companies = cursor.fetchone()[0]

    metric1, metric2, metric3 = st.columns(3)
    metric1.metric("Total laptops", f"{total_laptops:,}")
    metric2.metric("Laptop companies", f"{total_companies:,}")
    metric3.metric("Database", database_choice)

    create_tab, read_tab, update_tab, delete_tab = st.tabs(
        ["Create", "Read / Search", "Update", "Delete"]
    )

    # CREATE ---------------------------------------------------------
    with create_tab:
        st.subheader("Add a laptop")
        st.write("Enter the laptop details and its hardware specifications.")

        cursor.execute("SELECT COALESCE(MAX(laptop_id), 0) + 1 FROM laptops")
        next_laptop_id = int(cursor.fetchone()[0])

        with st.form("create_laptop_form"):
            col1, col2 = st.columns(2)
            with col1:
                new_id = st.number_input(
                    "Laptop ID", min_value=1, step=1, value=next_laptop_id
                )
                company = st.text_input("Company", placeholder="e.g. Dell")
                product = st.text_input("Product", placeholder="e.g. Inspiron 15")
                type_name = st.text_input("Laptop type", placeholder="e.g. Notebook")
                inches = st.number_input("Screen size (inches)", min_value=0.1, step=0.1, value=15.6)
                screen_resolution = st.text_input("Screen resolution", placeholder="e.g. Full HD 1920x1080")
            with col2:
                cpu = st.text_input("CPU", placeholder="e.g. Intel Core i5 2.4GHz")
                ram = st.text_input("RAM", placeholder="e.g. 8GB")
                memory = st.text_input("Memory", placeholder="e.g. 512GB SSD")
                gpu = st.text_input("GPU", placeholder="e.g. Intel UHD Graphics")

            create_submitted = st.form_submit_button("Add laptop", type="primary")

        if create_submitted:
            error_message = validate_laptop(
                int(new_id), company, product, type_name, float(inches),
                screen_resolution, cpu, ram, memory, gpu
            )
            if error_message:
                st.warning(error_message)
            else:
                try:
                    insert_laptop(
                        connection,
                        database_choice,
                        (int(new_id), company.strip(), product.strip(), type_name.strip(),
                         float(inches), screen_resolution.strip()),
                        (int(new_id), cpu.strip(), ram.strip(), memory.strip(), gpu.strip()),
                    )
                    st.success(f"Laptop ID {int(new_id)} was added successfully.")
                except Exception as error:
                    st.error(f"Could not add the laptop: {error}")

    # READ -----------------------------------------------------------
    with read_tab:
        st.subheader("View and search laptops")
        filter_col1, filter_col2 = st.columns(2)

        cursor.execute("SELECT DISTINCT company FROM laptops ORDER BY company")
        companies = [row[0] for row in cursor.fetchall()]
        cursor.execute("SELECT DISTINCT type_name FROM laptops ORDER BY type_name")
        laptop_types = [row[0] for row in cursor.fetchall()]

        with filter_col1:
            selected_company = st.selectbox("Filter by company", ["All"] + companies)
        with filter_col2:
            selected_type = st.selectbox("Filter by laptop type", ["All"] + laptop_types)

        search_text = st.text_input(
            "Search records", placeholder="Search by ID, company, product, CPU, RAM or GPU"
        )

        marker = "?" if database_choice == "SQLite" else "%s"
        conditions = []
        parameters = []

        if selected_company != "All":
            conditions.append(f"l.company = {marker}")
            parameters.append(selected_company)
        if selected_type != "All":
            conditions.append(f"l.type_name = {marker}")
            parameters.append(selected_type)
        if search_text.strip():
            conditions.append(f"""(
                CAST(l.laptop_id AS CHAR) LIKE {marker}
                OR l.company LIKE {marker}
                OR l.product LIKE {marker}
                OR s.cpu LIKE {marker}
                OR s.ram LIKE {marker}
                OR s.gpu LIKE {marker}
            )""")
            search_value = f"%{search_text.strip()}%"
            parameters.extend([search_value] * 6)

        read_query = RECORD_QUERY
        if conditions:
            read_query += " WHERE " + " AND ".join(conditions)
        read_query += " ORDER BY l.laptop_id"

        cursor.execute(read_query, tuple(parameters))
        displayed_records = cursor.fetchall()

        st.caption(f"Showing {len(displayed_records):,} matching record(s).")
        if displayed_records:
            dataframe = pd.DataFrame(displayed_records, columns=RECORD_COLUMNS)
            st.dataframe(dataframe, use_container_width=True, hide_index=True)
        else:
            st.info("No laptop records match the selected search or filters.")

    # UPDATE ---------------------------------------------------------
    with update_tab:
        st.subheader("Update a laptop")
        record_ids = get_record_ids(cursor)

        if not record_ids:
            st.info("There are no laptop records to update.")
        else:
            selected_update_id = st.selectbox("Select Laptop ID to update", record_ids, key="update_id")
            selected_record = get_record_by_id(cursor, "?" if database_choice == "SQLite" else "%s", selected_update_id)

            if selected_record:
                with st.form("update_laptop_form"):
                    st.caption(f"Editing Laptop ID: {selected_update_id}")
                    col1, col2 = st.columns(2)
                    with col1:
                        updated_company = st.text_input("Company", value=selected_record[1])
                        updated_product = st.text_input("Product", value=selected_record[2])
                        updated_type = st.text_input("Laptop type", value=selected_record[3])
                        updated_inches = st.number_input(
                            "Screen size (inches)", min_value=0.1, step=0.1,
                            value=float(selected_record[4])
                        )
                        updated_resolution = st.text_input("Screen resolution", value=selected_record[5])
                    with col2:
                        updated_cpu = st.text_input("CPU", value=selected_record[6])
                        updated_ram = st.text_input("RAM", value=selected_record[7])
                        updated_memory = st.text_input("Memory", value=selected_record[8])
                        updated_gpu = st.text_input("GPU", value=selected_record[9])

                    update_submitted = st.form_submit_button("Save changes", type="primary")

                if update_submitted:
                    error_message = validate_laptop(
                        selected_update_id, updated_company, updated_product, updated_type,
                        float(updated_inches), updated_resolution, updated_cpu,
                        updated_ram, updated_memory, updated_gpu
                    )
                    if error_message:
                        st.warning(error_message)
                    else:
                        try:
                            update_laptop(
                                connection,
                                database_choice,
                                (selected_update_id, updated_company.strip(), updated_product.strip(),
                                 updated_type.strip(), float(updated_inches), updated_resolution.strip()),
                                (selected_update_id, updated_cpu.strip(), updated_ram.strip(),
                                 updated_memory.strip(), updated_gpu.strip()),
                            )
                            st.success(f"Laptop ID {selected_update_id} was updated successfully.")
                        except Exception as error:
                            st.error(f"Could not update the laptop: {error}")

    # DELETE ---------------------------------------------------------
    with delete_tab:
        st.subheader("Delete a laptop")
        record_ids = get_record_ids(cursor)

        if not record_ids:
            st.info("There are no laptop records to delete.")
        else:
            selected_delete_id = st.selectbox("Select Laptop ID to delete", record_ids, key="delete_id")
            selected_record = get_record_by_id(cursor, "?" if database_choice == "SQLite" else "%s", selected_delete_id)

            if selected_record:
                st.write(
                    f"**{selected_record[1]} {selected_record[2]}**  "
                    f"| {selected_record[3]} | {selected_record[4]} inches | ID: {selected_record[0]}"
                )
                with st.form("delete_laptop_form"):
                    confirm_delete = st.checkbox("I confirm that I want to delete this laptop record.")
                    delete_submitted = st.form_submit_button("Delete laptop", type="primary")

                if delete_submitted:
                    if not confirm_delete:
                        st.warning("Please confirm the deletion before continuing.")
                    else:
                        try:
                            deleted = delete_laptop(connection, database_choice, selected_delete_id)
                            if deleted:
                                st.success(
                                    f"Laptop ID {selected_delete_id} was deleted successfully. "
                                    "Its linked specifications were also removed."
                                )
                            else:
                                st.warning("The selected laptop record was not found.")
                        except Exception as error:
                            st.error(f"Could not delete the laptop: {error}")

except Exception as error:
    if connection is not None:
        try:
            connection.rollback()
        except Exception:
            pass
    st.error(f"Database connection or operation failed: {error}")
    if database_choice == "MySQL":
        st.info("Check that MySQL Server is running and that the host, username and password are correct.")

finally:
    if cursor is not None:
        try:
            cursor.close()
        except Exception:
            pass
    if connection is not None:
        try:
            connection.close()
        except Exception:
            pass
