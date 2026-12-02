import os
from django import forms
from .models import Application, Job


class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = [
            "title",
            "company",
            "location",
            "job_type",
            "work_mode",
            "experience_level",
            "salary",
            "description",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g. Backend Python Developer"}),
            "company": forms.TextInput(attrs={"placeholder": "e.g. Acme Tech"}),
            "location": forms.TextInput(attrs={"placeholder": "e.g. Bengaluru, India or Remote"}),
            "salary": forms.TextInput(attrs={"placeholder": "e.g. ₹8–12 LPA (Optional)"}),
            "description": forms.Textarea(
                attrs={
                    "rows": 6,
                    "placeholder": "Describe responsibilities, required skills, experience level, and perks...",
                }
            ),
        }

    def clean_title(self):
        return self.cleaned_data["title"].strip()

    def clean_company(self):
        return self.cleaned_data["company"].strip()

    def clean_location(self):
        return self.cleaned_data["location"].strip()


class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ["applicant_name", "applicant_email", "resume", "cover_note"]
        widgets = {
            "applicant_name": forms.TextInput(attrs={"placeholder": "Your full name"}),
            "applicant_email": forms.EmailInput(attrs={"placeholder": "you@example.com"}),
            "cover_note": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Briefly highlight why you're a great fit for this role (optional)...",
                }
            ),
        }

    def clean_resume(self):
        resume = self.cleaned_data.get("resume")
        if resume:
            ext = os.path.splitext(resume.name)[1].lower()
            allowed_extensions = {".pdf", ".doc", ".docx"}
            if ext not in allowed_extensions:
                raise forms.ValidationError(
                    "Unsupported file format. Please upload a PDF, DOC, or DOCX resume."
                )

            max_size = 5 * 1024 * 1024  # 5 MB
            if resume.size > max_size:
                raise forms.ValidationError(
                    "Resume file size must be under 5 MB."
                )

        return resume