from django.contrib import admin
from .models import Application, Job


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ("title", "company", "location", "job_type", "is_open", "posted_by", "posted_at")
    list_filter = ("is_open", "job_type", "posted_at")
    search_fields = ("title", "company", "location", "description")
    list_editable = ("is_open",)
    ordering = ("-posted_at",)


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("applicant_name", "applicant_email", "job", "status", "applied_at")
    list_filter = ("status", "applied_at")
    search_fields = ("applicant_name", "applicant_email", "job__title", "job__company")
    list_editable = ("status",)
    ordering = ("-applied_at",)