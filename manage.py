#!/usr/bin/env python
import os
import sys


def main() -> None:
    """Run administrative tasks."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "sigma_project.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()


# check on settings.py file, database is localhost or not

# if you change anything on model.py .........

# python manage.py makemigrations 
# python managae.py migrate

# commands to upload the data ...........

# python manage.py import_city_data --city-name "Bangalore" --folder "Bangalore"
# python manage.py import_city_data --city-name "Pune" --folder "Pune"
# python manage.py import_city_data --city-name "Mumbai" --folder "Mumbai"

