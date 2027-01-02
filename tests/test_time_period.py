import datetime
from unittest.mock import patch

import pytest

from heath.day import Day
from heath.project import Project
from heath.shift import Shift
from heath.time_period import TimePeriod, lossless_round
from tests.utilities import (
    given_all_day_project_on_date,
    given_completed_day_for_date,
    given_completed_shift_for_project_between_times,
)


@pytest.mark.parametrize(
    "shift_date, expected_balance",
    (
        (datetime.date(2026, 3, 14), ("+", datetime.timedelta(hours=2))),  # Saturday
        (datetime.date(2026, 3, 15), ("+", datetime.timedelta(hours=2))),  # Sunday
        (datetime.date(2026, 3, 16), ("-", datetime.timedelta(hours=6))),  # Monday
    ),
)
def test_balance_only_expects_eight_hours_on_weekdays(shift_date, expected_balance):
    friday = given_completed_day_for_date(datetime.date(2026, 3, 13))
    short_day = Day(shift_date)
    start = datetime.datetime.combine(shift_date, datetime.time(9))
    short_day.add_shift(
        given_completed_shift_for_project_between_times(
            Project("Project"), start, start + datetime.timedelta(hours=2)
        )
    )

    period = SimpleTimePeriod([friday, short_day])
    assert period.worked_hours == datetime.timedelta(hours=10)
    assert period.balance == expected_balance


@pytest.mark.parametrize(
    "date, previous_hours, sign, day_balance, in_phase",
    (
        (datetime.date(2026, 3, 13), 7, "-", "-5:00", "18:00"),  # Friday
        (datetime.date(2026, 3, 14), 7, "-", "+3:00", "10:00"),  # Saturday
        (datetime.date(2026, 3, 15), 9, "+", "+3:00", "8:00"),  # Sunday
    ),
)
def test_active_day_overview_uses_completed_days_for_week_balance(
    date, previous_hours, sign, day_balance, in_phase
):
    project = Project("Project")
    thursday = Day(datetime.date(2026, 3, 12))
    today = Day(date)
    for day, hours in ((thursday, previous_hours), (today, 2)):
        start = datetime.datetime.combine(day.date, datetime.time(9))
        day.add_shift(
            given_completed_shift_for_project_between_times(
                project, start, start + datetime.timedelta(hours=hours)
            )
        )

    active = Shift(Project("Ongoing"), date)
    active.start(datetime.datetime.combine(date, datetime.time(11)))
    today.add_shift(active)
    period = SimpleTimePeriod([thursday, today])
    assert period.worked_hours == datetime.timedelta(hours=previous_hours + 2)
    week_balance = period.balance
    assert week_balance == (sign, datetime.timedelta(hours=1))

    # Fix the clock and isolate the platform-specific strftime formats.
    with (
        patch("heath.day.datetime", wraps=datetime) as clock,
        patch.object(today, "date", wraps=date) as header_date,
        patch("heath.day.pretty_time", lambda t: f"{t.hour}:{t.minute:02}"),
    ):
        clock.datetime.now.return_value = datetime.datetime.combine(
            date, datetime.time(12)
        )
        header_date.strftime.return_value = date.isoformat()
        overview = " ".join(today.overview(week_balance).split())

    assert f"Arbetade timmar 3:00 ({day_balance})" in overview
    assert "8 timmar 17:00" in overview
    assert f"I fas med veckan {in_phase}" in overview


def test_get_project_durations_for_time_period():
    # Given two sequential days
    given_day_1 = Day(datetime.date(2023, 9, 5))
    given_day_2 = Day(datetime.date(2023, 9, 6))

    # Given two projects
    given_project_1 = Project("Project 1")
    given_project_2 = Project("Project 2")

    # Given the first day has completed shifts
    given_day_1.add_shift(
        given_completed_shift_for_project_between_times(
            given_project_1,
            datetime.datetime(2023, 9, 5, 9),
            datetime.datetime(2023, 9, 5, 17),
        ),
    )
    expected_duration_project_1_date_1 = datetime.timedelta(hours=8)

    # Given the second day has completed shifts in both of the projects
    given_day_2.add_shift(
        given_completed_shift_for_project_between_times(
            given_project_2,
            datetime.datetime(2023, 9, 6, 8, 30),
            datetime.datetime(2023, 9, 6, 11),
        ),
    )

    given_day_2.add_shift(
        given_completed_shift_for_project_between_times(
            given_project_1,
            datetime.datetime(2023, 9, 6, 11),
            datetime.datetime(2023, 9, 6, 15),
        ),
    )

    given_day_2.add_shift(
        given_completed_shift_for_project_between_times(
            given_project_2,
            datetime.datetime(2023, 9, 6, 15),
            datetime.datetime(2023, 9, 6, 16, 45),
        ),
    )

    expected_duration_project_1_date_2 = datetime.timedelta(hours=4)
    expected_duration_project_2_date_2 = datetime.timedelta(hours=4, minutes=15)

    # Given a time period with the days
    given_time_period = SimpleTimePeriod([given_day_1, given_day_2])

    # When calling project_durations
    project_durations = given_time_period.project_durations()

    # Then the project_durations has the two project
    assert len(project_durations) == 2
    assert given_project_1.key in project_durations
    assert given_project_2.key in project_durations

    # And the first project has both dates
    assert len(project_durations[given_project_1.key]) == 2
    assert given_day_1.date in project_durations[given_project_1.key]
    assert given_day_2.date in project_durations[given_project_1.key]

    # And the second project has one date
    assert len(project_durations[given_project_2.key]) == 1
    assert given_day_2.date in project_durations[given_project_2.key]

    # And each entry has the expected duration
    assert (
        project_durations[given_project_1.key][given_day_1.date]
        == expected_duration_project_1_date_1
    )
    assert (
        project_durations[given_project_1.key][given_day_2.date]
        == expected_duration_project_1_date_2
    )
    assert (
        project_durations[given_project_2.key][given_day_2.date]
        == expected_duration_project_2_date_2
    )


@pytest.mark.parametrize(
    "given_durations, expected_durations",
    (
        ({}, {}),
        (
            {datetime.date(2023, 9, 6): datetime.timedelta(hours=8)},
            {datetime.date(2023, 9, 6): datetime.timedelta(hours=8)},
        ),
        (
            {
                datetime.date(2023, 9, 6): datetime.timedelta(hours=8),
                datetime.date(2023, 9, 7): datetime.timedelta(hours=8, minutes=30),
            },
            {
                datetime.date(2023, 9, 6): datetime.timedelta(hours=8),
                datetime.date(2023, 9, 7): datetime.timedelta(hours=8, minutes=30),
            },
        ),
        (
            # Round up biggest value even if it would round up on its own
            {
                datetime.date(2023, 9, 4): datetime.timedelta(hours=8, minutes=5),
                datetime.date(2023, 9, 5): datetime.timedelta(hours=8, minutes=5),
                datetime.date(2023, 9, 6): datetime.timedelta(hours=8, minutes=10),
                datetime.date(2023, 9, 7): datetime.timedelta(hours=8, minutes=5),
                datetime.date(2023, 9, 8): datetime.timedelta(hours=8, minutes=5),
            },
            {
                datetime.date(2023, 9, 4): datetime.timedelta(hours=8),
                datetime.date(2023, 9, 5): datetime.timedelta(hours=8),
                datetime.date(2023, 9, 6): datetime.timedelta(hours=8, minutes=30),
                datetime.date(2023, 9, 7): datetime.timedelta(hours=8),
                datetime.date(2023, 9, 8): datetime.timedelta(hours=8),
            },
        ),
        (
            # Round up latest value even if earlier values have same remainder
            {
                datetime.date(2023, 9, 4): datetime.timedelta(hours=8, minutes=10),
                datetime.date(2023, 9, 5): datetime.timedelta(hours=8, minutes=10),
                datetime.date(2023, 9, 6): datetime.timedelta(hours=8, minutes=10),
            },
            {
                datetime.date(2023, 9, 4): datetime.timedelta(hours=8),
                datetime.date(2023, 9, 5): datetime.timedelta(hours=8),
                datetime.date(2023, 9, 6): datetime.timedelta(hours=8, minutes=30),
            },
        ),
        (
            # *:15 and *:45 are handled equaly.
            {
                datetime.date(2023, 9, 4): datetime.timedelta(hours=7, minutes=45),
                datetime.date(2023, 9, 5): datetime.timedelta(hours=8, minutes=15),
                datetime.date(2023, 9, 6): datetime.timedelta(hours=7, minutes=45),
                datetime.date(2023, 9, 7): datetime.timedelta(hours=8, minutes=15),
            },
            {
                datetime.date(2023, 9, 4): datetime.timedelta(hours=7, minutes=30),
                datetime.date(2023, 9, 5): datetime.timedelta(hours=8, minutes=00),
                datetime.date(2023, 9, 6): datetime.timedelta(hours=8, minutes=00),
                datetime.date(2023, 9, 7): datetime.timedelta(hours=8, minutes=30),
            },
        ),
        (
            # Smaller values might become zero.
            {
                datetime.date(2023, 9, 4): datetime.timedelta(hours=0, minutes=20),
                datetime.date(2023, 9, 5): datetime.timedelta(hours=8, minutes=20),
                datetime.date(2023, 9, 6): datetime.timedelta(hours=8, minutes=25),
                datetime.date(2023, 9, 7): datetime.timedelta(hours=8, minutes=25),
            },
            {
                datetime.date(2023, 9, 4): datetime.timedelta(),
                datetime.date(2023, 9, 5): datetime.timedelta(hours=8, minutes=30),
                datetime.date(2023, 9, 6): datetime.timedelta(hours=8, minutes=30),
                datetime.date(2023, 9, 7): datetime.timedelta(hours=8, minutes=30),
            },
        ),
    ),
)
def test_lossless_round_on_compliant_data(given_durations, expected_durations):
    # Given durations
    # When using lossless_round
    rounded_durations = lossless_round(given_durations)

    # Then the result should have the same total duration as the input
    assert sum(rounded_durations.values(), datetime.timedelta()) == sum(
        given_durations.values(), datetime.timedelta()
    )

    # And the result should match the expexted durations
    assert rounded_durations == expected_durations


@pytest.mark.parametrize(
    "given_durations",
    (
        {
            datetime.date(2023, 9, 6): datetime.timedelta(hours=8, minutes=35)
        },  # Single day, not even half hours
        {
            datetime.date(2023, 9, 6): datetime.timedelta(
                hours=8, minutes=20
            ),  # Multiple days, not even half hours
            datetime.date(2023, 9, 7): datetime.timedelta(hours=7, minutes=25),
            datetime.date(2023, 9, 7): datetime.timedelta(hours=8, minutes=20),
        },
    ),
)
def test_lossless_round_on_non_compliant_data_returns_input_unchanged(given_durations):
    # Given durations
    # When using lossless_round
    rounded_durations = lossless_round(given_durations)

    # Then the input is returned
    assert rounded_durations == given_durations


def test_lossless_round_should_not_raise_on_all_day_projects():
    # Given an all day project and a regular project
    given_all_day_project = Project("AllDayProject", all_day=True)
    given_regular_project = Project("RegularProject")

    # Given two sequential dates
    given_date_1 = datetime.date(2023, 9, 5)
    given_date_2 = datetime.date(2023, 9, 6)

    # Given the first day has the all day project
    day_1 = given_all_day_project_on_date(given_date_1, given_all_day_project)

    # Given the second day has completed shift with the regular project
    day_2 = given_completed_day_for_date(given_date_2, given_regular_project)

    # Given a time period with the two days
    given_time_period = SimpleTimePeriod([day_1, day_2])

    # When requesting a report by project, using lossless round
    report = given_time_period.report(by_project=True, round_project_durations=True)

    # Then the function should not raise and return something
    assert report


class SimpleTimePeriod(TimePeriod):
    def __init__(self, days: list):
        super().__init__()
        self._days = days
