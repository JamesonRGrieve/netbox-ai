# SPDX-License-Identifier: AGPL-3.0-or-later
"""Every detail view resolves a template, and every model's fields render as detail rows.

The same in every netbox-* plugin, like ``detail.py``: a view that would 500 with
TemplateDoesNotExist, or a model whose fields detail_rows cannot read, fails here without a
database.
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil
from types import ModuleType

from django.template.loader import select_template
from django.test import SimpleTestCase
from netbox.views import generic

PACKAGE = __name__.split(".")[0]
detail = importlib.import_module(f"{PACKAGE}.detail")


def _view_modules() -> list[ModuleType]:
    views = importlib.import_module(f"{PACKAGE}.views")
    if not hasattr(views, "__path__"):
        return [views]
    names = [f"{views.__name__}.{m.name}" for m in pkgutil.iter_modules(views.__path__)]
    return [views, *(importlib.import_module(name) for name in names)]


def _detail_views() -> list[type[generic.ObjectView]]:
    found: dict[str, type[generic.ObjectView]] = {}
    for module in _view_modules():
        for _, cls in inspect.getmembers(module, inspect.isclass):
            # A base class such as GenericDetailView has no queryset: only concrete views count.
            if not issubclass(cls, generic.ObjectView) or getattr(cls, "queryset", None) is None:
                continue
            if cls.__module__.startswith(PACKAGE + "."):
                found[f"{cls.__module__}.{cls.__qualname__}"] = cls
    return list(found.values())


class DetailPageTest(SimpleTestCase):
    def test_every_detail_view_resolves_a_template(self) -> None:
        views = _detail_views()
        self.assertTrue(views)
        for view in views:
            with self.subTest(view=view.__name__):
                name = view().get_template_name()
                select_template(name if isinstance(name, list) else [name])

    def test_every_model_lists_its_fields(self) -> None:
        for view in _detail_views():
            model = view.queryset.model
            with self.subTest(model=model.__name__):
                rows = detail.detail_rows(model())
                self.assertTrue(all(set(row) == {"label", "kind", "value"} for row in rows))
