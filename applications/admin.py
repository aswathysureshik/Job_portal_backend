from django.contrib import admin
from .models import Candidate, Application, ApplicationAnswer

admin.site.register(Candidate)
admin.site.register(Application)
admin.site.register(ApplicationAnswer)