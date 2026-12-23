# S0E00 "Test rod": the two-shot test episode (EPT, D-147). Never published, never in content/: tools/episode/test_episode.py builds it in a
# temporary copy of the repo and runs every episode tool on it. Same shape as s1e01_data.py; own words, facts only from card E05.02.01.
# EDIT: keep it to two shots and one cut; three ideas of 20 s are the least chapters.py accepts (YouTube: ≥ 3 cues).

EPISODE, TITLE = "S0E00", "Test rod"
WPM = 143
SPEC = 2
PROFILES = {"lesson": {"name": "Test cut", "frame": "16:9 (1280×720)", "level": "MBBS", "depth": "test", "type": "Test", "length_target": [60, 80], "language": "English", "host": "none"}}
_F = lambda *n: [f"E05.02.01#f{i}" for i in n]
SCRIPTS = {"lesson": [
    dict(id="L01", seg="Open", shot="T01", text="Where does the solid rod under the back come from?", facts=[], hold=0.6, kind="question"),
    dict(id="L02", seg="Open", shot="T01", text="First, meet the notochord, the rod itself.", facts=_F(3), new=["notochord"], hold=2.0, kind="primer"),
    dict(id="L03", seg="1 The rod", shot="T01", text="Cut across, it is solid all the way through, with no space inside. It runs along the midline, right under the layer that will make the nervous system.", facts=_F(3, 5), hold=2.0),
    dict(id="L04", seg="2 The roll", shot="T02", text="Now go back. There is no rod yet, only a flat plate lying in the bottom layer. Then the plate lifts off. It rolls up along its length, and it closes. Now it is a solid notochord, and the layer below is whole again.", facts=_F(2, 3), scene_refs=["S-X X1"], hold=2.0),
    dict(id="L05", seg="3 The end", shot="T02", text="So what is left of it later? In adults only small bits remain. They sit in the soft centre of each disc of the spine. The rest is gone, but for a while it gave the signals that helped to build the spine around it.", facts=_F(5, 7), hold=2.0),
]}
IDEAS = {"lesson": [
    dict(id="S0E00.L.i01", frm="L01", to="L03", objective="Say what the notochord is", check_by="E05.02.01", title="The rod", next_q="How did it roll up?"),
    dict(id="S0E00.L.i02", frm="L04", to="L04", objective="Say how the notochord forms", check_by="E05.02.01", title="Plate to rod", next_q="What is left of it?"),
    dict(id="S0E00.L.i03", frm="L05", to="L05", objective="Say what remains of it", check_by="E05.02.01", title="What is left"),
]}
PRIMER = {"lesson": {"parts": [{"term": "notochord", "line": "L02", "card": "E05.02.01", "token": "meso", "view": "cut across"}], "hold": 2.0, "target_s": 5.5}}
REVIEW, CORE, RETIRED, SHOTS_RETIRED = {}, ["E05.02.01"], [], []
KNOWN = {"lesson": ["bottom layer"]}
LEXICON = ["notochord", "endoderm", "mesoderm"]
PRONUN = [("notochord", "NOH-toh-kord", "ˈnoʊtəkɔrd")]
NEEDS = {"T1": "nothing new: a need id, to test that needs pass through"}
SHOTS = [
    dict(id="T01", kind="3D", scene="sc-E05.02.01", day="18", view="cut across, from the head", what="The rod in the cut disc", labels=["Notochord"], tag="Simplified", needs=[], reuse="S1E01/S17"),
    dict(id="T02", kind="3D", scene="sc-E05.02.01", day="16.6→17.2", view="the same cut", what="The plate lifts off and rolls up", labels=["Rolled rod"], tag="Simplified", needs=["T1"], rows=["test"]),
]
TWISTERS = ["L02: 'notochord, the rod' — breathe at the comma"]
SHOT_RULES = ["Test episode: two shots, no host."]
LEFT_OUT = ["Everything: this episode only tests the tools."]
