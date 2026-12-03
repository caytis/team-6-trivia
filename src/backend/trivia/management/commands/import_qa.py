"""Import a QA dashboard snapshot from files: python manage.py import_qa --tests qa-report.json --bugs bugs.csv"""
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from trivia import qa_dashboard, qa_report


class Command(BaseCommand):
    help = "Import a test report (qa-report.json) and/or defect log (bugs.csv) into the staff QA dashboard."

    def add_arguments(self, parser):
        parser.add_argument("--tests", help="qa-report.json from a CI run or tools/qa/build_report.py")
        parser.add_argument("--bugs", help="defect log CSV (bugs.csv)")

    def handle(self, *args, **options):
        if not options["tests"] and not options["bugs"]:
            raise CommandError("Give --tests and/or --bugs.")
        for key, importer in (("tests", qa_dashboard.import_tests), ("bugs", qa_dashboard.import_bugs)):
            if not options[key]:
                continue
            path = Path(options[key])
            if not path.is_file():
                raise CommandError(f"File not found: {path}")
            try:
                imp = importer(path.read_bytes(), path.name)
            except qa_report.ReportError as exc:
                raise CommandError(f"{path.name} was not imported: {exc}") from exc
            self.stdout.write(self.style.SUCCESS(f"Imported {path.name} (import #{imp.id})."))
