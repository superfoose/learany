import uuid
from django.db import migrations, models


def generate_share_tokens(apps, schema_editor):
    """Generate share tokens for existing courses"""
    Course = apps.get_model('courses', 'Course')
    for course in Course.objects.all():
        course.share_token = uuid.uuid4()
        course.save(update_fields=['share_token'])


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0004_increase_field_lengths'),
    ]

    operations = [
        migrations.AddField(
            model_name='course',
            name='share_token',
            field=models.UUIDField(default=uuid.uuid4, null=True),
        ),
        migrations.AddField(
            model_name='course',
            name='original_prompt',
            field=models.CharField(blank=True, max_length=500, null=True),
        ),
        migrations.RunPython(generate_share_tokens, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='course',
            name='share_token',
            field=models.UUIDField(default=uuid.uuid4, unique=True),
        ),
    ]
