from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("quizz", "0006_quiz_allow_multiple_attempts"),
    ]

    operations = [
        migrations.AddField(
            model_name="quizattempt",
            name="attempt_count",
            field=models.PositiveIntegerField(default=0),
        ),
    ]
