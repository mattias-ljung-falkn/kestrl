from django.db import models

class SynchronizedData(models.Model):
    """
    Represents a piece of data synchronized from a source database.
    # This model has been corrected to remove duplicate field definitions.
    """
    source_id = models.CharField(max_length=255, unique=True)
    content = models.JSONField()
    timestamp = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.source_id

class TestObservationReport(models.Model):
    """
    Represents a Test Observation Report entity in the central database.
    """
    class LifecycleState(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        SUBMITTED = 'SUBMITTED', 'Submitted'
        IN_REVIEW = 'IN_REVIEW', 'In Review'
        CLOSED = 'CLOSED', 'Closed'

    class ReportType(models.TextChoices):
        PLANNED = 'PLANNED', 'Planned'
        UNPLANNED = 'UNPLANNED', 'Unplanned'
        REGRESSION = 'REGRESSION', 'Regression'

    lifecycle_state = models.CharField(
        max_length=20,
        choices=LifecycleState.choices,
        default=LifecycleState.DRAFT
    )
    report_type = models.CharField(
        max_length=20,
        choices=ReportType.choices,
        default=ReportType.PLANNED,
        verbose_name="Type"
    )
    title = models.CharField(max_length=255)
    reporter = models.CharField(max_length=100)
    planned_test_id = models.CharField(max_length=100, blank=True, null=True)
    planned_test_run_number = models.IntegerField(blank=True, null=True)
    system_id = models.CharField(max_length=100)
    affected_platforms = models.TextField(help_text="Comma-separated list of platforms.", blank=True, null=True)
    sub_system = models.CharField(max_length=100, blank=True, null=True)
    date_time = models.DateTimeField(auto_now_add=True)
    environment = models.CharField(max_length=100, blank=True, null=True)
    affected_baseline = models.CharField(max_length=100, blank=True, null=True)
    mission_readiness_safety_impact = models.TextField(blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    attachments = models.TextField(blank=True, null=True, help_text="List of attachment URLs or identifiers.")
    notes_log = models.TextField(blank=True, null=True, default="[]", help_text="A JSON array of note objects.")
    
    # This field will track the origin of the data
    source_system = models.CharField(max_length=100, default='unknown', help_text="The unique identifier of the source database.")

    def __str__(self):
        return f"{self.id}: {self.title}"

    class Meta:
        verbose_name = "Test Observation Report"
        verbose_name_plural = "Test Observation Reports"
        ordering = ['-date_time']

