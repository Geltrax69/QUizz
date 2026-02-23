from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("quizz", "0003_quiz_active_fields"),
    ]

    operations = [
        migrations.AddField(
            model_name="question",
            name="points",
            field=models.PositiveIntegerField(default=1),
        ),
        migrations.AddField(
            model_name="quizattempt",
            name="total_points",
            field=models.PositiveIntegerField(default=0),
        ),
    ]
