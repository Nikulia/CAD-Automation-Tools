import os
import datetime
import calendar
from dataclasses import dataclass, field
from typing import List
import pytz


@dataclass
class AgentConfig:
    """Configuration container loaded securely from environment variables.

    Attributes:
        yandex_email: Target Yandex email address.
        yandex_password: IMAP application-specific password.
        gemini_api_key: API key for Google Gemini LLM.
        telegram_token: Bot token obtained from @BotFather.
        telegram_chat_id: Numeric Telegram user ID for receiving alerts.
        user_name: User's primary name and informal aliases for context matching.
        timezone: IANA timezone string for schedule enforcement.
        work_start_hour: Start of the working day (24-hour format, inclusive).
        work_end_hour: End of the working day (24-hour format, exclusive).
        priority_colleagues: List of email addresses belonging to management or key teammates.
    """
    yandex_email: str
    yandex_password: str
    gemini_api_key: str
    telegram_token: str
    telegram_chat_id: str
    user_name: str = "Andrey"
    timezone: str = "Asia/Tbilisi"
    work_start_hour: int = 9
    work_end_hour: int = 19
    priority_colleagues: List[str] = field(default_factory=list)

    @classmethod
    def from_env(cls) -> "AgentConfig":
        """Factory method to instantiate configuration from OS environment variables.

        Raises:
            KeyError: If any mandatory environment secret is missing.
        """
        # Parse comma-separated colleague emails into a clean list
        colleagues_raw = os.environ.get("PRIORITY_COLLEAGUES", "")
        colleagues = [c.strip() for c in colleagues_raw.split(",") if c.strip()]

        return cls(
            yandex_email=os.environ["YANDEX_EMAIL"],
            yandex_password=os.environ["YANDEX_APP_PASSWORD"],
            gemini_api_key=os.environ["GEMINI_API_KEY"],
            telegram_token=os.environ["TELEGRAM_BOT_TOKEN"],
            telegram_chat_id=os.environ["TELEGRAM_CHAT_ID"],
            user_name=os.environ.get("USER_NAME", "Andrey"),
            timezone=os.environ.get("TIMEZONE", "Asia/Tbilisi"),
            priority_colleagues=colleagues,
        )


class WorkScheduleGuard:
    """Ensures the agent executes strictly during defined working hours."""

    def __init__(self, timezone_str: str, start_hour: int, end_hour: int):
        """Initializes the schedule guard with timezone and hour boundaries."""
        self.tz = pytz.timezone(timezone_str)
        self.start_hour = start_hour
        self.end_hour = end_hour

    def now(self) -> datetime.datetime:
        """Returns the current timezone-aware datetime snapshot."""
        return datetime.datetime.now(self.tz)

    def _resolve_time(self, current_time: Optional[datetime.datetime]) -> datetime.datetime:
        """Uses the provided time snapshot or falls back to the current time."""
        return current_time if current_time is not None else self.now()

    def is_working_time(self, current_time: Optional[datetime.datetime] = None) -> bool:
        """Checks if the given (or current) time falls within Monday–Friday working hours.

        Returns:
            True if it is a weekday and within working hours, False otherwise.
        """
        dt = self._resolve_time(current_time)
        is_weekday = dt.weekday() < 5
        is_work_hour = self.start_hour <= dt.hour < self.end_hour
        return is_weekday and is_work_hour

    @staticmethod
    def _adjust_to_previous_workday(target_date: datetime.date) -> datetime.date:
        """Moves a date backward to Friday if it falls on Saturday (5) or Sunday (6)."""
        if target_date.weekday() == 5: # Saturday -> Friday
            return target_date - datetime.timedelta(days=1)
        elif target_date.weekday() == 6: # Sunday -> Friday
            return target_date - datetime.timedelta(days=2)
        return target_date

    def is_report_day(self, current_time: Optional[datetime.datetime] = None) -> bool:
        """Checks if the given (or current) date is a mid-month or month-end reporting workday."""
        dt = self._resolve_time(current_time)
        today = dt.date()

        # 1. Mid-month target (15th) adjusted for weekends
        mid_month_target = self._adjust_to_previous_workday(today.replace(day=15))

        # 2. Month-end target (last day of month) adjusted for weekends
        last_day_num = calendar.monthrange(today.year, today.month)[1]
        end_month_target = self._adjust_to_previous_workday(today.replace(day=last_day_num))

        return today in (mid_month_target, end_month_target)

