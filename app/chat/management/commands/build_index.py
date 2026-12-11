from django.core.management.base import BaseCommand

from chat import rag


class Command(BaseCommand):
    help = "Embed every scene in office.json and save the search index."

    def handle(self, *args, **options):
        def progress(done, total):
            if done % 1280 == 0 or done == total:
                self.stdout.write(f"{done}/{total} chunks")

        scenes, chunks = rag.build_index(progress)
        self.stdout.write(f"Indexed {scenes} scenes in {chunks} chunks.")
