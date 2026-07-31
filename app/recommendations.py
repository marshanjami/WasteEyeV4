# =============================================================================
# app/recommendations.py
# Rule-Based Disposal Recommendations Engine
# -----------------------------------------------------------------------------
# This file defines disposal guidance for every waste class the model can detect.
# It is purely rule-based — no AI is involved here. Given a predicted class name,
# it returns structured disposal instructions, bin colour, recyclability status,
# and impact points to award the user.
#
# To add or edit guidance for a class, find its entry in DISPOSAL_RULES below
# and update the fields. Nothing else in the codebase needs to change.
# =============================================================================


# ── Disposal Rules Dictionary ──────────────────────────────────────────────────
# Key   : the class name exactly as returned by the model (lowercase)
# Value : a dict with all the guidance fields described below

DISPOSAL_RULES = {

    "plastic": {
        # Whether this material can be recycled
        "recyclable": True,

        # Short label used in history tags e.g. "RECYCLABLE / PLASTIC"
        "category_label": "Recyclable",

        # The bin the user should use
        "bin_colour": "Blue Recycling Bin",

        # Hex colour used to render the bin badge in the UI
        "bin_colour_hex": "#3B82F6",

        # Step-by-step disposal instructions shown on the scan result page
        "steps": [
            "Check the bottom of the item for a recycling number (1–7).",
            "Rinse thoroughly to remove any food residue or liquids.",
            "Flatten or crush the container to save space.",
            "Place in the <strong>Blue Recycling Bin</strong>.",
        ],

        # One-line summary shown on mobile result card
        "summary": "Our AI has identified this as plastic. This material is highly recyclable when clean.",

        # Recommended action label
        "action": "Recycle",

        # Impact points awarded per successful scan of this category
        "impact_points": 15,

        # Colour theme for the result card accent (Tailwind class fragment)
        "accent_color": "green",
    },

    "glass": {
        "recyclable": True,
        "category_label": "Recyclable",
        "bin_colour": "Green Recycling Bin",
        "bin_colour_hex": "#16A34A",
        "steps": [
            "Remove any lids, corks, or metal caps — recycle these separately.",
            "Rinse the bottle or jar to remove food or liquid residue.",
            "Do <strong>not</strong> wrap in paper or place inside bags.",
            "Place carefully in the <strong>Green Recycling Bin</strong>.",
        ],
        "summary": "Our AI has identified this as glass. Glass is 100% recyclable and can be recycled endlessly without quality loss.",
        "action": "Recycle",
        "impact_points": 12,
        "accent_color": "green",
    },

    "metal": {
        "recyclable": True,
        "category_label": "Recyclable",
        "bin_colour": "Blue Recycling Bin",
        "bin_colour_hex": "#3B82F6",
        "steps": [
            "Rinse cans or tins to remove any food residue.",
            "You do not need to remove paper labels — they burn off during processing.",
            "Crush cans lightly to save space if possible.",
            "Place in the <strong>Blue Recycling Bin</strong>.",
        ],
        "summary": "Our AI has identified this as metal. Aluminium and steel are highly valuable recyclables that save significant energy.",
        "action": "Recycle",
        "impact_points": 18,
        "accent_color": "green",
    },

    "paper": {
        "recyclable": True,
        "category_label": "Recyclable",
        "bin_colour": "Blue Recycling Bin",
        "bin_colour_hex": "#3B82F6",
        "steps": [
            "Ensure paper is dry and free from food contamination.",
            "Remove any plastic windows from envelopes before recycling.",
            "Flatten cardboard boxes to save space.",
            "Place in the <strong>Blue Recycling Bin</strong>.",
        ],
        "summary": "Our AI has identified this as paper or cardboard. Paper is easily recyclable when kept clean and dry.",
        "action": "Recycle",
        "impact_points": 10,
        "accent_color": "green",
    },

    "organic": {
        "recyclable": False,
        "category_label": "Non-Recyclable",
        "bin_colour": "Green Compost Bin",
        "bin_colour_hex": "#15803D",
        "steps": [
            "Do <strong>not</strong> place organic waste in the recycling bin.",
            "Separate food scraps from packaging before disposal.",
            "Place in the <strong>Green Compost Bin</strong> or compost heap.",
            "Consider home composting to turn food waste into garden fertiliser.",
        ],
        "summary": "Our AI has identified this as organic waste. Composting organic waste reduces landfill methane emissions significantly.",
        "action": "Compost",
        "impact_points": 8,
        "accent_color": "yellow",
    },

    "ewaste": {
        "recyclable": False,
        "category_label": "Non-Recyclable",
        "bin_colour": "E-Waste Collection Point",
        "bin_colour_hex": "#7C3AED",
        "steps": [
            "Do <strong>not</strong> place e-waste in any household bin.",
            "Remove or wipe any personal data from devices before disposal.",
            "Locate your nearest NEMA-registered e-waste collection point.",
            "Drop off at an authorised <strong>E-Waste Collection Centre</strong>.",
        ],
        "summary": "Our AI has identified this as electronic waste. E-waste contains hazardous materials and must be disposed of at authorised collection points.",
        "action": "Drop Off at E-Waste Centre",
        "impact_points": 20,
        "accent_color": "purple",
    },
}


def get_recommendation(predicted_class: str) -> dict:
    """
    Returns the full disposal recommendation for a predicted waste class.

    If the class is not found in DISPOSAL_RULES (which should not happen in
    normal operation), a safe fallback is returned so the app never crashes.

    Args:
        predicted_class : The class name returned by the model (e.g. 'plastic').

    Returns:
        A dict with all recommendation fields (see DISPOSAL_RULES above).
    """
    class_key = predicted_class.lower().strip()

    if class_key in DISPOSAL_RULES:
        return DISPOSAL_RULES[class_key]

    # Fallback for unexpected class names
    return {
        "recyclable": False,
        "category_label": "Unknown",
        "bin_colour": "General Waste Bin",
        "bin_colour_hex": "#6B7280",
        "steps": [
            "This item could not be classified with certainty.",
            "When in doubt, place in the <strong>General Waste Bin</strong>.",
            "Avoid contaminating recycling streams with unidentified items.",
        ],
        "summary": "This item could not be confidently classified. Please dispose of it carefully.",
        "action": "General Waste",
        "impact_points": 5,
        "accent_color": "gray",
    }


def get_history_tag(predicted_class: str) -> dict:
    """
    Returns just the tag label and style for the history page list.
    This keeps the history table display logic simple in the template.

    Args:
        predicted_class : The class name returned by the model.

    Returns:
        A dict with 'label' (e.g. "RECYCLABLE / PLASTIC") and
        'recyclable' (bool) for choosing the right tag style.
    """
    rec = get_recommendation(predicted_class)
    label = f"{rec['category_label'].upper()} / {predicted_class.upper()}"
    return {
        "label": label,
        "recyclable": rec["recyclable"],
        "category_label": rec["category_label"],
    }