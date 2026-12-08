# SPDX-License-Identifier: AGPL-3.0-or-later
# Hand-authored migration (NetBox disables makemigrations in production). Verify with:
#   python manage.py makemigrations netbox_ai --check --dry-run   (on a dev/ephemeral NetBox)
# Adds InferenceDeployment.engine_version: the backend engine release a deployment runs on.
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("netbox_ai", "0002_owuimodelconfig")]
    operations = [
        migrations.AddField(
            model_name="inferencedeployment",
            name="engine_version",
            field=models.CharField(
                blank=True, max_length=64,
                help_text="Backend engine release this deployment runs on (e.g. vLLM 0.34.0 or 0.35.0rc1.dev424); "
                "the renderer builds one engine environment per distinct version. Blank = the backend's default.",
            ),
        ),
    ]
