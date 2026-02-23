from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("quizz", "0007_quizattempt_attempt_count"),
    ]

    operations = [
        migrations.AddField(
            model_name="quizattempt",
            name="caught_violation",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="quizattempt",
            name="violation_reason",
            field=models.CharField(blank=True, default="", max_length=255),
        ),
    ]
