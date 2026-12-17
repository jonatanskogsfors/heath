from heath import exceptions
from heath.folder import LedgerFolder
from heath.ledger import Ledger
from heath.month import Month


def load_ledger(ledger_folder: LedgerFolder) -> Ledger:
    ledger = Ledger()
    if ledger_folder.projects:
        ledger.parse_projects(ledger_folder.projects.content)

    for year_file in ledger_folder.years:
        ledger.parse_year(year_file.year, year_file.content)

    for month_file in ledger_folder.ordered_months:
        try:
            ledger.parse_month(month_file.year, month_file.month, month_file.content)
        except exceptions.HeathError as e:
            raise exceptions.LedgerParseError(
                "Could not parse ledger.", month_file=month_file, cause=str(e)
            ) from e
    return ledger


def save_month(folder: LedgerFolder, month: Month):
    serialized_month = month.serialize()
    if month_file := folder.get_month(month.month, month.year):
        if serialized_month != month_file.content:
            month_file.write(serialized_month)
    else:
        folder.next_month.write(serialized_month)
