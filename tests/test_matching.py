def test_extract_skills_whole_words_and_canonical_names(rb):
    text = "Senior engineer: python, Node.js, C++, AWS and Agile. Must maintain detail."
    assert rb.extract_skills(text) == ["Python", "C++", "Node.js", "AWS", "Agile"]


def test_ai_is_not_found_inside_other_words(rb):
    assert rb.extract_skills("maintain the detail of the email") == []
    assert rb.extract_skills("Experience with AI systems") == ["AI"]


def test_java_is_not_found_inside_javascript(rb):
    assert rb.extract_skills("JavaScript developer") == ["JavaScript"]


def test_find_job_matches_scores_against_job_skills(rb):
    jd_skills, matched, missing, score = rb.find_job_matches(
        ["Python", "Docker", "SQL"], "Python, React, Docker and AWS")
    assert jd_skills == ["Python", "React", "Docker", "AWS"]
    assert matched == ["Python", "Docker"]
    assert missing == ["React", "AWS"]
    assert score == 50


def test_parse_resume_text(rb):
    parsed = rb.parse_resume_text("Priya Sharma\npriya@example.com\nSkilled in Python and Docker.")
    assert parsed["name"] == "Priya Sharma"
    assert parsed["email"] == "priya@example.com"
    assert parsed["skills"] == ["Python", "Docker"]


def test_verdict_thresholds(rb):
    assert rb.verdict_for(70)[2] == "Strong match"
    assert rb.verdict_for(40)[2] == "Partial match"
    assert rb.verdict_for(39)[2] == "Low match"
