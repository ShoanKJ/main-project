# interviews/management/commands/seed_questions.py

from django.core.management.base import BaseCommand
from interviews.models import Question
from interviews.services.question_bank import DEFAULT_QUESTIONS

class Command(BaseCommand):
    help = "Seed the database with default interview questions"

    def handle(self, *args, **options):
        total_created = 0
        for role, categories in DEFAULT_QUESTIONS.items():
            for category, questions in categories.items():
                for text in questions:
                    obj, created = Question.objects.get_or_create(
                        role=role,
                        category=category,
                        text=text,
                        defaults={"difficulty": 1},
                    )
                    if created:
                        total_created += 1
        self.stdout.write(self.style.SUCCESS(f"Seeded {total_created} questions successfully."))
