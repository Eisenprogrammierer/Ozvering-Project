from .checkpoints import (
    CHECKPOINT_DIR_ENV,
    DEFAULT_CHECKPOINT_DIR,
    checkpoint_kind,
    default_checkpoint_dir,
    find_checkpoint,
    is_loadable,
    list_checkpoints,
    resolve_checkpoint,
)
from .policies import (
    BDIPolicy,
    CHECKPOINT_VERSION,
    DUEL_CHECKPOINT_VERSION,
    DUEL_FEATURE_COUNT,
    OPPONENT_STAT_SLOTS,
    OpponentModel,
    DuelMLPPolicy,
    FEATURE_COUNT,
    MLPPolicy,
    QTablePolicy,
    RandomPolicy,
    checkpoint_version,
    default_actions,
    features,
    load_policy,
    make_policy,
    supports_campaign,
)


def __getattr__(name):
    """Лениво отдавать легаси-политику, не загружая warfare_support."""
    if name == "PolicyAgent":
        from .legacy import PolicyAgent

        return PolicyAgent
    raise AttributeError("module %r has no attribute %r" % (__name__, name))


__all__ = [
    "BDIPolicy",
    "DuelMLPPolicy",
    "CHECKPOINT_DIR_ENV",
    "CHECKPOINT_VERSION",
    "DUEL_CHECKPOINT_VERSION",
    "DUEL_FEATURE_COUNT",
    "OPPONENT_STAT_SLOTS",
    "DEFAULT_CHECKPOINT_DIR",
    "FEATURE_COUNT",
    "OpponentModel",
    "MLPPolicy",
    "PolicyAgent",
    "QTablePolicy",
    "RandomPolicy",
    "checkpoint_kind",
    "checkpoint_version",
    "default_actions",
    "default_checkpoint_dir",
    "features",
    "find_checkpoint",
    "is_loadable",
    "list_checkpoints",
    "load_policy",
    "make_policy",
    "resolve_checkpoint",
    "supports_campaign",
]
