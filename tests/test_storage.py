import datetime

from heath.folder import LedgerFolder
from heath.month import Month
from heath.project import Project
from heath.storage import load_ledger, save_month
from tests.utilities import given_completed_day_for_date, given_completed_month


def test_save_previous_month_does_not_overwrite_current_month(tmp_path):
    # Given two months that share week for their last and first days respectively
    given_previous_month_file = tmp_path / "2026-11.txt"
    given_previous_month = given_completed_month(2026, 11)
    given_previous_month_file.write_text(given_previous_month.serialize())

    given_current_month_file = tmp_path / "2026-12.txt"
    given_current_month = Month(2026, 12)
    given_current_month.add_day(given_completed_day_for_date(datetime.date(2026, 12, 1)))
    given_current_month_file.write_text(given_current_month.serialize())

    # Given a projects file with any used projects
    (tmp_path / "projects.cfg").write_text(
        Project.to_configuration_string(
            given_previous_month.projects + given_current_month.projects
        )
    )

    # Given a Ledger than knows about the two months
    given_folder = LedgerFolder(tmp_path)
    given_ledger = load_ledger(given_folder)

    # Given a comment is added to the last day of the previous month
    given_comment = "This is a very specific comment. Refrigerator"
    given_ledger.get_day(30, 11, 2026).comment = given_comment

    # Given the contents of the current month is stored
    current_file_content_before_save = given_current_month_file.read_bytes()

    # When saving the previous month
    save_month(given_folder, given_ledger.get_month(11, 2026))

    # Then the change is written to that month's file
    assert f"# {given_comment}" in given_previous_month_file.read_text()

    # And the current month is left untouched
    assert given_current_month_file.read_bytes() == current_file_content_before_save
