# Class names, labels, symptoms and care tips used by the plant health detector.

# Full class set kept for the colour-ensemble fallback.
CNN_CLASSES = [
    "Healthy", "Nutrient Deficiency", "Disease Detected", "Overwatered",
    "Needs Water", "Pest Infestation", "Root Rot", "Dead",
]
CNN_META = {
    "Healthy":             ("Low",      "#00e5a0", "OK",   "Strong green foliage, no stress signs."),
    "Unhealthy":           ("Medium",   "#ffd166", "WARN", "Signs of stress — wilting or discolouration."),
    "Needs Water":         ("Medium",   "#4fc3f7", "H2O",  "Pale appearance indicates dehydration."),
    "Overwatered":         ("High",     "#b48eff", "WET",  "Dark, waterlogged tissue detected."),
    "Disease Detected":    ("High",     "#ff5c6a", "BIO",  "Browning indicates leaf blight or fungal infection."),
    "Pest Infestation":    ("Medium",   "#ffd166", "BUG",  "Yellow spots with brown specks — pest damage."),
    "Nutrient Deficiency": ("Medium",   "#ffd166", "NUT",  "Yellowing indicates nutrient deficiency."),
    "Root Rot":            ("High",     "#ff5c6a", "ROT",  "Dark tissue at base — root rot."),
    "Dead":                ("Critical", "#888888", "RIP",  "Very little living tissue detected."),
}
CNN_SYMPTOMS = {
    "Healthy":             ["Green healthy foliage", "No yellowing or browning", "Good colour saturation"],
    "Unhealthy":           ["Wilting or drooping foliage", "Discolouration or loss of firmness", "Reduced green tissue"],
    "Needs Water":         ["Pale, washed-out leaf surface", "Low colour saturation", "Possible wilting"],
    "Overwatered":         ["Dark/blackened tissue", "Possible soft stem", "Brown edges"],
    "Disease Detected":    ["Brown/necrotic tissue", "Possible lesions or tip burn", "Reduced green tissue"],
    "Pest Infestation":    ["Irregular yellow spots + brown specks", "Localised damage", "Bite marks possible"],
    "Nutrient Deficiency": ["Yellowing leaf tissue", "Loss of green pigmentation", "Iron/nitrogen deficiency possible"],
    "Root Rot":            ["Dark discolouration at stem base", "Wilting despite moist soil", "Possible odour"],
    "Dead":                ["Almost no green tissue", "Predominantly brown/dry mass", "No active growth signs"],
}
CNN_RECS = {
    "Healthy":             ["Continue current care.", "Rotate every 2 weeks.", "Wipe leaves monthly."],
    "Unhealthy":           ["Check soil moisture and water if dry.", "Move to appropriate light.", "Inspect for pests or disease.", "Remove damaged leaves."],
    "Needs Water":         ["Water thoroughly until drainage.", "Move to bright indirect light.", "Check soil moisture daily."],
    "Overwatered":         ["Stop watering immediately.", "Inspect and trim rotted roots.", "Repot in well-draining mix."],
    "Disease Detected":    ["Isolate the plant.", "Remove brown leaves with sterilised scissors.", "Apply fungicide/neem oil."],
    "Pest Infestation":    ["Inspect leaf undersides.", "Wipe leaves with damp cloth + neem oil weekly.", "Isolate from other plants."],
    "Nutrient Deficiency": ["Apply balanced liquid fertiliser every 2 weeks.", "Check soil pH (6.0–7.0).", "Ensure adequate light."],
    "Root Rot":            ["Remove and inspect roots.", "Cut off black/mushy parts.", "Repot in sterile mix, reduce watering."],
    "Dead":                ["Check for any surviving green stems.", "Cut away dead material.", "Propagate any healthy cuttings."],
}
