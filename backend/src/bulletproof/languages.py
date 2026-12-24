"""The languages a CV can be written in, with the text the templates print."""

from __future__ import annotations

NAMES = {"en": "English", "it": "Italian"}

LABELS = {
    "en": {
        "summary": "Summary",
        "experience": "Experience",
        "skills": "Skills",
        "education": "Education",
        "certifications": "Certifications",
        "languages": "Languages",
        "draft": "DRAFT - not approved",
    },
    "it": {
        "summary": "Profilo",
        "experience": "Esperienza",
        "skills": "Competenze",
        "education": "Formazione",
        "certifications": "Certificazioni",
        "languages": "Lingue",
        "draft": "BOZZA - non approvata",
    },
}

# Used when the person has not written their own translation in the profile.
COMMON = {"it": {"Present": "Presente"}}
