from django.db import migrations, models
import django.core.validators


class Migration(migrations.Migration):

    dependencies = [
        ("interviews", "0004_delete_session"),
    ]

    operations = [
        migrations.AddField(
            model_name="interviewsession",
            name="question_count",
            field=models.PositiveIntegerField(
                default=10,
                validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(25)],
            ),
        ),
    ]
