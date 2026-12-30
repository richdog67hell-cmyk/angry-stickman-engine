"""python -m unittest -v   (needs Chromium; no API key, no voice model)"""
import json, unittest
from pathlib import Path
from studio import schema, render

DEMO = json.loads((Path(__file__).parent.parent / "examples/demo.json").read_text())

def story():
    board = json.loads(json.dumps(DEMO))
    words, clock = [], 0.0
    for sc in board["scenes"]:
        sc["t0"], first = clock, len(words)
        for w in sc["narration"].split():
            words.append({"w": w, "t0": clock, "t1": clock + .33}); clock += .36
        clock += .7; sc["t1"] = clock
        for item in sc["beats"] + sc["camera"]:
            item["t"] = words[first + schema.find_phrase(sc["narration"], item["at"])]["t0"]
    return {"scenes": board["scenes"], "words": words, "env": [.5] * int(clock * 30), "fps": 30, "duration": clock}

class Engine(unittest.TestCase):
    def test_demo_passes_rules(self):
        self.assertEqual(schema.validate(json.loads(json.dumps(DEMO)), strict=False)[0], [])

    def test_invented_number_rejected(self):
        board = json.loads(json.dumps(DEMO)); board["scenes"][0]["narration"] += " It costs 999 dollars."
        self.assertTrue(any("999" in e for e in schema.validate(board, "no figures here", strict=False)[0]))

    def test_model_art_cannot_run_code(self):
        with self.assertRaises(Exception):
            schema.clean_svg('<script>alert(1)</script>')
        self.assertNotIn("onload", schema.clean_svg('<rect width="1" height="1" onload="x()"/>'))

    def test_every_frame_draws_and_hands_reach_targets(self):
        with render.Stage(story()) as st:
            bad = st.page.evaluate("""()=>{for(let t=0;t<S.duration;t+=.1){const s=frame(t);if(/NaN|undefined/.test(s))return 'frame '+t;}
              for(const sc of S.scenes)for(const a of Object.values(sc.A))for(const g of a.gestures)if(g.kind==='reach'){
                const h=actorPose(sc,a,g.tc).hands[g.hand],x=sc.posA(a,g.tc)+(g.hand?46:-46),d=Math.hypot(g.to[0]-x,g.to[1]-(FLOOR-310));
                if(d>REACH+2)return 'out of reach by '+(d-REACH);}
              return null;}""")
        self.assertIsNone(bad)

if __name__ == "__main__":
    unittest.main()
