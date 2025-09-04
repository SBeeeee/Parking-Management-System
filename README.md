
---

# 🚗 Parking Lot Management System

A web-based application built with Flask and SQLite to efficiently manage 4-wheeler parking. The system provides separate dashboards for Admins and Users, supporting features like:

* Parking lot creation and management (Admin)
* Booking and releasing parking spots (User)
* Viewing spot availability and reservation reports
* Real-time cost calculation and reporting

---

## 📁 Features

### 👤 User

* Sign up / Log in
* Book available parking spots
* Release spot and calculate cost
* View personal reservation history and usage report

### 🛠️ Admin

* Add/edit/delete parking lots
* View all users and reservation history
* Track real-time spot usage
* Generate availability and usage reports

---

## 🚀 Tech Stack

* **Backend:** Python, Flask, SQLAlchemy
* **Frontend:** HTML, Jinja2 templates
* **Database:** SQLite

---

## 🔧 Setup Instructions

### 1. Clone the Repository

```bash
git clone https://github.com/23f3001455/Parking-Management-System
cd parking-management
```

### 2. Create Virtual Environment (Optional but Recommended)

```bash
python -m venv venv
source venv/bin/activate  # On Windows use: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install flask flask_sqlalchemy
```

### 4. Run the Application

```bash
python app.py
```

You will see the app running at: `http://127.0.0.1:5000/`

---

## 🧪 Test Credentials

An admin user is automatically created on first run:

* **Username:** `admin`
* **Password:** `passadmin`

Users can register themselves using the **Sign Up** page.

---

## 🗃️ Project Structure

```
parking-management/
│
├── app.py                    # Main Flask application
├── parking.db                # SQLite database (auto-generated)
├── templates/                # All HTML templates
│   ├── login.html
│   ├── signup.html
│   ├── landing.html
│   ├── admin_dashboard.html
│   ├── user_dashboard.html
│   ├── add_parking_lot.html
│   ├── edit_parking_lot.html
│   ├── view_parking_spots.html
│   ├── reservation_history_admin.html
│   ├── admin_report.html
│   ├── user_report.html
│   ├── book_slot.html
│   └── view_users.html
```

---

## 📊 Reports

* **Admin Report:** Shows number of available spots across parking lots.
* **User Report:** Shows usage history in hours per parking lot.

---

## 📌 Notes

* Spot cost is calculated based on the number of hours (rounded up, minimum 1 hour).
* Admin cannot delete a lot if it contains **occupied** spots.
* The database and tables are created automatically on the first run.

---
