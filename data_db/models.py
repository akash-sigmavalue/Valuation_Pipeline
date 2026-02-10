from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _


class City(models.Model):
    name = models.CharField(
        _("City Name"),
        db_index=True,
        unique=True,
        blank=False,
        default="Pune",
        max_length=100,
    )

    class Meta:
        verbose_name = _("city")
        verbose_name_plural = _("cities")
        indexes = [
            models.Index(fields=["name"], name="city_name_idx"),
        ]
        db_table = "data_db_city"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("city_detail", kwargs={"pk": self.pk})


class ValuationProject(models.Model):
    city = models.ForeignKey(
        City,
        on_delete=models.CASCADE,
        related_name="valuation_projects",
    )
    project = models.CharField(
        max_length=255,
        db_column="project",
        db_index=True,
    )
    location = models.CharField(
        max_length=255,
        db_column="Location",
        blank=True,
        null=True,
    )
    total_floors = models.IntegerField(
        db_column="total_floors",
        blank=True,
        null=True,
    )
    status = models.CharField(
        max_length=64,
        db_column="Status",
        blank=True,
        null=True,
    )
    rate_0th_floor = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        db_column="rate_0th_floor",
        blank=True,
        null=True,
    )
    bhk = models.CharField(
        max_length=64,
        db_column="BHK",
        blank=True,
        null=True,
    )
    version = models.CharField(
        max_length=50,
        db_column="Data Version",
        blank=True,
        null=True,
    )
    lat = models.FloatField(db_column="lat")
    lng = models.FloatField(db_column="lng")
    rate_with_super_area = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        db_column="rate_with_super_area",
        blank=True,
        null=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["city", "project"]),
            models.Index(fields=["city", "lat", "lng"]),
        ]
        db_table = "data_db_valuationproject"

    def __str__(self):
        return f"{self.city} - {self.project}"


class ProjectTotalFloors(models.Model):
    city = models.ForeignKey(
        City,
        on_delete=models.CASCADE,
        related_name="project_total_floors",
    )
    project = models.CharField(
        max_length=255,
        db_column="project",
        db_index=True,
    )
    location_cluster = models.IntegerField(
        db_column="location_cluster",
        blank=True,
        null=True,
    )
    total_floors = models.IntegerField(
        db_column="total_floors",
        blank=True,
        null=True,
    )
    lat = models.FloatField(db_column="lat")
    lng = models.FloatField(db_column="lng")

    class Meta:
        indexes = [
            models.Index(fields=["city", "project"]),
            models.Index(fields=["city", "lat", "lng"]),
        ]
        db_table = "data_db_projecttotalfloors"

    def __str__(self):
        return f"{self.city} - {self.project} ({self.total_floors} floors)"


class BusStation(models.Model):
    city = models.ForeignKey(
        City,
        verbose_name=_("City"),
        null=True,
        on_delete=models.SET_NULL,
        related_name="bus_stations",
    )
    name = models.CharField(
        _("Place Name"),
        max_length=255,
        db_index=True,
    )
    place_id = models.CharField(
        _("Google Place ID"),
        max_length=255,
        unique=True,
        db_index=True,
        help_text="Unique identifier from Google Places API",
    )
    vicinity = models.CharField(
        _("Vicinity"),
        max_length=500,
        blank=True,
        null=True,
        help_text="Address or vicinity description",
    )
    lat = models.FloatField(
        _("Latitude"),
        db_index=True,
    )
    lng = models.FloatField(
        _("Longitude"),
        db_index=True,
    )

    class Meta:
        verbose_name = _("bus station")
        verbose_name_plural = _("bus stations")
        indexes = [
            models.Index(fields=["city", "name"], name="bus_city_name_idx"),
            models.Index(fields=["city", "lat", "lng"], name="bus_city_geo_idx"),
            models.Index(fields=["place_id"], name="bus_place_id_idx"),
        ]
        db_table = "data_db_busstation"

    def __str__(self):
        return f"{self.name} ({self.city.name if self.city else 'No City'})"

    def get_absolute_url(self):
        return reverse("busstation_detail", kwargs={"pk": self.pk})


class Garden(models.Model):
    city = models.ForeignKey(
        City,
        on_delete=models.CASCADE,
        related_name="gardens",
        db_index=True,
    )
    name = models.CharField(
        max_length=255,
        db_column="name",
        db_index=True,
    )
    place_id = models.CharField(
        max_length=255,
        db_column="place_id",
        unique=True,
        db_index=True,
    )
    types = models.CharField(
        max_length=255,
        db_column="types",
        blank=True,
        null=True,
    )
    rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        db_column="rating",
        blank=True,
        null=True,
    )
    user_ratings_total = models.IntegerField(
        db_column="user_ratings_total",
        blank=True,
        null=True,
    )
    vicinity = models.TextField(
        db_column="vicinity",
        blank=True,
        null=True,
    )
    lat = models.FloatField(db_column="lat")
    lng = models.FloatField(db_column="lng")
    photos = models.JSONField(
        db_column="photos",
        blank=True,
        null=True,
        default=list,
    )

    class Meta:
        indexes = [
            models.Index(fields=["city", "name"]),
            models.Index(fields=["city", "lat", "lng"]),
            models.Index(fields=["place_id"]),
        ]
        db_table = "data_db_garden"

    def __str__(self):
        return f"{self.city} - {self.name} ({self.place_id})"


class Hospital(models.Model):
    city = models.ForeignKey(
        City,
        verbose_name=_("City"),
        null=True,
        on_delete=models.SET_NULL,
        related_name="hospitals",
    )
    name = models.CharField(
        _("Place Name"),
        max_length=255,
        db_index=True,
    )
    place_id = models.CharField(
        _("Google Place ID"),
        max_length=255,
        unique=True,
        db_index=True,
        help_text="Unique identifier from Google Places API",
    )
    vicinity = models.CharField(
        _("Vicinity"),
        max_length=500,
        blank=True,
        null=True,
        help_text="Address or vicinity description",
    )
    lat = models.FloatField(
        _("Latitude"),
        db_index=True,
    )
    lng = models.FloatField(
        _("Longitude"),
        db_index=True,
    )

    class Meta:
        verbose_name = _("hospital")
        verbose_name_plural = _("hospitals")
        indexes = [
            models.Index(fields=["city", "name"], name="hospital_city_name_idx"),
            models.Index(fields=["city", "lat", "lng"], name="hospital_city_geo_idx"),
            models.Index(fields=["place_id"], name="hospital_place_id_idx"),
        ]
        db_table = "data_db_hospital"

    def __str__(self):
        return f"{self.name} ({self.city.name if self.city else 'No City'})"

    def get_absolute_url(self):
        return reverse("hospital_detail", kwargs={"pk": self.pk})


class Malls(models.Model):
    city = models.ForeignKey(
        City,
        on_delete=models.CASCADE,
        related_name="malls",
        db_index=True,
    )
    name = models.CharField(
        max_length=255,
        db_column="name",
        db_index=True,
    )
    place_id = models.CharField(
        max_length=255,
        db_column="place_id",
        unique=True,
        db_index=True,
    )
    types = models.CharField(
        max_length=255,
        db_column="types",
        blank=True,
        null=True,
    )
    rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        db_column="rating",
        blank=True,
        null=True,
    )
    user_ratings_total = models.IntegerField(
        db_column="user_ratings_total",
        blank=True,
        null=True,
    )
    vicinity = models.TextField(
        db_column="vicinity",
        blank=True,
        null=True,
    )
    lat = models.FloatField(db_column="lat")
    lng = models.FloatField(db_column="lng")
    photos = models.JSONField(
        db_column="photos",
        blank=True,
        null=True,
        default=list,
    )

    class Meta:
        indexes = [
            models.Index(fields=["city", "name"]),
            models.Index(fields=["city", "lat", "lng"]),
            models.Index(fields=["place_id"]),
        ]
        db_table = "data_db_malls"

    def __str__(self):
        return f"{self.city} - {self.name} ({self.place_id})"


class MetroStation(models.Model):
    city = models.ForeignKey(
        City,
        on_delete=models.CASCADE,
        related_name="metro_stations",
        db_index=True,
    )
    name = models.CharField(
        max_length=255,
        db_column="name",
        db_index=True,
    )
    place_id = models.CharField(
        max_length=255,
        db_column="place_id",
        unique=True,
        db_index=True,
    )
    reference = models.CharField(
        max_length=255,
        db_column="reference",
        unique=True,
        db_index=True,
    )
    rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        db_column="rating",
        blank=True,
        null=True,
    )
    user_ratings_total = models.IntegerField(
        db_column="user_ratings_total",
        blank=True,
        null=True,
    )
    vicinity = models.TextField(
        db_column="vicinity",
        blank=True,
        null=True,
    )
    lat = models.FloatField(db_column="lat")
    lng = models.FloatField(db_column="lng")

    class Meta:
        indexes = [
            models.Index(fields=["city", "name"]),
            models.Index(fields=["city", "lat", "lng"]),
            models.Index(fields=["place_id"]),
        ]
        db_table = "data_db_metrostations"

    def __str__(self):
        return f"{self.city} - {self.name} ({self.place_id})"


class ResidentialROI(models.Model):
    city = models.ForeignKey(
        City,
        on_delete=models.CASCADE,
        related_name="residential_rois",
        db_index=True,
    )
    project = models.CharField(
        max_length=255,
        db_column="project",
        db_index=True,
    )
    location = models.CharField(
        max_length=255,
        db_column="location",
        blank=True,
        null=True,
        db_index=True,
    )
    bhk = models.CharField(
        max_length=20,
        db_column="bhk",
        db_index=True,
    )
    super_area = models.FloatField(
        db_column="super_area",
        blank=True,
        null=True,
    )
    super_areas_list = models.JSONField(
        db_column="super_areas_list",
        blank=True,
        null=True,
        default=list,
    )
    price = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        db_column="price",
        blank=True,
        null=True,
    )
    rate = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        db_column="rate",
        blank=True,
        null=True,
        help_text="Rate per sq.ft (or your unit).",
    )
    rate_weighted_average = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        db_column="rate_weighted_average",
        blank=True,
        null=True,
    )
    count_of_entries = models.IntegerField(
        db_column="count_of_entries",
        blank=True,
        null=True,
    )
    total_buy_entries = models.IntegerField(
        db_column="total_buy_entries",
        blank=True,
        null=True,
    )
    rent_entries = models.IntegerField(
        db_column="rent_entries",
        blank=True,
        null=True,
    )
    roi = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        db_column="roi",
        blank=True,
        null=True,
        help_text="ROI (decide: percent like 3.25, or fraction like 0.0325).",
    )
    lat = models.FloatField(db_column="lat", blank=True, null=True)
    lng = models.FloatField(db_column="lng", blank=True, null=True)
    location_cluster = models.IntegerField(
        db_column="location_cluster",
        blank=True,
        null=True,
        db_index=True,
    )
    total_floors = models.IntegerField(
        db_column="total_floors",
        blank=True,
        null=True,
    )
    status = models.CharField(
        max_length=50,
        db_column="status",
        blank=True,
        null=True,
        db_index=True,
    )

    class Meta:
        indexes = [
            models.Index(fields=["city", "project"]),
            models.Index(fields=["city", "location"]),
            models.Index(fields=["city", "bhk"]),
            models.Index(fields=["city", "location_cluster"]),
            models.Index(fields=["city", "lat", "lng"]),
        ]
        db_table = "data_db_residentialroi"

    def __str__(self):
        return f"{self.city} - {self.project} - {self.bhk}"


class ReraFordashboard(models.Model):
    city = models.ForeignKey(
        City,
        on_delete=models.CASCADE,
        db_index=True,
    )
    rera_id = models.CharField(
        max_length=50,
        db_column="rera_id",
        db_index=True,
    )
    project_name = models.CharField(
        max_length=255,
        db_column="project_name",
        db_index=True,
    )
    project_status = models.CharField(
        max_length=80,
        db_column="project_status",
        blank=True,
        null=True,
        db_index=True,
    )
    latitude = models.FloatField(db_column="latitude", blank=True, null=True)
    longitude = models.FloatField(db_column="longitude", blank=True, null=True)
    organization_or_individual = models.CharField(
        max_length=255,
        db_column="organization_or_individual",
        blank=True,
        null=True,
        db_index=True,
    )
    proposed_date_of_completion = models.CharField(
        max_length=50,
        db_column="proposed_date_of_completion",
        blank=True,
        null=True,
        help_text="Store as string in DD-MM-YYYY format from CSV.",
    )
    project_type = models.CharField(
        max_length=80,
        db_column="project_type",
        blank=True,
        null=True,
        db_index=True,
    )
    litigations_related = models.BooleanField(
        db_column="litigations_related_to_project",
        blank=True,
        null=True,
        help_text="True/False; map Yes/No while importing.",
    )
    plot_no = models.CharField(
        max_length=255,
        db_column="plot_no",
        blank=True,
        null=True,
    )
    building_name = models.CharField(
        max_length=255,
        db_column="building_name",
        blank=True,
        null=True,
    )
    number_of_slab_of_super_structure = models.IntegerField(
        db_column="number_of_slab_of_super_structure",
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
    )
    total_floors = models.IntegerField(
        db_column="total_floors",
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
    )
    boundaries_east = models.CharField(
        max_length=255, db_column="boundaries_east", blank=True, null=True
    )
    boundaries_west = models.CharField(
        max_length=255, db_column="boundaries_west", blank=True, null=True
    )
    boundaries_north = models.CharField(
        max_length=255, db_column="boundaries_north", blank=True, null=True
    )
    boundaries_south = models.CharField(
        max_length=255, db_column="boundaries_south", blank=True, null=True
    )
    state = models.CharField(
        max_length=80, db_column="state", blank=True, null=True, db_index=True
    )
    division = models.CharField(
        max_length=80, db_column="division", blank=True, null=True, db_index=True
    )
    district = models.CharField(
        max_length=80, db_column="district", blank=True, null=True, db_index=True
    )
    taluka = models.CharField(
        max_length=80, db_column="taluka", blank=True, null=True, db_index=True
    )
    village = models.CharField(
        max_length=120, db_column="village", blank=True, null=True, db_index=True
    )
    street = models.CharField(
        max_length=255, db_column="street", blank=True, null=True
    )
    locality = models.CharField(
        max_length=255, db_column="locality", blank=True, null=True
    )
    pin_code = models.CharField(
        max_length=12, db_column="pin_code", blank=True, null=True, db_index=True
    )
    total_building_count = models.IntegerField(
        db_column="total_building_count",
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
    )
    sanctioned_buildings_count = models.IntegerField(
        db_column="sanctioned_buildings_count",
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
    )
    proposed_but_not_sanctioned_buildings_count = models.IntegerField(
        db_column="proposed_but_not_sanctioned_buildings_count",
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
    )
    aggregate_recreational_open_space_area_sqmt = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        db_column="aggregate_area_sqmt_recreational_open_space",
        blank=True,
        null=True,
    )
    builtup_area_proposed_fsi_sqmt_proposed_not_sanctioned = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        db_column="builtup_area_proposed_fsi_sqmt_proposed_not_sanctioned",
        blank=True,
        null=True,
    )
    builtup_area_approved_fsi_sqmt = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        db_column="builtup_area_approved_fsi_sqmt",
        blank=True,
        null=True,
    )
    total_fsi = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        db_column="total_fsi",
        blank=True,
        null=True,
        help_text="Keep higher precision because FSI can be fractional.",
    )
    bank_name = models.CharField(
        max_length=255, db_column="bank_name", blank=True, null=True
    )
    ifsc_code = models.CharField(
        max_length=20, db_column="ifsc_code", blank=True, null=True, db_index=True
    )
    website_of_organization = models.URLField(
        max_length=500,
        db_column="website_of_organization",
        blank=True,
        null=True,
    )
    contact = models.CharField(
        max_length=50,
        db_column="contact",
        blank=True,
        null=True,
    )
    past_experience = models.BooleanField(
        db_column="past_experience",
        blank=True,
        null=True,
        help_text="True/False; map Yes/No while importing.",
    )
    efficiency_rating = models.DecimalField(
        max_digits=10,
        decimal_places=6,
        db_column="efficiency_rating",
        blank=True,
        null=True,
    )
    apartment_rating = models.DecimalField(
        max_digits=10,
        decimal_places=6,
        db_column="apartment_rating",
        blank=True,
        null=True,
    )
    landarea_rating = models.DecimalField(
        max_digits=10,
        decimal_places=6,
        db_column="landarea_rating",
        blank=True,
        null=True,
    )
    project_rating = models.DecimalField(
        max_digits=10,
        decimal_places=6,
        db_column="project_rating",
        blank=True,
        null=True,
    )
    experience_rating = models.DecimalField(
        max_digits=10,
        decimal_places=6,
        db_column="experience_rating",
        blank=True,
        null=True,
    )
    past_experience_details = models.JSONField(
        db_column="past_experience_details",
        blank=True,
        null=True,
        default=dict,
    )

    class Meta:
        indexes = [
            models.Index(fields=["state", "district", "taluka", "village"]),
            models.Index(fields=["project_status", "project_type"]),
            models.Index(fields=["latitude", "longitude"]),
        ]
        db_table = "data_db_rerafordashboard"

    def __str__(self):
        return f"{self.rera_id} - {self.project_name}"


class School(models.Model):
    city = models.ForeignKey(
        City,
        verbose_name=_("City"),
        null=True,
        on_delete=models.SET_NULL,
        related_name="schools",
    )
    name = models.CharField(
        _("Place Name"),
        max_length=255,
        db_index=True,
    )
    place_id = models.CharField(
        _("Google Place ID"),
        max_length=255,
        unique=True,
        db_index=True,
        help_text="Unique identifier from Google Places API",
    )
    vicinity = models.CharField(
        _("Vicinity"),
        max_length=500,
        blank=True,
        null=True,
        help_text="Address or vicinity description",
    )
    lat = models.FloatField(
        _("Latitude"),
        db_index=True,
    )
    lng = models.FloatField(
        _("Longitude"),
        db_index=True,
    )

    class Meta:
        verbose_name = _("school")
        verbose_name_plural = _("schools")
        indexes = [
            models.Index(fields=["city", "name"], name="school_city_name_idx"),
            models.Index(fields=["city", "lat", "lng"], name="school_city_geo_idx"),
            models.Index(fields=["place_id"], name="school_place_id_idx"),
        ]
        db_table = "data_db_school"

    def __str__(self):
        return f"{self.name} ({self.city.name if self.city else 'No City'})"

    def get_absolute_url(self):
        return reverse("school_detail", kwargs={"pk": self.pk})


class ReraId(models.Model):
    """RERA ID mapping data from ReraId.xlsx files."""
    
    city = models.ForeignKey(
        City,
        on_delete=models.CASCADE,
        related_name="rera_ids",
        db_index=True,
    )
    
    index = models.IntegerField(
        db_column="index",
        blank=True,
        null=True,
        db_index=True,
        help_text="Index from the Excel file",
    )
    
    rera_id = models.JSONField(
        db_column="rera_id",
        blank=True,
        null=True,
        default=dict,
        help_text="Dictionary mapping project names to RERA IDs (e.g., {'Project Name': 'P52100014771'})",
    )
    
    modified_project_name = models.CharField(
        max_length=255,
        db_column="modified_project_name",
        blank=True,
        null=True,
        db_index=True,
    )
    
    project_lat = models.FloatField(
        db_column="project_lat",
        blank=True,
        null=True,
        db_index=True,
    )
    
    project_lng = models.FloatField(
        db_column="project_lng",
        blank=True,
        null=True,
        db_index=True,
    )
    
    class Meta:
        indexes = [
            models.Index(fields=["city", "modified_project_name"]),
            models.Index(fields=["city", "project_lat", "project_lng"]),
            models.Index(fields=["index"]),
        ]
        db_table = "data_db_reraid"
    
    def __str__(self):
        return f"{self.city} - {self.modified_project_name} (Index: {self.index})"

