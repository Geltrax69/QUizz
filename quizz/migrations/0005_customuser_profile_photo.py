from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("quizz", "0004_question_points_and_attempt_total_points"),
    ]

    operations = [
        migrations.AddField(
            model_name="customuser",
            name="profile_photo",
            field=models.FileField(blank=True, null=True, upload_to="profile_photos/"),
        ),
    ]
