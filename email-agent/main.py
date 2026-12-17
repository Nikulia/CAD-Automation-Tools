import sys
from agent.config import AgentConfig, WorkScheduleGuard
from agent.orchestrator import EmailTriageAgent
from agent.notifier import TelegramNotifier


def main() -> None:
    """Application entry point: validates schedule constraints and triggers the agent."""
    config = AgentConfig.from_env()
    schedule_guard = WorkScheduleGuard(
        timezone_str=config.timezone,
        start_hour=config.work_start_hour,
        end_hour=config.work_end_hour,
    )
    # Capture a single consistent timestamp for the entire execution cycle
    current_time = schedule_guard.now()

    if not schedule_guard.is_working_time(current_time):
        print("Outside working hours. Skipping execution.")
        sys.exit(0)

    if schedule_guard.is_report_day(current_time):
        notifier = TelegramNotifier(
            bot_token=config.telegram_token,
            chat_id=config.telegram_chat_id,
        )
        notifier.notify_report_reminder()
        print("[REMINDER SENT] Report notification dispatched.")

    agent = EmailTriageAgent(config)
    agent.run()


if __name__ == "__main__":
    main()
