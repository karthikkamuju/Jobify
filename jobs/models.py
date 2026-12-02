from django.conf import settings
from django.db import models


class Job(models.Model):
    JOB_TYPE_CHOICES = [
        ("full_time", "Full-time"),
        ("internship", "Internship"),
        ("contract", "Contract"),
    ]

    WORK_MODE_CHOICES = [
        ("On-site", "On-site"),
        ("Hybrid", "Hybrid"),
        ("Remote", "Remote"),
    ]

    EXPERIENCE_CHOICES = [
        ("Fresher", "Fresher"),
        ("0-2 years", "0-2 years"),
        ("2-5 years", "2-5 years"),
    ]

    title = models.CharField(max_length=200)
    company = models.CharField(max_length=200)
    location = models.CharField(max_length=200)
    salary = models.CharField(max_length=100, blank=True)
    job_type = models.CharField(max_length=30, choices=JOB_TYPE_CHOICES, default="full_time")
    work_mode = models.CharField(max_length=30, choices=WORK_MODE_CHOICES, default="On-site")
    experience_level = models.CharField(max_length=30, choices=EXPERIENCE_CHOICES, default="Fresher")
    description = models.TextField()
    is_open = models.BooleanField(default=True)
    posted_at = models.DateTimeField(auto_now_add=True)
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="posted_jobs",
        null=True,
        blank=True,
    )
    saved_by = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="saved_jobs",
        blank=True,
    )

    class Meta:
        ordering = ["-posted_at"]

    def __str__(self):
        return f"{self.title} at {self.company}"


class Application(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("submitted", "Submitted"),
        ("reviewed", "Reviewed"),
        ("shortlisted", "Shortlisted"),
        ("rejected", "Rejected"),
        ("hired", "Hired"),
    ]

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applications")
    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="job_applications",
        null=True,
        blank=True,
    )
    applicant_name = models.CharField(max_length=150)
    applicant_email = models.EmailField()
    cover_note = models.TextField(blank=True)
    resume = models.FileField(upload_to="resumes/", blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-applied_at"]

    def __str__(self):
        return f"{self.applicant_name} - {self.job.title}"