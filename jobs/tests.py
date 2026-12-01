from django.contrib.auth.models import User
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from .models import Application, Job


class JobifyWorkflowTests(TestCase):
    def setUp(self):
        self.employer = User.objects.create_user(
            username="employer1", email="employer@example.com", password="Password123!"
        )
        self.candidate = User.objects.create_user(
            username="candidate1", email="candidate@example.com", password="Password123!"
        )
        self.job = Job.objects.create(
            title="Python Backend Developer",
            company="Acme Tech",
            location="Bengaluru",
            job_type="full_time",
            salary="12 LPA",
            description="Build Django APIs and background services.",
            posted_by=self.employer,
            is_open=True,
        )

    def _sample_resume(self, filename="resume.pdf", content=b"%PDF-1.4 sample resume"):
        return SimpleUploadedFile(filename, content, content_type="application/pdf")

    def test_job_list_renders_posted_job(self):
        response = self.client.get(reverse("job_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Python Backend Developer")

    def test_employer_cannot_apply_to_own_job(self):
        self.client.login(username="employer1", password="Password123!")
        response = self.client.post(
            reverse("job_detail", args=[self.job.pk]),
            {
                "applicant_name": "Employer One",
                "applicant_email": "employer@example.com",
                "resume": self._sample_resume(),
                "cover_note": "Testing self-apply block.",
            },
        )
        self.assertRedirects(response, reverse("job_detail", args=[self.job.pk]))
        self.assertEqual(Application.objects.count(), 0)

    def test_candidate_can_apply_once_and_duplicate_is_blocked(self):
        self.client.login(username="candidate1", password="Password123!")
        url = reverse("job_detail", args=[self.job.pk])

        first_response = self.client.post(
            url,
            {
                "applicant_name": "Candidate One",
                "applicant_email": "candidate@example.com",
                "resume": self._sample_resume(),
                "cover_note": "Excited to apply.",
            },
        )
        self.assertRedirects(first_response, url)
        self.assertEqual(Application.objects.count(), 1)

        second_response = self.client.post(
            url,
            {
                "applicant_name": "Candidate One",
                "applicant_email": "candidate@example.com",
                "resume": self._sample_resume(),
                "cover_note": "Second attempt.",
            },
        )
        self.assertEqual(second_response.status_code, 200)
        self.assertEqual(Application.objects.count(), 1)

    def test_invalid_resume_extension_is_rejected(self):
        self.client.login(username="candidate1", password="Password123!")
        bad_file = SimpleUploadedFile("script.exe", b"MZ...", content_type="application/octet-stream")
        response = self.client.post(
            reverse("job_detail", args=[self.job.pk]),
            {
                "applicant_name": "Candidate One",
                "applicant_email": "candidate@example.com",
                "resume": bad_file,
                "cover_note": "Invalid file test.",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Application.objects.count(), 0)
        self.assertContains(response, "Unsupported file format")

    def test_employer_status_update_sends_email_notification(self):
        pending_key = Application.STATUS_CHOICES[0][0]
        shortlisted_key, shortlisted_label = next(
            (
                choice
                for choice in Application.STATUS_CHOICES
                if "shortlist" in choice[0].lower() or "shortlist" in choice[1].lower()
            ),
            Application.STATUS_CHOICES[-1],
        )

        app = Application.objects.create(
            job=self.job,
            applicant=self.candidate,
            applicant_name="Candidate One",
            applicant_email="candidate@example.com",
            resume=self._sample_resume(),
            status=pending_key,
        )
        self.client.login(username="employer1", password="Password123!")
        response = self.client.post(
            reverse("update_application_status", args=[app.pk]),
            {"status": shortlisted_key},
        )
        self.assertRedirects(response, reverse("job_detail", args=[self.job.pk]))
        app.refresh_from_db()
        self.assertEqual(app.status, shortlisted_key)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(shortlisted_label, mail.outbox[0].body)

    def test_candidate_can_only_withdraw_pending_application(self):
        pending_key = Application.STATUS_CHOICES[0][0]
        app = Application.objects.create(
            job=self.job,
            applicant=self.candidate,
            applicant_name="Candidate One",
            applicant_email="candidate@example.com",
            resume=self._sample_resume(),
            status=pending_key,
        )
        self.client.login(username="candidate1", password="Password123!")
        response = self.client.post(reverse("withdraw_application", args=[app.pk]))
        self.assertRedirects(response, reverse("my_applications"))
        self.assertEqual(Application.objects.count(), 0)