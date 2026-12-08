# SPDX-License-Identifier: AGPL-3.0-or-later
# Hand-authored migration (NetBox disables makemigrations in production). Verify with:
#   python manage.py makemigrations netbox_ai --check --dry-run   (on a dev/ephemeral NetBox)
# Adds InferenceDeployment.model_file_system_prompt (the model-file/backend-level SYSTEM prompt) and
# the OwuiModelConfig child — per-(GatewayRoute, OWUI ServiceInstance) presentation + capability
# config the openwebui provider realizes as workspace-model overrides.
import django.db.models.deletion
import taggit.managers
import utilities.json
from django.db import migrations, models

_BASE = [
    ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False)),
    ("created", models.DateTimeField(auto_now_add=True, blank=True, null=True)),
    ("last_updated", models.DateTimeField(auto_now=True, blank=True, null=True)),
    ("custom_field_data", models.JSONField(blank=True, default=dict, encoder=utilities.json.CustomFieldJSONEncoder)),
]
_TAGS = ("tags", taggit.managers.TaggableManager(through="extras.TaggedItem", to="extras.Tag"))


class Migration(migrations.Migration):
    dependencies = [
        ("extras", "__first__"),
        ("netbox_services", "0001_initial"),
        ("netbox_ai", "0001_initial"),
    ]
    operations = [
        migrations.AddField(
            model_name="inferencedeployment",
            name="model_file_system_prompt",
            field=models.TextField(blank=True),
        ),
        migrations.CreateModel(
            name="OwuiModelConfig",
            fields=[
                *_BASE,
                ("display_name", models.CharField(blank=True, max_length=200)),
                ("owui_system_prompt", models.TextField(blank=True)),
                ("web_search", models.BooleanField(default=False)),
                ("code_execution", models.BooleanField(default=False)),
                ("code_interpreter", models.BooleanField(default=False)),
                ("vision", models.BooleanField(default=False)),
                ("native_tools", models.BooleanField(default=False)),
                ("gateway_route", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="owui_configs", to="netbox_ai.gatewayroute")),
                ("service_instance", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="owui_model_configs", to="netbox_services.serviceinstance")),
                _TAGS,
            ],
            options={
                "verbose_name": "OWUI Model Config",
                "verbose_name_plural": "OWUI Model Configs",
                "ordering": ["service_instance", "gateway_route"],
                "constraints": [models.UniqueConstraint(fields=("gateway_route", "service_instance"), name="netbox_ai_owuimodelconfig_unique")],
            },
        ),
    ]
