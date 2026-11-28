from model.contracts import DecisionQuestions

OUTFIT_QUESTIONS: DecisionQuestions = {
    "occasion": {
        "type": "choice",
        "instructions": (
            "Choose the occasion the target outfit is intended for. Use its metadata "
            "and garments as evidence. Choose unknown if the occasion is unclear."
        ),
        "criteria": {
            "everyday": "Everyday wear, errands or an informal daytime outing.",
            "work": "Office, business meeting or another professional setting.",
            "date": "A romantic date, including a daytime date.",
            "party": "Birthday, party, night out or cocktail reception.",
            "ceremony": "Graduation, christening or a ceremony of unspecified kind.",
            "wedding_guest": "A wedding where the outfit is identified as guest attire.",
            "formal_event": "Gala, ball or formal dinner.",
            "vacation": "Holiday, beach, resort or leisure travel.",
            "sport": "Training, gym or another sporting activity.",
            "unknown": "The available evidence does not identify an occasion.",
        },
    },
    "season": {
        "type": "choice",
        "instructions": (
            "Choose the season the target outfit is intended for. Give priority to "
            "explicit season references in the outfit title or description. "
            "Choose unknown when the outfit could plausibly fit several seasons."
        ),
        "criteria": {
            "spring": "Spring. Light layers, thin cardigans and light trench coats are possible clues.",
            "summer": "Summer. Light linen, sandals, airy clothing and beachwear are possible clues.",
            "autumn": "Autumn or fall. Medium-weight knitwear, ankle boots and transitional jackets are possible clues.",
            "winter": "Winter. Heavy coats, puffers, thick knitwear, gloves and insulated boots are possible clues.",
            "unknown": "The available evidence does not identify a season.",
        },
    },
    "style": {
        "type": "choice",
        "instructions": (
            "Choose the dominant aesthetic of the target outfit using its title and "
            "the combination of garments. If several styles apply, choose the one "
            "best supported by the whole outfit. Choose unknown when evidence is insufficient."
        ),
        "criteria": {
            "casual": "Relaxed, informal combinations such as a T-shirt, jeans and sneakers.",
            "classic": "Traditional combinations such as a blazer, shirt, tailored trousers and loafers.",
            "minimalist": "Clean lines, few details and a restrained color palette.",
            "romantic": "Lace, ruffles, bows, flowing fabrics or a combination of delicate details.",
            "boho": "Flowing silhouettes, embroidery, fringe, crochet or paisley.",
            "preppy": "Collegiate references such as polos, argyle knitwear, pleated skirts and loafers.",
            "grunge": "Combat boots, distressed denim, flannel and informal layering.",
            "streetwear": "An urban-inspired combination of hoodies, oversized pieces, cargo pants, sneakers or graphics.",
            "sporty": "Sports-inspired pieces such as tracksuits, track jackets or technical clothing.",
            "glamorous": "A showy look with sequins, metallic finishes or statement accessories.",
            "unknown": "The available evidence does not identify a dominant aesthetic.",
        },
    },
}
