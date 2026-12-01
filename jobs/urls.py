from django.urls import path
from . import views

urlpatterns = [
    path("", views.job_list, name="job_list"),
    path("post/", views.post_job, name="post_job"),
    path("my-jobs/", views.my_jobs, name="my_jobs"),
    path("my-applications/", views.my_applications, name="my_applications"),
    path("saved-jobs/", views.saved_jobs, name="saved_jobs"),
    path("signup/", views.signup, name="signup"),
    path("<int:pk>/", views.job_detail, name="job_detail"),
    path("<int:pk>/edit/", views.edit_job, name="edit_job"),
    path("<int:pk>/delete/", views.delete_job, name="delete_job"),
    path("<int:pk>/toggle-status/", views.toggle_job_status, name="toggle_job_status"),
    path("<int:pk>/save/", views.toggle_save_job, name="toggle_save_job"),
    path(
        "<int:pk>/applicants/export/",
        views.export_applicants_csv,
        name="export_applicants_csv",
    ),
    path(
        "applications/<int:pk>/status/",
        views.update_application_status,
        name="update_application_status",
    ),
    path(
        "applications/<int:pk>/withdraw/",
        views.withdraw_application,
        name="withdraw_application",
    ),
]