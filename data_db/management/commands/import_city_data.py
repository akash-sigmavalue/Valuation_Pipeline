from __future__ import annotations

import ast
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
from django.core.management.base import BaseCommand, CommandError

from data_db.models import (
    BusStation,
    City,
    Garden,
    Hospital,
    Malls,
    MetroStation,
    ProjectTotalFloors,
    ReraFordashboard,
    ReraId,
    ResidentialROI,
    School,
    ValuationProject,
)


class Command(BaseCommand):
    help = "Import all CSV/XLSX data for a single city from its folder."

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Setup logging to file
        self.log_file = Path("import_errors.log")
        self.logger = logging.getLogger("import_city_data")
        self.logger.setLevel(logging.INFO)
        
        # Create file handler if it doesn't exist
        if not self.logger.handlers:
            file_handler = logging.FileHandler(self.log_file, mode='a', encoding='utf-8')
            file_handler.setLevel(logging.INFO)
            formatter = logging.Formatter(
                '%(asctime)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)
        
        self.current_file = None  # Track which file is being processed

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--city-name",
            required=True,
            help="City name as stored in the database (e.g. 'Pune', 'Mumbai').",
        )
        parser.add_argument(
            "--folder",
            required=True,
            help="Path to the folder containing that city's CSV/XLSX files.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        city_name: str = options["city_name"]
        folder = Path(options["folder"]).resolve()

        if not folder.exists() or not folder.is_dir():
            raise CommandError(f"Folder does not exist or is not a directory: {folder}")

        try:
            city = City.objects.get(name__iexact=city_name)
        except City.DoesNotExist as exc:
            raise CommandError(
                f"City with name '{city_name}' not found in database. "
                f"Create it first or use the correct spelling."
            ) from exc

        self.stdout.write(self.style.MIGRATE_HEADING(f"Importing data for city: {city}"))
        self.stdout.write(self.style.NOTICE(f"Using folder: {folder}"))
        self.stdout.write(self.style.NOTICE(f"Error log file: {self.log_file.absolute()}"))
        
        # Log session start
        self.logger.info("=" * 80)
        self.logger.info(f"IMPORT SESSION STARTED - City: {city.name}, Folder: {folder}")
        self.logger.info("=" * 80)

        self._import_valuation_projects(city, folder)
        self._import_project_total_floors(city, folder)
        self._import_bus_stations(city, folder)
        self._import_gardens(city, folder)
        self._import_hospitals(city, folder)
        self._import_malls(city, folder)
        self._import_metro_stations(city, folder)
        self._import_rera(city, folder)
        self._import_residential_roi(city, folder)
        self._import_schools(city, folder)
        self._import_rera_id(city,folder)

        self.logger.info("=" * 80)
        self.logger.info(f"IMPORT SESSION COMPLETED - City: {city.name}")
        self.logger.info("=" * 80)
        self.stdout.write(self.style.SUCCESS("Finished importing data."))
        self.stdout.write(self.style.NOTICE(f"Check {self.log_file.absolute()} for detailed error logs."))

    # ---------- Helpers ----------

    @staticmethod
    def _read_csv(path: Path) -> pd.DataFrame:
        print("File Path ", path)
        df = pd.read_csv(path)
        # print(path)
        # Replace NaN with None so Django can handle nulls
        return df.where(pd.notnull(df), None)

    @staticmethod
    def _read_excel(path: Path) -> pd.DataFrame:
        df = pd.read_excel(path)
        return df.where(pd.notnull(df), None)

    @staticmethod
    def _safe_numeric(value: Any) -> Any:
        """
        Safely convert pandas NaN, numpy NaN, string 'nan', empty strings, etc. to None.
        This is critical for DecimalField, IntegerField, and FloatField in Django.
        """
        if value is None:
            return None
        
        # Check for pandas/numpy NaN
        if pd.isna(value):
            return None
        
        # Check for string representations of NaN
        if isinstance(value, str):
            value_lower = value.lower().strip()
            if value_lower in ('nan', 'none', 'null', '', 'n/a', 'na'):
                return None
        
        # Check for float NaN
        if isinstance(value, float) and (value != value):  # NaN check: NaN != NaN
            return None
        
        return value

    @staticmethod
    def _safe_decimal(value: Any) -> Any:
        """
        Convert value to None if it's NaN/empty, otherwise return as-is for DecimalField.
        Handles string values that look like JSON arrays (e.g., '"[5500000.0]"').
        """
        cleaned = Command._safe_numeric(value)
        if cleaned is None:
            return None
        
        # If it's already a number, return as-is (don't process further)
        if isinstance(cleaned, (int, float)):
            return cleaned
        
        # Handle string values that look like JSON arrays (e.g., '"[5500000.0]"')
        if isinstance(cleaned, str):
            cleaned_str = cleaned.strip()
            # Check if it looks like a JSON array string
            if cleaned_str.startswith('[') and cleaned_str.endswith(']'):
                try:
                    # Parse the JSON array and get the first element
                    parsed = json.loads(cleaned_str)
                    if isinstance(parsed, list) and len(parsed) > 0:
                        # If the parsed value is a number, return it
                        if isinstance(parsed[0], (int, float)):
                            return parsed[0]
                        # If it's still a string, continue processing
                        cleaned_str = str(parsed[0])
                    else:
                        return None
                except (json.JSONDecodeError, ValueError, TypeError):
                    # If parsing fails, try to extract number from string
                    pass
            
            # Try to convert string to number
            try:
                # Remove any quotes or brackets if still present
                cleaned_str = cleaned_str.strip('"\'[]')
                return float(cleaned_str)
            except (ValueError, TypeError):
                return None
        
        return None

    @staticmethod
    def _safe_int(value: Any) -> int | None:
        """Convert value to int or None for IntegerField."""
        cleaned = Command._safe_numeric(value)
        if cleaned is None:
            return None
        
        # If it's already a number, convert to int
        if isinstance(cleaned, (int, float)):
            try:
                return int(cleaned)
            except (ValueError, TypeError, OverflowError):
                return None
        
        # If it's a string, try to convert
        if isinstance(cleaned, str):
            try:
                # Handle JSON array strings
                cleaned_str = cleaned.strip()
                if cleaned_str.startswith('[') and cleaned_str.endswith(']'):
                    parsed = json.loads(cleaned_str)
                    if isinstance(parsed, list) and len(parsed) > 0:
                        if isinstance(parsed[0], (int, float)):
                            return int(parsed[0])
                        cleaned_str = str(parsed[0])
                
                # Remove quotes/brackets and convert
                cleaned_str = cleaned_str.strip('"\'[]')
                return int(float(cleaned_str))
            except (ValueError, TypeError, json.JSONDecodeError):
                return None
        
        return None

    @staticmethod
    def _safe_float(value: Any) -> float | None:
        """
        Convert value to float or None for FloatField.
        Handles string values that look like JSON arrays (e.g., '"[5500000.0]"').
        """
        cleaned = Command._safe_numeric(value)
        if cleaned is None:
            return None
        
        # If it's already a number, return as float (don't process further)
        if isinstance(cleaned, (int, float)):
            return float(cleaned)
        
        # Handle string values that look like JSON arrays (e.g., '"[5500000.0]"')
        if isinstance(cleaned, str):
            cleaned_str = cleaned.strip()
            # Check if it looks like a JSON array string
            if cleaned_str.startswith('[') and cleaned_str.endswith(']'):
                try:
                    # Parse the JSON array and get the first element
                    parsed = json.loads(cleaned_str)
                    if isinstance(parsed, list) and len(parsed) > 0:
                        # If the parsed value is a number, return it
                        if isinstance(parsed[0], (int, float)):
                            return float(parsed[0])
                        # If it's still a string, continue processing
                        cleaned_str = str(parsed[0])
                    else:
                        return None
                except (json.JSONDecodeError, ValueError, TypeError):
                    # If parsing fails, try to extract number from string
                    pass
            
            # Try to convert string to float
            try:
                # Remove any quotes or brackets if still present
                cleaned_str = cleaned_str.strip('"\'[]')
                return float(cleaned_str)
            except (ValueError, TypeError):
                return None
        
        return None

    @staticmethod
    def _safe_bool(value: Any) -> bool | None:
        """Convert value to bool or None for BooleanField."""
        cleaned = Command._safe_numeric(value)
        if cleaned is None:
            return None
        if isinstance(cleaned, bool):
            return cleaned
        if isinstance(cleaned, str):
            cleaned_lower = cleaned.lower().strip()
            if cleaned_lower in ('yes', 'true', '1', 'y'):
                return True
            if cleaned_lower in ('no', 'false', '0', 'n'):
                return False
        return None

    def _import_valuation_projects(self, city: City, folder: Path) -> None:
        path = folder / "final_dataset_with_proj_with_rate.csv"
        if not path.exists():
            return

        self.current_file = path.name
        self.stdout.write(self.style.NOTICE(f"Importing valuation projects from {path.name}"))
        self.logger.info(f"Processing file: {path.name} (ValuationProject)")
        df = self._read_csv(path)

        objs: list[ValuationProject] = []
        for _, row in df.iterrows():
            objs.append(
                ValuationProject(
                    city=city,
                    project=self._safe_numeric(row.get("project")),
                    location=self._safe_numeric(row.get("Location")),
                    total_floors=self._safe_int(row.get("total_floors")),
                    status=self._safe_numeric(row.get("Status")),
                    rate_0th_floor=self._safe_decimal(row.get("rate_0th_floor")),
                    bhk=self._safe_numeric(row.get("BHK")),
                    version=self._safe_numeric(row.get("Data Version")),
                    lat=self._safe_float(row.get("lat")),
                    lng=self._safe_float(row.get("lng")),
                    rate_with_super_area=self._safe_decimal(row.get("rate_with_super_area")),

                )
            )

        if objs:
            ValuationProject.objects.bulk_create(objs, batch_size=1000)
        self.stdout.write(self.style.SUCCESS(f"Inserted {len(objs)} valuation project rows."))

    def _import_project_total_floors(self, city: City, folder: Path) -> None:
        path = folder / "unique_projects_with_Total_Floors_v3.csv"
        if not path.exists():
            return

        self.current_file = path.name
        self.stdout.write(self.style.NOTICE(f"Importing project total floors from {path.name}"))
        self.logger.info(f"Processing file: {path.name} (ProjectTotalFloors)")
        df = self._read_csv(path)

        objs: list[ProjectTotalFloors] = []
        for _, row in df.iterrows():
            objs.append(
                ProjectTotalFloors(
                    city=city,
                    project=self._safe_numeric(row.get("project")),
                    location_cluster=self._safe_int(row.get("location_cluster")),
                    total_floors=self._safe_int(row.get("total_floors")),
                    lat=self._safe_float(row.get("lat")),
                    lng=self._safe_float(row.get("lng")),
                )
            )

        if objs:
            ProjectTotalFloors.objects.bulk_create(objs, batch_size=1000)
        self.stdout.write(self.style.SUCCESS(f"Inserted {len(objs)} project total floors rows."))

    def _import_bus_stations(self, city: City, folder: Path) -> None:
        path = folder / "bus_station.xlsx"
        if not path.exists():
            return

        self.current_file = path.name
        self.stdout.write(self.style.NOTICE(f"Importing bus stations from {path.name}"))
        self.logger.info(f"Processing file: {path.name} (BusStation)")
        df = self._read_excel(path)

        objs: list[BusStation] = []
        for _, row in df.iterrows():
            objs.append(
                BusStation(
                    city=city,
                    name=self._safe_numeric(row.get("name")),
                    place_id=self._safe_numeric(row.get("place_id")),
                    vicinity=self._safe_numeric(row.get("vicinity")),
                    lat=self._safe_float(row.get("lat")),
                    lng=self._safe_float(row.get("lng")),
                )
            )

        if objs:
            # place_id is unique, so ignore duplicates if re-run
            BusStation.objects.bulk_create(objs, batch_size=1000, ignore_conflicts=True)
        self.stdout.write(self.style.SUCCESS(f"Inserted {len(objs)} bus station rows."))

    def _import_gardens(self, city: City, folder: Path) -> None:
        path = folder / "gardens.xlsx"
        if not path.exists():
            return

        self.current_file = path.name
        self.stdout.write(self.style.NOTICE(f"Importing gardens from {path.name}"))
        self.logger.info(f"Processing file: {path.name} (Garden)")
        df = self._read_excel(path)

        objs: list[Garden] = []
        for _, row in df.iterrows():
            objs.append(
                Garden(
                    city=city,
                    name=self._safe_numeric(row.get("name")),
                    place_id=self._safe_numeric(row.get("place_id")),
                    types=self._safe_numeric(row.get("types")),
                    rating=self._safe_decimal(row.get("rating")),
                    user_ratings_total=self._safe_int(row.get("user_ratings_total")),
                    vicinity=self._safe_numeric(row.get("vicinity")),
                    lat=self._safe_float(row.get("lat")),
                    lng=self._safe_float(row.get("lng")),
                )
            )

        if objs:
            Garden.objects.bulk_create(objs, batch_size=1000, ignore_conflicts=True)
        self.stdout.write(self.style.SUCCESS(f"Inserted {len(objs)} garden rows."))

    def _import_hospitals(self, city: City, folder: Path) -> None:
        path = folder / "hospitals.xlsx"
        if not path.exists():
            return

        self.current_file = path.name
        self.stdout.write(self.style.NOTICE(f"Importing hospitals from {path.name}"))
        self.logger.info(f"Processing file: {path.name} (Hospital)")
        df = self._read_excel(path)

        objs: list[Hospital] = []
        for _, row in df.iterrows():
            objs.append(
                Hospital(
                    city=city,
                    name=self._safe_numeric(row.get("name")),
                    place_id=self._safe_numeric(row.get("place_id")),
                    vicinity=self._safe_numeric(row.get("vicinity")),
                    lat=self._safe_float(row.get("lat")),
                    lng=self._safe_float(row.get("lng")),
                )
            )

        if objs:
            Hospital.objects.bulk_create(objs, batch_size=1000, ignore_conflicts=True)
        self.stdout.write(self.style.SUCCESS(f"Inserted {len(objs)} hospital rows."))

    def _import_malls(self, city: City, folder: Path) -> None:
        path = folder / "malls.xlsx"
        if not path.exists():
            return

        self.current_file = path.name
        self.stdout.write(self.style.NOTICE(f"Importing malls from {path.name}"))
        self.logger.info(f"Processing file: {path.name} (Malls)")
        df = self._read_excel(path)

        objs: list[Malls] = []
        for _, row in df.iterrows():
            objs.append(
                Malls(
                    city=city,
                    name=self._safe_numeric(row.get("name")),
                    place_id=self._safe_numeric(row.get("place_id")),
                    types=self._safe_numeric(row.get("types")),
                    rating=self._safe_decimal(row.get("rating")),
                    user_ratings_total=self._safe_int(row.get("user_ratings_total")),
                    vicinity=self._safe_numeric(row.get("vicinity")),
                    lat=self._safe_float(row.get("lat")),
                    lng=self._safe_float(row.get("lng")),
                )
            )

        if objs:
            Malls.objects.bulk_create(objs, batch_size=1000, ignore_conflicts=True)
        self.stdout.write(self.style.SUCCESS(f"Inserted {len(objs)} mall rows."))

    def _import_metro_stations(self, city: City, folder: Path) -> None:
        path = folder / "metro_station.xlsx"
        if not path.exists():
            return

        self.current_file = path.name
        self.stdout.write(self.style.NOTICE(f"Importing metro stations from {path.name}"))
        self.logger.info(f"Processing file: {path.name} (MetroStation)")
        df = self._read_excel(path)

        objs: list[MetroStation] = []
        for _, row in df.iterrows():
            objs.append(
                MetroStation(
                    city=city,
                    name=self._safe_numeric(row.get("name")),
                    place_id=self._safe_numeric(row.get("place_id")),
                    reference=self._safe_numeric(row.get("reference")),
                    rating=self._safe_decimal(row.get("rating")),
                    user_ratings_total=self._safe_int(row.get("user_ratings_total")),
                    vicinity=self._safe_numeric(row.get("vicinity")),
                    lat=self._safe_float(row.get("lat")),
                    lng=self._safe_float(row.get("lng")),
                )
            )

        if objs:
            MetroStation.objects.bulk_create(objs, batch_size=1000, ignore_conflicts=True)
        self.stdout.write(self.style.SUCCESS(f"Inserted {len(objs)} metro station rows."))

    def _import_rera(self, city: City, folder: Path) -> None:
        path = folder / "rera_for_dashboard_and_apf_report.csv"
        if not path.exists():
            return

        self.current_file = path.name
        self.stdout.write(self.style.NOTICE(f"Importing RERA data from {path.name}"))
        self.logger.info(f"Processing file: {path.name} (ReraFordashboard)")
        df = self._read_csv(path)
        self.stdout.write(self.style.NOTICE(f"  Found {len(df)} rows in CSV"))

        # proposed_date_of_completion will be stored as string (DD-MM-YYYY format)

        objs: list[ReraFordashboard] = []
        errors: list[dict[str, Any]] = []
        skipped: int = 0
        
        for idx, (_, row) in enumerate(df.iterrows(), start=1):
            try:
                # Extract and clean all values with detailed logging
                rera_id = row.get("rera_id")
                project_name = self._safe_numeric(row.get("Project Name"))
                
                # Skip rows where project_name is None (required field)
                if not project_name or pd.isna(project_name):
                    skipped += 1
                    if skipped <= 10:  # Log first 10 skipped rows
                        self.stdout.write(
                            self.style.WARNING(
                                f"  Skipping row {idx}: project_name is missing (rera_id: {rera_id})"
                            )
                        )
                    continue
                
                # Log progress every 1000 rows
                if idx % 1000 == 0:
                    self.stdout.write(self.style.NOTICE(f"  Processing row {idx}/{len(df)}... (skipped: {skipped})"))
                
                obj = ReraFordashboard(
                    city=city,
                    rera_id=rera_id if pd.notna(rera_id) else None,
                    project_name=project_name,  # Already validated above
                    project_status=self._safe_numeric(row.get("Project Status")),
                    latitude=self._safe_float(row.get("latitude")),
                    longitude=self._safe_float(row.get("longitude")),
                    organization_or_individual=self._safe_numeric(row.get("Organization/Individual")),
                    proposed_date_of_completion=self._safe_numeric(row.get("Propsed date of completion")),
                    project_type=self._safe_numeric(row.get("Project type")),
                    litigations_related=self._safe_bool(row.get("Litigations related to the project ?")),
                    plot_no=self._safe_numeric(row.get("Plot no")),
                    building_name=self._safe_numeric(row.get("Building name")),
                    number_of_slab_of_super_structure=self._safe_int(row.get("Number of Slab of Super Structure")),
                    total_floors=self._safe_int(row.get("Total Floors")),
                    boundaries_east=self._safe_numeric(row.get("boundaries east")),
                    boundaries_west=self._safe_numeric(row.get("boundaries west")),
                    boundaries_north=self._safe_numeric(row.get("boundaries north")),
                    boundaries_south=self._safe_numeric(row.get("boundaries south")),
                    state=self._safe_numeric(row.get("state")),
                    division=self._safe_numeric(row.get("division")),
                    district=self._safe_numeric(row.get("district")),
                    taluka=self._safe_numeric(row.get("taluka")),
                    village=self._safe_numeric(row.get("village")),
                    street=self._safe_numeric(row.get("street")),
                    locality=self._safe_numeric(row.get("locality")),
                    pin_code=self._safe_numeric(row.get("pin code")),
                    total_building_count=self._safe_int(row.get("Total Building Count")),
                    sanctioned_buildings_count=self._safe_int(row.get("Sanctioned Buildings Count")),
                    proposed_but_not_sanctioned_buildings_count=self._safe_int(row.get("Proposed But Not Sanctioned Buildings Count")),
                    aggregate_recreational_open_space_area_sqmt=self._safe_decimal(row.get("Aggregate area(In sqmts) of recreational open space")),
                    builtup_area_proposed_fsi_sqmt_proposed_not_sanctioned=self._safe_decimal(row.get("Built-up-Area as per Proposed FSI (In sqmts) ( Proposed but not sanctioned)")),
                    builtup_area_approved_fsi_sqmt=self._safe_decimal(row.get("Built-up-Area as per Approved FSI (In sqmts)")),
                    total_fsi=self._safe_decimal(row.get("TotalFSI")),
                    bank_name=self._safe_numeric(row.get("Bank_name")),
                    ifsc_code=self._safe_numeric(row.get("IFSC_code")),
                    website_of_organization=self._safe_numeric(row.get("website of Organization")),
                    contact=self._safe_numeric(row.get("Contact")),
                    past_experience=self._safe_bool(row.get("Past Experience")),
                    efficiency_rating=self._safe_decimal(row.get("Efficiency_rating")),
                    apartment_rating=self._safe_decimal(row.get("Apartment_rating")),
                    landarea_rating=self._safe_decimal(row.get("Landarea_rating")),
                    project_rating=self._safe_decimal(row.get("Project_rating")),
                    experience_rating=self._safe_decimal(row.get("experience_rating")),
                    past_experience_details=self._safe_numeric(row.get("Past Experience Details")),
                )
                objs.append(obj)
            except Exception as e:
                error_info = {
                    'row_index': idx,
                    'rera_id': str(rera_id) if 'rera_id' in locals() else 'N/A',
                    'project_name': str(project_name) if 'project_name' in locals() else 'N/A',
                    'error_type': type(e).__name__,
                    'error_message': str(e),
                    'field_values': {k: str(v) for k, v in row.to_dict().items() if pd.notna(v)}
                }
                errors.append(error_info)
                self.stdout.write(
                    self.style.ERROR(
                        f"\nERROR at row {idx} (rera_id: {error_info['rera_id']}, project: {error_info['project_name']}):\n"
                        f"  Error Type: {error_info['error_type']}\n"
                        f"  Error Message: {error_info['error_message']}\n"
                        f"  Problematic field values: {error_info['field_values']}\n"
                    )
                )

        if skipped > 0:
            self.stdout.write(
                self.style.WARNING(
                    f"\n⚠ Skipped {skipped} rows due to missing project_name (required field)."
                )
            )
        
        if errors:
            self.stdout.write(
                self.style.WARNING(
                    f"\n⚠ Found {len(errors)} errors during row processing. "
                    f"Attempting to insert {len(objs)} valid rows..."
                )
            )

        if objs:
            try:
                # Insert in batches - duplicates are allowed, so no need for ignore_conflicts or update_or_create
                batch_size = 1000
                total_inserted = 0
                for i in range(0, len(objs), batch_size):
                    batch = objs[i:i + batch_size]
                    try:
                        ReraFordashboard.objects.bulk_create(batch, batch_size=batch_size)
                        total_inserted += len(batch)
                        self.stdout.write(
                            self.style.SUCCESS(f"  Inserted batch {i//batch_size + 1}: {len(batch)} rows")
                        )
                    except Exception as e:
                        self.stdout.write(
                            self.style.ERROR(
                                f"\nERROR inserting batch {i//batch_size + 1} (rows {i+1} to {min(i+batch_size, len(objs))}):\n"
                                f"  Error Type: {type(e).__name__}\n"
                                f"  Error Message: {str(e)}\n"
                            )
                        )
                        self.logger.error(
                            f"FILE: {self.current_file} | BATCH: {i//batch_size + 1} | "
                            f"ERROR: {type(e).__name__} | MESSAGE: {str(e)}"
                        )
                        # Try inserting one by one to find the problematic row
                        for j, obj in enumerate(batch, start=i+1):
                            try:
                                obj.save()  # Simple save - duplicates are allowed
                                total_inserted += 1
                            except Exception as single_error:
                                self.stdout.write(
                                    self.style.ERROR(
                                        f"  Row {j} failed: {type(single_error).__name__}: {str(single_error)}\n"
                                        f"    rera_id: {obj.rera_id}, project_name: {obj.project_name}"
                                    )
                                )
                                self.logger.error(
                                    f"FILE: {self.current_file} | ROW: {j} | RERA_ID: {obj.rera_id} | "
                                    f"PROJECT: {obj.project_name} | ERROR: {type(single_error).__name__} | "
                                    f"MESSAGE: {str(single_error)}"
                                )
                self.stdout.write(self.style.SUCCESS(f"Successfully inserted {total_inserted} RERA rows."))
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(
                        f"\nCRITICAL ERROR during bulk insert:\n"
                        f"  Error Type: {type(e).__name__}\n"
                        f"  Error Message: {str(e)}\n"
                        f"  Traceback will follow..."
                    )
                )
                raise
        else:
            self.stdout.write(self.style.WARNING("No valid rows to insert."))

    def _import_residential_roi(self, city: City, folder: Path) -> None:
        # Only Pune folder has this currently
        path = folder / "o3a_pune_residential_add_roi.csv"
        if not path.exists():
            return

        self.current_file = path.name
        self.stdout.write(self.style.NOTICE(f"Importing residential ROI from {path.name}"))
        self.logger.info(f"Processing file: {path.name} (ResidentialROI)")
        df = self._read_csv(path)
        self.stdout.write(self.style.NOTICE(f"  Found {len(df)} rows in CSV"))

        objs: list[ResidentialROI] = []
        errors: list[dict[str, Any]] = []
        
        for idx, (_, row) in enumerate(df.iterrows(), start=1):
            try:
                # Log progress every 1000 rows
                if idx % 1000 == 0:
                    self.stdout.write(self.style.NOTICE(f"  Processing row {idx}/{len(df)}..."))
                
                project = self._safe_numeric(row.get("project"))
                
                # Try to create object and catch field-specific errors
                try:
                    obj = ResidentialROI(
                        city=city,
                        project=project,
                        location=self._safe_numeric(row.get("location")),
                        bhk=self._safe_numeric(row.get("bhk")),
                        super_area=self._safe_float(row.get("super_area")),
                        price=self._safe_decimal(row.get("price")),
                        rate=self._safe_decimal(row.get("rate")),
                        rate_weighted_average=self._safe_decimal(row.get("rate_weighted_average")),
                        count_of_entries=self._safe_int(row.get("count_of_entries")),
                        total_buy_entries=self._safe_int(row.get("total_buy_entries")),
                        rent_entries=self._safe_int(row.get("rent_entries")),
                        roi=self._safe_decimal(row.get("roi")),
                        lat=self._safe_float(row.get("lat")),
                        lng=self._safe_float(row.get("lng")),
                        location_cluster=self._safe_int(row.get("location_cluster")),
                        total_floors=self._safe_int(row.get("total_floors")),
                        status=self._safe_numeric(row.get("status")),
                    )
                    objs.append(obj)
                except AttributeError as attr_err:
                    # This is the 'float' object has no attribute 'strip' error
                    # Find which field caused it by checking each field
                    field_values = {}
                    problematic_field = None
                    for field_name in ['super_area', 'price', 'rate', 'rate_weighted_average', 'roi', 'lat', 'lng']:
                        raw_value = row.get(field_name)
                        field_values[field_name] = f"{type(raw_value).__name__}: {raw_value}"
                        if isinstance(raw_value, float) and 'strip' in str(attr_err):
                            problematic_field = field_name
                    
                    error_info = {
                        'file': self.current_file,
                        'row_index': idx,
                        'project': str(project) if project else 'N/A',
                        'error_type': type(attr_err).__name__,
                        'error_message': str(attr_err),
                        'problematic_field': problematic_field,
                        'field_values': field_values,
                        'all_row_data': {k: f"{type(v).__name__}: {v}" for k, v in row.to_dict().items()}
                    }
                    errors.append(error_info)
                    
                    # Log to file with full details
                    self.logger.error(
                        f"FILE: {self.current_file} | ROW: {idx} | PROJECT: {project} | "
                        f"ERROR: {type(attr_err).__name__} | MESSAGE: {str(attr_err)} | "
                        f"PROBLEMATIC_FIELD: {problematic_field} | "
                        f"FIELD_VALUES: {field_values}"
                    )
                    
                    self.stdout.write(
                        self.style.ERROR(
                            f"\nERROR at row {idx} (project: {error_info['project']}):\n"
                            f"  File: {self.current_file}\n"
                            f"  Error Type: {error_info['error_type']}\n"
                            f"  Error Message: {error_info['error_message']}\n"
                            f"  Problematic Field: {error_info['problematic_field']}\n"
                            f"  Field Values: {error_info['field_values']}\n"
                        )
                    )
            except Exception as e:
                error_info = {
                    'file': self.current_file,
                    'row_index': idx,
                    'project': str(project) if 'project' in locals() else 'N/A',
                    'error_type': type(e).__name__,
                    'error_message': str(e),
                }
                errors.append(error_info)
                
                # Log to file
                self.logger.error(
                    f"FILE: {self.current_file} | ROW: {idx} | PROJECT: {project if 'project' in locals() else 'N/A'} | "
                    f"ERROR: {type(e).__name__} | MESSAGE: {str(e)}"
                )
                
                self.stdout.write(
                    self.style.ERROR(
                        f"\nERROR at row {idx} (project: {error_info['project']}):\n"
                        f"  File: {self.current_file}\n"
                        f"  Error Type: {error_info['error_type']}\n"
                        f"  Error Message: {error_info['error_message']}\n"
                    )
                )

        if errors:
            self.stdout.write(
                self.style.WARNING(
                    f"\n⚠ Found {len(errors)} errors during row processing. "
                    f"Attempting to insert {len(objs)} valid rows..."
                )
            )

        if objs:
            try:
                # Insert in batches with error handling
                batch_size = 1000
                total_inserted = 0
                for i in range(0, len(objs), batch_size):
                    batch = objs[i:i + batch_size]
                    try:
                        ResidentialROI.objects.bulk_create(batch, batch_size=batch_size, ignore_conflicts=True)
                        total_inserted += len(batch)
                        self.stdout.write(
                            self.style.SUCCESS(f"  Inserted batch {i//batch_size + 1}: {len(batch)} rows")
                        )
                    except Exception as e:
                        self.stdout.write(
                            self.style.ERROR(
                                f"\nERROR inserting batch {i//batch_size + 1} (rows {i+1} to {min(i+batch_size, len(objs))}):\n"
                                f"  Error Type: {type(e).__name__}\n"
                                f"  Error Message: {str(e)}\n"
                            )
                        )
                        # Try inserting one by one to find the problematic row
                        for j, obj in enumerate(batch, start=i+1):
                            try:
                                obj.save()
                                total_inserted += 1
                            except Exception as single_error:
                                self.stdout.write(
                                    self.style.ERROR(
                                        f"  Row {j} failed: {type(single_error).__name__}: {str(single_error)}\n"
                                        f"    project: {obj.project}, bhk: {obj.bhk}"
                                    )
                                )
                self.stdout.write(self.style.SUCCESS(f"Successfully inserted {total_inserted} residential ROI rows."))
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(
                        f"\nCRITICAL ERROR during bulk insert:\n"
                        f"  Error Type: {type(e).__name__}\n"
                        f"  Error Message: {str(e)}\n"
                    )
                )
                raise
        else:
            self.stdout.write(self.style.WARNING("No valid rows to insert."))

    def _import_schools(self, city: City, folder: Path) -> None:
        path = folder / "schools.xlsx"
        if not path.exists():
            return

        self.current_file = path.name
        self.stdout.write(self.style.NOTICE(f"Importing schools from {path.name}"))
        self.logger.info(f"Processing file: {path.name} (School)")
        df = self._read_excel(path)

        objs: list[School] = []
        for _, row in df.iterrows():
            objs.append(
                School(
                    city=city,
                    name=self._safe_numeric(row.get("name")),
                    place_id=self._safe_numeric(row.get("place_id")),
                    vicinity=self._safe_numeric(row.get("vicinity")),
                    lat=self._safe_float(row.get("lat")),
                    lng=self._safe_float(row.get("lng")),
                )
            )

        if objs:
            School.objects.bulk_create(objs, batch_size=1000, ignore_conflicts=True)
        self.stdout.write(self.style.SUCCESS(f"Inserted {len(objs)} school rows."))

    def _import_rera_id(self, city: City, folder: Path) -> None:
        path = folder / "ReraId.xlsx"
        if not path.exists():
            return

        self.current_file = path.name
        self.stdout.write(self.style.NOTICE(f"Importing RERA ID data from {path.name}"))
        self.logger.info(f"Processing file: {path.name} (ReraId)")
        df = self._read_excel(path)
        self.stdout.write(self.style.NOTICE(f"  Found {len(df)} rows in Excel"))

        objs: list[ReraId] = []
        errors: list[dict[str, Any]] = []
        
        for idx, (_, row) in enumerate(df.iterrows(), start=1):
            try:
                # Log progress every 1000 rows
                if idx % 1000 == 0:
                    self.stdout.write(self.style.NOTICE(f"  Processing row {idx}/{len(df)}..."))
                
                # Parse RERA_ID field - it's a dictionary string like {"Project Name": "P52100014771"}
                # Try different column name variations
                rera_id_raw = (
                    row.get("RERA_ID") or 
                    row.get("RERA ID") or 
                    row.get("rera_id")
                )
                rera_id_dict = None
                
                if rera_id_raw and pd.notna(rera_id_raw):
                    if isinstance(rera_id_raw, str):
                        try:
                            rera_id_str = str(rera_id_raw).strip()
                            
                            # Skip if empty
                            if not rera_id_str or rera_id_str.lower() in ('nan', 'none', 'null', ''):
                                rera_id_dict = None
                            else:
                                # Try to parse as JSON/dictionary string
                                # Method 1: Try direct JSON parsing
                                try:
                                    rera_id_dict = json.loads(rera_id_str)
                                except json.JSONDecodeError:
                                    # Method 2: Try replacing single quotes with double quotes
                                    try:
                                        # Replace single quotes with double quotes, but preserve escaped quotes
                                        fixed_str = rera_id_str.replace("'", '"')
                                        rera_id_dict = json.loads(fixed_str)
                                    except:
                                        # Method 3: Use ast.literal_eval (safer than eval)
                                        try:
                                            rera_id_dict = ast.literal_eval(rera_id_str)
                                        except:
                                            # Method 4: Try eval as last resort (only for trusted data)
                                            try:
                                                rera_id_dict = eval(rera_id_str)
                                            except:
                                                # If all parsing fails, store as raw string in dict
                                                rera_id_dict = {"raw": rera_id_str}
                                                self.logger.warning(
                                                    f"FILE: {self.current_file} | ROW: {idx} | "
                                                    f"Could not parse RERA_ID, storing as raw: {rera_id_str[:100]}"
                                                )
                                
                                # Ensure it's a dictionary
                                if not isinstance(rera_id_dict, dict):
                                    rera_id_dict = {"value": rera_id_dict}
                        except Exception as parse_error:
                            # If parsing fails completely, store the raw string in a dict
                            rera_id_dict = {"raw": str(rera_id_raw)}
                            self.logger.warning(
                                f"FILE: {self.current_file} | ROW: {idx} | "
                                f"Could not parse RERA_ID: {str(rera_id_raw)[:100]} | Error: {str(parse_error)}"
                            )
                
                obj = ReraId(
                    city=city,
                    index=self._safe_int(row.get("Index")),
                    rera_id=rera_id_dict,
                    modified_project_name=self._safe_numeric(row.get("Modified_Project_Name")),
                    project_lat=self._safe_float(row.get("Project_lat")),
                    project_lng=self._safe_float(row.get("Project_lng")),
                )
                objs.append(obj)
            except Exception as e:
                error_info = {
                    'file': self.current_file,
                    'row_index': idx,
                    'error_type': type(e).__name__,
                    'error_message': str(e),
                }
                errors.append(error_info)
                self.stdout.write(
                    self.style.ERROR(
                        f"\nERROR at row {idx}:\n"
                        f"  File: {self.current_file}\n"
                        f"  Error Type: {error_info['error_type']}\n"
                        f"  Error Message: {error_info['error_message']}\n"
                    )
                )
                self.logger.error(
                    f"FILE: {self.current_file} | ROW: {idx} | "
                    f"ERROR: {type(e).__name__} | MESSAGE: {str(e)}"
                )

        if errors:
            self.stdout.write(
                self.style.WARNING(
                    f"\n⚠ Found {len(errors)} errors during row processing. "
                    f"Attempting to insert {len(objs)} valid rows..."
                )
            )

        if objs:
            try:
                ReraId.objects.bulk_create(objs, batch_size=1000, ignore_conflicts=True)
                self.stdout.write(self.style.SUCCESS(f"Successfully inserted {len(objs)} RERA ID rows."))
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(
                        f"\nCRITICAL ERROR during bulk insert:\n"
                        f"  Error Type: {type(e).__name__}\n"
                        f"  Error Message: {str(e)}\n"
                    )
                )
                self.logger.error(
                    f"FILE: {self.current_file} | CRITICAL ERROR: {type(e).__name__} | MESSAGE: {str(e)}"
                )
                raise
        else:
            self.stdout.write(self.style.WARNING("No valid rows to insert."))


