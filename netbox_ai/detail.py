# SPDX-License-Identifier: AGPL-3.0-or-later
"""A detail page for every model, so no record page is ever a TemplateDoesNotExist.

NetBox's ``generic.ObjectView`` renders ``<app_label>/<model_name>.html``. Through
:class:`GenericDetailView`, a model with no template of its own falls back to
``<app_label>/object_detail.html``, which lists every field from :func:`detail_rows`. A model
that needs a richer page gets its own template, and that one wins.

This file is the same in every netbox-* plugin (copied byte-identical, like
``tools/ratchet.py``): change it in netbox-services, the reference copy, first.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.utils.text import capfirst
from netbox.views import generic

if TYPE_CHECKING:
    from django.http import HttpRequest

# Shown elsewhere on the page (tags and custom fields have their own panels) or of no use to a
# reader.
HIDDEN_FIELDS = frozenset(
    {"id", "created", "last_updated", "custom_field_data", "tags", "comments"}
)


def _row(label: str, kind: str, value: object) -> dict[str, object]:
    return {"label": label, "kind": kind, "value": value}


def _json_text(value: object) -> str | None:
    if value in (None, {}, []):
        return None
    return json.dumps(value, indent=2, sort_keys=True, default=str)


def _field_row(instance: models.Model, field: models.Field[object, object]) -> dict[str, object]:
    name = field.name
    label = capfirst(str(field.verbose_name))
    if isinstance(field, models.ForeignKey):  # OneToOneField included
        has_value = getattr(instance, field.attname) is not None
        return _row(label, "object", getattr(instance, name) if has_value else None)
    value = getattr(instance, name)
    if field.choices:
        shown = getattr(instance, f"get_{name}_display")() if value not in (None, "") else None
        return _row(label, "plain", shown)
    if isinstance(field, models.BooleanField):
        return _row(label, "bool", value)
    if isinstance(field, ArrayField):
        return _row(label, "list", [str(item) for item in value or []])
    if isinstance(field, models.JSONField):
        return _row(label, "json", _json_text(value))
    if isinstance(field, models.TextField):
        return _row(label, "text", value or None)
    return _row(label, "plain", None if value == "" else value)


def detail_rows(instance: models.Model) -> list[dict[str, object]]:
    """Every field of ``instance`` as ``{"label", "kind", "value"}``, in declaration order.

    ``kind`` tells the template how to render the value: ``object`` (a link), ``objects``
    (links), ``bool``, ``list``, ``json`` and ``text`` (both preformatted, each in its own card)
    or ``plain``. The instance need not be saved: a relation it cannot follow yet is empty.
    """
    opts = instance._meta
    generic_fks = [f for f in opts.private_fields if isinstance(f, GenericForeignKey)]
    gfk_parts = {name for f in generic_fks for name in (f.ct_field, f.fk_field)}
    rows: list[dict[str, object]] = []
    for field in opts.get_fields():
        name = field.name
        if name in HIDDEN_FIELDS or name in gfk_parts:
            continue
        if isinstance(field, GenericForeignKey):
            label = capfirst(name.replace("_", " "))
            rows.append(_row(label, "object", getattr(instance, name, None)))
        elif isinstance(field, models.ManyToManyField):
            related = list(getattr(instance, name).all()) if instance.pk is not None else []
            rows.append(_row(capfirst(str(field.verbose_name)), "objects", related))
        elif isinstance(field, models.Field) and field.concrete:
            rows.append(_field_row(instance, field))
    return rows


class GenericDetailView(generic.ObjectView):
    """An ObjectView that renders the model's own template if it has one, else
    ``object_detail.html``."""

    def get_template_name(self) -> str | list[str]:
        if self.template_name is not None:
            return self.template_name
        opts = self.queryset.model._meta
        return [f"{opts.app_label}/{opts.model_name}.html", f"{opts.app_label}/object_detail.html"]

    def get_extra_context(self, request: HttpRequest, instance: models.Model) -> dict[str, object]:
        context = {**super().get_extra_context(request, instance)}
        context["detail_rows"] = detail_rows(instance)
        context["detail_has_comments"] = any(
            f.name == "comments" for f in instance._meta.concrete_fields
        )
        return context
