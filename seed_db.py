import os
import sys
import django
from datetime import date, timedelta

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'intern_pulse.settings')
django.setup()

from interns.models import InternProfile, InternshipStatus, FTEConversionStatus
from notifications.models import NotificationRecord, NotificationSchedule, NotificationAuditLog
from notifications.agent.runner import AutonomousAgentDaemon

def seed():
    print("[+] Cleaning up old demo data...")
    NotificationAuditLog.objects.all().delete()
    NotificationRecord.objects.all().delete()
    NotificationSchedule.objects.all().delete()
    InternProfile.objects.all().delete()

    today = date.today()

    interns_data = [
        {
            "full_name": "Sabarinathan MB",
            "email": "sabarinathan.mb@company.com",
            "department": "Core Engineering",
            "reporting_manager_name": "Ajeeth",
            "reporting_manager_email": "ajeeth@company.com",
            "talent_manager_name": "Meera Joshi",
            "talent_manager_email": "meera.j@company.com",
            "start_date": today - timedelta(days=76),
            "lwd": today + timedelta(days=14),
            "internship_status": InternshipStatus.ACTIVE,
            "task_progress_percentage": 85,
            "current_task_summary": "Distributed Cache Optimization & Microservice Refactoring",
            "pending_evaluations_count": 1,
            "fte_conversion_status": FTEConversionStatus.UNDER_REVIEW,
            "closure_formalities_completed": False
        },
        {
            "full_name": "Rithysh Kumar",
            "email": "rithysh.kumar@company.com",
            "department": "Data Science & AI",
            "reporting_manager_name": "Ajeeth",
            "reporting_manager_email": "ajeeth@company.com",
            "talent_manager_name": "Meera Joshi",
            "talent_manager_email": "meera.j@company.com",
            "start_date": today - timedelta(days=83),
            "lwd": today + timedelta(days=7),
            "internship_status": InternshipStatus.ACTIVE,
            "task_progress_percentage": 94,
            "current_task_summary": "Customer Churn Prediction Model & Feature Store Integration",
            "pending_evaluations_count": 0,
            "fte_conversion_status": FTEConversionStatus.APPROVED,
            "closure_formalities_completed": False
        },
        {
            "full_name": "Siddesh",
            "email": "siddesh@company.com",
            "department": "Product Management",
            "reporting_manager_name": "Ajeeth",
            "reporting_manager_email": "ajeeth@company.com",
            "talent_manager_name": "Kabir Mehta",
            "talent_manager_email": "kabir.m@company.com",
            "start_date": today - timedelta(days=89),
            "lwd": today + timedelta(days=1),
            "internship_status": InternshipStatus.ACTIVE,
            "task_progress_percentage": 78,
            "current_task_summary": "Q4 Feature Roadmap Definition & Competitor Benchmarking",
            "pending_evaluations_count": 2,
            "fte_conversion_status": FTEConversionStatus.UNDER_REVIEW,
            "closure_formalities_completed": False
        },
        {
            "full_name": "Rajavel",
            "email": "rajavel@company.com",
            "department": "UI/UX Design",
            "reporting_manager_name": "Ajeeth",
            "reporting_manager_email": "ajeeth@company.com",
            "talent_manager_name": "Kabir Mehta",
            "talent_manager_email": "kabir.m@company.com",
            "start_date": today - timedelta(days=90),
            "lwd": today,
            "internship_status": InternshipStatus.ACTIVE,
            "task_progress_percentage": 100,
            "current_task_summary": "Design System 2.0 Component Library & Dark Mode Guidelines",
            "pending_evaluations_count": 0,
            "fte_conversion_status": FTEConversionStatus.APPROVED,
            "closure_formalities_completed": False
        },
        {
            "full_name": "Dhivakar",
            "email": "dhivakar@company.com",
            "department": "Cloud & Infrastructure",
            "reporting_manager_name": "Ajeeth",
            "reporting_manager_email": "ajeeth@company.com",
            "talent_manager_name": "Meera Joshi",
            "talent_manager_email": "meera.j@company.com",
            "start_date": today - timedelta(days=60),
            "lwd": today + timedelta(days=30),
            "internship_status": InternshipStatus.ACTIVE,
            "task_progress_percentage": 45,
            "current_task_summary": "Kubernetes Cluster Auto-scaling & CI/CD Pipeline Optimization",
            "pending_evaluations_count": 1,
            "fte_conversion_status": FTEConversionStatus.UNDER_REVIEW,
            "closure_formalities_completed": False
        },
        {
            "full_name": "Kamal",
            "email": "kamal@company.com",
            "department": "DevOps & Security",
            "reporting_manager_name": "Ajeeth",
            "reporting_manager_email": "ajeeth@company.com",
            "talent_manager_name": "Kabir Mehta",
            "talent_manager_email": "kabir.m@company.com",
            "start_date": today - timedelta(days=95),
            "lwd": today - timedelta(days=3),
            "internship_status": InternshipStatus.COMPLETED,
            "task_progress_percentage": 100,
            "current_task_summary": "SOC2 Compliance Audit Readiness & IAM Role Automation",
            "pending_evaluations_count": 0,
            "fte_conversion_status": FTEConversionStatus.NOT_APPLICABLE,
            "closure_formalities_completed": False
        }
    ]

    for data in interns_data:
        intern = InternProfile.objects.create(**data)
        print(f"[OK] Created Intern: {intern.full_name} (LWD: {intern.lwd})")

    print("\n[+] Executing Autonomous Agent Cycle...")
    daemon = AutonomousAgentDaemon()
    summary = daemon.run_autonomous_agent_cycle(reference_date=today)
    print(f"[OK] Seed complete! Cycle summary: {summary}")

if __name__ == '__main__':
    seed()
