from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0003_courseprogress'),
    ]

    operations = [
        migrations.AlterField(
            model_name='course',
            name='title',
            field=models.CharField(max_length=500),
        ),
        migrations.AlterField(
            model_name='course',
            name='subject',
            field=models.CharField(max_length=300),
        ),
        migrations.AlterField(
            model_name='chapter',
            name='title',
            field=models.CharField(max_length=500),
        ),
        migrations.AlterField(
            model_name='episode',
            name='title',
            field=models.CharField(max_length=500),
        ),
        migrations.AlterField(
            model_name='episode',
            name='youtube_search_query',
            field=models.CharField(max_length=500),
        ),
        migrations.AlterField(
            model_name='episode',
            name='youtube_video_title',
            field=models.CharField(blank=True, max_length=500, null=True),
        ),
    ]
