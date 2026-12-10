from datetime import date, timedelta
from io import StringIO
from django.test import TestCase
from django.core.management import call_command
from rest_framework.test import APIClient
from rest_framework import status

from interns.models import InternProfile, InternshipStatus, FTEConversionStatus
from notifications.models import (
    NotificationRecord,
    NotificationState,
    NotificationAuditLog,
    MilestoneStage,
    AuditEventType
)
from notifications.agent.runner import AutonomousAgentDaemon
from notifications.agent.llm_engine import synthesize_agent_insights, calculate_offboarding_risk


class AutonomousAgentTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.today = date(2026, 9, 11)
        self.lwd = self.today + timedelta(days=7)  # 7 days remaining

        self.intern = InternProfile.objects.create(
            full_name="Taylor Swift",
            email="taylor.swift@example.com",
            department="Product Design",
            reporting_manager_name="Manager John",
            reporting_manager_email="john@example.com",
            talent_manager_name="TM Lead",
            talent_manager_email="tm.lead@example.com",
            start_date=date(2026, 3, 11),
            lwd=self.lwd,
            internship_status=InternshipStatus.ACTIVE,
            task_progress_percentage=80,
            current_task_summary="Designing mobile offboarding UI",
            pending_evaluations_count=2,
            fte_conversion_status=FTEConversionStatus.UNDER_REVIEW,
            closure_formalities_completed=False
        )

    def test_llm_intelligence_synthesis(self):
        """
        Verify that LLM engine computes correct risk level and natural language executive summaries.
        """
        risk_eval = calculate_offboarding_risk(self.intern, days_remaining=7)
        self.assertEqual(risk_eval["risk_level"], "HIGH")  # 2 pending evals with <= 14 days left

        payload = {
            "days_remaining": 7,
            "current_task_summary": "Designing mobile UI",
            "recommended_next_action": "Complete pending evaluations and finalize FTE decision."
        }
        insights = synthesize_agent_insights(self.intern, MilestoneStage.SEVEN_DAYS, payload)

        self.assertIn("Agent Analysis", insights["executive_summary"])
        self.assertIn("HIGH Risk", insights["email_subject"])
        self.assertIn("Taylor Swift", insights["email_body"])
        self.assertIn("webhook_card", insights)

    def test_autonomous_agent_cycle_execution(self):
        """
        Verify that AutonomousAgentDaemon completes a full cycle:
        milestone triggering -> LLM enrichment -> multi-channel dispatch -> snooze reset -> post-LWD audit.
        """
        daemon = AutonomousAgentDaemon()
        # Run cycle for 7 days before LWD date
        cycle_summary = daemon.run_autonomous_agent_cycle(reference_date=self.lwd - timedelta(days=7))

        self.assertGreaterEqual(cycle_summary["milestone_triggers"]["triggered"], 1)
        self.assertGreaterEqual(cycle_summary["llm_insights_synthesized"], 1)

        record = NotificationRecord.objects.get(intern=self.intern, milestone_stage=MilestoneStage.SEVEN_DAYS, recipient_role='Reporting Manager')
        self.assertIsNotNone(record.content_payload.get("executive_summary"))

    def test_snooze_expiration_auto_reset(self):
        """
        Verify that the agent daemon automatically resets expired snoozed reminders to PENDING.
        """
        record = NotificationRecord.objects.create(
            intern=self.intern,
            recipient_email=self.intern.reporting_manager_email,
            milestone_stage=MilestoneStage.THIRTY_DAYS,
            title="Snoozed Reminder",
            content_payload={},
            state=NotificationState.SNOOZED,
            snoozed_until=self.today - timedelta(days=1)  # Expired yesterday
        )

        daemon = AutonomousAgentDaemon()
        reset_count = daemon.process_expired_snoozes(current_date=self.today)

        self.assertEqual(reset_count, 1)
        record.refresh_from_db()
        self.assertEqual(record.state, NotificationState.PENDING)
        self.assertIn("Snooze period expired", record.manager_notes)

    def test_post_lwd_closure_audit(self):
        """
        Verify that post-LWD compliance agent flags interns past LWD with pending closure formalities.
        """
        self.intern.lwd = self.today - timedelta(days=2)
        self.intern.closure_formalities_completed = False
        self.intern.save()

        daemon = AutonomousAgentDaemon()
        audit_count = daemon.run_post_lwd_closure_audits(current_date=self.today)

        self.assertEqual(audit_count, 1)
        self.assertTrue(
            NotificationAuditLog.objects.filter(
                intern=self.intern,
                actor='Post-LWD Compliance Agent'
            ).exists()
        )

    def test_agent_cli_command(self):
        """
        Verify python manage.py run_agent --once management command execution.
        """
        out = StringIO()
        call_command('run_agent', '--once', stdout=out)
        output_str = out.getvalue()

        self.assertIn("Starting Autonomous Intern LWD AI Agent Daemon", output_str)
        self.assertIn("Single Agent Cycle Completed", output_str)

    def test_agent_status_api_endpoint(self):
        """
        Verify telemetry API GET /api/notifications/agent/status/ and POST /run_cycle/
        """
        response = self.client.get("/api/notifications/agent/status/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["agent_status"], "ACTIVE_ONLINE")
        self.assertIn("metrics", response.data)

        # Test POST run_cycle
        post_response = self.client.post("/api/notifications/agent/status/run_cycle/")
        self.assertEqual(post_response.status_code, status.HTTP_200_OK)
        self.assertEqual(post_response.data["status"], "Autonomous Agent Cycle Executed")
