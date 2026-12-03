from ufg.catalog import category_of


FAMILIES = {
    "constant-weight-codes": {
        "title": "Constant-weight codes",
        "summary": (
            "Build the largest possible set of binary words with the same number of ones. "
            "In A(n, d, w), n is the word length, d is the minimum number of positions "
            "where any two words differ, and w is the number of ones in each word."
        ),
        "columns": (("length", "Length"), ("distance", "Min. distance"), ("weight", "Ones")),
        "notation": "A({}, {}, {})",
    },
    "ramsey-numbers": {
        "title": "Ramsey numbers",
        "summary": (
            "Improve the lower bound on R(s, t) by constructing a graph with no clique "
            "of size s and no independent set of size t."
        ),
        "columns": (("clique", "Clique size"), ("independent", "Independent set size")),
        "notation": "R({}, {})",
    },
    "cage-graphs": {
        "title": "Cage graphs",
        "summary": (
            "Find a smaller connected graph where every vertex has the same degree "
            "and the shortest cycle has the specified length, called the girth."
        ),
        "columns": (("degree", "Degree"), ("girth", "Girth")),
        "notation": "({}, {}) cage",
    },
    "strongly-regular-graphs": {
        "title": "Strongly regular graphs",
        "summary": (
            "Construct a graph with the specified number of vertices and a fixed degree. "
            "The other two parameters count the common neighbors of adjacent and nonadjacent pairs."
        ),
        "columns": (("vertices", "Vertices"), ("degree", "Degree"),
                    ("adjacent", "Adjacent"), ("nonadjacent", "Nonadjacent")),
        "notation": "SRG({}, {}, {}, {})",
    },
}

FAMILY_BY_CHECKER = {
    "constant_weight": "constant-weight-codes",
    "ramsey_lower": "ramsey-numbers",
    "ramsey": "ramsey-numbers",
    "cage": "cage-graphs",
    "strongly_regular": "strongly-regular-graphs",
}


def catalog_cards(specs):
    cards, families = [], {}
    for spec in specs:
        card = {"href": f"/p/{spec['id']}", "title": spec["title"], "status": spec["status"],
                "answer": spec["answer"], "category": category_of(spec)}
        verify = spec["verify"]
        checker = verify.get("checker")
        slug = FAMILY_BY_CHECKER.get(checker)
        if slug is None:
            cards.append(card)
            continue
        if slug not in families:
            families[slug] = {**card, **FAMILIES[slug], "href": f"/families/{slug}", "variants": []}
            cards.append(families[slug])
        family = families[slug]
        parameters = verify["parameters"] if checker != "ramsey" else {
            "clique": verify["clique"], "independent": verify["clique"],
        }
        values = tuple(parameters[key] for key, _ in family["columns"])
        family["variants"].append({**card, "parameters": values, "label": family["notation"].format(*values)})
    for family in families.values():
        family["variants"].sort(key=lambda variant: variant["parameters"])
        statuses = {variant["status"] for variant in family["variants"]}
        family["status"] = next(status for status in ("open", "contested", "explained") if status in statuses)
    return cards, families
