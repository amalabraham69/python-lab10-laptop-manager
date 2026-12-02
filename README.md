# Laptop Specifications Manager — Lab 10

**Course:** Python Programming (MCA411-2)  
**Student:** Amal Abraham  
**Register number:** 2647207  
**Domain:** Laptop Specifications Database

## 1. Project overview

This is a Streamlit web application for managing the Laptop Specifications Database developed in Lab 9. It uses Python DB-API and supports both SQLite and MySQL.

The database has two related tables:

- `laptops`: laptop ID, company, product, type, screen size and screen resolution.
- `laptop_specs`: laptop ID, CPU, RAM, memory and GPU.

`laptop_specs.laptop_id` is linked to `laptops.laptop_id`. Deleting a laptop also deletes its linked specifications.

## 2. Files

| File | Purpose |
|---|---|
| `app.py` | Streamlit interface and database functions for Create, Read, Update and Delete |
| `laptop_specs.db` | SQLite database supplied from Lab 9 |
| `laptop_price_selected_columns.csv` | Dataset used to load records into an empty database |
| `mysql_setup.sql` | MySQL database and table creation script |
| `requirements.txt` | Required Python packages |
| `screenshots/README.txt` | Screenshots that must be captured after running the application |

## 3. Run the application locally

Install Python, then open Command Prompt in this project folder.

```bash
py -m pip install -r requirements.txt
py -m streamlit run app.py
```

The application opens in your browser. Select **SQLite** in the sidebar to use the included `laptop_specs.db` file.

## 4. Use MySQL

1. Install and start MySQL Server.
2. Open MySQL Workbench or the MySQL command line.
3. Run the statements in `mysql_setup.sql`. The application can also create the database and tables automatically when the MySQL account has permission to create databases.
4. Start the Streamlit application.
5. Select **MySQL** in the sidebar and enter the host, username, password and database name. The default database name is `laptop_db`.
6. The application loads the supplied CSV dataset only when the selected MySQL `laptops` table is empty.

The MySQL password is entered in the password field. It is not stored in the Python source code.

### Optional: use Streamlit secrets

For a deployed application, add a `.streamlit/secrets.toml` file locally (do not upload real passwords to GitHub):

```toml
[mysql]
host = "your-mysql-host"
user = "your-mysql-username"
password = "your-mysql-password"
database = "laptop_db"
```

Add the same values under **App settings → Secrets** in Streamlit Community Cloud. The app reads these settings automatically. The MySQL server must be reachable from the deployed application; a MySQL server running only on your personal computer will not be reachable by a cloud deployment.

## 5. Application functions

- **Create:** validates required fields and inserts a laptop and its specifications together.
- **Read / Search:** displays joined records in a table and supports company, laptop-type and text-search filters.
- **Update:** selects a record by laptop ID and edits both related tables.
- **Delete:** requires confirmation and removes the laptop and linked specifications.

All values entered by users are passed through parameterized SQL queries. Insert, update and delete operations use `commit()` and `rollback()`. Database cursors and connections are closed after each Streamlit run.

## 6. GitHub and deployment

To create the required GitHub repository:

1. Create a new repository on GitHub.
2. Upload the project files (do not upload passwords or `secrets.toml`).
3. In Streamlit Community Cloud, choose **Create app**, select the repository and branch, and set the main file to `app.py`.
4. Configure MySQL secrets if you intend to use MySQL online. SQLite can be selected for a basic demonstration, but the SQLite file on a hosted service may reset when the app is redeployed or its environment is replaced.
5. After deployment, copy the generated app URL into your lab submission.

The application has not been deployed by this project package, so a live URL and GitHub repository URL must be added after you publish it.

## 7. Screenshots to capture

After running the application, capture screenshots showing:

1. The application connected to SQLite (or MySQL) and the database selection.
2. A successful Create operation.
3. The Read / Search table displaying records and a search/filter result.
4. An Update operation showing the updated value.
5. The Delete confirmation and successful deletion message.

Place the screenshots in the `screenshots` folder before final submission.
