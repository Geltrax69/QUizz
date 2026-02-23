from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("quizz", "0002_quiz_models"),
    ]

    operations = [
        migrations.AddField(
            model_name="quiz",
            name="finished_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="quiz",
            name="is_active",
            field=models.BooleanField(default=True),
        ),
    ]
