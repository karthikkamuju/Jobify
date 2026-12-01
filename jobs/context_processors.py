def saved_jobs_count(request):
    if request.user.is_authenticated:
        return {
            "saved_jobs_count": request.user.saved_jobs.count(),
        }
    return {
        "saved_jobs_count": 0,
    }