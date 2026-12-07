"""Адаптер дневного мира к данным кампании автоматов.

Первый срез перехода на единый 4-2-1-движок: содержимое
``agora_world.json`` превращается в данные кампании (фракции, органы,
персонажи, работы) **в памяти**. Файлы контента не переписываются, а
``WorldEngine`` пока остаётся совместимым слоем.

Соответствие сущностей первого среза:

* полития мира → фракция-сторона кампании;
* узел мира → орган фракции своей политии и сцена для аватара;
* должность мира → пост фракции (рабочее место без владельца);
* стартовая должность мира → ``office_id`` аватара;
* персонаж мира → ``Character`` кампании;
* действие мира → работа фракции (в том числе свободного жителя).

Свободный житель не имеет мандата и лидерства, поэтому получает
отдельную одноимённую сторону ``free``: в ней только он сам и один
орган — узел старта. Остальные стороны живут сами, а сторона ``free``
не автоиграется. Аватар получает дневной бюджет действий из
``actions_per_day`` мира. Это и есть «бесфракционный аватар» внутри
общей модели кампании.
"""

from __future__ import annotations

import math
from typing import Dict, List, Mapping

from .canon import DOMAIN_SKILLS, SKILL_ORDER

FREE_SIDE = "free"
FREE_AVATAR_ID = "free_avatar"

# Домен мира → вид органа кампании. Виды берутся из
# ``configs/campaigns/base/organ_kinds.json``; неизвестный домен
# становится ``support``, а не ошибкой контента.
ORGAN_KIND_BY_DOMAIN = {
    "order": "command",
    "meaning": "meaning",
    "provision": "maintenance",
    "status": "legitimacy",
    "knowledge": "information",
    "care": "care",
    "exchange": "exchange",
}

# Домен мира → форма работы кампании. Формы перечислены в
# ``configs/campaigns/forms.json``.
FORM_BY_DOMAIN = {
    "order": "information",
    "meaning": "meaning",
    "provision": "provision",
    "status": "information",
    "knowledge": "knowledge",
    "care": "care",
    "exchange": "exchange",
}

# Стоимость мира считается в правах/состояниях актора, а кампания — в
# активах фракции. Первый срез переводит только представимые ключи;
# остальные не выдумываются и отбрасываются.
COST_KEY_MAP = {
    "influence": "influence",
    "favor": "morale",
    "evidence": "influence",
}
ASSET_KEYS = {
    "legitimacy",
    "influence",
    "cohesion",
    "supply",
    "fear",
    "morale",
    "energy",
    "myth",
}


def _as_mapping(value) -> Mapping:
    return value if isinstance(value, Mapping) else {}


def _text(value, default="") -> str:
    if value is None:
        return str(default)
    text = str(value).strip()
    return text or str(default)


def _number(value, default=0.0) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return float(default)
    if math.isnan(result) or math.isinf(result):
        return float(default)
    return result


def _clamp(value, low=0.0, high=1.0) -> float:
    return max(low, min(high, _number(value, low)))


def _profile_skills(profile) -> Dict[str, float]:
    """Навыки профиля с теми же умолчаниями, что у ``WorldEngine``."""
    raw = _as_mapping(profile.get("skills"))
    return {
        key: _clamp(raw.get(key, 0.08)) for key in SKILL_ORDER
    }


def _profile_aptitude(profile, domain) -> float:
    aptitudes = _as_mapping(profile.get("aptitudes"))
    if domain in aptitudes:
        return _clamp(aptitudes.get(domain))
    keys = DOMAIN_SKILLS.get(_text(domain)) or ()
    if not keys:
        return 0.0
    skills = _profile_skills(profile)
    return _clamp(
        sum(skills.get(key, 0.0) for key in keys) / max(1, len(keys))
    )


def _connection_strength(profile, kinds) -> float:
    kinds = {_text(kind) for kind in (kinds or ()) if _text(kind)}
    best = 0.0
    for connection in profile.get("connections") or ():
        if not isinstance(connection, Mapping):
            continue
        if kinds and _text(connection.get("kind")) not in kinds:
            continue
        best = max(best, _clamp(connection.get("strength", 0.0)))
    return best


def _avatar_resources(profile, node, office) -> Dict[str, float]:
    """Личные ресурсы на старте: та же формула, что при приёме на пост."""
    domain = _text((node or {}).get("domain"))
    aptitude = _profile_aptitude(profile, domain)
    connection = _connection_strength(
        profile, (office or {}).get("connection_kinds") or ()
    )
    return {
        "influence": round(
            _clamp(0.22 + 0.25 * aptitude + 0.10 * connection), 6
        ),
        "favor": round(_clamp(0.18 + 0.20 * connection), 6),
        "evidence": 0.0,
        "standing": round(
            _clamp(0.28 + 0.25 * aptitude + 0.10 * connection), 6
        ),
    }


def _logit(probability) -> float:
    p = _clamp(probability, 0.01, 0.99)
    return math.log(p / (1.0 - p))


def _node_id(node) -> str:
    return _text(_as_mapping(node).get("id"))


def _polity_side(node) -> str:
    return _text(_as_mapping(node).get("polity"))


def _assets_from_nodes(nodes) -> Dict[str, float]:
    """Свести статистику узлов в стартовые активы фракции.

    Это проекция первого среза, а не новый баланс: сила узлов мира
    становится влиянием, легитимность и сцепка переносятся напрямую,
    богатство — в снабжение. Пустой список даёт нейтральные значения.
    """
    items = [dict(node) for node in nodes if isinstance(node, Mapping)]
    if not items:
        return {}

    def average(key):
        values = [
            _clamp(_as_mapping(node.get("stats")).get(key))
            for node in items
        ]
        return sum(values) / len(values)

    return {
        "influence": round(average("power"), 6),
        "legitimacy": round(average("legitimacy"), 6),
        "cohesion": round(average("cohesion"), 6),
        "supply": round(average("wealth"), 6),
        "morale": round(average("cohesion"), 6),
        "energy": 1.0,
    }


def _scenes_from_world(nodes) -> List[dict]:
    """Каталог сцен мира для аватара: узлы и их соседи по дереву.

    Сцена — статичное место, а не сторона кампании. Родитель и дети
    дают переходы; политии остаются полем сцены, а не её владельцем.
    """
    records = {
        _node_id(node): dict(node)
        for node in nodes
        if isinstance(node, Mapping) and _node_id(node)
    }
    children = {node_id: [] for node_id in records}
    for node_id, node in records.items():
        parent = _text(node.get("parent"))
        if parent in children and parent != node_id:
            children[parent].append(node_id)
    scenes = []
    for node_id, node in records.items():
        scenes.append(
            {
                "id": node_id,
                "name": _text(node.get("name"), node_id),
                "domain": _text(node.get("domain")),
                "level": _text(node.get("level")),
                "polity": _text(node.get("polity")),
                "kind": _text(node.get("kind")),
                "parent": _text(node.get("parent")),
                "children": sorted(children[node_id]),
                "tags": [
                    str(item)
                    for item in (node.get("tags") or ())
                    if str(item).strip()
                ],
                "description": _text(node.get("description")),
                "relations": {
                    str(key): _number(value)
                    for key, value in _as_mapping(
                        node.get("relations")
                    ).items()
                },
                "relation_axes": {
                    str(target): {
                        str(axis): _number(value)
                        for axis, value in _as_mapping(axes).items()
                    }
                    for target, axes in _as_mapping(
                        node.get("relation_axes")
                    ).items()
                },
            }
        )
    return scenes


def _office_applies(office: Mapping, node: Mapping) -> bool:
    """Подходит ли должность узлу по домену и уровню."""
    levels = [
        _text(item) for item in (office.get("levels") or ())
    ]
    return (
        _text(office.get("domain")) == _text(node.get("domain"))
        and (
            "*" in levels
            or _text(node.get("level")) in levels
        )
    )


def _post_from_office(
    office: Mapping,
    node: Mapping,
    *,
    post_id=None,
) -> dict:
    """Пост кампании из должности мира и узла-места.

    Привязка к персонажу не выдумывается: пост лишь описывает рабочее
    место. ``id`` по умолчанию включает узел, потому что одна должность
    может действовать в нескольких узлах политии.
    """
    node_id = _node_id(node)
    office_id = _text(office.get("id"))
    return {
        "id": post_id or ("%s:%s" % (node_id, office_id)),
        "title": _text(office.get("label"), office_id),
        "organ_id": node_id,
        "node_id": node_id,
        "node_name": _text(node.get("name"), node_id),
        "office_id": office_id,
        "domain": _text(office.get("domain")),
        "level": _text(node.get("level")),
        "levels": [
            _text(item) for item in (office.get("levels") or ())
        ],
        "rank": int(_number(office.get("rank"), 0)),
        "authority": round(
            _clamp(_number(office.get("authority"), 0.0)), 6
        ),
        "skill": _text(office.get("skill")),
        "requires": dict(_as_mapping(office.get("requires"))),
        "connection_kinds": [
            _text(item)
            for item in (office.get("connection_kinds") or ())
        ],
    }


def _posts_for_nodes(nodes, offices) -> List[dict]:
    """Все рабочие места узлов: должность × подходящий узел."""
    result = []
    for node in nodes:
        if not isinstance(node, Mapping) or not _node_id(node):
            continue
        for office in offices:
            if not isinstance(office, Mapping):
                continue
            if not _text(office.get("id")):
                continue
            if _office_applies(office, node):
                result.append(_post_from_office(office, node))
    return result


def _free_posts(start_node, offices, office_id) -> List[dict]:
    """Рабочие места свободного жителя на стартовом узле.

    У свободной стороны один человек, поэтому ``id`` поста — это id
    должности: стартовая должность сразу считается занятой аватаром.
    """
    result = []
    seen = set()
    for post in _posts_for_nodes([start_node], offices):
        item = dict(post)
        item["id"] = item["office_id"]
        if item["id"] in seen:
            continue
        seen.add(item["id"])
        result.append(item)
    start_office_id = _text(office_id)
    if start_office_id and start_office_id not in seen:
        office = next(
            (
                item
                for item in offices
                if isinstance(item, Mapping)
                and _text(item.get("id")) == start_office_id
            ),
            None,
        )
        if office is not None:
            result.insert(
                0,
                _post_from_office(
                    office, start_node, post_id=start_office_id
                ),
            )
    return result


def _organ_from_node(
    node: Mapping,
    nodes_by_id: Mapping,
    side: str,
    *,
    isolate: bool = False,
) -> dict:
    """Собрать орган кампании из узла мира.

    ``isolate`` обнуляет связи: сторона ``free`` состоит из одного узла и
    не должна тянуть рёбра в чужую политию.
    """
    node_id = _node_id(node)
    links: List[str] = []
    if not isolate:
        parent = _text(node.get("parent"))
        parent_node = nodes_by_id.get(parent)
        if parent_node is not None and _polity_side(parent_node) == side:
            links.append(parent)
        for other_id, other in nodes_by_id.items():
            if _text(other.get("parent")) != node_id:
                continue
            if _polity_side(other) == side and other_id != node_id:
                links.append(other_id)
    return {
        "id": node_id,
        "name": _text(node.get("name"), node_id),
        "kind": ORGAN_KIND_BY_DOMAIN.get(
            _text(node.get("domain")), "support"
        ),
        "description": _text(node.get("description")),
        "links": sorted(set(links)),
    }


def _translate_cost(raw) -> Dict[str, float]:
    cost: Dict[str, float] = {}
    for key, value in _as_mapping(raw).items():
        mapped = COST_KEY_MAP.get(str(key), str(key))
        if mapped not in ASSET_KEYS:
            continue
        cost[mapped] = cost.get(mapped, 0.0) + _number(value)
    return {key: round(value, 6) for key, value in cost.items() if value}


def _action_form(action: Mapping) -> str:
    domains = _as_mapping(action.get("actor")).get("domains") or ()
    for domain in domains:
        form = FORM_BY_DOMAIN.get(_text(domain))
        if form:
            return form
    return "information"


def _pick_organ(action: Mapping, organs) -> str:
    """Выбрать орган-исполнитель работы мира.

    Сначала ищется орган того же вида, что домен действия; иначе берётся
    первый орган стороны. Пустой список органов возвращает пустую строку.
    """
    records = [dict(item) for item in organs if isinstance(item, Mapping)]
    if not records:
        return ""
    domains = _as_mapping(action.get("actor")).get("domains") or ()
    for domain in domains:
        kind = ORGAN_KIND_BY_DOMAIN.get(_text(domain))
        if not kind:
            continue
        for organ in records:
            if _text(organ.get("kind")) == kind:
                return _text(organ.get("id"))
    return _text(records[0].get("id"))


def _actions_for_faction(world_actions, organs) -> List[dict]:
    if not organs:
        return []
    return [
        _action_from_world(item, _pick_organ(item, organs))
        for item in world_actions
        if isinstance(item, Mapping) and _text(item.get("id"))
    ]


def _action_from_world(action: Mapping, organ_id: str) -> dict:
    """Перевести действие мира в работу кампании первого среза.

    ``success_chance`` мира — статическая вероятность. В кампании шанс
    логистический, поэтому она переносится в ``base`` того же значения
    (``slope = 0``), а не теряется.
    """
    action_id = _text(action.get("id"))
    target = _as_mapping(action.get("target"))
    chance = _clamp(_number(action.get("success_chance"), 0.5), 0.01, 0.99)
    cost = _translate_cost(_as_mapping(action.get("cost")).get("player"))
    template = {"form": _action_form(action), "duration": 1.0}
    if not cost:
        # У мира есть бесплатные действия: рутина, ремесло, карьера.
        # Работе нужен ненулевой объём, иначе она не собирается; эффекты
        # задаёт обработчик формы, а не стоимость.
        template["amount"] = 1.0
    return {
        "id": action_id,
        "label": _text(action.get("label"), action_id),
        "description": _text(action.get("description")),
        "organ_id": organ_id,
        "target": "rival" if target.get("required") else "self",
        "cost": cost,
        "cooldown": int(_number(action.get("cooldown_days"), 0)),
        "once": bool(action.get("once", False)),
        "chance": {
            "base": round(_logit(chance), 6),
            "slope": 0.0,
            "attack": "influence",
            "defense": "cohesion",
        },
        "template": template,
        "hints": {"essence": action_id},
        "ai": bool(action.get("ai", True)),
        "ai_priority": 1.0,
    }


def _character_from_world(
    character: Mapping,
    nodes_by_id: Mapping,
    fallback_side: str,
    axes=(),
) -> dict:
    node_id = _text(character.get("node_id"))
    node = nodes_by_id.get(node_id)
    side = _polity_side(node) or fallback_side
    character_id = _text(character.get("id"))
    # Кампанийный персонаж — не только BDI: для экрана и разговоров
    # нужны круг общения, подпись должности и стартовые чувства к герою.
    # Всё это остаётся контентом и переносится в запись как есть.
    relations = {
        _text(axis): _number(character.get(axis), 0.0)
        for axis in axes
        if _text(axis) and character.get(axis) is not None
    }
    portrait = _text(
        character.get("portrait"), "characters/%s" % character_id
    )
    health = _number(character.get("health"), 100.0)
    return {
        "id": "world_%s" % character_id,
        "world_id": character_id,
        "name": _text(character.get("name"), character_id),
        "side": side,
        "archetype": "citizen",
        "force": 5.0,
        "post_id": _text(character.get("role")),
        "role": _text(character.get("role")),
        "circle": _text(character.get("circle"), "acquaintance"),
        "tags": [
            _text(tag) for tag in character.get("tags") or () if _text(tag)
        ],
        "scene_id": node_id,
        "portrait": portrait,
        "description": _text(character.get("description")),
        "health": health,
        "sickness": _number(character.get("sickness"), 0.0),
        "wound": _number(character.get("wound"), 0.0),
        "alive": bool(character.get("alive", health > 0.0)),
        "relations": relations,
        "needs": {},
        "personality": {},
    }


def _avatar_character(
    profile: Mapping,
    *,
    node_id: str,
    office_id: str,
) -> dict:
    name = _text(profile.get("name"), "Свободный житель")
    return {
        "id": FREE_AVATAR_ID,
        "name": name,
        "side": FREE_SIDE,
        "archetype": _text(profile.get("archetype_id"), "citizen"),
        "force": 10.0,
        "post_id": office_id,
        "office_id": office_id,
        "scene_id": node_id,
        "is_player": True,
        "description": _text(profile.get("summary")),
        "needs": {},
        "personality": {},
    }


def world_campaign_data(
    world,
    *,
    profile=None,
    node_id=None,
    office_id=None,
    seed=7,
    include_actions=True,
):
    """Собрать данные кампании из конфига дневного мира.

    Функция не меняет ``world`` и не читает файлы: это чистый адаптер
    между двумя формами контента. Ошибки формы (нет узлов, нет стартового
    узла) поднимаются как ``ValueError``, чтобы тест или загрузчик не
    играли в молча другой мир.
    """
    world = dict(world or {})
    profile = dict(profile or {})
    nodes = [
        dict(item)
        for item in (world.get("nodes") or ())
        if isinstance(item, Mapping) and _node_id(item)
    ]
    if not nodes:
        raise ValueError("в мире нет узлов")
    nodes_by_id = {_node_id(item): item for item in nodes}
    world_offices = [
        dict(item)
        for item in (world.get("offices") or ())
        if isinstance(item, Mapping) and _text(item.get("id"))
    ]
    polities = [
        dict(item)
        for item in (world.get("polities") or ())
        if isinstance(item, Mapping) and _text(item.get("id"))
    ]
    if not polities:
        # Мир без политий всё равно должен подниматься: единственная
        # сторона собирается из polity первого узла или из ``world``.
        fallback = _polity_side(nodes[0]) or "world"
        polities = [{"id": fallback, "label": fallback}]
    polity_ids = [_text(item.get("id")) for item in polities]
    world_actions = [
        dict(item)
        for item in (world.get("actions") or ())
        if isinstance(item, Mapping) and _text(item.get("id"))
    ]

    start_node_id = _text(node_id) or _node_id(nodes[0])
    if start_node_id not in nodes_by_id:
        raise ValueError("стартовый узел %r отсутствует" % start_node_id)
    start_node = nodes_by_id[start_node_id]
    start_polity = _polity_side(start_node)
    if start_polity not in polity_ids:
        start_polity = polity_ids[0]

    factions: List[dict] = []
    for index, polity in enumerate(polities):
        side = _text(polity.get("id"))
        polity_nodes = [
            item for item in nodes if _polity_side(item) == side
        ]
        organs = [
            _organ_from_node(item, nodes_by_id, side)
            for item in polity_nodes
        ]
        # Соперник — следующая полития по порядку конфига. Мир не задаёт
        # союз/вражду между политиями, поэтому цикл даёт каждому соседа и
        # не сваливает все работы в одну сторону.
        rival = polity_ids[(index + 1) % len(polity_ids)]
        factions.append(
            {
                "side": side,
                "id": side,
                "name": _text(polity.get("label"), side),
                "kind": _text(polity.get("kind"), "state"),
                "assets": _assets_from_nodes(polity_nodes),
                "organs": organs,
                "posts": _posts_for_nodes(polity_nodes, world_offices),
                "actions": (
                    _actions_for_faction(world_actions, organs)
                    if include_actions
                    else []
                ),
                "rival_side": rival,
            }
        )

    free_organs = [
        _organ_from_node(start_node, nodes_by_id, FREE_SIDE, isolate=True)
    ]
    free_name = _text(profile.get("name"), "Свободный житель")
    factions.append(
        {
            "side": FREE_SIDE,
            "id": FREE_SIDE,
            "name": free_name,
            "kind": "free",
            # Свободный житель — не организация: у него нет коллективной
            # воли, которую можно распустить. Без этого флага тик
            # организации мог «распустить» одинокого героя.
            "no_organization": True,
            "assets": _assets_from_nodes([start_node]),
            "organs": free_organs,
            "posts": _free_posts(
                start_node, world_offices, office_id
            ),
            "actions": (
                _actions_for_faction(world_actions, free_organs)
                if include_actions
                else []
            ),
            "rival_side": start_polity,
        }
    )

    relation_axes = world.get("relation_axes")
    axes = tuple(
        str(axis)
        for axis in (
            relation_axes
            if isinstance(relation_axes, Mapping)
            else {"affinity": 1.0, "trust": 1.0, "fear": 1.0, "respect": 1.0}
        )
    )
    characters: List[dict] = [
        _character_from_world(item, nodes_by_id, start_polity, axes)
        for item in (world.get("characters") or ())
        if isinstance(item, Mapping) and _text(item.get("id"))
    ]
    # Локальная публика сцен — те же люди мира, только объявленные в
    # сценах. Без переноса улица, школа и храм оставались пустыми.
    known_characters = {item["world_id"] for item in characters}
    for scene in world.get("scenes") or ():
        if not isinstance(scene, Mapping):
            continue
        location = _text(scene.get("location"))
        for person in scene.get("public") or ():
            if not isinstance(person, Mapping):
                continue
            person_id = _text(person.get("id"))
            if not person_id or person_id in known_characters:
                continue
            entry = dict(person)
            entry.setdefault("node_id", location)
            characters.append(
                _character_from_world(
                    entry, nodes_by_id, start_polity, axes
                )
            )
            known_characters.add(person_id)
    avatar = _avatar_character(
        profile, node_id=start_node_id, office_id=_text(office_id)
    )
    characters.append(avatar)

    speeds = []
    for value in world.get("time_speeds") or (1, 2, 4, 8):
        speed = _number(value, 0.0)
        if speed >= 1.0 and speed not in speeds:
            speeds.append(speed)
    if not speeds:
        speeds = [1.0]
    cycle_seconds = max(
        1.0, _number(world.get("seconds_per_day"), 86400.0)
    )
    scenario = {
        "mode": "automata",
        "player_side": FREE_SIDE,
        "enemy_side": start_polity,
        "free_avatar": True,
        "avatar_actor": True,
        "actions_per_day": max(
            1, int(_number(world.get("actions_per_day"), 3))
        ),
        "cycle_limit": 0,
        "rivals": {FREE_SIDE: start_polity},
        "realtime": {
            "cycle_seconds": cycle_seconds,
            "turn_seconds": cycle_seconds,
            # Цикл кампании — день мира: от него зависит дневной бюджет
            # действий аватара и смена суток.
            "organization_interval_seconds": cycle_seconds,
            "speeds": speeds,
        },
        "ai_model": {"works_per_tick": 1},
    }
    # Оси и веса отношений — данные мира. Без переноса кампания знала
    # только четыре легаси-оси и теряла романтику, родство, обряд и
    # вассальную верность из разговоров.
    relation_model = {}
    for source_key, target_key in (
        ("relation_axes", "axes"),
        ("relation_effect_weights", "effect_weights"),
        ("relation_forms", "forms"),
    ):
        value = world.get(source_key)
        if isinstance(value, Mapping) and value:
            relation_model[target_key] = dict(value)
    if relation_model:
        scenario["relation_model"] = relation_model
    return {
        "schema": 1,
        "template_id": "agora_free",
        "preset_id": "agora_free",
        "title": _text(world.get("title"), "Свободный мир"),
        "description": _text(world.get("subtitle")),
        "seed": int(_number(seed, 7)),
        "role_id": "free_citizen",
        "leadership": "none",
        "player": {
            "role_id": "free_citizen",
            "faction_id": FREE_SIDE,
            "character_id": FREE_AVATAR_ID,
            "leadership": "none",
        },
        "player_faction_id": FREE_SIDE,
        "player_character_id": FREE_AVATAR_ID,
        "player_identity": dict(profile),
        "avatar": {
            "schema": 1,
            "character_id": FREE_AVATAR_ID,
            "faction_id": FREE_SIDE,
            "office_id": _text(office_id),
            "scene_id": start_node_id,
            "control_mode": "direct",
        },
        "factions": factions,
        "characters": characters,
        "organizations": [],
        "automata": [],
        "environment": {},
        "events": {},
        "playwright": {},
        "scenario": scenario,
        # Стартовые личные ресурсы героя считаются по должности и
        # профилю мира, чтобы влияние/связи/репутация не начинались с
        # нуля там, где WorldEngine их уже выдавал.
        "avatar_resources": _avatar_resources(
            profile,
            start_node,
            next(
                (
                    item
                    for item in world_offices
                    if _text(item.get("id")) == _text(office_id)
                ),
                {},
            ),
        ),
        "scenes": _scenes_from_world(nodes),
        # Личные предметы мира остаются контентом: кампания хранит
        # каталог, а состояние героя — только идентификаторы.
        "items": [
            dict(item)
            for item in world.get("items") or ()
            if isinstance(item, Mapping) and _text(item.get("id"))
        ],
        "max_items": max(1, int(_number(world.get("max_items"), 6))),
        "map": {},
    }


def build_world_campaign(
    world,
    *,
    profile=None,
    node_id=None,
    office_id=None,
    seed=7,
    include_actions=True,
):
    """Собрать ``AutomataCampaign`` из дневного мира.

    Импорт ленивый: адаптер данных не должен тянуть движок кампании в
    тестах и инструментах, которым нужна только форма.
    """
    from .automata import AutomataCampaign

    data = world_campaign_data(
        world,
        profile=profile,
        node_id=node_id,
        office_id=office_id,
        seed=seed,
        include_actions=include_actions,
    )
    return AutomataCampaign(data, seed=seed)


def free_start_entry(storyline, archetype_id=""):
    """Стартовая точка свободного жителя по архетипу.

    Данные живут в сюжете (``free_start``), поэтому новый архетип не
    требует правки Python. Строка вместо объекта считается ``node_id``.
    """
    data = (storyline or {}).get("free_start") or {}
    if not isinstance(data, Mapping):
        return {}
    entry = data.get(_text(archetype_id)) or {}
    if isinstance(entry, str):
        return {"node_id": entry}
    return dict(entry) if isinstance(entry, Mapping) else {}


def free_campaign_from_storyline(
    storyline,
    world,
    *,
    profile=None,
    archetype_id=None,
    seed=None,
):
    """Собрать свободную партию из сюжета и мира.

    Это единая точка входа свободного режима для инструментов и будущего
    экрана: архетип берётся из профиля, стартовые узел и должность — из
    ``free_start``. Сюжет не переписывается.
    """
    profile = dict(profile or {})
    archetype = _text(archetype_id) or _text(profile.get("archetype_id"))
    entry = free_start_entry(storyline, archetype)
    seed_value = (
        seed
        if seed is not None
        else (storyline or {}).get("campaign_seed", 7)
    )
    return build_world_campaign(
        world,
        profile=profile,
        node_id=entry.get("node_id"),
        office_id=entry.get("office_id"),
        seed=seed_value,
    )


__all__ = [
    "FREE_AVATAR_ID",
    "FREE_SIDE",
    "build_world_campaign",
    "free_campaign_from_storyline",
    "free_start_entry",
    "world_campaign_data",
]
