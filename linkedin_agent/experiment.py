"""Controlled experiments for the learning loop.

The loop already enforces the proven first-person format. To DISCOVER new wins
(not just confirm old ones) we vary ONE dimension at a time across posts, tag
each post with its arm, and read age-matched results per arm.

First experiment targets the real bottleneck: shares are ~0, so we test which
CLOSING MECHANIC drives engagement/shares. Keep the story identical; vary only
the ending. One variable = clean attribution.
"""

from datetime import datetime

ACTIVE_EXPERIMENT = "closing_mechanic"

EXPERIMENTS = {
    "closing_mechanic": {
        "dimension": "How the post ends (the share/engagement driver)",
        "arms": {
            # Dec 2026: no "tag someone" / "repost this" asks. Two natural endings.
            "simple_question": "End with one short, simple question about the reader's own life.",
            "plain_close": "End on the last true line. No question and no call to action.",
        },
    },
}


def assign_arm(experiment: str = ACTIVE_EXPERIMENT, when: datetime = None) -> str:
    """Deterministically rotate arms by run slot (date + hour), so the 5 daily
    posts spread evenly across arms over time."""
    arms = list(EXPERIMENTS[experiment]["arms"].keys())
    when = when or datetime.now()
    idx = (when.toordinal() * 24 + when.hour) % len(arms)
    return arms[idx]


def arm_instruction(arm: str, experiment: str = ACTIVE_EXPERIMENT) -> str:
    return EXPERIMENTS[experiment]["arms"].get(arm, "")
