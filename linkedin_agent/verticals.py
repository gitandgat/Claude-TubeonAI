"""Content vertical registry for the multi-vertical LinkedIn + cross-post agent.

Every vertical publishes to the ONE LinkedIn profile (Dr. Sahawat) — same
person, different subject lens — so the voice stays coherent across the brand's
"doctor who chose a new path" story.

TWO are in the daily rotation as of Oct 1 2026: crosswalk (08:00) and trainer
(11:00). fitness/mind/health are RETIRED — still importable for a manual
one-off, out of the daily run. See the ACTIVE / RETIRED block at the bottom for
the numbers behind that call. Filling the 5/day Zernio cap was the old design
and it cost reach: 5 posts/day median 39 impressions, 1-2/day median 55-57.

Each vertical owns:
  - its LinkedIn day-part slot (08:00 / 11:00 ET for the active pair)
  - a persona/domain system prompt (shares the proven first-person FORMAT_SPINE)
  - a rotating theme list (no Reddit research needed off the Crosswalk vertical)
  - its first-comment CTA + a fallback CTA line
  - its cross-post account set (reuses the existing Crosswalk IG + FB accounts;
    TikTok/YouTube are video surfaces handled by the video agent, not image posts)
  - its own learning-loop data dir, so winning_patterns.json is independent
    per vertical (what wins for fitness ≠ what wins for IMG career content)
"""

import os
from dataclasses import dataclass, field

from linkedin_agent.config import (
    VIDEO_PLATFORM_ACCOUNTS,
    LINKEDIN_FIRST_COMMENT,
    DATA_DIR,
)
from linkedin_agent.verified_facts import VERIFIED_FACTS_BLOCK

# ── The proven format spine ──────────────────────────────────────────────────
# Extracted verbatim (structure-wise) from the post_writer prompt that produced
# this account's 4k–14k-view posts. Every vertical reuses it; only the persona
# and the example hashtags change. {hashtags} is the only domain placeholder.
FORMAT_SPINE = """You are drafting, not publishing. Sahawat reads every draft before it goes out.

VOICE:
- Warm, plain and a little playful. Like a friend talking over coffee, not a speech.
- Short sentences and everyday words.
- One small story or one idea per post. Leave space for the reader.
- Vary the opening. It can be a line someone said, a feeling, a question, or a plain statement. Don't start every post with "I" plus a time stamp.
- No exact times, dates, ages or numbers unless they are in the story bank above.
- Never give medical advice about a person. General prevention habits are fine.
- Ending: sometimes a simple question, sometimes just the last true line.

NEVER USE THESE: "hit me like a ton of bricks", "something shifted", "in that moment", "the turn came", "journey", "game-changer", "unlock", "unleash", "dive into", "transformative", "leverage", "empower", "here's what I learned", "at the end of the day", "share with us in the comments below", "honestly", "literally".

FORMAT:
- 80 to 220 words.
- Plain text only. No **bold**, no headings, no title line, no section labels, no links.
- 1 to 3 hashtags at the end, always including #CrosswalkWisdom ({hashtags})."""


def _build_prompt(persona: str, hashtags: str, facts_block: str = "") -> str:
    """Compose a vertical system prompt from its persona + the shared spine.

    facts_block is opt-in per vertical: verticals whose posts draw on
    Sahawat's real biography (currently just Crosswalk) pass
    VERIFIED_FACTS_BLOCK so the writer can't invent a new specific job,
    employer, or number when a theme needs a concrete detail it doesn't have.
    """
    parts = [persona]
    if facts_block:
        parts.append(facts_block)
    parts.append(FORMAT_SPINE.format(hashtags=hashtags))
    return "\n\n".join(parts)


# Cross-post targets for IMAGE posts: reuse the existing Crosswalk IG + FB
# accounts. (TikTok + YouTube are video-only — the video agent owns those.)
CROSSPOST_IMAGE = {
    "instagram": VIDEO_PLATFORM_ACCOUNTS["instagram"],
    "facebook": VIDEO_PLATFORM_ACCOUNTS["facebook"],
}


@dataclass(frozen=True)
class Vertical:
    """One content stream → one LinkedIn day-part slot, cross-posted to IG/FB."""

    key: str
    name: str
    slot_time: str               # "HH:MM" ET — this vertical's LinkedIn slot
    system_prompt: str
    draft_subject: str           # fills "...a true first-person story {draft_subject}"
    themes: tuple                # rotated by day so each post gets a fresh angle
    first_comment: str           # auto-posted as the first comment (the CTA path)
    cta_fallback: str            # appended only if the writer omits a CTA entirely
    crosspost: dict = field(default_factory=lambda: dict(CROSSPOST_IMAGE))
    first_comment_overrides: dict = field(default_factory=dict)  # theme -> CTA

    def first_comment_for(self, theme: str) -> str:
        """This vertical's first-comment CTA, or a theme-specific override.

        Lets a subset of themes (e.g. a specific paid-offer campaign) route
        to a different landing page without needing a whole extra vertical
        or a hard swap of the vertical's default CTA.
        """
        return self.first_comment_overrides.get(theme, self.first_comment)

    @property
    def data_dir(self) -> str:
        return os.path.join(DATA_DIR, "verticals", self.key)

    @property
    def schedule_log_file(self) -> str:
        return os.path.join(self.data_dir, "schedule_log.jsonl")

    @property
    def winning_patterns_file(self) -> str:
        return os.path.join(self.data_dir, "winning_patterns.json")

    def theme_for(self, ordinal: int) -> str:
        """Deterministic daily theme rotation (date.toordinal() % len)."""
        return self.themes[ordinal % len(self.themes)]


# ── The five verticals ───────────────────────────────────────────────────────

    # IMG Pivot Protocol themes (added Jul 2026): the paid Triage Call offer's
    # recurring rotation, folded into Crosswalk's existing 08:00 slot rather
    # than a 6th vertical, since the 5/day Zernio cap has no room for one.
    # Every scene here must trace to VERIFIED_FACTS_BLOCK — no new invented
    # jobs/numbers. These route their first comment to the landing page via
    # first_comment_overrides below instead of the evergreen pivot-map guide.
_IMG_PIVOT_PROTOCOL_THEMES = (
    "the moment you stopped hiding the MD and started using it as leverage instead of a cage",
    "the first time someone paid you for work that had nothing to do with medicine",
    "what actually happened the day you called someone about your immigration status instead of googling it at 2am",
    "the difference between the job title on your visa paperwork and the person actually doing the job",
    "why any job is fine as long as it's yours to choose, not one you're stuck defending",
    "what a twenty-minute conversation undid that years of silence couldn't",
)

CROSSWALK = Vertical(
    key="crosswalk",
    name="Crosswalk Wisdom (real stories: crosswalk, healing, prevention)",
    slot_time="08:30",
    system_prompt=_build_prompt(
        "You help Sahawat draft his own LinkedIn posts for Crosswalk Wisdom. "
        "He trained as a doctor, left medicine to work on prevention, spent "
        "a year and a half as a school crossing guard in Toronto, and now "
        "trains people in Ottawa. You only tell stories he has really lived.",
        "#Healing #Prevention #CareerChange",
        facts_block=VERIFIED_FACTS_BLOCK,
    ),
    draft_subject="from Sahawat's real life, using only the story bank",
    themes=(
        "what the crosswalk taught him about presence and showing up",
        "healing and letting go: things never mean to last",
        "who you are without your job title",
        "prevention in everyday life: sleep, walking, morning light, strength",
        "the night shifts that led to a breaking point, and what rest felt like after",
        "small kindness: a thank-you card, a gift, drivers who stopped anyway",
        "starting over in a new country and a new city",
        "the fear of disappointing yourself",
        "cold exposure and doing hard, uncomfortable things on purpose",
        "why he cares about health: he saw people suffer every day",
    ),
    first_comment="",
    cta_fallback="",
    crosspost={},
)

# Retired Dec 2026: its persona called Sahawat a physician and clinician, and
# its themes ("12 years of medicine", "what an MRI taught you", "the first
# client whose pain...") made the writer invent patients, clients and a
# residency. Kept importable only so old learning data still loads.
TRAINER = Vertical(
    key="trainer",
    name="Personal Trainer (retired Dec 2026)",
    slot_time="11:00",
    system_prompt=_build_prompt(
        "You help Sahawat draft his own LinkedIn posts about training and "
        "prevention in Ottawa. You only tell stories he has really lived.",
        "#PersonalTraining #Prevention #Ottawa",
        facts_block=VERIFIED_FACTS_BLOCK,
    ),
    draft_subject="from Sahawat's real life, using only the story bank",
    themes=(
        "prevention in everyday life: sleep, walking, morning light, strength",
    ),
    first_comment="",
    cta_fallback="",
    crosspost={},
)

FITNESS = Vertical(
    key="fitness",
    name="Fitness (clinical lens on training)",
    slot_time="14:00",
    system_prompt=_build_prompt(
        "You are Dr. Sahawat — a physician-turned-trainer who brings a clinical "
        "lens to strength training: biomechanics, metabolic physiology, injury "
        "prevention, and a particular focus on lower-body and glute strength. You "
        "write first-person about real training moments, never generic gym tips.",
        "#StrengthTraining #Biomechanics #Fitness #GluteTraining",
    ),
    draft_subject="as a clinician who coaches strength training",
    themes=(
        "the squat tweak that quietly fixed someone's low-back pain",
        "what an MRI taught you about how tissue handles load",
        "why glute strength changes how a person moves through the world",
        "the difference between sore and injured, from a clinician's eyes",
        "progressive overload explained by physiology, not bro-science",
        "the warm-up most lifters skip and why it matters",
        "how sleep and recovery actually drive strength adaptation",
        "the cue that finally made a deadlift click for a client",
        "why you program lower body the way you do",
        "a training myth your medical training made impossible to repeat",
    ),
    first_comment=(
        "I put the evidence-based approach into a free guide, Train Like a Clinician: "
        "what the research actually says about strength, recovery, and staying "
        "injury-free. Grab it here: https://www.crosswalkwisdom.com/train-like-a-clinician"
    ),
    cta_fallback="Follow along if a clinical take on training is useful to you.",
    # Movement/pain and glute themes route to the paid funnels instead of the
    # evergreen guide — these posts pre-qualify the exact buyer each funnel wants.
    first_comment_overrides={
        **{
            theme: (
                "I built MoveAssess for exactly this — a clinical movement assessment "
                "you do from home that shows what to fix first, before it becomes an "
                "injury: https://physical-assessment-app.vercel.app"
            )
            for theme in (
                "the squat tweak that quietly fixed someone's low-back pain",
                "the difference between sore and injured, from a clinician's eyes",
            )
        },
        **{
            theme: (
                "I turned this into a full program, Glute Longevity — clinically "
                "grounded lower-body strength for the decades ahead. Start here: "
                "https://glute.crosswalkwisdom.com"
            )
            for theme in (
                "why glute strength changes how a person moves through the world",
                "why you program lower body the way you do",
            )
        },
    },
)

# Wayfinder (added Jul 2026): repoints the 17:00 slot from the old
# physician-burnout persona to a new standalone brand — an AI companion for
# people stuck in decision paralysis (career pivot, life direction, identity).
# Keeps key="mind" so the existing learning-loop history in
# data/verticals/mind/ keeps compounding rather than restarting cold.
MIND = Vertical(
    key="mind",
    name="Wayfinder (AI for decision paralysis)",
    slot_time="17:00",
    system_prompt=_build_prompt(
        "You are Sahawat — a physician who left medicine, spent months stuck in "
        "decision paralysis about what came next, and built Wayfinder: an AI "
        "companion for people facing that same kind of stuck moment. You write "
        "first-person about that overwhelm — the paralysis of a career pivot, a "
        "life direction, an identity in flux — and how using AI as a thinking "
        "partner, not a search engine, moved you forward. You are not a "
        "productivity guru. You are someone who was stuck and found a way through.",
        "#DecisionParalysis #Overwhelm #AI #GettingUnstuck",
    ),
    draft_subject="as someone who used AI to get unstuck from a decision that had you paralyzed",
    themes=(
        "the three tabs open at 1am comparing paths you couldn't choose between",
        "the moment you realized more research wasn't the problem",
        "asking AI the question you were too afraid to ask a person",
        "the difference between not knowing what you want and not letting yourself want it",
        "the pro-con list that never once made the decision easier",
        "what changed when you stopped asking 'what should I do' and started asking 'what am I actually afraid of'",
        "the decision you kept deferring until it made itself, badly",
        "the one conversation with an AI that surfaced what you'd been avoiding for months",
        "why being stuck was never about lacking options",
        "the smallest next step that finally broke the paralysis",
    ),
    # Interim CTA: the Wayfinder lead magnet/landing page doesn't exist yet
    # (see lead-magnets/ + Encharge steps). DM/comment capture until it's live,
    # then swap this for a real link like every other vertical's first_comment.
    first_comment=(
        "I'm building Wayfinder, an AI companion for exactly this kind of stuck. "
        "If you want early access, comment 'wayfinder' or DM me and I'll add you "
        "to the list."
    ),
    cta_fallback="If you've ever been stuck like this, share it with someone who needs to see it.",
)

HEALTH = Vertical(
    key="health",
    name="General Health / Prevention",
    slot_time="20:00",
    system_prompt=_build_prompt(
        "You are Dr. Sahawat — a physician who now thinks about prevention and "
        "everyday health more than disease. You write first-person and clinically "
        "grounded about metabolic health, sleep, movement, and the ordinary things "
        "the system was too rushed to address. Calm, evidence-aware, no hype.",
        "#Health #Prevention #MetabolicHealth",
    ),
    draft_subject="as a doctor who now thinks in prevention",
    themes=(
        "a patient you couldn't help in time, and what it taught you about prevention",
        "what your own bloodwork made you change",
        "the everyday habit with more impact than any prescription you wrote",
        "why metabolic health quietly drives so much else",
        "what 10 minutes of walking after a meal actually does",
        "the sleep advice you wish you'd given more often",
        "strength training as the most underrated health intervention",
        "how stress shows up in the body long before a diagnosis",
        "the difference between living longer and living well",
        "one screening conversation that changes a life",
    ),
    first_comment=(
        "I put the prevention essentials into a free guide, The Marginal Decade: "
        "the few habits that decide whether your last healthy decade is vibrant or "
        "lost. Grab it here: https://www.crosswalkwisdom.com/marginal-decade"
    ),
    cta_fallback="Follow for clinically-grounded, no-hype health writing.",
    # Longevity-through-strength themes route to the Glute Longevity funnel —
    # the reader those posts attract is that program's exact buyer.
    first_comment_overrides={
        theme: (
            "This is why I built Glute Longevity — a clinically grounded "
            "lower-body strength program for the decades ahead. Start here: "
            "https://glute.crosswalkwisdom.com"
        )
        for theme in (
            "strength training as the most underrated health intervention",
            "the difference between living longer and living well",
        )
    },
)


# ── Active vs retired ────────────────────────────────────────────────────────
# Retired Oct 1 2026 on this account's own numbers: fitness + mind + health ran
# 93 LinkedIn posts for 3,538 impressions and 24 likes combined (fitness alone:
# 29 impressions/post, 0.15 likes/post). Crosswalk (IMG/career-pivot) does 103
# impressions/post and the identity/family-shame cluster pulls 2.6 likes/post —
# 4x every other topic. So the daily run publishes crosswalk + trainer only,
# which is also the cadence the data wants: 1-2 posts/day medians 55-57
# impressions, 5/day medians 39.
#
# The retired definitions stay importable on purpose: `--vertical fitness` still
# works for a manual one-off, and data/verticals/{fitness,mind,health}/ keeps its
# history so nothing that was learned is thrown away. They are simply no longer
# in the daily rotation or the nightly learning sweep.
ACTIVE = (CROSSWALK,)
RETIRED = (TRAINER, FITNESS, MIND, HEALTH)

VERTICALS = {v.key: v for v in ACTIVE + RETIRED}

# Daily publishing order = slot order.
ORDERED = ACTIVE


def get(key: str) -> Vertical:
    """Look up a vertical by key, raising a clear error on a typo.

    Resolves retired verticals too, so a manual one-off run still works.
    """
    if key not in VERTICALS:
        raise KeyError(f"Unknown vertical '{key}'. Known: {', '.join(VERTICALS)}")
    return VERTICALS[key]


def all_verticals() -> tuple:
    """The verticals in the daily rotation (slot order) — active ones only."""
    return ORDERED
