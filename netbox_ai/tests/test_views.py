# SPDX-License-Identifier: AGPL-3.0-or-later
"""UI view tests (list, add, detail, edit, delete) against real DB rows (no mocks)."""

from __future__ import annotations

from importlib import import_module
from typing import Any

from netbox_services.orm import manager

from netbox_ai.models import GatewayRouteTarget
from netbox_ai.tests.utils import (
    make_catalog,
    make_deployment,
    make_gpu,
    make_owui_config,
    make_route,
    make_variant,
)


_django_test: Any = import_module("django.test")
_django_urls: Any = import_module("django.urls")
_TestCase: Any = _django_test.TestCase
_reverse: Any = _django_urls.reverse


class AIViewsTest(_TestCase):
    user: Any
    objects: dict[str, Any]

    @classmethod
    def setUpTestData(cls) -> None:
        users_mod: Any = import_module("users.models")
        cls.user = users_mod.User.objects.create_superuser("ai-viewer", "ai@example.com", "pass")
        catalog = make_catalog("view-model")
        variant = make_variant(catalog=catalog)
        gpu = make_gpu()
        deployment = make_deployment(variant=variant, gpus=[gpu])
        route = make_route()
        target = manager(GatewayRouteTarget).create(route=route, deployment=deployment)
        owui = make_owui_config(gateway_route=route)
        cls.objects = {
            "modelcatalog": catalog,
            "modelvariant": variant,
            "gpudevice": gpu,
            "inferencedeployment": deployment,
            "gatewayroute": route,
            "gatewayroutetarget": target,
            "owuimodelconfig": owui,
        }

    def setUp(self) -> None:
        self.client.force_login(self.user)

    def test_all_crud_views_render(self) -> None:
        for name, obj in self.objects.items():
            for route, kwargs in (
                (f"plugins:netbox_ai:{name}_list", {}),
                (f"plugins:netbox_ai:{name}_add", {}),
                (f"plugins:netbox_ai:{name}", {"pk": obj.pk}),
                (f"plugins:netbox_ai:{name}_edit", {"pk": obj.pk}),
                (f"plugins:netbox_ai:{name}_delete", {"pk": obj.pk}),
            ):
                with self.subTest(route=route):
                    resp = self.client.get(_reverse(route, kwargs=kwargs))
                    expected = (200, 302) if route.endswith("_delete") else (200,)
                    self.assertIn(resp.status_code, expected)
