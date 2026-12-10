from django.db import models

class InternshipStatus(models.TextChoices):
    ACTIVE = 'ACTIVE', 'Active'
    COMPLETED = 'COMPLETED', 'Completed'
    TERMINATED = 'TERMINATED', 'Terminated'
    EXTENDED = 'EXTENDED', 'Extended'

class FTEConversionStatus(models.TextChoices):
    NOT_APPLICABLE = 'NOT_APPLICABLE', 'Not Applicable'
    UNDER_REVIEW = 'UNDER_REVIEW', 'Under Review'
    APPROVED = 'APPROVED', 'Approved'
    REJECTED = 'REJECTED', 'Rejected'

class InternProfile(models.Model):
    full_name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    department = models.CharField(max_length=100, default='Engineering')
    
    reporting_manager_name = models.CharField(max_length=255)
    reporting_manager_email = models.EmailField()
    
    talent_manager_name = models.CharField(max_length=255, blank=True, default='')
    talent_manager_email = models.EmailField(blank=True, default='')
    
    start_date = models.DateField()
    lwd = models.DateField(help_text="Last Working Day of the intern")
    
    internship_status = models.CharField(
        max_length=20,
        choices=InternshipStatus.choices,
        default=InternshipStatus.ACTIVE
    )
    
    task_progress_percentage = models.IntegerField(default=0, help_text="Current task progress percentage 0-100")
    current_task_summary = models.CharField(max_length=500, blank=True, default="Ongoing project tasks")
    
    pending_evaluations_count = models.IntegerField(default=0, help_text="Number of pending evaluation reviews")
    
    fte_conversion_status = models.CharField(
        max_length=20,
        choices=FTEConversionStatus.choices,
        default=FTEConversionStatus.UNDER_REVIEW
    )
    
    closure_formalities_completed = models.BooleanField(default=False, help_text="Whether exit formalities are complete")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.full_name} (LWD: {self.lwd})"

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        old_lwd = None
        if not is_new:
            try:
                orig = InternProfile.objects.get(pk=self.pk)
                old_lwd = orig.lwd
            except InternProfile.DoesNotExist:
                pass

        super().save(*args, **kwargs)

        # Trigger schedule sync if new record or LWD changed
        if is_new or (old_lwd and old_lwd != self.lwd):
            from notifications.services.scheduler import sync_intern_lwd_schedules
            sync_intern_lwd_schedules(self, old_lwd=old_lwd)
