from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("quizz", "0005_customuser_profile_photo"),
    ]

    operations = [
        migrations.AddField(
            model_name="quiz",
            name="allow_multiple_attempts",
            field=models.BooleanField(default=False),
        ),
    ]
