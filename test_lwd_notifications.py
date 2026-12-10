from datetime import date, timedelta
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status

from interns.models import InternProfile, InternshipStatus, FTEConversionStatus
from notifications.models import (
    NotificationSchedule,
    NotificationRecord,
    NotificationAuditLog,
    MilestoneStage,
    NotificationState,
    AuditEventType
)
from notifications.services.scheduler import trigger_due_milestone_notifications


class InternLWDNotificationTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.today = date(2026, 9, 11)
        self.initial_lwd = self.today + timedelta(days=30)  # LWD in 30 days

        self.intern = InternProfile.objects.create(
            full_name="Alex Johnson",
            email="alex.johnson@example.com",
            department="Software Engineering",
            reporting_manager_name="Sarah Connor",
            reporting_manager_email="sarah.connor@example.com",
            talent_manager_name="TM Team",
            talent_manager_email="tm@example.com",
            start_date=date(2026, 3, 11),
            lwd=self.initial_lwd,
            internship_status=InternshipStatus.ACTIVE,
            task_progress_percentage=75,
            current_task_summary="Building notification service module",
            pending_evaluations_count=1,
            fte_conversion_status=FTEConversionStatus.UNDER_REVIEW,
            closure_formalities_completed=False
        )

    def test_milestone_schedule_generation_on_creation(self):
        """
        Verify that creating an InternProfile automatically generates 6 milestone notification schedules.
        """
        schedules = NotificationSchedule.objects.filter(intern=self.intern)
        self.assertEqual(schedules.count(), 6)

        thirty_day_schedule = schedules.get(milestone_stage=MilestoneStage.THIRTY_DAYS)
        self.assertEqual(thirty_day_schedule.scheduled_date, self.initial_lwd - timedelta(days=30))
        self.assertEqual(thirty_day_schedule.scheduled_date, self.today)

        lwd_day_schedule = schedules.get(milestone_stage=MilestoneStage.LWD_DAY)
        self.assertEqual(lwd_day_schedule.scheduled_date, self.initial_lwd)

        post_lwd_schedule = schedules.get(milestone_stage=MilestoneStage.POST_LWD)
        self.assertEqual(post_lwd_schedule.scheduled_date, self.initial_lwd + timedelta(days=1))

    def test_recalculate_schedules_on_lwd_change(self):
        """
        Verify that changing an intern's LWD automatically updates unsent schedule target dates
        and creates audit logs.
        """
        new_lwd = self.today + timedelta(days=45)
        self.intern.lwd = new_lwd
        self.intern.save()

        schedules = NotificationSchedule.objects.filter(intern=self.intern)
        thirty_day_schedule = schedules.get(milestone_stage=MilestoneStage.THIRTY_DAYS)
        self.assertEqual(thirty_day_schedule.scheduled_date, new_lwd - timedelta(days=30))

        # Check Audit Log for Reschedule Event
        reschedule_logs = NotificationAuditLog.objects.filter(
            intern=self.intern,
            event_type=AuditEventType.RESCHEDULED
        )
        self.assertTrue(reschedule_logs.exists())

    def test_rich_notification_payload_and_trigger(self):
        """
        Verify that triggering notifications generates rich payloads containing all required fields:
        name, LWD, days remaining, status, task progress, pending eval, FTE status, recommended action.
        """
        res = trigger_due_milestone_notifications(current_date=self.today)
        self.assertEqual(res["triggered"], 1)

        # Check Notification Record created for manager
        record = NotificationRecord.objects.get(
            intern=self.intern,
            milestone_stage=MilestoneStage.THIRTY_DAYS,
            recipient_role='Reporting Manager'
        )

        payload = record.content_payload
        self.assertEqual(payload["intern_name"], "Alex Johnson")
        self.assertEqual(payload["lwd"], self.initial_lwd.isoformat())
        self.assertEqual(payload["days_remaining"], 30)
        self.assertEqual(payload["current_internship_status"], "ACTIVE")
        self.assertEqual(payload["current_task_progress_percentage"], 75)
        self.assertEqual(payload["pending_evaluations_count"], 1)
        self.assertEqual(payload["fte_conversion_status"], "UNDER_REVIEW")
        self.assertIn("LWD planning meeting", payload["recommended_next_action"])

    def test_deduplication(self):
        """
        Verify that running the scheduler multiple times on the same date does NOT produce duplicate notifications.
        """
        res1 = trigger_due_milestone_notifications(current_date=self.today)
        self.assertEqual(res1["triggered"], 1)

        records_before = NotificationRecord.objects.filter(intern=self.intern).count()

        # Run again on same date
        res2 = trigger_due_milestone_notifications(current_date=self.today)
        records_after = NotificationRecord.objects.filter(intern=self.intern).count()

        self.assertEqual(records_before, records_after)
        self.assertTrue(
            NotificationAuditLog.objects.filter(
                intern=self.intern,
                event_type=AuditEventType.DEDUPLICATED_SKIP
            ).exists()
        )

    def test_manager_acknowledge_workflow(self):
        """
        Verify Manager can acknowledge a notification via API.
        """
        trigger_due_milestone_notifications(current_date=self.today)
        record = NotificationRecord.objects.get(intern=self.intern, milestone_stage=MilestoneStage.THIRTY_DAYS, recipient_role='Reporting Manager')

        url = f"/api/notifications/records/{record.id}/acknowledge/"
        response = self.client.post(url, {"manager_notes": "Reviewed and scheduled sync meeting."})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        record.refresh_from_db()
        self.assertEqual(record.state, NotificationState.ACKNOWLEDGED)
        self.assertIsNotNone(record.acknowledged_at)
        self.assertIn("Reviewed and scheduled sync meeting", record.manager_notes)

        # Audit check
        self.assertTrue(
            NotificationAuditLog.objects.filter(
                notification=record,
                event_type=AuditEventType.ACKNOWLEDGED
            ).exists()
        )

    def test_manager_snooze_workflow(self):
        """
        Verify Manager can snooze a notification for N days.
        """
        trigger_due_milestone_notifications(current_date=self.today)
        record = NotificationRecord.objects.get(intern=self.intern, milestone_stage=MilestoneStage.THIRTY_DAYS, recipient_role='Reporting Manager')

        url = f"/api/notifications/records/{record.id}/snooze/"
        response = self.client.post(url, {"snooze_days": 5, "manager_notes": "Will review next week."})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        record.refresh_from_db()
        self.assertEqual(record.state, NotificationState.SNOOZED)
        self.assertEqual(record.snoozed_until, date.today() + timedelta(days=5))

        # Audit check
        self.assertTrue(
            NotificationAuditLog.objects.filter(
                notification=record,
                event_type=AuditEventType.SNOOZED
            ).exists()
        )

    def test_manager_resolve_workflow(self):
        """
        Verify Manager can resolve a notification.
        """
        trigger_due_milestone_notifications(current_date=self.today)
        record = NotificationRecord.objects.get(intern=self.intern, milestone_stage=MilestoneStage.THIRTY_DAYS, recipient_role='Reporting Manager')

        url = f"/api/notifications/records/{record.id}/resolve/"
        response = self.client.post(url, {"manager_notes": "All planning completed."})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        record.refresh_from_db()
        self.assertEqual(record.state, NotificationState.RESOLVED)
        self.assertIsNotNone(record.resolved_at)

        # Audit check
        self.assertTrue(
            NotificationAuditLog.objects.filter(
                notification=record,
                event_type=AuditEventType.RESOLVED
            ).exists()
        )
