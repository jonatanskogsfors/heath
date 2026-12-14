import datetime
import locale
import sys
from collections.abc import Callable
from pathlib import Path

import click
import git
from tabulate import tabulate

from heath import completions, exceptions, time_utils
from heath.config import Config
from heath.day import Day
from heath.exceptions import ProjectError
from heath.folder import LedgerFolder
from heath.ledger import Ledger
from heath.project import Project
from heath.shift import Shift
from heath.time_period import CustomTimePeriod


@click.group()
@click.version_option()
@click.option("-f", "--folder", type=Path, envvar="HEATH_FOLDER")
@click.pass_context
def cli(ctx, folder: Path):
    if not folder:
        folder = Path.cwd()
    ledger_folder = LedgerFolder(folder)

    if not ledger_folder.valid:
        sys.exit("Ledger folder not valid")

    ctx.ensure_object(dict)
    ctx.obj["FOLDER"] = ledger_folder
    ctx.obj["CONFIG"] = Config(ledger_folder.config.path)


@cli.command(help="Show ledger for year.")
@click.argument("year", type=int, required=False)
@click.option(
    "-a",
    "--include_active_day",
    is_flag=True,
    help="Show current duration for any non complete day.",
)
@click.option("-p", "--by-project", is_flag=True, help="Group by project per day.")
@click.option(
    "-P",
    "--by-project-total",
    is_flag=True,
    help="Group by project for the whole year.",
)
@click.option(
    "-r",
    "--round-durations",
    is_flag=True,
    help="Round project durations to nearest half hours if possible."
    "Total duration will remain unaffected.",
)
@click.option("-s", "--stats", is_flag=True, help="Show statistics.")
@click.option("-o", "--overview", is_flag=True, help="Brief overview of year.")
@click.pass_context
def year(
    ctx,
    year: int | None,
    include_active_day: bool,
    by_project: bool,
    by_project_total: bool,
    round_durations: bool,
    stats: bool,
    overview: bool,
):
    ledger = _get_ledger(ctx)

    year_ledger = ledger.get_year(year) if year else ledger.current_year

    if stats:
        report = year_ledger.statistics_report()
    elif overview:
        report = year_ledger.overview()
    else:
        report = year_ledger.report(
            include_active_day=include_active_day,
            by_project=by_project,
            by_project_total=by_project_total,
            round_project_durations=round_durations,
        )
    print("\n" + report + "\n")


@cli.command(help="Show ledger for month.")
@click.argument("month_number", type=click.IntRange(1, 12), required=False)
@click.argument("year", type=int, required=False)
@click.option(
    "-a",
    "--include_active_day",
    is_flag=True,
    help="Show current duration for any non complete day.",
)
@click.option(
    "-c", "--include-comments", is_flag=True, help="Show any comments for days."
)
@click.option("-p", "--by-project", is_flag=True, help="Group by project per day.")
@click.option(
    "-P",
    "--by-project-total",
    is_flag=True,
    help="Group by project for the whole month.",
)
@click.option(
    "-r",
    "--round-durations",
    is_flag=True,
    help="Round project durations to nearest half hours if possible."
    "Total duration will remain unaffected.",
)
@click.option("-s", "--stats", is_flag=True, help="Show statistics.")
@click.option("-o", "--overview", is_flag=True, help="Brief overview of month.")
@click.pass_context
def month(
    ctx,
    month_number: int | None,
    year: int | None,
    include_active_day: bool,
    include_comments: bool,
    by_project: bool,
    by_project_total: bool,
    round_durations: bool,
    stats: bool,
    overview: bool,
):
    ledger = _get_ledger(ctx)

    month_ledger = (
        ledger.get_month(month_number, year) if month_number else ledger.current_month
    )

    if stats:
        report = month_ledger.statistics_report()
    elif overview:
        report = month_ledger.overview()
    else:
        report = month_ledger.report(
            include_active_day=include_active_day,
            include_comments=include_comments,
            by_project=by_project,
            by_project_total=by_project_total,
            round_project_durations=round_durations,
        )
    print("\n" + report + "\n")


@cli.command(help="Show ledger for custom interval.")
@click.argument("start_date", type=str)
@click.argument("end_date", type=str)
@click.option(
    "-a",
    "--include_active_day",
    is_flag=True,
    help="Show current duration for any non complete day.",
)
@click.option(
    "-c", "--include-comments", is_flag=True, help="Show any comments for days."
)
@click.option("-p", "--by-project", is_flag=True, help="Group by project per day.")
@click.option(
    "-P",
    "--by-project-total",
    is_flag=True,
    help="Group by project for the whole interval.",
)
@click.option(
    "-r",
    "--round-durations",
    is_flag=True,
    help="Round project durations to nearest half hours if possible."
    "Total duration will remain unaffected.",
)
@click.option("-s", "--stats", is_flag=True, help="Show statistics.")
@click.option("-o", "--overview", is_flag=True, help="Brief overview of interval.")
@click.pass_context
def interval(
    ctx,
    start_date: str,
    end_date: str,
    include_active_day: bool,
    include_comments: bool,
    by_project: bool,
    by_project_total: bool,
    round_durations: bool,
    stats: bool,
    overview: bool,
):
    ledger = _get_ledger(ctx)

    interval_ledger = ledger.get_custom_time_period(
        datetime.datetime.strptime(start_date, "%Y-%m-%d").date(),
        datetime.datetime.strptime(end_date, "%Y-%m-%d").date(),
    )

    if stats:
        report = interval_ledger.statistics_report()
    elif overview:
        report = interval_ledger.overview()
    else:
        report = interval_ledger.report(
            include_active_day=include_active_day,
            include_comments=include_comments,
            by_project=by_project,
            by_project_total=by_project_total,
            round_project_durations=round_durations,
        )

    print("\n" + report + "\n")


@cli.command(help="Show ledger for week.")
@click.argument("week_number", type=click.IntRange(0, 53), required=False)
@click.argument("year", type=int, required=False)
@click.option(
    "-a",
    "--include_active_day",
    is_flag=True,
    help="Show current duration for any non complete day.",
)
@click.option(
    "-c", "--include-comments", is_flag=True, help="Show any comments for days."
)
@click.option("-p", "--by-project", is_flag=True, help="Group by project per day.")
@click.option(
    "-P",
    "--by-project-total",
    is_flag=True,
    help="Group by project for the whole week.",
)
@click.option(
    "-r",
    "--round-durations",
    is_flag=True,
    help="Round project durations to nearest half hours if possible."
    "Total duration will remain unaffected.",
)
@click.option("-s", "--stats", is_flag=True, help="Show statistics.")
@click.option("-o", "--overview", is_flag=True, help="Brief overview of week.")
@click.pass_context
def week(
    ctx,
    week_number: int | None,
    year: int | None,
    include_active_day: bool,
    include_comments: bool,
    by_project: bool,
    by_project_total: bool,
    round_durations: bool,
    stats: bool,
    overview: bool,
):
    ledger = _get_ledger(ctx)

    week_ledger = (
        ledger.get_week(week_number, year)
        if week_number is not None
        else ledger.current_week
    )

    if stats:
        report = week_ledger.statistics_report()
    elif overview:
        report = week_ledger.overview()
    else:
        report = week_ledger.report(
            include_active_day=include_active_day,
            include_comments=include_comments,
            by_project=by_project,
            by_project_total=by_project_total,
            round_project_durations=round_durations,
        )

    print("\n" + report + "\n")


@cli.command(help="Show ledger for day.")
@click.argument("day_number", type=click.IntRange(1, 31), required=False)
@click.argument("month_number", type=click.IntRange(1, 12), required=False)
@click.argument("year_number", type=int, required=False)
@click.option(
    "-a",
    "--include_active_shift",
    is_flag=True,
    help="Show current duration for any non complete shift.",
)
@click.option("-c", "--include-comments", is_flag=True, help="Show any comment for day.")
@click.option("-p", "--by-project", is_flag=True, help="Sum worked hours by project.")
@click.option("-o", "--overview", is_flag=True, help="Brief overview of day.")
@click.pass_context
def day(
    ctx,
    day_number: int | None,
    month_number: int | None,
    year_number: int | None,
    include_active_shift: bool,
    include_comments: bool,
    by_project: bool,
    overview: bool,
):
    ledger = _get_ledger(ctx)

    if (
        day_ledger := ledger.get_day(day_number, month_number, year_number)
        if day_number
        else ledger.today
    ):
        if overview:
            week_year, week_number, _ = day_ledger.date.isocalendar()
            days_in_week = [
                d
                for d in ledger.get_week(week_number, week_year).all_days
                if d.date <= day_ledger.date
            ]
            partial_week = CustomTimePeriod(
                days_in_week[0].date, days_in_week[-1].date, days_in_week
            )
            day_string = day_ledger.overview(week_balance=partial_week.balance)
        else:
            day_string = day_ledger.report(
                include_active_shift=include_active_shift,
                include_comments=include_comments,
                by_project=by_project,
            )
        print("\n" + day_string + "\n")

    else:
        print("No information for day.")


@cli.group(help="Handle projects.")
@click.pass_context
def projects(ctx):
    pass


@projects.command("ls", help="List all known projects.")
@click.pass_context
def projects_ls(ctx):
    ledger = _get_ledger(ctx)
    projects_data = [
        (
            project.key,
            project.name,
            ("No", "Yes")[project.all_day],
            project.report,
        )
        for project in sorted(ledger.projects.values(), key=lambda p: p.key)
    ]
    print(
        "\n"
        + tabulate(
            projects_data,
            headers=("ID", "Projekt", "Heldag", "Rapporteras som"),
        )
        + "\n"
    )


@projects.command("add", help="Add a project.")
@click.pass_context
def projects_add(ctx):
    ledger = _get_ledger(ctx)
    folder: LedgerFolder = ctx.obj["FOLDER"]

    project_id = _input_until(
        "Id",
        condition=lambda v: v and v not in ledger.projects,
        error_msg="Id must be unique and not empty.",
    )
    project_name = _input_until("Name")
    project_report = _input_until("Report as")
    project_allday = _input_bool("All day", defaul_value=False)
    new_project = Project(project_id, project_name, project_report, project_allday)

    ledger.add_project(new_project)
    folder.projects.write(ledger.export_projects())


@cli.command(help="Start a new shift for a project.")
@click.argument("project", shell_complete=completions.complete_projects)
@click.argument("start_time")
@click.option("-s", "--same-day", is_flag=True, help="Do not create a new day.")
@click.option(
    "-n",
    "--dry-run",
    is_flag=True,
    help="Do not write change to file but show results.",
)
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def start(
    ctx, project: str, start_time: str, same_day: bool, dry_run: bool, verbose: bool
):
    ledger = _get_ledger(ctx)
    folder: LedgerFolder = ctx.obj["FOLDER"]
    verbose |= dry_run

    today = datetime.date.today()
    if ledger.last_day.date != today and not same_day:
        ledger.add_day(Day(today))

    new_shift = Shift(ledger.get_project(project), ledger.last_day.date)
    start_datetime = datetime.datetime.combine(
        new_shift.date,
        time_utils.parse_time(start_time),
    )
    new_shift.start(start_datetime)
    ledger.last_day.add_shift(new_shift)

    if not dry_run:
        _write_month_to_disk(
            ledger, folder, ledger.current_month.year, ledger.current_month.month
        )

    if verbose:
        print("\n" + ledger.last_day.report() + "\n")


@cli.command(help="Set lunch duration for an ongoing shift.")
@click.argument("lunch_duration")
@click.option(
    "-n",
    "--dry-run",
    is_flag=True,
    help="Do not write change to file but show results.",
)
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def lunch(ctx, lunch_duration: str, dry_run: bool, verbose: bool):
    ledger = _get_ledger(ctx)
    folder: LedgerFolder = ctx.obj["FOLDER"]
    verbose |= dry_run

    lunch_duration = time_utils.parse_duration(lunch_duration)
    ledger.current_shift.lunch(lunch_duration)

    if not dry_run:
        _write_month_to_disk(
            ledger, folder, ledger.current_month.year, ledger.current_month.month
        )

    if verbose:
        print("\n" + ledger.last_day.report() + "\n")


@cli.command(help="Set stop time for an ongoing shift.")
@click.argument("stop_time")
@click.option(
    "-n",
    "--dry-run",
    is_flag=True,
    help="Do not write change to file but show results.",
)
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def stop(ctx, stop_time: str, dry_run: bool, verbose: bool):
    ledger = _get_ledger(ctx)
    folder: LedgerFolder = ctx.obj["FOLDER"]
    verbose |= dry_run

    stop_datetime = datetime.datetime.combine(
        ledger.last_day.date,
        time_utils.parse_time(stop_time),
    )
    ledger.current_shift.stop(stop_datetime)

    if not dry_run:
        _write_month_to_disk(
            ledger, folder, ledger.current_month.year, ledger.current_month.month
        )

    if verbose:
        print("\n" + ledger.last_day.report() + "\n")


@cli.command(help="Switch to a new shift.")
@click.argument("project", shell_complete=completions.complete_projects)
@click.argument("start_time")
@click.option(
    "-n",
    "--dry-run",
    is_flag=True,
    help="Do not write change to file but show results.",
)
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def switch(ctx, project: str, start_time: str, dry_run: bool, verbose: bool):
    ledger = _get_ledger(ctx)
    folder: LedgerFolder = ctx.obj["FOLDER"]
    verbose |= dry_run

    if ledger.current_shift.completed:
        sys.exit("There is no ongoing shift to switch from.")

    new_shift = Shift(ledger.get_project(project), ledger.last_day.date)
    switch_datetime = datetime.datetime.combine(
        new_shift.date,
        time_utils.parse_time(start_time),
    )

    ledger.current_shift.stop(switch_datetime)

    new_shift.start(switch_datetime)
    ledger.last_day.add_shift(new_shift)

    if not dry_run:
        _write_month_to_disk(
            ledger, folder, ledger.current_month.year, ledger.current_month.month
        )

    if verbose:
        print("\n" + ledger.last_day.report() + "\n")


@cli.command(help="Add all day project for day")
@click.argument("project", shell_complete=completions.complete_allday_projects)
@click.argument("day_number", type=click.IntRange(1, 31), required=False)
@click.argument("month_number", type=click.IntRange(1, 12), required=False)
@click.argument("year", type=int, required=False)
@click.option(
    "-n",
    "--dry-run",
    is_flag=True,
    help="Do not write change to file but show results.",
)
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def allday(
    ctx,
    project: str,
    day_number: int | None,
    month_number: int | None,
    year: int | None,
    dry_run: bool,
    verbose: bool,
):
    ledger = _get_ledger(ctx)
    folder: LedgerFolder = ctx.obj["FOLDER"]
    verbose |= dry_run

    try:
        all_day_project = ledger.get_project(project, all_day=True)
    except ProjectError:
        sys.exit(f"Project {project} is not an all day project.")

    today = datetime.date.today()
    year = year or today.year
    month_number = month_number or today.month
    day_number = day_number or today.day
    date = datetime.date(year, month_number, day_number)

    day = Day(date)
    day.add_shift(Shift(all_day_project, date))
    ledger.add_day(day)

    if not dry_run:
        _write_month_to_disk(
            ledger, folder, ledger.current_month.year, ledger.current_month.month
        )

    if verbose:
        print("\n" + ledger.last_day.report() + "\n")


@cli.command(help="Add comment for day.")
@click.argument("comment_string")
@click.argument("day_number", type=click.IntRange(1, 31), required=False)
@click.argument("month_number", type=click.IntRange(1, 12), required=False)
@click.argument("year", type=int, required=False)
@click.option("-e", "--edit", is_flag=True, help="Edit existing comment.")
@click.option(
    "-n",
    "--dry-run",
    is_flag=True,
    help="Do not write change to file but show results.",
)
@click.option("-v", "--verbose", is_flag=True)
@click.pass_context
def comment(
    ctx,
    comment_string: str,
    day_number: int,
    month_number: int,
    year: int,
    edit: bool,
    dry_run: bool,
    verbose: bool,
):
    ledger = _get_ledger(ctx)
    folder: LedgerFolder = ctx.obj["FOLDER"]
    verbose |= dry_run

    if (
        day := ledger.get_day(day_number, month_number, year)
        if day_number
        else ledger.today
    ):
        if day.comment and not edit:
            sys.exit(
                f"{day.date} already has a comment. "
                "Use flag '--edit' to change existing comment"
            )
        day.comment = comment_string

        if not dry_run:
            _write_month_to_disk(ledger, folder, day.date.year, day.date.month)

        if verbose:
            print("\n" + ledger.last_day.report(include_comments=True) + "\n")


@cli.command(help="Edit month file in external editor.")
@click.argument("month_number", type=click.IntRange(1, 12), required=False)
@click.argument("year", type=int, required=False)
@click.pass_context
def edit(
    ctx,
    month_number: int,
    year: int,
):
    folder: LedgerFolder = ctx.obj["FOLDER"]
    config: Config = ctx.obj["CONFIG"]

    month_number = month_number or datetime.date.today().month
    year = year or datetime.date.today().year

    if month_file := folder.get_month(month_number, year):
        validated_ledger = False
        confirm_when_valid = False
        while not validated_ledger:
            try:
                click.edit(filename=str(month_file), editor=config.get("tools", "editor"))
            except click.ClickException:
                pass

            try:
                _load_ledger(folder)
                validated_ledger = True
                if confirm_when_valid:
                    print("All ledger files are valid.")
            except exceptions.LedgerParseError as e:
                confirm_when_valid = True
                month_file = e.month_file
                if not _input_bool(
                    f"File '{month_file.path.name}' failed validation. "
                    f"{e.cause} Edit file?",
                    defaul_value=True,
                ):
                    break

    else:
        sys.exit(f"Ledger has no month file for '{year}-{month_number:02}'.")


@cli.command(help="Commit edits to ledger repo.")
@click.option("-m", "--commit-message", type=str, required=False)
@click.pass_context
def push(ctx, commit_message: str | None):
    ledger = _get_ledger(ctx)
    folder: LedgerFolder = ctx.obj["FOLDER"]

    try:
        ledger_repo = git.Repo(folder.path)
    except git.InvalidGitRepositoryError:
        sys.exit(f"Ledger '{folder.path}' is not a git repository.")

    already_staged = [
        file.a_path for file in ledger_repo.index.diff(ledger_repo.head.commit)
    ]
    changed_files = [file.a_path for file in ledger_repo.index.diff(None)]
    new_files = [
        file for file in ledger_repo.untracked_files if Path(file) in folder.file_names
    ]

    if already_staged:
        print("\nAlready staged files:")
        for file in already_staged:
            print(f" - {file}")
    if changed_files:
        print("\nChanged files:")
        for file in changed_files:
            print(f" - {file}")
    if new_files:
        print("\nNew files:")
        for file in new_files:
            print(f" - {file}")

    if input("\nCommit? [Y/n]: ") in "jJyY":
        for file in changed_files + new_files:
            ledger_repo.index.add(file)

        ledger_repo.index.commit(commit_message or ledger.today.date.isoformat())
        origin = ledger_repo.remote()
        origin.push(force_with_lease=True)
    else:
        sys.exit("Aborting")


@cli.command(help="Pull from ledger repo.")
@click.pass_context
def pull(ctx):
    folder: LedgerFolder = ctx.obj["FOLDER"]

    try:
        ledger_repo = git.Repo(folder.path)
        origin = ledger_repo.remote()
        origin.pull(rebase=True)

    except git.GitCommandError:
        sys.exit("Could not pull. Check git status.")
    except git.InvalidGitRepositoryError:
        sys.exit(f"Ledger '{folder.path}' is not a git repository.")


def _load_ledger(ledger_folder: LedgerFolder) -> Ledger:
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


def _get_ledger(ctx) -> Ledger:
    if "LEDGER" not in ctx.obj:
        ctx.obj["LEDGER"] = _load_ledger(ctx.obj["FOLDER"])
    return ctx.obj["LEDGER"]


def _input_bool(prompt: str, defaul_value: bool = False):
    default = " [Y/n]" if defaul_value else " [y/N]"
    value = input(f"{prompt}{default}: ")
    while value.lower() not in "yn":
        value = input(f"{prompt}{default}: ")
    if value.lower() == "y":
        value = True
    elif value.lower() == "n":
        value = False
    else:
        value = defaul_value
    return value


def _input_until(prompt: str, condition: Callable | None = None, error_msg: str = ""):
    value = input(f"{prompt}: ")
    if condition is not None:
        while not condition(value):
            if error_msg:
                print(error_msg)
            value = input(f"{prompt}: ")
    return value


def _write_month_to_disk(
    ledger: Ledger, folder: LedgerFolder, year: int, month_number: int
):
    month = ledger.get_month(month_number, year)

    serialized_month = month.serialize()
    if month_file := folder.months.get(ledger.current_month.key):
        if serialized_month != month_file.content:
            month_file.write(serialized_month)
    else:
        folder.next_month.write(serialized_month)


def main():
    locale.setlocale(locale.LC_TIME, "")
    try:
        cli(obj={})
    except exceptions.HeathError as e:
        print(e)
    except Exception as e:
        print(f'Unexpected error! Contemplate the following internal error:\n"{e}"')


if __name__ == "__main__":
    main()
