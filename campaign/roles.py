# campaign/roles.py
from __future__ import annotations
from ozvering_i18n import config_root

from dataclasses import dataclass, field
import json
from pathlib import Path
import re
from typing import Dict, Iterable, Mapping, Optional, Tuple

from .canon import ENTITY_KINDS, SOCIAL_LAYERS
from .errors import CampaignError

ROLE_ID_RE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")


class RoleError(CampaignError):
    pass


def _read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError:
        raise RoleError("конфиг ролей не найден: %s" % path)
    except (OSError, ValueError) as exc:
        raise RoleError("не удалось прочитать %s: %s" % (path, exc))


def _text(value, default=""):
    if value is None:
        return default
    return str(value)


def _tags(value):
    if value is None:
        return ()
    if not isinstance(value, (list, tuple)):
        return (str(value).strip(),)
    return tuple(str(item).strip() for item in value if str(item).strip())


def _string_list(value):
    if value is None:
        return ()
    if isinstance(value, str):
        text = value.strip()
        return (text,) if text else ()
    if not isinstance(value, Iterable):
        return ()
    result = []
    for item in value:
        text = str(item).strip()
        if text:
            result.append(text)
    return tuple(result)


def _as_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return int(default)


def _entity_kind(value, role_id):
    text = str(value or "").strip().lower()
    if not text:
        return "character"
    if text not in ENTITY_KINDS:
        raise RoleError(
            "%s: entity_kind=%r не из %s"
            % (role_id, text, ", ".join(ENTITY_KINDS))
        )
    return text


def _social_layer(value, role_id):
    text = str(value or "").strip().lower()
    if not text:
        return ""
    if text not in SOCIAL_LAYERS:
        raise RoleError(
            "%s: social_layer=%r не из %s"
            % (role_id, text, ", ".join(SOCIAL_LAYERS))
        )
    return text


@dataclass(frozen=True)
class RoleSpec:

    id: str
    label: str
    description: str = ""
    short_label: str = ""
    leadership: str = "nominal"
    faction_kind: str = "automaton"
    faction_slot: str = "player"
    faction_choice: bool = False
    storyline_id: str = ""
    story_mode: str = ""
    available: bool = True
    sort_order: int = 0
    grants: Mapping[str, object] = field(default_factory=dict)
    tags: Tuple[str, ...] = ()

    entity_kind: str = "character"
    social_layer: str = ""
    start_offices: Tuple[str, ...] = ()
    start_faction: str = ""
    storyline_tags: Tuple[str, ...] = ()
    playable: bool = True
    identity_sections: Tuple[str, ...] = ()
    archetype_id: str = ""

    def __post_init__(self):
        role_id = str(self.id or "").strip()
        label = str(self.label or "").strip()
        if not ROLE_ID_RE.match(role_id):
            raise RoleError(
                "id роли: строчная латиница, цифры и _, первый символ — буква"
            )
        if not label:
            raise RoleError("%s: пустой label" % role_id)
        if not str(self.leadership or "").strip():
            raise RoleError("%s: пустой leadership" % role_id)
        if not str(self.faction_kind or "").strip():
            raise RoleError("%s: пустой faction_kind" % role_id)
        if not str(self.faction_slot or "").strip():
            raise RoleError("%s: пустой faction_slot" % role_id)
        if not isinstance(self.grants, Mapping):
            raise RoleError("%s: grants должен быть объектом" % role_id)
        object.__setattr__(self, "id", role_id)
        object.__setattr__(self, "label", label)
        object.__setattr__(self, "description", _text(self.description))
        object.__setattr__(
            self, "short_label", _text(self.short_label) or label
        )
        object.__setattr__(self, "leadership", str(self.leadership).strip())
        object.__setattr__(
            self, "faction_kind", str(self.faction_kind).strip()
        )
        object.__setattr__(
            self, "faction_slot", str(self.faction_slot).strip()
        )
        object.__setattr__(self, "faction_choice", bool(self.faction_choice))
        object.__setattr__(
            self, "storyline_id", str(self.storyline_id or "").strip()
        )
        story_mode = str(self.story_mode or "").strip().lower()
        if story_mode not in ("", "auto", "free", "chapter"):
            raise RoleError(
                "%s: story_mode=%r не из auto/free/chapter"
                % (role_id, story_mode)
            )
        object.__setattr__(self, "story_mode", story_mode)
        object.__setattr__(self, "available", bool(self.available))
        object.__setattr__(self, "sort_order", _as_int(self.sort_order, 0))
        object.__setattr__(self, "grants", dict(self.grants))
        object.__setattr__(self, "tags", _tags(self.tags))

        object.__setattr__(
            self,
            "entity_kind",
            _entity_kind(self.entity_kind, role_id),
        )
        object.__setattr__(
            self,
            "social_layer",
            _social_layer(self.social_layer, role_id),
        )
        object.__setattr__(
            self, "start_offices", _string_list(self.start_offices)
        )
        object.__setattr__(
            self, "start_faction", str(self.start_faction or "").strip()
        )
        object.__setattr__(
            self, "storyline_tags", _string_list(self.storyline_tags)
        )
        object.__setattr__(self, "playable", bool(self.playable))
        object.__setattr__(
            self,
            "identity_sections",
            _string_list(self.identity_sections),
        )
        object.__setattr__(
            self, "archetype_id", str(self.archetype_id or "").strip()
        )

    @classmethod
    def from_data(cls, data, index=0):
        if not isinstance(data, Mapping):
            raise RoleError("role[%d] должен быть объектом" % index)
        return cls(
            id=data.get("id"),
            label=data.get("label") or data.get("name"),
            description=data.get("description", ""),
            short_label=data.get("short_label", ""),
            leadership=data.get("leadership", "nominal"),
            faction_kind=data.get("faction_kind", "automaton"),
            faction_slot=data.get("faction_slot", "player"),
            faction_choice=data.get("faction_choice", False),
            storyline_id=data.get("storyline_id", ""),
            story_mode=data.get("story_mode", ""),
            available=data.get("available", True),
            sort_order=data.get("sort_order", index),
            grants=data.get("grants") or {},
            tags=data.get("tags") or (),
            entity_kind=data.get("entity_kind", "character"),
            social_layer=data.get("social_layer", ""),
            start_offices=data.get("start_offices") or (),
            start_faction=data.get("start_faction", ""),
            storyline_tags=data.get("storyline_tags") or (),
            playable=data.get("playable", True),
            identity_sections=data.get("identity_sections") or (),
            archetype_id=data.get("archetype_id", ""),
        )

    @property
    def display_name(self):
        return self.short_label or self.label

    @property
    def is_available(self):
        return bool(self.available)

    @property
    def is_playable(self):
        return bool(self.playable)

    def as_dict(self):
        return {
            "id": self.id,
            "label": self.label,
            "short_label": self.short_label,
            "description": self.description,
            "leadership": self.leadership,
            "faction_kind": self.faction_kind,
            "faction_slot": self.faction_slot,
            "faction_choice": self.faction_choice,
            "storyline_id": self.storyline_id,
            "story_mode": self.story_mode,
            "available": self.available,
            "sort_order": self.sort_order,
            "grants": dict(self.grants),
            "tags": list(self.tags),
            "entity_kind": self.entity_kind,
            "social_layer": self.social_layer,
            "start_offices": list(self.start_offices),
            "start_faction": self.start_faction,
            "storyline_tags": list(self.storyline_tags),
            "playable": self.playable,
            "identity_sections": list(self.identity_sections),
            "archetype_id": self.archetype_id,
        }


class RoleCatalog:

    def __init__(self, roles, schema=1):
        roles = list(roles or ())
        if not roles:
            raise RoleError("в каталоге нет ни одной роли")
        self.roles: Dict[str, RoleSpec] = {}
        for role in roles:
            if not isinstance(role, RoleSpec):
                raise RoleError("каталог должен содержать RoleSpec")
            if role.id in self.roles:
                raise RoleError("повторяется id роли: %s" % role.id)
            self.roles[role.id] = role
        self.schema = _as_int(schema, 1)
        if not self.available_roles():
            raise RoleError("в каталоге нет ни одной доступной роли")

    @classmethod
    def load(cls, root=None):
        path = Path(root) if root is not None else default_root()
        if path.is_file():
            data = _read_json(path)
            return cls.from_data(data, root=path.parent)
        if not path.is_dir():
            raise RoleError("каталог ролей не найден: %s" % path)
        main_path = path / "roles.json"
        files = []
        if main_path.is_file():
            files.append(main_path)
        files.extend(
            item
            for item in sorted(path.glob("*.json"))
            if item != main_path
        )
        if not files:
            raise RoleError("в %s нет JSON-файлов ролей" % path)
        roles = []
        schema = 1
        for source in files:
            data = _read_json(source)
            if not isinstance(data, Mapping):
                raise RoleError("%s должен быть объектом" % source.name)
            if "roles" in data:
                raw = data.get("roles")
                if not isinstance(raw, (list, tuple)):
                    raise RoleError(
                        "%s: roles должен быть списком" % source.name
                    )
                if source == main_path:
                    schema = _as_int(data.get("schema", 1), 1)
                roles.extend(
                    RoleSpec.from_data(item, len(roles) + index)
                    for index, item in enumerate(raw)
                )
            elif data.get("id"):
                roles.append(RoleSpec.from_data(data, len(roles)))
            else:
                raise RoleError(
                    "%s: нужен объект роли или ключ roles" % source.name
                )
        return cls(roles, schema=schema)

    @classmethod
    def from_data(cls, data, root=None):
        del root
        if not isinstance(data, Mapping):
            raise RoleError("roles.json должен быть объектом")
        raw = data.get("roles")
        if not isinstance(raw, (list, tuple)):
            raise RoleError("roles должен быть списком")
        roles = [
            RoleSpec.from_data(item, index) for index, item in enumerate(raw)
        ]
        return cls(roles, schema=data.get("schema", 1))

    def role(self, role_id):
        role_id = str(role_id or "").strip()
        role = self.roles.get(role_id)
        if role is None:
            raise RoleError("нет роли %r" % (role_id,))
        return role

    def require(self, role_id, available=True):
        role = self.role(role_id)
        if available and not role.available:
            raise RoleError("роль %r недоступна" % (role_id,))
        return role

    def available_roles(
        self,
        entity_kind: Optional[str] = None,
        social_layer: Optional[str] = None,
        playable: Optional[bool] = None,
        storyline_tag: Optional[str] = None,
    ):
        kind = (
            str(entity_kind).strip().lower()
            if entity_kind is not None
            else None
        )
        layer = (
            str(social_layer).strip().lower()
            if social_layer is not None
            else None
        )
        tag = (
            str(storyline_tag).strip()
            if storyline_tag is not None
            else None
        )
        result = []
        for role in self.roles.values():
            if not role.available:
                continue
            if playable is not None and role.playable != bool(playable):
                continue
            if kind is not None and role.entity_kind != kind:
                continue
            if layer is not None and role.social_layer != layer:
                continue
            if tag is not None and tag not in role.storyline_tags:
                continue
            result.append(role)
        return sorted(
            result,
            key=lambda role: (role.sort_order, role.label, role.id),
        )

    def all_roles(self):
        return sorted(
            self.roles.values(),
            key=lambda role: (role.sort_order, role.label, role.id),
        )

    def default_role(self):
        available = self.available_roles()
        if not available:
            raise RoleError("нет доступных ролей")
        return available[0]

    def select(self, role_id=None):
        if role_id is None:
            return self.default_role()
        return self.require(role_id, available=True)

    def as_dict(self):
        return {
            "schema": self.schema,
            "roles": [self.roles[key].as_dict() for key in sorted(self.roles)],
        }


def default_root():
    return config_root() / "roles"


_DEFAULT = None


def default_catalog():
    global _DEFAULT
    if _DEFAULT is None:
        _DEFAULT = RoleCatalog.load()
    return _DEFAULT


__all__ = [
    "ROLE_ID_RE",
    "ENTITY_KINDS",
    "SOCIAL_LAYERS",
    "RoleError",
    "RoleSpec",
    "RoleCatalog",
    "default_root",
    "default_catalog",
]
