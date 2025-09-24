from django.contrib import admin
from .models import SynchronizedData, TestObservationReport

# Register your models here to make them accessible in the Django admin interface.
admin.site.register(SynchronizedData)
admin.site.register(TestObservationReport)
