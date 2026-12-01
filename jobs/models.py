from django.conf import settings
from django.db import models


class Job(models.Model):
    JOB_TYPE_CHOICES = [
        ("FULL_TIME", "Full Time"),
        ("INTERNSHIP", "Internship"),
        ("REMOTE", "Remote"),
    ]

    title = models.CharField(max_length=200)
    company = models.CharField(max_length=150)
    location = models.CharField(max_length=150)
    salary = models.CharField(max_length=100, blank=True)
    job_type = models.CharField(
        max_length=20,
        choices=JOB_TYPE_CHOICES,
        default="FULL_TIME",
    )
    description = models.TextField()
    is_open = models.BooleanField(default=True)
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="jobs",
        null=True,
        blank=True,
    )
    saved_by = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="saved_jobs",
        blank=True,
    )
    posted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.company}"


class Application(models.Model):
    STATUS_CHOICES = [
        ("PENDING", "Pending Review"),
        ("SHORTLISTED", "Shortlisted"),
        ("REJECTED", "Rejected"),
    ]

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applications")
    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="my_applications",
        null=True,
        blank=True,
    )
    applicant_name = models.CharField(max_length=150)
    applicant_email = models.EmailField()
    resume = models.FileField(upload_to="resumes/", blank=True, null=True)
    cover_note = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDING",
    )
    applied_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.applicant_name} -> {self.job.title} ({self.get_status_display()})"