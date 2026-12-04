def candidate(name, email, skills):
    return {"name": name, "email": email, "skills": skills, "parsed_resume": ""}


def test_reupload_updates_the_same_person(rb):
    rb.add_candidate_to_db(candidate("Jane Doe", "jane@example.com", ["Python"]))
    rb.add_candidate_to_db(candidate("Jane Doe", "JANE@example.com", ["Python", "AWS"]))
    people = rb.load_candidates()
    assert len(people) == 1
    assert people.iloc[0]["skill_list"] == ["Python", "AWS"]


def test_candidates_without_email_are_kept_separately(rb):
    rb.add_candidate_to_db(candidate("A One", "Not Found", ["SQL"]))
    rb.add_candidate_to_db(candidate("B Two", "Not Found", ["Java"]))
    assert len(rb.load_candidates()) == 2


def test_delete_candidate_removes_all_their_records(rb):
    rb.add_candidate_to_db(candidate("Jane Doe", "jane@example.com", ["Python"]))
    rb.add_candidate_to_db(candidate("Raj Patel", "raj@example.com", ["SQL"]))
    rb.delete_candidate("jane@example.com")
    assert list(rb.load_candidates()["name"]) == ["Raj Patel"]
