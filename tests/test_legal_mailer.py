from src.legal_mailer import MatterIntake, plan_matter_delivery


def test_deadline_creates_follow_up_decision() -> None:
    matter = MatterIntake("MAT-7", "client@example.org", "Ari", "2026-12-01")
    plan = plan_matter_delivery(matter)
    assert plan.follow_up is True
    assert "MAT-7" in plan.subject
    assert "2026-12-01" in plan.body


def test_missing_deadline_does_not_schedule_follow_up() -> None:
    matter = MatterIntake("MAT-8", "client@example.org", "Ari", " ")
    assert plan_matter_delivery(matter).follow_up is False
