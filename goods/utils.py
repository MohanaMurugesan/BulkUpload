from openpyxl import Workbook
from django.conf import settings
from pathlib import Path
from datetime import datetime


def create_invalid_excel(invalid_rows):

    report_dir = Path(settings.MEDIA_ROOT) / "import_reports"
    report_dir.mkdir(parents=True, exist_ok=True)

    filename = f"invalid_products_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    file_path = report_dir / filename

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Invalid Products"

    headers = [
        "Row Number",
        "Name",
        "Category",
        "Shop Name",
        "Description",
        "Price",
        "Reason"
    ]

    sheet.append(headers)

    for row in invalid_rows:

        sheet.append([
            row["row_number"],
            row["name"],
            row["category"],
            row["shop_name"],
            row["description"],
            row["price"],
            ", ".join(row["errors"])
        ])

    workbook.save(file_path)

    return str(file_path)