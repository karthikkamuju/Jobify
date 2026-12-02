import csv
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import PermissionDenied
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from .forms import ApplicationForm, JobForm
from .models import Application, Job


def job_list(request):
    query = request.GET.get("q", "").strip()
    location = request.GET.get("location", "").strip()
    job_type = request.GET.get("job_type", "").strip()
    open_only = request.GET.get("open_only") == "1"
    saved_only = request.user.is_authenticated and request.GET.get("saved_only") == "1"
    selected_work_modes = request.GET.getlist("work_mode")
    selected_experience = request.GET.getlist("experience")
    sort_by = request.GET.get("sort", "recommended").strip()

    jobs = Job.objects.annotate(app_count=Count("applications"))

    if query:
        q_filter = (
            Q(title__icontains=query)
            | Q(company__icontains=query)
            | Q(location__icontains=query)
        )
        if hasattr(Job, "description"):
            q_filter |= Q(description__icontains=query)
        jobs = jobs.filter(q_filter)

    if location:
        jobs = jobs.filter(location__icontains=location)

    if job_type:
        jobs = jobs.filter(job_type=job_type)

    if open_only:
        jobs = jobs.filter(is_open=True)

    if saved_only:
        jobs = jobs.filter(saved_by=request.user)

    if selected_work_modes and hasattr(Job, "work_mode"):
        jobs = jobs.filter(work_mode__in=selected_work_modes)

    if selected_experience and hasattr(Job, "experience_level"):
        jobs = jobs.filter(experience_level__in=selected_experience)

    if sort_by == "newest":
        jobs = jobs.order_by("-posted_at", "-pk")
    else:
        jobs = jobs.order_by("-is_open", "-app_count", "-posted_at")

    paginator = Paginator(jobs, 5)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    saved_job_ids = set()
    applied_job_ids = set()
    if request.user.is_authenticated:
        page_job_ids = [job.pk for job in page_obj]
        saved_job_ids = set(
            request.user.saved_jobs.filter(pk__in=page_job_ids).values_list(
                "pk", flat=True
            )
        )
        applied_job_ids = set(
            Application.objects.filter(
                applicant=request.user, job_id__in=page_job_ids
            ).values_list("job_id", flat=True)
        )

    return render(
        request,
        "job_list.html",
        {
            "jobs": page_obj,
            "page_obj": page_obj,
            "query": query,
            "location": location,
            "selected_job_type": job_type,
            "open_only": open_only,
            "saved_only": saved_only,
            "selected_work_modes": selected_work_modes,
            "selected_experience": selected_experience,
            "saved_job_ids": saved_job_ids,
            "applied_job_ids": applied_job_ids,
            "job_type_choices": Job.JOB_TYPE_CHOICES,
            "total_jobs_count": Job.objects.count(),
        },
    )


@login_required
def post_job(request):
    if request.method == "POST":
        form = JobForm(request.POST)
        if form.is_valid():
            job = form.save(commit=False)
            job.posted_by = request.user
            job.save()
            messages.success(request, f'Job "{job.title}" has been posted.')
            return redirect("job_list")
    else:
        form = JobForm()

    return render(request, "post_job.html", {"form": form})


@login_required
def my_applications(request):
    all_applications = (
        Application.objects.filter(applicant=request.user)
        .select_related("job")
        .order_by("-applied_at")
    )

    total_count = all_applications.count()
    pending_count = all_applications.filter(status__iexact="pending").count()
    shortlisted_count = all_applications.filter(status__iexact="shortlisted").count()
    rejected_count = all_applications.filter(status__iexact="rejected").count()

    status_filter = request.GET.get("status", "").strip()
    matched_status = next(
        (key for key, _ in Application.STATUS_CHOICES if key.lower() == status_filter.lower()),
        "",
    )
    if matched_status:
        status_filter = matched_status
        applications = all_applications.filter(status=matched_status)
    else:
        status_filter = ""
        applications = all_applications

    return render(
        request,
        "my_applications.html",
        {
            "applications": applications,
            "total_count": total_count,
            "pending_count": pending_count,
            "shortlisted_count": shortlisted_count,
            "rejected_count": rejected_count,
            "selected_status": status_filter,
            "status_choices": Application.STATUS_CHOICES,
        },
    )


@login_required
def my_jobs(request):
    base_jobs = (
        Job.objects.filter(posted_by=request.user)
        .annotate(
            app_count=Count("applications"),
            pending_count=Count(
                "applications",
                filter=Q(applications__status__iexact="pending"),
            ),
            shortlisted_count=Count(
                "applications",
                filter=Q(applications__status__iexact="shortlisted"),
            ),
        )
        .order_by("-posted_at")
    )

    total_jobs_count = base_jobs.count()
    open_jobs_count = base_jobs.filter(is_open=True).count()
    closed_jobs_count = base_jobs.filter(is_open=False).count()
    total_applicants_count = Application.objects.filter(
        job__posted_by=request.user
    ).count()
    total_shortlisted_count = Application.objects.filter(
        job__posted_by=request.user, status__iexact="shortlisted"
    ).count()

    status_filter = request.GET.get("status", "").strip()
    if status_filter == "open":
        jobs = base_jobs.filter(is_open=True)
    elif status_filter == "closed":
        jobs = base_jobs.filter(is_open=False)
    else:
        status_filter = ""
        jobs = base_jobs

    return render(
        request,
        "my_jobs.html",
        {
            "jobs": jobs,
            "total_jobs_count": total_jobs_count,
            "open_jobs_count": open_jobs_count,
            "closed_jobs_count": closed_jobs_count,
            "total_applicants_count": total_applicants_count,
            "total_shortlisted_count": total_shortlisted_count,
            "selected_status": status_filter,
        },
    )


@login_required
def toggle_save_job(request, pk):
    job = get_object_or_404(Job, pk=pk)

    if request.method == "POST":
        if job.saved_by.filter(pk=request.user.pk).exists():
            job.saved_by.remove(request.user)
            messages.info(request, f'Removed "{job.title}" from saved jobs.')
        else:
            job.saved_by.add(request.user)
            messages.success(request, f'Saved "{job.title}" for later.')

    next_url = request.POST.get("next", "")
    if next_url.startswith("/") and not next_url.startswith("//"):
        return redirect(next_url)
    return redirect("job_detail", pk=job.pk)


@login_required
def saved_jobs(request):
    jobs = (
        Job.objects.filter(saved_by=request.user)
        .annotate(app_count=Count("applications"))
        .order_by("-posted_at")
    )

    applied_job_ids = set(
        Application.objects.filter(
            applicant=request.user, job__in=jobs
        ).values_list("job_id", flat=True)
    )

    return render(
        request,
        "saved_jobs.html",
        {
            "jobs": jobs,
            "applied_job_ids": applied_job_ids,
        },
    )


@login_required
def withdraw_application(request, pk):
    application = get_object_or_404(Application, pk=pk, applicant=request.user)

    if request.method == "POST" and application.status.lower() == "pending":
        job_title = application.job.title
        application.delete()
        messages.info(request, f'Your application for "{job_title}" was withdrawn.')

    return redirect("my_applications")


@login_required
def edit_job(request, pk):
    job = get_object_or_404(Job, pk=pk)
    if job.posted_by != request.user and not request.user.is_staff:
        raise PermissionDenied

    if request.method == "POST":
        form = JobForm(request.POST, instance=job)
        if form.is_valid():
            form.save()
            messages.success(request, "Job details updated.")
            return redirect("job_detail", pk=job.pk)
    else:
        form = JobForm(instance=job)

    return render(request, "post_job.html", {"form": form, "job": job, "is_edit": True})


@login_required
def delete_job(request, pk):
    job = get_object_or_404(Job, pk=pk)
    if job.posted_by != request.user and not request.user.is_staff:
        raise PermissionDenied

    if request.method == "POST":
        title = job.title
        job.delete()
        messages.info(request, f'Job "{title}" was deleted.')
        return redirect("job_list")

    return render(request, "confirm_delete.html", {"job": job})


@login_required
def toggle_job_status(request, pk):
    job = get_object_or_404(Job, pk=pk)
    if job.posted_by != request.user and not request.user.is_staff:
        raise PermissionDenied

    if request.method == "POST":
        job.is_open = not job.is_open
        job.save()
        state = "reopened" if job.is_open else "closed"
        messages.success(request, f'Position "{job.title}" has been {state}.')

    next_url = request.POST.get("next", "")
    if next_url.startswith("/") and not next_url.startswith("//"):
        return redirect(next_url)
    return redirect("job_detail", pk=job.pk)


def job_detail(request, pk):
    job = get_object_or_404(Job, pk=pk)
    can_manage = request.user.is_authenticated and (
        job.posted_by == request.user or request.user.is_staff
    )

    already_applied = False
    is_saved = False
    if request.user.is_authenticated:
        already_applied = Application.objects.filter(
            job=job, applicant=request.user
        ).exists()
        is_saved = job.saved_by.filter(pk=request.user.pk).exists()

    if request.method == "POST":
        if job.posted_by == request.user:
            messages.error(request, "You cannot apply to your own job listing.")
            return redirect("job_detail", pk=job.pk)

        if not job.is_open:
            messages.error(request, "This position is closed and no longer accepting applications.")
            return redirect("job_detail", pk=job.pk)

        form = ApplicationForm(request.POST, request.FILES)
        if form.is_valid():
            email = form.cleaned_data["applicant_email"].strip().lower()
            email_exists = Application.objects.filter(
                job=job, applicant_email__iexact=email
            ).exists()

            if already_applied or email_exists:
                messages.warning(
                    request,
                    "An application for this job has already been submitted with this account or email.",
                )
            else:
                application = form.save(commit=False)
                application.job = job
                application.applicant_email = email
                if request.user.is_authenticated:
                    application.applicant = request.user
                application.save()
                messages.success(
                    request,
                    f"Application submitted! Your resume and details have been sent to {job.company}.",
                )
                return redirect("job_detail", pk=job.pk)
    else:
        initial_data = {}
        if request.user.is_authenticated:
            last_app = (
                Application.objects.filter(applicant=request.user)
                .order_by("-applied_at")
                .first()
            )
            if last_app:
                initial_data["applicant_name"] = last_app.applicant_name
                initial_data["applicant_email"] = last_app.applicant_email
            else:
                initial_data["applicant_name"] = (
                    request.user.get_full_name() or request.user.username
                )
                initial_data["applicant_email"] = request.user.email

        form = ApplicationForm(initial=initial_data)

    status_filter = request.GET.get("status", "").strip()
    applications = job.applications.order_by("-applied_at")
    total_applications = applications.count()

    matched_status = next(
        (key for key, _ in Application.STATUS_CHOICES if key.lower() == status_filter.lower()),
        "",
    )
    if matched_status:
        status_filter = matched_status
        applications = applications.filter(status=matched_status)
    else:
        status_filter = ""

    return render(
        request,
        "job_detail.html",
        {
            "job": job,
            "form": form,
            "can_manage": can_manage,
            "already_applied": already_applied,
            "is_saved": is_saved,
            "applications": applications,
            "application_count": total_applications,
            "filtered_count": applications.count(),
            "selected_status": status_filter,
            "status_choices": Application.STATUS_CHOICES,
        },
    )


@login_required
def update_application_status(request, pk):
    application = get_object_or_404(Application, pk=pk)
    job = application.job

    if job.posted_by != request.user and not request.user.is_staff:
        raise PermissionDenied

    if request.method == "POST":
        raw_status = request.POST.get("status", "").strip()
        matched_status = next(
            (key for key, _ in Application.STATUS_CHOICES if key.lower() == raw_status.lower()),
            None,
        )
        if matched_status and matched_status != application.status:
            application.status = matched_status
            application.save()

            if matched_status.lower() in {"shortlisted", "rejected"}:
                send_mail(
                    subject=f"Application Update: {job.title} at {job.company}",
                    message=(
                        f"Hi {application.applicant_name},\n\n"
                        f"Your application status for {job.title} at {job.company} "
                        f"has been updated to: {application.get_status_display()}.\n\n"
                        f"Thank you for using Jobify."
                    ),
                    from_email="noreply@jobify.local",
                    recipient_list=[application.applicant_email],
                    fail_silently=True,
                )

            messages.success(
                request,
                f"Updated {application.applicant_name}'s status to {application.get_status_display()}.",
            )

    return redirect("job_detail", pk=job.pk)


@login_required
def export_applicants_csv(request, pk):
    job = get_object_or_404(Job, pk=pk)
    if job.posted_by != request.user and not request.user.is_staff:
        raise PermissionDenied

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="applicants_job_{job.pk}.csv"'

    writer = csv.writer(response)
    writer.writerow(["Applicant Name", "Email", "Status", "Applied At", "Cover Note"])

    applications = job.applications.order_by("-applied_at")
    status_filter = request.GET.get("status", "").strip()
    matched_status = next(
        (key for key, _ in Application.STATUS_CHOICES if key.lower() == status_filter.lower()),
        "",
    )
    if matched_status:
        applications = applications.filter(status=matched_status)

    for app in applications:
        writer.writerow([
            app.applicant_name,
            app.applicant_email,
            app.get_status_display(),
            app.applied_at.strftime("%Y-%m-%d %H:%M"),
            app.cover_note or "",
        ])

    return response


def signup(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome to Jobify, {user.username}!")
            return redirect("job_list")
    else:
        form = UserCreationForm()

    return render(request, "signup.html", {"form": form})