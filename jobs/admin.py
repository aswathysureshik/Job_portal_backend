from django.contrib import admin
from .models import (
    Category,
    Industry,
    Location,
    Company,
    Job,
    JobLocation
)

admin.site.register(Category)
admin.site.register(Industry)
admin.site.register(Location)
admin.site.register(Company)
admin.site.register(Job)
admin.site.register(JobLocation)