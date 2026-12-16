# Class names, colours, symptoms and care tips for the plant health detector.

# CNN classes (full set kept for the colour-ensemble fallback)
CNN_CLASSES = [
    "Healthy","Nutrient Deficiency","Disease Detected",
    "Overwatered","Needs Water","Pest Infestation","Root Rot","Dead",
]

# The trained .keras model is binary: index 0 = Healthy, 1 = Unhealthy.
# (Trained on whole-plant houseplant images: healthy vs wilted/unhealthy.)
CNN_BINARY_CLASSES = ["Healthy", "Unhealthy"]

# (colour, emoji, urgency, summary) — colours stored as hex so this module
# carries no dependency on the UI palette.
CNN_CLASS_META = {
    "Healthy":             ("#00e5a0", "✅", "Low",      "The plant shows strong, vibrant green foliage with no visible signs of stress."),
    "Unhealthy":           ("#fbbf24", "⚠", "Medium",   "The plant shows signs of stress — wilting, drooping, or discolouration."),
    "Needs Water":         ("#38bdf8", "💧", "Medium",   "Pale appearance indicates dehydration or too much direct sunlight."),
    "Overwatered":         ("#a78bfa", "🌊", "High",     "Dark, waterlogged tissue — consistent with overwatering."),
    "Disease Detected":    ("#f43f5e", "🦠", "High",     "Extensive browning indicates leaf blight or fungal infection."),
    "Pest Infestation":    ("#fbbf24", "🐛", "Medium",   "Mixed colour patterns — pest damage detected."),
    "Nutrient Deficiency": ("#fbbf24", "⚠", "Medium",   "Significant yellowing indicates nutrient deficiency."),
    "Root Rot":            ("#f43f5e", "⛔", "High",     "Dark tissue at the base — root rot detected."),
    "Dead":                ("#888",    "💀", "Critical", "Very little living tissue detected."),
}
CNN_SYMPTOMS = {
    "Healthy":             ["Predominantly green, healthy-looking foliage","No significant yellowing or browning","Good colour saturation indicates active chlorophyll"],
    "Unhealthy":           ["Wilting or drooping foliage","Discolouration or loss of firmness","Reduced healthy green tissue"],
    "Needs Water":         ["Washed-out, pale colouration across leaf surface","Low colour saturation","Possible wilting or curling"],
    "Overwatered":         ["Dark/blackened tissue detected","Possible soft stem","Brown edges consistent with root rot damage"],
    "Disease Detected":    ["Brown/necrotic tissue across leaf surface","Possible lesions or tip burn","Reduced healthy green tissue"],
    "Pest Infestation":    ["Irregular yellow spots mixed with brown specks","Localised tissue damage from insects","Possible bite marks on leaf surface"],
    "Nutrient Deficiency": ["Yellowing of leaf tissue","Loss of green pigmentation","Possible iron, nitrogen, or magnesium deficiency"],
    "Root Rot":            ["Dark discolouration at stem base","Wilting despite moist soil","Possible unpleasant odour"],
    "Dead":                ["Almost no green tissue visible","Predominantly brown/dry mass","No signs of active growth"],
}
CNN_RECS = {
    "Healthy":             ["Continue your current watering and light schedule.","Rotate the plant every 2 weeks for even light exposure.","Wipe leaves monthly to maximise light absorption.","Monitor for any emerging spots or colour changes."],
    "Unhealthy":           ["Check soil moisture and water if the top 2–3 cm are dry.","Move the plant to appropriate light for its species.","Inspect for pests or disease on leaves and stems.","Remove damaged or dead leaves and monitor for recovery."],
    "Needs Water":         ["Water thoroughly until it drains from the bottom.","If in direct sun, move to bright indirect light.","Check the top 2–3 cm of soil — water when dry.","Consider raising humidity with a pebble tray or misting."],
    "Overwatered":         ["Stop watering immediately and let the soil dry out completely.","Remove the plant from the pot and inspect roots.","Repot in fresh, well-draining mix.","Ensure the new pot has adequate drainage holes."],
    "Disease Detected":    ["Isolate the plant immediately to prevent spread.","Remove all visibly brown leaves with sterilised scissors.","Apply a copper-based fungicide or neem oil.","Reduce overhead watering — water at the base only."],
    "Pest Infestation":    ["Inspect the undersides of leaves for mites, aphids, or scale.","Wipe leaves with a damp cloth and apply neem oil weekly.","Isolate the plant to prevent pest spread.","Introduce beneficial insects if infestation is severe."],
    "Nutrient Deficiency": ["Apply a balanced liquid fertiliser (N-P-K) every 2 weeks.","Check soil pH — nutrient lockout occurs outside 6.0–7.0.","Ensure the plant receives adequate indirect light.","Inspect roots for rot that may be blocking nutrient absorption."],
    "Root Rot":            ["Remove the plant and inspect all roots — cut off any black or mushy parts.","Dust cut roots with cinnamon as a natural antifungal.","Repot in sterile, well-draining mix with added perlite.","Reduce watering frequency and improve pot drainage."],
    "Dead":                ["Check whether any green stems or roots remain.","Cut away all dead material to encourage new growth at the base.","Provide correct watering and light if attempting to revive the plant.","Consider propagating any surviving healthy cuttings."],
}
