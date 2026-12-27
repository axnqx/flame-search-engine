from app.services.relevance_service import rank_documents, rank_slices, score
from app.storage.document import ContentSlice


def test_exact_title_match_ranks_first():
    matches = [
        ContentSlice("reply", "section", "Pump trips after 20 minutes", "Replace the clogged suction filter.", 7),
        ContentSlice("nav", "section", "Site links", "Contact and about us.", 5),
    ]
    ranked = rank_slices("Pump trips after 20 minutes", matches)
    assert ranked[0].slice_id == "reply"
    assert score("pump", "Pump trips", "", "maintenance") > score("pump", "Company values", "", "finance")


def test_role_intent_changes_results_for_the_same_query():
    corpus = [
        {"title": "Cloudflare Workers paid plan pricing", "text": "Minimum monthly charge and extra request cost."},
        {"title": "Cloudflare Workers paid plan runtime limits", "text": "Memory and CPU time allowed for a request."},
        {"title": "Cloudflare Workers customer isolation", "text": "Tenants are isolated and V8 fixes are applied."},
    ]
    finance = rank_documents("Cloudflare Workers paid plan", corpus, "finance")
    engineering = rank_documents("Cloudflare Workers paid plan", corpus, "engineering")
    security = rank_documents("Cloudflare Workers paid plan", corpus, "security")
    assert max(range(3), key=finance.__getitem__) == 0
    assert max(range(3), key=engineering.__getitem__) == 1
    assert max(range(3), key=security.__getitem__) == 2


def test_b9_mobile_kitchen_roles_select_distinct_role_evidence():
    corpus = [
        {"title": "Mobile kitchens for disaster relief", "text": "Rapid shelter and emergency meal logistics."},
        {"title": "Mobile kitchens for outdoor festivals", "text": "Venue permits, crowd capacity, sanitation and vendors."},
        {"title": "Community cooking course", "text": "Local officials offer a mobile kitchen for cooking lessons."},
    ]
    query = "what is a mobile kitchen"
    relief = rank_documents(query, corpus, "disaster relief coordinator")
    festival = rank_documents(query, corpus, "planner of a large open-air festival")
    community = rank_documents(query, corpus, "local official setting up a community cooking course")
    assert max(range(3), key=relief.__getitem__) == 0
    assert max(range(3), key=festival.__getitem__) == 1
    assert max(range(3), key=community.__getitem__) == 2
