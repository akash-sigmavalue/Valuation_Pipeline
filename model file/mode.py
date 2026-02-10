from django.db import models


class ValuationProject(models.Model):
    CITY_CHOICES = [
        ("pune", "Pune"),
        ("mumbai", "Mumbai"),
        ("bangalore", "Bangalore"),
    ]

    # Not in CSVs, but required to distinguish rows
    city = models.CharField(max_length=32, choices=CITY_CHOICES, db_index=True)

    # Core identifiers
    project = models.CharField(
        max_length=255,
        db_column="project",
        db_index=True,
    )

    # Mumbai (and generally) location string
    location = models.CharField(
        max_length=255,
        db_column="Location",
        blank=True,
        null=True,
    )

    # Building / structure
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

    # Mumbai-only valuation extra
    rate_0th_floor = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        db_column="rate_0th_floor",
        blank=True,
        null=True,
    )

    # Mumbai-only reco extra
    bhk = models.CharField(
        max_length=64,
        db_column="BHK",
        blank=True,
        null=True,
    )

    # Geo coordinates
    lat = models.FloatField(db_column="lat")
    lng = models.FloatField(db_column="lng")

    # Pricing (main valuation metric)
    rate_with_super_area = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        db_column="rate_with_super_area",
        blank=True,
        null=True,
    )

    # Housekeeping
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "valuation_project"
        indexes = [
            models.Index(fields=["city", "project"]),
            models.Index(fields=["city", "lat", "lng"]),
        ]

    def __str__(self):
        return f"{self.city} - {self.project}"
    


from django.db import models


class ProjectTotalFloors(models.Model):
    # FK to your existing city model
    city = models.ForeignKey(
        "your_app.City",       # ← change to the real app + model name
        on_delete=models.CASCADE,
        related_name="project_total_floors",
    )

    # From CSV: 'project'
    project = models.CharField(
        max_length=255,
        db_column="project",
        db_index=True,
    )

    # From CSV: 'location_cluster'
    location_cluster = models.IntegerField(
        db_column="location_cluster",
        blank=True,
        null=True,
    )

    # From CSV: 'total_floors'
    total_floors = models.IntegerField(
        db_column="total_floors",
        blank=True,
        null=True,
    )

    # From CSV: 'lat', 'lng'
    lat = models.FloatField(db_column="lat")
    lng = models.FloatField(db_column="lng")

    class Meta:
        db_table = "project_total_floors"
        indexes = [
            models.Index(fields=["city", "project"]),
            models.Index(fields=["city", "lat", "lng"]),
        ]

    def __str__(self):
        return f"{self.city} - {self.project} ({self.total_floors} floors)"

# bus station ----------------

class BusStation(models.Model):
    """Model for storing place information with Google Places API data."""
    
    city = models.ForeignKey(
        City,
        verbose_name=_("City"),
        null=True,
        on_delete=models.SET_NULL,
        related_name="places",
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
        verbose_name = _("place")
        verbose_name_plural = _("places")
        indexes = [
            models.Index(fields=["city", "name"], name="place_city_name_idx"),
            models.Index(fields=["city", "lat", "lng"], name="place_city_geo_idx"),
            models.Index(fields=["place_id"], name="place_id_idx"),
        ]

    def __str__(self):
        return f"{self.name} ({self.city.name if self.city else 'No City'})"

    def get_absolute_url(self):
        return reverse("place_detail", kwargs={"pk": self.pk})
    

# garden ________________


class Garden(models.Model):
    # FK to your existing city model (change app + model name)
    city = models.ForeignKey(
        "your_app.City",
        on_delete=models.CASCADE,
        related_name="places",
        db_index=True,
    )

    # From your fields
    name = models.CharField(
        max_length=255,
        db_column="name",
        db_index=True,
    )

    # Google Place ID (usually unique)
    place_id = models.CharField(
        max_length=255,
        db_column="place_id",
        unique=True,
        db_index=True,
    )

    types = models.CharField(
        db_column="place_id",
        unique=True,
        db_index=True,
    )

    rating = models.DecimalField(
        max_digits=3,          # supports 0.0 to 9.9 (you’ll store 0.0–5.0)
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

    # photos: best to store as JSON (because photo objects can have multiple keys)
    # If you only have photo_reference list, tell me and I’ll simplify it.
    photos = models.JSONField(
        db_column="photos",
        blank=True,
        null=True,
        default=list,
    )

    class Meta:
        db_table = "gardens"
        indexes = [
            models.Index(fields=["city", "name"]),
            models.Index(fields=["city", "lat", "lng"]),
            models.Index(fields=["place_id"]),
        ]

    def __str__(self):
        return f"{self.city} - {self.name} ({self.place_id})"
    

# hospital................


class Hospital(models.Model):
    """Model for storing place information with Google Places API data."""
    
    city = models.ForeignKey(
        City,
        verbose_name=_("City"),
        null=True,
        on_delete=models.SET_NULL,
        related_name="places",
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
        verbose_name = _("place")
        verbose_name_plural = _("places")
        indexes = [
            models.Index(fields=["city", "name"], name="place_city_name_idx"),
            models.Index(fields=["city", "lat", "lng"], name="place_city_geo_idx"),
            models.Index(fields=["place_id"], name="place_id_idx"),
        ]

    def __str__(self):
        return f"{self.name} ({self.city.name if self.city else 'No City'})"

    def get_absolute_url(self):
        return reverse("place_detail", kwargs={"pk": self.pk})



# Mall ________________


class Malls(models.Model):
    # FK to your existing city model (change app + model name)
    city = models.ForeignKey(
        "your_app.City",
        on_delete=models.CASCADE,
        related_name="places",
        db_index=True,
    )

    # From your fields
    name = models.CharField(
        max_length=255,
        db_column="name",
        db_index=True,
    )

    # Google Place ID (usually unique)
    place_id = models.CharField(
        max_length=255,
        db_column="place_id",
        unique=True,
        db_index=True,
    )

    types = models.CharField(
        db_column="place_id",
        unique=True,
        db_index=True,
    )

    rating = models.DecimalField(
        max_digits=3,          # supports 0.0 to 9.9 (you’ll store 0.0–5.0)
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

    # photos: best to store as JSON (because photo objects can have multiple keys)
    # If you only have photo_reference list, tell me and I’ll simplify it.
    photos = models.JSONField(
        db_column="photos",
        blank=True,
        null=True,
        default=list,
    )

    class Meta:
        db_table = "malls"
        indexes = [
            models.Index(fields=["city", "name"]),
            models.Index(fields=["city", "lat", "lng"]),
            models.Index(fields=["place_id"]),
        ]

    def __str__(self):
        return f"{self.city} - {self.name} ({self.place_id})"
    

# metro station ________________


class MetroStation(models.Model):
    # FK to your existing city model (change app + model name)
    city = models.ForeignKey(
        "your_app.City",
        on_delete=models.CASCADE,
        related_name="places",
        db_index=True,
    )

    # From your fields
    name = models.CharField(
        max_length=255,
        db_column="name",
        db_index=True,
    )

    # Google Place ID (usually unique)
    place_id = models.CharField(
        max_length=255,
        db_column="place_id",
        unique=True,
        db_index=True,
    )

    reference = models.CharField(
        db_column="reference",
        unique=True,
        db_index=True,
    )

    rating = models.DecimalField(
        max_digits=3,          # supports 0.0 to 9.9 (you’ll store 0.0–5.0)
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
        db_table = "metrostation"
        indexes = [
            models.Index(fields=["city", "name"]),
            models.Index(fields=["city", "lat", "lng"]),
            models.Index(fields=["place_id"]),
        ]

    def __str__(self):
        return f"{self.city} - {self.name} ({self.place_id})"
    

# residential roi__________________________
    

class ResidentialROI(models.Model):
    # FK to your existing city model (change app + model name)
    city = models.ForeignKey(
        "your_app.City",
        on_delete=models.CASCADE,
        related_name="project_market_snapshots",
        db_index=True,
    )

    # Core identifiers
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

    # BHK can be "1", "2", "2.5", "Studio", etc. -> keep flexible
    bhk = models.CharField(
        max_length=20,
        db_column="bhk",
        db_index=True,
    )

    # Areas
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

    # Pricing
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

    # Counts / metrics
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
        max_digits=7,          # e.g., 9999.99% if you store as percent; adjust if decimal fraction
        decimal_places=2,
        db_column="roi",
        blank=True,
        null=True,
        help_text="ROI (decide: percent like 3.25, or fraction like 0.0325).",
    )

    # Geo / clustering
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

    # Status (kept generic; if you have fixed values, convert to choices)
    status = models.CharField(
        max_length=50,
        db_column="status",
        blank=True,
        null=True,
        db_index=True,
    )

    class Meta:
        db_table = "project_market_snapshot"
        indexes = [
            models.Index(fields=["city", "project"]),
            models.Index(fields=["city", "location"]),
            models.Index(fields=["city", "bhk"]),
            models.Index(fields=["city", "location_cluster"]),
            models.Index(fields=["city", "lat", "lng"]),
        ]

    def __str__(self):
        return f"{self.city} - {self.project} - {self.bhk}"
    

# rera_for_dashboard_and_apf_report________________________

class ReraProjectMaster(models.Model):
    # Core identifiers
    rera_id = models.CharField(
        max_length=50,
        db_column="rera_id",
        unique=True,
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

    # Geo
    latitude = models.FloatField(db_column="latitude", blank=True, null=True)
    longitude = models.FloatField(db_column="longitude", blank=True, null=True)

    organization_or_individual = models.CharField(
        max_length=255,
        db_column="organization_or_individual",
        blank=True,
        null=True,
        db_index=True,
    )

    proposed_date_of_completion = models.DateField(
        db_column="proposed_date_of_completion",
        blank=True,
        null=True,
        help_text="Store as DateField; parse incoming CSV like DD-MM-YYYY before saving.",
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

    # Site / structure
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

    # Boundaries
    boundaries_east = models.CharField(max_length=255, db_column="boundaries_east", blank=True, null=True)
    boundaries_west = models.CharField(max_length=255, db_column="boundaries_west", blank=True, null=True)
    boundaries_north = models.CharField(max_length=255, db_column="boundaries_north", blank=True, null=True)
    boundaries_south = models.CharField(max_length=255, db_column="boundaries_south", blank=True, null=True)

    # Address / admin
    state = models.CharField(max_length=80, db_column="state", blank=True, null=True, db_index=True)
    division = models.CharField(max_length=80, db_column="division", blank=True, null=True, db_index=True)
    district = models.CharField(max_length=80, db_column="district", blank=True, null=True, db_index=True)
    taluka = models.CharField(max_length=80, db_column="taluka", blank=True, null=True, db_index=True)
    village = models.CharField(max_length=120, db_column="village", blank=True, null=True, db_index=True)

    street = models.CharField(max_length=255, db_column="street", blank=True, null=True)
    locality = models.CharField(max_length=255, db_column="locality", blank=True, null=True)
    pin_code = models.CharField(max_length=12, db_column="pin_code", blank=True, null=True, db_index=True)

    # Buildings / counts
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

    # Areas / FSI (sq.m)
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

    # Bank / contact
    bank_name = models.CharField(max_length=255, db_column="bank_name", blank=True, null=True)
    ifsc_code = models.CharField(max_length=20, db_column="ifsc_code", blank=True, null=True, db_index=True)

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

    # Experience / ratings
    past_experience = models.BooleanField(
        db_column="past_experience",
        blank=True,
        null=True,
        help_text="True/False; map Yes/No while importing.",
    )

    efficiency_rating = models.DecimalField(max_digits=10, decimal_places=6, db_column="efficiency_rating", blank=True, null=True)
    apartment_rating = models.DecimalField(max_digits=10, decimal_places=6, db_column="apartment_rating", blank=True, null=True)
    landarea_rating = models.DecimalField(max_digits=10, decimal_places=6, db_column="landarea_rating", blank=True, null=True)
    project_rating = models.DecimalField(max_digits=10, decimal_places=6, db_column="project_rating", blank=True, null=True)
    experience_rating = models.DecimalField(max_digits=10, decimal_places=6, db_column="experience_rating", blank=True, null=True)

    # This looks like nested dict/string -> store as JSON
    past_experience_details = models.JSONField(
        db_column="past_experience_details",
        blank=True,
        null=True,
        default=dict,
    )

    class Meta:
        db_table = "rera_project_master"
        indexes = [
            models.Index(fields=["state", "district", "taluka", "village"]),
            models.Index(fields=["project_status", "project_type"]),
            models.Index(fields=["latitude", "longitude"]),
        ]

    def __str__(self):
        return f"{self.rera_id} - {self.project_name}"



# Schools................


class School(models.Model):
    """Model for storing place information with Google Places API data."""
    
    city = models.ForeignKey(
        City,
        verbose_name=_("City"),
        null=True,
        on_delete=models.SET_NULL,
        related_name="places",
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
        verbose_name = _("place")
        verbose_name_plural = _("places")
        indexes = [
            models.Index(fields=["city", "name"], name="place_city_name_idx"),
            models.Index(fields=["city", "lat", "lng"], name="place_city_geo_idx"),
            models.Index(fields=["place_id"], name="place_id_idx"),
        ]

    def __str__(self):
        return f"{self.name} ({self.city.name if self.city else 'No City'})"

    def get_absolute_url(self):
        return reverse("place_detail", kwargs={"pk": self.pk})
