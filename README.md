# Bulk Upload

Bulk Upload is a Django project for uploading product data using Excel files.

## Features

* User registration and login
* Upload Excel files
* Validate product data
* Import valid rows automatically
* Edit invalid rows
* Manage products
* Send invalid-row reports through email
* Track product history

## Technologies Used

* Python
* Django
* PostgreSQL
* pandas
* openpyxl
* Celery
* Redis
* Bootstrap
* jQuery
* DataTables

## Required Excel Columns

```text
name
category
shop_name
description
price
```

## Installation

Clone the repository:

```bash
git clone https://github.com/MohanaMurugesan0105/bulkupload.git
```

Open the project folder:

```bash
cd bulkupload
```

Create and activate a virtual environment:

```bash
python3 -m venv env
source env/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run migrations:

```bash
python manage.py migrate
```

Start the server:

```bash
python manage.py runserver
```

## Celery and Redis

Start Redis:

```bash
sudo systemctl start redis-server
```

Start the Celery worker:

```bash
celery -A project_name worker --loglevel=info
```

Replace `project_name` with the Django project folder that contains `settings.py`.

## Author

Mohana Murugesan
