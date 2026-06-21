# Call4Care

## Video Demo

TODO: Add your CS50 final project video link here.

## Description

Call4Care is a Flask-based web application developed as my CS50x final project. The project is designed as a non-emergency home-based healthcare support platform that connects patients or caregivers with approved nurses, doctors, pharmacists, and administrators.

The idea behind Call4Care is similar to an on-demand service model, but applied to home-based healthcare support rather than transport. A patient or caregiver can submit a request for care, such as elderly home care, disability support, wound dressing, blood pressure checks, diabetes/glucose checks, medication assistance, post-hospital follow-up, or general nursing assessment. A nurse or nurse aide can then view open requests, accept a case, update the care status, and add visit notes. If the case requires additional input, the nurse can request a doctor review or medication support from a pharmacist.

The application is intentionally designed for non-emergency care. It is not an ambulance system, emergency triage tool, diagnostic system, or real prescribing platform. It is a demonstration of how a multi-role healthcare support workflow could be structured in a web application.

## Project Purpose

The main purpose of this project was to build a full-stack web application that demonstrates authentication, role-based access control, database relationships, user workflows, and server-side logic using Python, Flask, SQLite, HTML, CSS, Bootstrap, and JavaScript.

The project includes five main user roles:

1. Patient or caregiver
2. Nurse or nurse aide
3. Doctor
4. Pharmacist
5. Administrator

Each role has a different dashboard and different permissions. This was a deliberate design choice because healthcare-related systems require clear separation of responsibilities. For example, patients can request care and view their own requests, nurses can accept and update care requests, doctors can review referred cases, pharmacists can update medication support requests, and administrators can approve healthcare providers and monitor platform activity.

## Technologies Used

The project uses the following technologies:

* Python
* Flask
* SQLite
* CS50 SQL library
* Werkzeug password hashing
* HTML
* CSS
* Bootstrap
* JavaScript
* Jinja templates

Flask was used as the backend framework because it is lightweight, beginner-friendly, and fits well with the CS50x web development material. SQLite was used as the database because it is simple to set up locally and sufficient for a final project prototype. Bootstrap was used to make the interface clean and responsive without spending excessive time on custom CSS.

## Main Features

### Authentication

Users can register and log in using their email address and password. Passwords are hashed using Werkzeug before they are stored in the database. This means the application does not store plain-text passwords.

The application uses Flask sessions to keep users logged in. Once a user logs in, their user ID, full name, and role are stored in the session. These values are then used to redirect the user to the correct dashboard and to protect role-specific routes.

### Role-Based Access Control

Call4Care uses two custom decorators:

* `login_required`
* `role_required`

The `login_required` decorator prevents unauthenticated users from accessing protected pages. The `role_required` decorator prevents users from accessing pages that do not belong to their role.

For example, a patient cannot access the nurse dashboard, and a nurse cannot access the admin dashboard. This was important because the application has multiple user types with different responsibilities.

### Provider Approval

Patients are approved automatically after registration, but nurses, doctors, and pharmacists are not. These healthcare providers must be approved by an administrator before they can log in and use their dashboards.

This design reflects a basic safety principle: healthcare providers should not be allowed to access patient requests without some form of approval. In this project, admin approval is a simplified demonstration of that concept.

### Patient Workflow

A patient or caregiver can:

* Register and log in
* Submit a new care request
* Select the type of care needed
* Add urgency, address, and description
* View all submitted care requests
* Cancel a request while it is still pending
* View full request details
* Track the assigned nurse
* View visit notes
* View doctor review updates
* View medication support updates

The patient request begins with the status `pending`. Once a nurse accepts it, the status changes and the patient can track the progress.

### Nurse Workflow

A nurse or nurse aide can:

* View open patient care requests
* Accept a pending request
* View requests they have accepted
* Update request status
* Add visit notes
* Request doctor review
* Request medication support from a pharmacist

The nurse is the central provider role in the application. The nurse connects the patient to other support roles when needed.

The care request status can move through the following stages:

* `pending`
* `accepted`
* `on_the_way`
* `arrived`
* `completed`
* `cancelled`

This status flow gives the application its “Uber-like” structure, where the user can track the progression of a service request.

### Doctor Review Workflow

A nurse can request doctor input for an accepted care request. The doctor can then:

* View pending review requests
* Open a referred case
* See patient and care request details
* View nurse visit notes
* Submit a recommendation
* Mark the review as completed

This allows a doctor to be included only when needed. The doctor is not required for every care request, which keeps the workflow simple but realistic.

### Pharmacist Workflow

A nurse can also request medication support from a pharmacist. The pharmacist can:

* View active medication requests
* Open a medication request
* Update the medication request status
* Add pharmacist notes

Medication request statuses include:

* `pending`
* `processing`
* `ready`
* `completed`
* `cancelled`

This module is for demonstration only. It does not represent real medication dispensing, prescribing, or clinical decision-making.

### Admin Workflow

The administrator can:

* View dashboard statistics
* View total users
* View patient counts
* View provider counts
* View pending provider approvals
* View total, pending, and completed care requests
* View recent users
* View recent care requests
* Approve providers
* Activate or deactivate users
* View all care requests submitted on the platform

The admin role gives the project a monitoring and governance layer.

## Application Structure

The project follows a standard Flask structure:

```text
call4care/
├── app.py
├── helpers.py
├── schema.sql
├── requirements.txt
├── README.md
├── .gitignore
├── instance/
│   └── call4care.db
├── static/
│   ├── css/
│   │   └── styles.css
│   ├── js/
│   │   └── main.js
│   └── images/
│       └── care_image.png
└── templates/
    ├── layout.html
    ├── index.html
    ├── auth/
    │   ├── login.html
    │   └── register.html
    ├── patient/
    │   ├── dashboard.html
    │   ├── request_care.html
    │   ├── requests.html
    │   └── request_detail.html
    ├── nurse/
    │   ├── dashboard.html
    │   ├── open_requests.html
    │   ├── my_requests.html
    │   └── update_request.html
    ├── doctor/
    │   ├── dashboard.html
    │   ├── reviews.html
    │   └── review_case.html
    ├── pharmacist/
    │   ├── dashboard.html
    │   ├── requests.html
    │   └── update_request.html
    └── admin/
        ├── dashboard.html
        ├── users.html
        ├── pending_providers.html
        └── requests.html
```

## Database Design

The application uses SQLite. The database is stored in:

```text
instance/call4care.db
```

The database schema is defined in:

```text
schema.sql
```

The main tables are:

### users

This table stores all users, including patients, nurses, doctors, pharmacists, and administrators.

Important columns include:

* `id`
* `full_name`
* `email`
* `phone`
* `role`
* `password_hash`
* `approved`
* `created_at`

The `role` column determines which dashboard the user can access. The `approved` column controls whether a user can log in.

### patient_profiles

This table was included for future patient profile information such as age, sex, disability status, chronic conditions, emergency contact, and address. The current version of the app focuses mainly on care requests rather than detailed patient profiles.

### provider_profiles

This table was included for future provider information such as qualification, registration number, service area, and availability. In the current version, provider approval is handled mainly through the `users` table.

### care_requests

This table stores the main patient care requests.

Important columns include:

* `id`
* `patient_id`
* `nurse_id`
* `service_type`
* `description`
* `address`
* `urgency`
* `status`
* `created_at`
* `completed_at`

The `patient_id` links the request to the patient. The `nurse_id` is empty until a nurse accepts the request.

### visit_notes

This table stores notes added by nurses during care request updates.

Important columns include:

* `id`
* `care_request_id`
* `nurse_id`
* `notes`
* `created_at`

This makes it possible to keep a simple history of care updates.

### doctor_reviews

This table stores doctor review requests and recommendations.

Important columns include:

* `id`
* `care_request_id`
* `doctor_id`
* `requested_by`
* `reason`
* `recommendation`
* `status`
* `created_at`
* `reviewed_at`

A nurse creates a doctor review request, and a doctor completes it by adding a recommendation.

### medication_requests

This table stores medication support requests.

Important columns include:

* `id`
* `care_request_id`
* `patient_id`
* `pharmacist_id`
* `medication_name`
* `notes`
* `status`
* `created_at`

A nurse creates the medication request, and a pharmacist updates it.

## Important Routes

### Public Routes

```text
/
```

Displays the homepage.

```text
/register
```

Allows a new user to create an account.

```text
/login
```

Allows an approved user to log in.

```text
/logout
```

Logs out the current user.

### Dashboard Route

```text
/dashboard
```

Redirects the logged-in user to the correct dashboard based on their role.

### Patient Routes

```text
/patient/dashboard
```

Displays the patient dashboard.

```text
/patient/request-care
```

Allows the patient to submit a new care request.

```text
/patient/requests
```

Shows all requests submitted by the logged-in patient.

```text
/patient/request/<request_id>
```

Shows full details for one patient request.

```text
/patient/cancel-request/<request_id>
```

Allows the patient to cancel a request only if it is still pending.

### Nurse Routes

```text
/nurse/dashboard
```

Displays the nurse dashboard.

```text
/nurse/open-requests
```

Shows pending care requests that have not yet been accepted.

```text
/nurse/accept/<request_id>
```

Allows a nurse to accept a pending request.

```text
/nurse/my-requests
```

Shows care requests accepted by the logged-in nurse.

```text
/nurse/update-request/<request_id>
```

Allows the nurse to update a request status and add visit notes.

```text
/nurse/request-doctor-review/<request_id>
```

Allows the nurse to request doctor review for a care request.

```text
/nurse/request-medication/<request_id>
```

Allows the nurse to request medication support.

### Doctor Routes

```text
/doctor/dashboard
```

Displays the doctor dashboard.

```text
/doctor/reviews
```

Shows pending doctor review requests.

```text
/doctor/review-case/<review_id>
```

Allows the doctor to review a case and submit a recommendation.

### Pharmacist Routes

```text
/pharmacist/dashboard
```

Displays the pharmacist dashboard.

```text
/pharmacist/requests
```

Shows active medication support requests.

```text
/pharmacist/update-request/<medication_request_id>
```

Allows the pharmacist to update medication request status and notes.

### Admin Routes

```text
/admin/dashboard
```

Displays platform statistics and recent activity.

```text
/admin/users
```

Shows all users.

```text
/admin/pending-providers
```

Shows nurses, doctors, and pharmacists waiting for approval.

```text
/admin/approve-user/<user_id>
```

Approves a provider account.

```text
/admin/deactivate-user/<user_id>
```

Deactivates a user account.

```text
/admin/activate-user/<user_id>
```

Reactivates a user account.

```text
/admin/requests
```

Shows all care requests on the platform.

## How to Run the Project

### 1. Activate the Python environment

```bash
conda activate cs50
```

Or use the name of the environment created for CS50.

### 2. Move into the project folder

```bash
cd ~project/call4care
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

If `requirements.txt` has not been updated, install the main dependencies manually:

```bash
pip install flask cs50 werkzeug
```

### 4. Create the database

```bash
sqlite3 instance/call4care.db < schema.sql
```

### 5. Run the application

```bash
flask run
```

The app should then be available at:

```text
http://127.0.0.1:5000
```

## Creating an Admin User

The application requires an admin account to approve nurses, doctors, and pharmacists.

One way to create the first admin user is to open Python from the project folder:

```bash
python
```

Then run:

```python
from werkzeug.security import generate_password_hash
from cs50 import SQL

db = SQL("sqlite:///instance/call4care.db")

db.execute(
    """
    INSERT INTO users (full_name, email, phone, role, password_hash, approved)
    VALUES (?, ?, ?, ?, ?, ?)
    """,
    "Call4Care Admin",
    "admin@call4care.com",
    "0000000000",
    "admin",
    generate_password_hash("admin123"),
    1
)

print("Admin user created.")
```

Then log in using:

```text
Email: admin@call4care.com
Password: admin123
```

For security, this password should be changed if the app were ever used beyond demonstration.

## Design Decisions

### Why Flask?

Flask was chosen because it is simple, flexible, and appropriate for a CS50 final project. It allowed me to focus on route logic, templates, sessions, and database interactions without needing a large framework.

### Why SQLite?

SQLite was chosen because it is easy to set up and does not require a separate database server. This makes it suitable for a local prototype and final project submission.

### Why Role-Based Dashboards?

The project has different types of users, and each user type needs different permissions. A single dashboard would not make sense because patients, nurses, doctors, pharmacists, and administrators all perform different actions.

Role-based dashboards made the application clearer and safer.

### Why Admin Approval?

In a healthcare-related system, providers should not be able to access patient requests immediately after registration. The admin approval process is a simplified way to show that provider access should be controlled.

### Why Non-Emergency Care Only?

This application is not designed for emergencies, diagnosis, or real prescribing. Limiting the project to non-emergency home-based care made the scope more realistic and safer for a student project.

## Limitations

Call4Care is a prototype and has several limitations:

* It does not verify real healthcare provider credentials.
* It does not include real emergency response functionality.
* It does not include real prescription or medication dispensing logic.
* It does not include payment processing.
* It does not include real GPS tracking.
* It does not include email, SMS, or WhatsApp notifications.
* It does not include file uploads for medical documents.
* It does not include detailed patient medical records.
* It uses SQLite and is intended for local demonstration rather than production deployment.

These limitations are intentional because the aim of the project was to demonstrate core full-stack web application development concepts within the scope of CS50x.

## Future Improvements

Future versions of Call4Care could include:

* Detailed patient profiles
* Detailed provider profiles
* Provider qualification and registration document uploads
* Provider availability schedules
* Location-based nurse matching
* Appointment scheduling
* Real-time notifications
* Email or SMS alerts
* Patient ratings and feedback
* More detailed admin analytics
* Search and filtering for admin tables
* PostgreSQL instead of SQLite
* Deployment to a production server
* Stronger security and environment-based configuration

## Files I Wrote

The main application logic is in:

```text
app.py
```

The database schema is in:

```text
schema.sql
```

The shared page layout is in:

```text
templates/layout.html
```

The homepage is in:

```text
templates/index.html
```

The main stylesheet is in:

```text
static/css/styles.css
```

Role-specific templates are organised under:

```text
templates/patient/
templates/nurse/
templates/doctor/
templates/pharmacist/
templates/admin/
```

## What I Learned

Through this project, I learned how to design and build a multi-role Flask web application. I learned how to use sessions for login, decorators for access control, SQL tables for related data, and Jinja templates for dynamic pages.

I also learned how to think through user workflows. The most important part of the project was not only creating pages, but making sure that the different users interact correctly. For example, a patient creates a request, a nurse accepts it, a doctor can review it, a pharmacist can support medication requests, and an admin can monitor and approve users.

This project helped me understand how backend logic, frontend templates, and database design work together in a full-stack application.

## Disclaimer

Call4Care is a CS50x final project prototype. It is designed for educational demonstration only. It should not be used for real clinical care, emergency response, diagnosis, prescribing, medication dispensing, or patient management.
