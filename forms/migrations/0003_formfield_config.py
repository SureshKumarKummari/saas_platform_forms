from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('forms', '0002_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='formfield',
            name='config',
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
